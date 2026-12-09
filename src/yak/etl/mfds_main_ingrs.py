from __future__ import annotations

import argparse
import hashlib
import math
import os
import time
from urllib.parse import unquote

import httpx
import pandas as pd
from dotenv import load_dotenv

from yak.bronze import BronzeWriter
from yak.db import upsert_dataframe

load_dotenv()

DEFAULT_MAIN_INGRS_URL = (
    "https://apis.data.go.kr/1471000/DrugPrdtPrmsnInfoService08/getDrugPrdtMcpnDtlInq08"
)


def get_api_config() -> tuple[str, str]:
    api_key = os.environ.get("DATA_GO_KR_API_KEY", "").strip()
    if not api_key or api_key == "your_api_key_here":
        raise RuntimeError(".env 파일에 DATA_GO_KR_API_KEY를 먼저 입력해 주세요.")
    api_url = os.environ.get("MFDS_MAIN_INGRS_URL", DEFAULT_MAIN_INGRS_URL).strip()
    return api_url, unquote(api_key)


def clean_text(val: object) -> str | None:
    if val is None:
        return None
    text = str(val).strip()
    return text if text else None


def make_ingr_key(
    item_seq: str,
    tamt_seq: str | None,
    mtral_sn: str | None,
    mtral_code: str | None,
    mtral_nm: str | None,
    qnt: str | None,
    ingd_unit_cd: str | None,
    cpnt_ctnt_cont: str | None,
) -> str:
    raw = "|".join(
        [
            item_seq,
            tamt_seq or "",
            mtral_sn or "",
            mtral_code or "",
            mtral_nm or "",
            qnt or "",
            ingd_unit_cd or "",
            cpnt_ctnt_cont or "",
        ]
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def fetch_page(
    client: httpx.Client,
    api_url: str,
    service_key: str,
    page_no: int,
    num_of_rows: int = 100,
    max_retries: int = 4,
) -> tuple[int, list[dict]]:
    params = {
        "serviceKey": service_key,
        "pageNo": page_no,
        "numOfRows": num_of_rows,
        "type": "json",
    }
    last_err: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            resp = client.get(api_url, params=params, timeout=30.0)
            resp.raise_for_status()
            payload = resp.json()
            root = payload.get("response", payload)
            code = str(root.get("header", {}).get("resultCode") or "")
            if code != "00":
                msg = root.get("header", {}).get("resultMsg")
                raise RuntimeError(f"주성분상세 API 오류 (code={code}, msg={msg})")
            body = root.get("body", {})
            total_count = int(body.get("totalCount") or 0)
            raw_items = body.get("items", [])
            if isinstance(raw_items, dict):
                items = raw_items.get("item", [])
                if isinstance(items, dict):
                    items = [items]
            elif isinstance(raw_items, list):
                items = raw_items
            else:
                items = []
            return total_count, items
        except (httpx.HTTPError, ValueError, RuntimeError) as err:
            last_err = err
            if attempt < max_retries:
                wait_sec = 1.5 * attempt
                print(
                    f"  [경고] page {page_no} 실패 ({err}) -> {wait_sec:.1f}초 후 재시도 "
                    f"({attempt}/{max_retries})"
                )
                time.sleep(wait_sec)
    raise RuntimeError(f"page {page_no} 최종 실패: {last_err}") from last_err


def transform_items(items: list[dict]) -> pd.DataFrame:
    rows = []
    for item in items:
        item_seq = clean_text(item.get("ITEM_SEQ"))
        if not item_seq:
            continue
        tamt_seq = clean_text(item.get("TAMT_SEQ"))
        mtral_sn = clean_text(item.get("MTRAL_SN"))
        mtral_code = clean_text(item.get("MTRAL_CODE"))
        mtral_nm = clean_text(item.get("MTRAL_NM"))
        qnt = clean_text(item.get("QNT"))
        ingd_unit_cd = clean_text(item.get("INGD_UNIT_CD"))
        cpnt_ctnt_cont = clean_text(item.get("CPNT_CTNT_CONT"))

        rows.append(
            {
                "ingr_key": make_ingr_key(
                    item_seq,
                    tamt_seq,
                    mtral_sn,
                    mtral_code,
                    mtral_nm,
                    qnt,
                    ingd_unit_cd,
                    cpnt_ctnt_cont,
                ),
                "item_seq": item_seq,
                "prduct": clean_text(item.get("PRDUCT")),
                "entrps": clean_text(item.get("ENTRPS")),
                "entrps_prmisn_no": clean_text(item.get("ENTRPS_PRMISN_NO")),
                "bizrno": clean_text(item.get("BIZRNO")),
                "tamt_seq": tamt_seq,
                "mtral_sn": mtral_sn,
                "mtral_code": mtral_code,
                "mtral_nm": mtral_nm,
                "qnt": qnt,
                "ingd_unit_cd": ingd_unit_cd,
                "main_ingr_eng": clean_text(item.get("MAIN_INGR_ENG")),
                "cpnt_ctnt_cont": cpnt_ctnt_cont,
            }
        )
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows).drop_duplicates(subset=["ingr_key"], keep="last")


def load_mfds_main_ingrs(
    start_page: int = 1,
    max_pages: int | None = None,
    page_size: int = 100,
    delay: float = 0.03,
    flush_every: int = 25,
) -> int:
    api_url, service_key = get_api_config()
    print(f"[식약처 주성분상세 적재] 시작={start_page}, 페이지 크기={page_size}")

    total_loaded = 0
    buffer: list[dict] = []

    with (
        httpx.Client() as client,
        BronzeWriter("mfds_drug_main_ingrs", append=start_page > 1) as bronze,
    ):
        total_count, first_items = fetch_page(
            client, api_url, service_key, start_page, page_size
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
            items = (
                first_items
                if page == start_page
                else fetch_page(client, api_url, service_key, page, page_size)[1]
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
                    table_name="mfds_drug_main_ingrs",
                    pk_columns=["ingr_key"],
                )
                total_loaded += len(df)
                buffer.clear()
                print(
                    f"  진행률: [{page}/{end_page}] 페이지 완료 (누적 {total_loaded:,}건)"
                )

            if delay > 0 and page < end_page:
                time.sleep(delay)

    print(f"[식약처 주성분상세 적재 완료] 총 {total_loaded:,}건")
    return total_loaded


def main() -> None:
    parser = argparse.ArgumentParser(description="식약처 의약품 제품 주성분 상세 ETL")
    parser.add_argument("--start-page", type=int, default=1)
    parser.add_argument("--max-pages", type=int, default=None)
    args = parser.parse_args()
    load_mfds_main_ingrs(start_page=args.start_page, max_pages=args.max_pages)


if __name__ == "__main__":
    main()
