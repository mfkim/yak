from __future__ import annotations

import argparse
import math
import os
import time
import xml.etree.ElementTree as ET
from urllib.parse import unquote

import httpx
import pandas as pd
from dotenv import load_dotenv

from yak.bronze import BronzeWriter
from yak.db import upsert_dataframe

load_dotenv()

DEFAULT_INGR_URL = (
    "https://apis.data.go.kr/B551182/msupCmpnMeftInfoService/getMajorCmpnNmCdList"
)


def get_api_config() -> tuple[str, str]:
    api_key = os.environ.get("DATA_GO_KR_API_KEY", "").strip()
    if not api_key or api_key == "your_api_key_here":
        raise RuntimeError(".env 파일에 DATA_GO_KR_API_KEY를 먼저 입력해 주세요.")
    api_url = os.environ.get("HIRA_INGR_URL", DEFAULT_INGR_URL).strip()
    return api_url, unquote(api_key)


def clean_opt(val: object) -> str | None:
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
    max_retries: int = 8,
) -> tuple[int, list[dict[str, str]]]:
    params = {
        "ServiceKey": service_key,
        "gnlNm": "%",
        "pageNo": page_no,
        "numOfRows": num_of_rows,
    }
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
                raise RuntimeError(f"HIRA 성분약효 API 오류 (code={code}, msg={msg})")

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
        ingr_code = (item.get("gnlNmCd") or "").strip()
        if not ingr_code:
            continue
        rows.append(
            {
                "ingr_code": ingr_code,
                "ingr_name": (item.get("gnlNm") or "").strip(),
                "iqty_txt": (item.get("iqtyTxt") or "").strip(),
                "unit": (item.get("unit") or "").strip(),
                "meft_div_no": clean_opt(item.get("meftDivNo")),
                "div_name": clean_opt(item.get("divNm")),
                "route": clean_opt(item.get("injcPthCdNm")),
                "form_name": clean_opt(item.get("fomnTpCdNm")),
            }
        )
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows).drop_duplicates(
        subset=["ingr_code", "ingr_name", "iqty_txt", "unit"], keep="last"
    )


def load_hira_ingr(
    start_page: int = 1,
    max_pages: int | None = None,
    page_size: int = 1000,
    delay: float = 0.3,
    flush_every: int = 10,
) -> int:
    api_url, service_key = get_api_config()
    print(f"[HIRA 성분약효 API 적재] 시작={start_page}, 페이지 크기={page_size}")

    total_loaded = 0
    buffer: list[dict[str, str]] = []

    with (
        httpx.Client() as client,
        BronzeWriter("hira_ingr_master", append=start_page > 1) as bronze,
    ):
        total_count, first_items = fetch_page(
            client, api_url, service_key, start_page, page_size
        )
        total_pages = math.ceil(total_count / page_size) if total_count else 0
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
                _, items = fetch_page(client, api_url, service_key, page, page_size)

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
                    table_name="hira_ingr_master",
                    pk_columns=["ingr_code", "ingr_name", "iqty_txt", "unit"],
                    chunk_size=2000,
                )
                total_loaded += len(df)
                buffer.clear()
                print(
                    f"  진행률: [{page}/{end_page}] 페이지 완료 (누적 {total_loaded:,}건)"
                )

            if delay > 0 and page < end_page:
                time.sleep(delay)

    print(f"[HIRA 성분약효 API 적재 완료] 총 {total_loaded:,}건")
    return total_loaded


def main() -> None:
    parser = argparse.ArgumentParser(description="심평원 의약품 성분·약효 API ETL")
    parser.add_argument("--start-page", type=int, default=1)
    parser.add_argument("--max-pages", type=int, default=None)
    parser.add_argument("--page-size", type=int, default=1000)
    args = parser.parse_args()

    load_hira_ingr(
        start_page=args.start_page,
        max_pages=args.max_pages,
        page_size=args.page_size,
    )


if __name__ == "__main__":
    main()
