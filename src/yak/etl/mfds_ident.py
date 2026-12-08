from __future__ import annotations

import argparse
import datetime
import math
import os
import re
import time
from urllib.parse import unquote

import httpx
import pandas as pd
from dotenv import load_dotenv

from yak.bronze import BronzeWriter
from yak.db import parse_yyyymmdd, upsert_dataframe

load_dotenv()

DEFAULT_IDENT_URL = "https://apis.data.go.kr/1471000/MdcinGrnIdntfcInfoService03/getMdcinGrnIdntfcInfoList03"


def get_api_config() -> tuple[str, str]:
    api_key = os.environ.get("DATA_GO_KR_API_KEY", "").strip()
    if not api_key or api_key == "your_api_key_here":
        raise RuntimeError(".env 파일에 DATA_GO_KR_API_KEY를 먼저 입력해 주세요.")
    api_url = os.environ.get("MFDS_IDENT_URL", DEFAULT_IDENT_URL).strip()
    return api_url, unquote(api_key)


def clean_text(val: object) -> str | None:
    if val is None:
        return None
    text = str(val).strip()
    return text if text else None


def parse_flexible_date(val: object) -> datetime.date | None:
    text = clean_text(val)
    if not text:
        return None
    digits = re.sub(r"\D", "", text)
    return parse_yyyymmdd(digits[:8]) if len(digits) >= 8 else None


def fetch_page(
    client: httpx.Client,
    api_url: str,
    service_key: str,
    page_no: int,
    num_of_rows: int = 100,
    max_retries: int = 4,
) -> dict:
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
            code = root.get("header", {}).get("resultCode")
            if code != "00":
                msg = root.get("header", {}).get("resultMsg")
                raise RuntimeError(f"낱알식별 API 오류 (code={code}, msg={msg})")
            return root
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


def extract_items(payload: dict) -> tuple[int, list[dict]]:
    body = payload.get("body", {})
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


def transform_items(items: list[dict]) -> pd.DataFrame:
    rows = []
    for item in items:
        item_seq = clean_text(item.get("ITEM_SEQ"))
        if not item_seq:
            continue
        rows.append(
            {
                "item_seq": item_seq,
                "item_name": clean_text(item.get("ITEM_NAME")) or "",
                "item_eng_name": clean_text(item.get("ITEM_ENG_NAME")),
                "entp_seq": clean_text(item.get("ENTP_SEQ")),
                "entp_name": clean_text(item.get("ENTP_NAME")),
                "bizrno": clean_text(item.get("BIZRNO")),
                "chart": clean_text(item.get("CHART")),
                "item_image": clean_text(item.get("ITEM_IMAGE")),
                "print_front": clean_text(item.get("PRINT_FRONT")),
                "print_back": clean_text(item.get("PRINT_BACK")),
                "drug_shape": clean_text(item.get("DRUG_SHAPE")),
                "color_class1": clean_text(item.get("COLOR_CLASS1")),
                "color_class2": clean_text(item.get("COLOR_CLASS2")),
                "line_front": clean_text(item.get("LINE_FRONT")),
                "line_back": clean_text(item.get("LINE_BACK")),
                "leng_long": clean_text(item.get("LENG_LONG")),
                "leng_short": clean_text(item.get("LENG_SHORT")),
                "thick": clean_text(item.get("THICK")),
                "form_code_name": clean_text(item.get("FORM_CODE_NAME")),
                "class_no": clean_text(item.get("CLASS_NO")),
                "class_name": clean_text(item.get("CLASS_NAME")),
                "etc_otc_name": clean_text(item.get("ETC_OTC_NAME")),
                "mark_code_front_anal": clean_text(item.get("MARK_CODE_FRONT_ANAL")),
                "mark_code_back_anal": clean_text(item.get("MARK_CODE_BACK_ANAL")),
                "mark_code_front_img": clean_text(item.get("MARK_CODE_FRONT_IMG")),
                "mark_code_back_img": clean_text(item.get("MARK_CODE_BACK_IMG")),
                "mark_code_front": clean_text(item.get("MARK_CODE_FRONT")),
                "mark_code_back": clean_text(item.get("MARK_CODE_BACK")),
                "edi_code_raw": clean_text(item.get("EDI_CODE")),
                "std_cd_raw": clean_text(item.get("STD_CD")),
                "item_permit_date": parse_flexible_date(item.get("ITEM_PERMIT_DATE")),
                "img_regist_date": parse_flexible_date(item.get("IMG_REGIST_TS")),
                "change_date": parse_flexible_date(item.get("CHANGE_DATE")),
            }
        )
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows).drop_duplicates(subset=["item_seq"], keep="last")


def load_mfds_idents(
    start_page: int = 1,
    max_pages: int | None = None,
    page_size: int = 100,
    delay: float = 0.05,
    flush_every: int = 10,
) -> int:
    api_url, service_key = get_api_config()
    print(f"[낱알식별 적재] 시작={start_page}, 페이지 크기={page_size}")

    total_loaded = 0
    buffer: list[dict] = []

    with (
        httpx.Client() as client,
        BronzeWriter("mfds_drug_idents", append=start_page > 1) as bronze,
    ):
        first_payload = fetch_page(client, api_url, service_key, start_page, page_size)
        total_count, first_items = extract_items(first_payload)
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
                payload = fetch_page(client, api_url, service_key, page, page_size)
                _, items = extract_items(payload)

            if items:
                bronze.write_batch(items)
                buffer.extend(items)

            should_flush = ((page - start_page + 1) % flush_every == 0) or (
                page == end_page
            )
            if should_flush and buffer:
                df = transform_items(buffer)
                upsert_dataframe(
                    df, table_name="mfds_drug_idents", pk_columns=["item_seq"]
                )
                total_loaded += len(df)
                buffer.clear()
                print(
                    f"  진행률: [{page}/{end_page}] 페이지 완료 (누적 {total_loaded:,}건)"
                )

            if delay > 0 and page < end_page:
                time.sleep(delay)

    print(f"[낱알식별 적재 완료] 총 {total_loaded:,}건")
    return total_loaded


def main() -> None:
    parser = argparse.ArgumentParser(description="식약처 의약품 낱알식별 ETL")
    parser.add_argument("--start-page", type=int, default=1)
    parser.add_argument("--max-pages", type=int, default=None)
    args = parser.parse_args()
    load_mfds_idents(start_page=args.start_page, max_pages=args.max_pages)


if __name__ == "__main__":
    main()
