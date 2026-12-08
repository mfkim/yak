from __future__ import annotations

import argparse
import datetime
import math
import os
import re
import time
import xml.etree.ElementTree as ET
from urllib.parse import unquote

import httpx
import pandas as pd
from dotenv import load_dotenv

from yak.db import build_raw_payload, parse_yyyymmdd, upsert_dataframe

load_dotenv()

DEFAULT_BIOEQ_URL = (
    "https://apis.data.go.kr/1471000/MdcBioEqInfoService01/getMdcBioEqList01"
)
DEFAULT_COMP_URL = (
    "https://apis.data.go.kr/1471000/MdcCompDrugInfoService04/getMdcCompDrugList04"
)


def get_api_key() -> str:
    api_key = os.environ.get("DATA_GO_KR_API_KEY", "").strip()
    if not api_key or api_key == "your_api_key_here":
        raise RuntimeError(".env 파일에 DATA_GO_KR_API_KEY를 먼저 입력해 주세요.")
    return unquote(api_key)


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


def fetch_json_page(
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
                raise RuntimeError(f"생동성 API 오류 (code={code}, msg={msg})")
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


def fetch_xml_page(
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
    }
    last_err: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            resp = client.get(api_url, params=params, timeout=30.0)
            resp.raise_for_status()
            root = ET.fromstring(resp.text)

            err_hdr = root.find("cmmMsgHeader")
            if err_hdr is not None:
                msg = (
                    err_hdr.findtext("returnAuthMsg")
                    or err_hdr.findtext("errMsg")
                    or ""
                ).strip()
                raise RuntimeError(f"대조약 게이트웨이 오류: {msg}")

            code = (root.findtext(".//header/resultCode") or "").strip()
            if code != "00":
                msg = (root.findtext(".//header/resultMsg") or "").strip()
                raise RuntimeError(f"대조약 API 오류 (code={code}, msg={msg})")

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
                wait_sec = 1.5 * attempt
                print(
                    f"  [경고] page {page_no} 실패 ({err}) -> {wait_sec:.1f}초 후 재시도 "
                    f"({attempt}/{max_retries})"
                )
                time.sleep(wait_sec)
    raise RuntimeError(f"page {page_no} 최종 실패: {last_err}") from last_err


def transform_items(bioeq_type: str, items: list[dict]) -> pd.DataFrame:
    rows = []
    for item in items:
        item_seq = clean_text(item.get("ITEM_SEQ"))
        if not item_seq:
            continue
        if bioeq_type == "BIOEQ":
            ingr_name = clean_text(item.get("INGR_KOR_NAME"))
            ingr_qty = clean_text(item.get("INGR_QTY"))
            comp_drug_gb = None
            notice_date = parse_flexible_date(item.get("BIOEQ_PRODT_NOTICE_DATE"))
        else:
            ingr_name = clean_text(item.get("INGR_NAME"))
            ingr_qty = None
            comp_drug_gb = clean_text(item.get("COMP_DRUG_GB_KOR"))
            notice_date = parse_flexible_date(item.get("BIOEQ_NOTICE_DATE"))

        rows.append(
            {
                "bioeq_type": bioeq_type,
                "item_seq": item_seq,
                "item_name": clean_text(item.get("ITEM_NAME")) or "",
                "entp_name": clean_text(item.get("ENTP_NAME")),
                "bizrno": clean_text(item.get("BIZRNO")),
                "ingr_name": ingr_name,
                "ingr_qty": ingr_qty,
                "comp_drug_gb": comp_drug_gb,
                "shape_code_name": clean_text(item.get("SHAPE_CODE_NAME")),
                "notice_date": notice_date,
                "raw_payload": build_raw_payload(item),
            }
        )
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows).drop_duplicates(
        subset=["bioeq_type", "item_seq"], keep="last"
    )


def load_one_type(
    client: httpx.Client,
    bioeq_type: str,
    api_url: str,
    service_key: str,
    is_xml: bool,
    start_page: int = 1,
    max_pages: int | None = None,
    page_size: int = 100,
    delay: float = 0.05,
    flush_every: int = 10,
) -> int:
    fetcher = fetch_xml_page if is_xml else fetch_json_page
    label = "대조약(COMP)" if bioeq_type == "COMP" else "생동성인정(BIOEQ)"
    print(f"[{label} 적재] 시작={start_page}, 페이지 크기={page_size}")

    total_loaded = 0
    buffer: list[dict] = []

    total_count, first_items = fetcher(
        client, api_url, service_key, start_page, page_size
    )
    total_pages = math.ceil(total_count / page_size) if total_count else 0
    if total_pages == 0:
        print("  조회된 데이터가 없습니다.")
        return 0

    end_page = (
        min(total_pages, start_page + max_pages - 1) if max_pages else total_pages
    )
    print(f"  전체: {total_count:,}건 ({start_page}~{end_page} / {total_pages} 페이지)")

    for page in range(start_page, end_page + 1):
        if page == start_page:
            items = first_items
        else:
            _, items = fetcher(client, api_url, service_key, page, page_size)

        if items:
            buffer.extend(items)

        should_flush = ((page - start_page + 1) % flush_every == 0) or (
            page == end_page
        )
        if should_flush and buffer:
            df = transform_items(bioeq_type, buffer)
            upsert_dataframe(
                df,
                table_name="mfds_drug_bioeq",
                pk_columns=["bioeq_type", "item_seq"],
            )
            total_loaded += len(df)
            buffer.clear()
            print(
                f"  진행률: [{page}/{end_page}] 페이지 완료 (누적 {total_loaded:,}건)"
            )

        if delay > 0 and page < end_page:
            time.sleep(delay)

    print(f"[{label} 적재 완료] 총 {total_loaded:,}건")
    return total_loaded


def main() -> None:
    parser = argparse.ArgumentParser(description="식약처 생동성인정 + 대조약 통합 ETL")
    parser.add_argument(
        "--only",
        choices=["bioeq", "comp"],
        default=None,
        help="특정 유형만 적재 (미지정 시 둘 다 적재)",
    )
    parser.add_argument("--start-page", type=int, default=1)
    parser.add_argument("--max-pages", type=int, default=None)
    args = parser.parse_args()

    service_key = get_api_key()
    bioeq_url = os.environ.get("MFDS_BIOEQ_URL", DEFAULT_BIOEQ_URL).strip()
    comp_url = os.environ.get("MFDS_COMP_URL", DEFAULT_COMP_URL).strip()

    with httpx.Client() as client:
        if args.only in (None, "bioeq"):
            load_one_type(
                client,
                "BIOEQ",
                bioeq_url,
                service_key,
                is_xml=False,
                start_page=args.start_page,
                max_pages=args.max_pages,
            )
        if args.only in (None, "comp"):
            load_one_type(
                client,
                "COMP",
                comp_url,
                service_key,
                is_xml=True,
                start_page=args.start_page,
                max_pages=args.max_pages,
            )


if __name__ == "__main__":
    main()
