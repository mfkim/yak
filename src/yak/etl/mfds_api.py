from __future__ import annotations

import argparse
import math
import os
import re
import time
import xml.etree.ElementTree as ET
from html import unescape
from urllib.parse import unquote

import httpx
import pandas as pd
from dotenv import load_dotenv

from yak.db import build_raw_payload, parse_yyyymmdd, upsert_dataframe

load_dotenv()

DEFAULT_MFDS_URL = "https://apis.data.go.kr/1471000/DrugPrdtPrmsnInfoService08/getDrugPrdtPrmsnDtlInq08"

# 대용량 XML 4종은 개별 TEXT 컬럼에 저장되므로 raw_payload 중복 적재 제외
RAW_PAYLOAD_EXCLUDE_KEYS = frozenset(
    {"EE_DOC_DATA", "UD_DOC_DATA", "NB_DOC_DATA", "PN_DOC_DATA"}
)


def get_api_config() -> tuple[str, str]:
    api_key = os.environ.get("DATA_GO_KR_API_KEY", "").strip()
    if not api_key or api_key == "your_api_key_here":
        raise RuntimeError(".env 파일에 DATA_GO_KR_API_KEY를 먼저 입력해 주세요.")
    api_url = os.environ.get("MFDS_API_URL", DEFAULT_MFDS_URL).strip()
    return api_url, unquote(api_key)


def clean_text(val: object) -> str | None:
    if val is None:
        return None
    text = str(val).strip()
    return text if text else None


def parse_mfds_doc_xml(raw_xml: object) -> str | None:
    """식약처 XML(EE/UD/NB_DOC_DATA)에서 SECTION/ARTICLE title과 PARAGRAPH 본문을 추출"""
    text = clean_text(raw_xml)
    if not text:
        return None

    lines: list[str] = []
    try:
        root = ET.fromstring(text)
        for elem in root.iter():
            tag = elem.tag.upper()
            if tag in ("SECTION", "ARTICLE"):
                title = (elem.attrib.get("title") or "").strip()
                if title:
                    lines.append(unescape(title))
            elif tag == "PARAGRAPH":
                para = "".join(elem.itertext()).strip()
                if para:
                    para = unescape(para)
                    para = re.sub(r"<[^>]+>", " ", para)
                    para = re.sub(r"[ \t]+", " ", para).strip()
                    if para:
                        lines.append(para)
        if lines:
            return "\n".join(lines)
    except ET.ParseError:
        pass

    fallback = unescape(text)
    fallback = re.sub(r"<[^>]+>", " ", fallback)
    fallback = re.sub(r"\s+", " ", fallback).strip()
    return fallback or None


def fetch_page(
    client: httpx.Client,
    api_url: str,
    service_key: str,
    page_no: int = 1,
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
            result_code = payload.get("header", {}).get("resultCode")
            if result_code != "00":
                msg = payload.get("header", {}).get("resultMsg")
                raise RuntimeError(f"MFDS API 오류 (code={result_code}, msg={msg})")
            return payload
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
    total_count = int(body.get("totalCount", 0))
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
                "entp_name": clean_text(item.get("ENTP_NAME")),
                "entp_eng_name": clean_text(item.get("ENTP_ENG_NAME")),
                "etc_otc_code": clean_text(item.get("ETC_OTC_CODE")),
                "cancel_name": clean_text(item.get("CANCEL_NAME")),
                "item_permit_date": parse_yyyymmdd(
                    clean_text(item.get("ITEM_PERMIT_DATE"))
                ),
                "cancel_date": parse_yyyymmdd(clean_text(item.get("CANCEL_DATE"))),
                "change_date": parse_yyyymmdd(clean_text(item.get("CHANGE_DATE"))),
                "atc_code": clean_text(item.get("ATC_CODE")),
                "rare_drug_yn": clean_text(item.get("RARE_DRUG_YN")),
                "pack_unit": clean_text(item.get("PACK_UNIT")),
                "chart": clean_text(item.get("CHART")),
                "material_name": clean_text(item.get("MATERIAL_NAME")),
                "main_item_ingr": clean_text(item.get("MAIN_ITEM_INGR")),
                "main_ingr_eng": clean_text(item.get("MAIN_INGR_ENG")),
                "ingr_name": clean_text(item.get("INGR_NAME")),
                "edi_code_raw": clean_text(item.get("EDI_CODE")),
                "bar_code_raw": clean_text(item.get("BAR_CODE")),
                "storage_method": clean_text(item.get("STORAGE_METHOD")),
                "valid_term": clean_text(item.get("VALID_TERM")),
                "ee_doc_data": parse_mfds_doc_xml(item.get("EE_DOC_DATA")),
                "ud_doc_data": parse_mfds_doc_xml(item.get("UD_DOC_DATA")),
                "nb_doc_data": parse_mfds_doc_xml(item.get("NB_DOC_DATA")),
                "pn_doc_data": parse_mfds_doc_xml(item.get("PN_DOC_DATA")),
                "cnsgn_manuf": clean_text(item.get("CNSGN_MANUF")),
                "ee_doc_id": clean_text(item.get("EE_DOC_ID")),
                "ud_doc_id": clean_text(item.get("UD_DOC_ID")),
                "nb_doc_id": clean_text(item.get("NB_DOC_ID")),
                "insert_file": clean_text(item.get("INSERT_FILE")),
                "reexam_target": clean_text(item.get("REEXAM_TARGET")),
                "reexam_date": clean_text(item.get("REEXAM_DATE")),
                "permit_kind_name": clean_text(item.get("PERMIT_KIND_NAME")),
                "entp_no": clean_text(item.get("ENTP_NO")),
                "make_material_flag": clean_text(item.get("MAKE_MATERIAL_FLAG")),
                "newdrug_class_name": clean_text(item.get("NEWDRUG_CLASS_NAME")),
                "induty_type": clean_text(item.get("INDUTY_TYPE")),
                "narcotic_kind_code": clean_text(item.get("NARCOTIC_KIND_CODE")),
                "gbn_name": clean_text(item.get("GBN_NAME")),
                "total_content": clean_text(item.get("TOTAL_CONTENT")),
                "bizrno": clean_text(item.get("BIZRNO")),
                "data_protect_start_date": clean_text(
                    item.get("DATA_PROTECT_START_DATE")
                ),
                "data_protect_end_date": clean_text(item.get("DATA_PROTECT_END_DATE")),
                "raw_payload": build_raw_payload(
                    item, exclude_keys=RAW_PAYLOAD_EXCLUDE_KEYS
                ),
            }
        )
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows).drop_duplicates(subset=["item_seq"], keep="last")


def probe_mfds_api(num_of_rows: int = 5) -> None:
    api_url, service_key = get_api_config()
    print(f"[MFDS API Probe] URL: {api_url}")

    with httpx.Client() as client:
        payload = fetch_page(
            client, api_url, service_key, page_no=1, num_of_rows=num_of_rows
        )

    total_count, items = extract_items(payload)
    total_pages = math.ceil(total_count / 100) if total_count else 0
    print(f"  전체 품목 수: {total_count:,}건 (100건씩 약 {total_pages:,} 페이지)")
    if items:
        df = transform_items(items[:1])
        sample = df.iloc[0]
        raw = sample["raw_payload"] or {}
        print(f"  샘플 item_seq={sample['item_seq']} / item_name={sample['item_name']}")
        print(f"  raw_payload 키 수: {len(raw)}개")
        for key in (
            "INDUTY_TYPE",
            "PERMIT_KIND_NAME",
            "NARCOTIC_KIND_CODE",
            "NEWDRUG_CLASS_NAME",
            "CNSGN_MANUF",
            "EE_DOC_ID",
            "INSERT_FILE",
            "BIZRNO",
        ):
            if key in raw:
                print(f"    - {key}: {raw[key]}")
        print(f"  정제된 효능·효과:\n{sample['ee_doc_data']}")


def load_mfds_drugs(
    start_page: int = 1,
    max_pages: int | None = None,
    page_size: int = 100,
    delay: float = 0.05,
    flush_every: int = 5,
) -> int:
    api_url, service_key = get_api_config()
    print(f"[MFDS 허가정보 적재] 시작 페이지={start_page}, 페이지 크기={page_size}")

    total_loaded = 0
    buffer: list[dict] = []

    with httpx.Client() as client:
        first_payload = fetch_page(
            client, api_url, service_key, page_no=start_page, num_of_rows=page_size
        )
        total_count, first_items = extract_items(first_payload)
        total_pages = math.ceil(total_count / page_size) if total_count else 0
        end_page = total_pages
        if max_pages is not None:
            end_page = min(total_pages, start_page + max_pages - 1)

        print(
            f"  전체 품목: {total_count:,}건 (총 {total_pages:,} 페이지 중 "
            f"{start_page}~{end_page} 페이지 수집)"
        )

        for page in range(start_page, end_page + 1):
            if page == start_page:
                items = first_items
            else:
                payload = fetch_page(
                    client, api_url, service_key, page_no=page, num_of_rows=page_size
                )
                _, items = extract_items(payload)

            if items:
                buffer.extend(items)

            should_flush = ((page - start_page + 1) % flush_every == 0) or (
                page == end_page
            )
            if should_flush and buffer:
                df = transform_items(buffer)
                upsert_dataframe(df, table_name="mfds_drugs", pk_columns=["item_seq"])
                total_loaded += len(df)
                buffer.clear()
                print(
                    f"  진행률: [{page}/{end_page}] 페이지 완료 "
                    f"(누적 {total_loaded:,}건 적재)"
                )

            if delay > 0 and page < end_page:
                time.sleep(delay)

    print(f"[MFDS 허가정보 적재 완료] 총 {total_loaded:,}건")
    return total_loaded


def main() -> None:
    parser = argparse.ArgumentParser(description="식약처 의약품 제품 허가정보 ETL")
    parser.add_argument(
        "--probe", action="store_true", help="1페이지 테스트 및 XML 정제 확인"
    )
    parser.add_argument(
        "--start-page", type=int, default=1, help="수집 시작 페이지 (이어받기용)"
    )
    parser.add_argument(
        "--max-pages", type=int, default=None, help="최대 수집 페이지 수 (테스트용)"
    )
    parser.add_argument("--page-size", type=int, default=100, help="페이지당 조회 건수")
    parser.add_argument(
        "--delay", type=float, default=0.05, help="페이지 간 대기 시간(초)"
    )
    args = parser.parse_args()

    if args.probe:
        probe_mfds_api()
    else:
        load_mfds_drugs(
            start_page=args.start_page,
            max_pages=args.max_pages,
            page_size=args.page_size,
            delay=args.delay,
        )


if __name__ == "__main__":
    main()
