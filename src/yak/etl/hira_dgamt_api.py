from __future__ import annotations

import argparse
import datetime
import math
import os
import time
import xml.etree.ElementTree as ET
from urllib.parse import unquote

import httpx
import pandas as pd
from dotenv import load_dotenv

from yak.bronze import BronzeWriter
from yak.db import parse_yyyymmdd, upsert_dataframe

load_dotenv()

DEFAULT_DGAMT_URL = (
    "https://apis.data.go.kr/B551182/dgamtCrtrInfoService1.2/getDgamtList"
)
FALLBACK_DATE = datetime.date(1900, 1, 1)


def get_api_config() -> tuple[str, str]:
    api_key = os.environ.get("DATA_GO_KR_API_KEY", "").strip()
    if not api_key or api_key == "your_api_key_here":
        raise RuntimeError(".env 파일에 DATA_GO_KR_API_KEY를 먼저 입력해 주세요.")
    api_url = os.environ.get("HIRA_PRICE_URL", DEFAULT_DGAMT_URL).strip()
    return api_url, unquote(api_key)


def clean_text(val: object) -> str | None:
    if val is None:
        return None
    text = str(val).strip()
    return text if text else None


def fetch_page(
    client: httpx.Client,
    api_url: str,
    service_key: str,
    page_no: int,
    num_of_rows: int = 1000,
    apply_date: str | None = None,
    max_retries: int = 8,
) -> tuple[int, list[dict[str, str]]]:
    params: dict[str, str | int] = {
        "ServiceKey": service_key,
        "pageNo": page_no,
        "numOfRows": num_of_rows,
    }
    if apply_date:
        params["adtStaDd"] = apply_date
    else:
        params["itmNm"] = "%"

    last_err: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            resp = client.get(api_url, params=params, timeout=40.0)
            resp.raise_for_status()
            root = ET.fromstring(resp.text)

            err_hdr = root.find("cmmMsgHeader")
            if err_hdr is not None:
                msg = (
                    err_hdr.findtext("returnAuthMsg")
                    or err_hdr.findtext("errMsg")
                    or ""
                ).strip()
                raise RuntimeError(f"HIRA 게이트웨이 오류: {msg}")

            code = (root.findtext(".//header/resultCode") or "").strip()
            if code != "00":
                msg = (root.findtext(".//header/resultMsg") or "").strip()
                raise RuntimeError(f"HIRA 약가 API 오류 (code={code}, msg={msg})")

            total_str = (root.findtext(".//body/totalCount") or "0").strip()
            total_count = int(total_str) if total_str.isdigit() else 0

            items = [
                {child.tag: (child.text or "").strip() for child in item_el}
                for item_el in root.findall(".//body/items/item")
            ]
            return total_count, items
        except (httpx.HTTPError, ET.ParseError, RuntimeError) as err:
            last_err = err
            if attempt < max_retries:
                if "ResourceLimitException" in str(err):
                    wait_sec = min(30.0, 5.0 * (2 ** (attempt - 1)))
                else:
                    wait_sec = 2.0 * attempt
                print(
                    f"  [경고] page {page_no} 실패 ({err}) -> {wait_sec:.1f}초 후 재시도 "
                    f"({attempt}/{max_retries})"
                )
                time.sleep(wait_sec)
    raise RuntimeError(f"page {page_no} 최종 실패: {last_err}") from last_err


def transform_items(items: list[dict[str, str]]) -> pd.DataFrame:
    rows = []
    for item in items:
        edi_code = clean_text(item.get("mdsCd"))
        if not edi_code:
            continue
        start_date = parse_yyyymmdd(clean_text(item.get("adtStaDd"))) or FALLBACK_DATE
        rows.append(
            {
                "edi_code": edi_code,
                "apply_start_date": start_date,
                "item_name": clean_text(item.get("itmNm")) or "",
                "entp_name": clean_text(item.get("mnfEntpNm")),
                "ingr_code": clean_text(item.get("gnlNmCd")),
                "meft_div_no": clean_text(item.get("meftDivNo")),
                "route": clean_text(item.get("injcPthNm")),
                "spec": clean_text(item.get("nomNm")),
                "unit": clean_text(item.get("unit")),
                "max_price": clean_text(item.get("mxCprc")),
                "pay_type": clean_text(item.get("payTpNm")),
                "etc_otc": clean_text(item.get("spcGnlTpNm")),
                "sbst_psbl_type": clean_text(item.get("sbstPsblTpNm")),
                "lprc_ess_type": clean_text(item.get("lprcEssTpNm")),
                "lprc_ess_add_price": clean_text(item.get("lprcEssAddcCuprc")),
                "opt_cpmd_type": clean_text(item.get("optCpmdImplTpNm")),
                "prev_edi_code": clean_text(item.get("chgBfMdsCd")),
                "next_edi_code": clean_text(item.get("chgAfMdsCd")),
                "sell_expect_date": parse_yyyymmdd(clean_text(item.get("sellEptDd"))),
            }
        )
    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)
    for num_col in ("max_price", "lprc_ess_add_price"):
        df[num_col] = pd.to_numeric(
            df[num_col].astype("string").str.replace(",", "", regex=False),
            errors="coerce",
        ).astype("Int64")

    return df.drop_duplicates(subset=["edi_code", "apply_start_date"], keep="last")


def load_hira_dgamt(
    apply_date: str | None = None,
    start_page: int = 1,
    max_pages: int | None = None,
    page_size: int = 1000,
    delay: float = 0.3,
    flush_every: int = 10,
) -> int:
    api_url, service_key = get_api_config()
    mode = f"증분(adtStaDd={apply_date})" if apply_date else "전량(itmNm=%)"
    print(
        f"[HIRA 약가기준 API 적재] 모드={mode}, 시작={start_page}, 페이지 크기={page_size}"
    )

    total_loaded = 0
    buffer: list[dict[str, str]] = []

    with (
        httpx.Client() as client,
        BronzeWriter("hira_dgamt", append=start_page > 1) as bronze,
    ):
        total_count, first_items = fetch_page(
            client, api_url, service_key, start_page, page_size, apply_date
        )
        total_pages = math.ceil(total_count / page_size) if total_count else 0
        if total_pages == 0:
            print("  조회된 데이터가 없습니다.")
            return 0

        end_page = (
            min(total_pages, start_page + max_pages - 1) if max_pages else total_pages
        )
        print(
            f"  전체: {total_count:,}건 ({start_page}~{end_page} / {total_pages} 페이지)"
        )

        for page in range(start_page, end_page + 1):
            if page == start_page:
                items = first_items
            else:
                _, items = fetch_page(
                    client, api_url, service_key, page, page_size, apply_date
                )

            if items:
                bronze.write_batch(items)
                buffer.extend(items)

            should_flush = ((page - start_page + 1) % flush_every == 0) or (
                page == end_page
            )
            if should_flush and buffer:
                df = transform_items(buffer)
                upsert_dataframe(
                    df,
                    table_name="hira_dgamt",
                    pk_columns=["edi_code", "apply_start_date"],
                    chunk_size=2000,
                )
                total_loaded += len(df)
                buffer.clear()
                print(
                    f"  진행률: [{page}/{end_page}] 페이지 완료 (누적 {total_loaded:,}건)"
                )

            if delay > 0 and page < end_page:
                time.sleep(delay)

    print(f"[HIRA 약가기준 API 적재 완료] 총 {total_loaded:,}건")
    return total_loaded


def main() -> None:
    parser = argparse.ArgumentParser(description="심평원 약가기준정보 API ETL")
    parser.add_argument(
        "--date", default=None, help="증분 수집 적용시작일자 (예: 20261201)"
    )
    parser.add_argument("--start-page", type=int, default=1)
    parser.add_argument("--max-pages", type=int, default=None)
    parser.add_argument("--page-size", type=int, default=1000)
    args = parser.parse_args()

    load_hira_dgamt(
        apply_date=args.date,
        start_page=args.start_page,
        max_pages=args.max_pages,
        page_size=args.page_size,
    )


if __name__ == "__main__":
    main()
