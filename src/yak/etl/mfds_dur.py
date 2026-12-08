from __future__ import annotations

import argparse
import datetime
import hashlib
import math
import os
import re
import time
from dataclasses import dataclass
from urllib.parse import unquote

import httpx
import pandas as pd
from dotenv import load_dotenv

from yak.bronze import BronzeWriter
from yak.db import parse_yyyymmdd, upsert_dataframe

load_dotenv()

DUR_BASE_URL = "https://apis.data.go.kr/1471000/DURPrdlstInfoService03"


@dataclass(frozen=True)
class DurSpec:
    code: str
    label: str
    table_name: str
    endpoint: str


DUR_SPECS: list[DurSpec] = [
    DurSpec(
        "age",
        "특정연령대금기",
        "mfds_dur_age",
        f"{DUR_BASE_URL}/getSpcifyAgrdeTabooInfoList03",
    ),
    DurSpec(
        "pregnancy",
        "임부금기",
        "mfds_dur_pregnancy",
        f"{DUR_BASE_URL}/getPwnmTabooInfoList03",
    ),
    DurSpec(
        "elderly",
        "노인주의",
        "mfds_dur_elderly",
        f"{DUR_BASE_URL}/getOdsnAtentInfoList03",
    ),
    DurSpec(
        "dosage",
        "용량주의",
        "mfds_dur_dosage",
        f"{DUR_BASE_URL}/getCpctyAtentInfoList03",
    ),
    DurSpec(
        "duration",
        "투여기간주의",
        "mfds_dur_duration",
        f"{DUR_BASE_URL}/getMdctnPdAtentInfoList03",
    ),
    DurSpec(
        "efficacy_dup",
        "효능군중복",
        "mfds_dur_efficacy_dup",
        f"{DUR_BASE_URL}/getEfcyDplctInfoList03",
    ),
    DurSpec(
        "split",
        "서방정분할주의",
        "mfds_dur_split",
        f"{DUR_BASE_URL}/getSeobangjeongPartitnAtentInfoList03",
    ),
]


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


def make_rule_key(
    dur_type: str,
    item_seq: str,
    ingr_code: str | None,
    dur_seq: str | None,
    effect_name: str | None,
    sers_name: str | None,
    prohbt_content: str | None,
) -> str:
    raw = "|".join(
        [
            dur_type,
            item_seq,
            ingr_code or "",
            dur_seq or "",
            effect_name or "",
            sers_name or "",
            prohbt_content or "",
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
                raise RuntimeError(f"DUR API 오류 (code={code}, msg={msg})")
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


def transform_items(dur_type: str, items: list[dict]) -> pd.DataFrame:
    rows = []
    for item in items:
        item_seq = clean_text(item.get("ITEM_SEQ"))
        if not item_seq:
            continue

        ingr_code = clean_text(item.get("INGR_CODE"))
        dur_seq = clean_text(item.get("DUR_SEQ"))
        effect_name = clean_text(item.get("EFFECT_NAME"))
        sers_name = clean_text(item.get("SERS_NAME"))
        prohbt_content = clean_text(item.get("PROHBT_CONTENT"))

        rule_key = make_rule_key(
            dur_type,
            item_seq,
            ingr_code,
            dur_seq,
            effect_name,
            sers_name,
            prohbt_content,
        )

        if dur_type == "efficacy_dup":
            rows.append(
                {
                    "rule_key": rule_key,
                    "dur_seq": dur_seq,
                    "type_name": clean_text(item.get("TYPE_NAME")),
                    "item_seq": item_seq,
                    "item_name": clean_text(item.get("ITEM_NAME")),
                    "entp_name": clean_text(item.get("ENTP_NAME")),
                    "bizrno": clean_text(item.get("BIZRNO")),
                    "etc_otc_code": clean_text(item.get("ETC_OTC_CODE")),
                    "etc_otc_name": clean_text(item.get("ETC_OTC_NAME")),
                    "class_code": clean_text(item.get("CLASS_CODE")),
                    "class_name": clean_text(item.get("CLASS_NAME")),
                    "chart": clean_text(item.get("CHART")),
                    "form_code": clean_text(item.get("FORM_CODE")),
                    "form_code_name": clean_text(item.get("FORM_CODE_NAME")),
                    "form_name": clean_text(item.get("FORM_NAME")),
                    "mix": clean_text(item.get("MIX")),
                    "ingr_code": ingr_code,
                    "ingr_name": clean_text(item.get("INGR_NAME")),
                    "ingr_eng_name": clean_text(item.get("INGR_ENG_NAME")),
                    "ingr_eng_name_full": clean_text(item.get("INGR_ENG_NAME_FULL")),
                    "mix_ingr": clean_text(item.get("MIX_INGR")),
                    "main_ingr": clean_text(item.get("MAIN_INGR")),
                    "effect_name": effect_name,
                    "sers_name": sers_name,
                    "prohbt_content": prohbt_content,
                    "remark": clean_text(item.get("REMARK")),
                    "item_permit_date": parse_flexible_date(
                        item.get("ITEM_PERMIT_DATE")
                    ),
                    "notification_date": parse_flexible_date(
                        item.get("NOTIFICATION_DATE")
                    ),
                    "change_date": parse_flexible_date(item.get("CHANGE_DATE")),
                }
            )
        elif dur_type == "split":
            rows.append(
                {
                    "rule_key": rule_key,
                    "type_name": clean_text(item.get("TYPE_NAME")),
                    "item_seq": item_seq,
                    "item_name": clean_text(item.get("ITEM_NAME")),
                    "entp_name": clean_text(item.get("ENTP_NAME")),
                    "bizrno": clean_text(item.get("BIZRNO")),
                    "etc_otc_name": clean_text(item.get("ETC_OTC_NAME")),
                    "class_code": clean_text(item.get("CLASS_CODE")),
                    "class_name": clean_text(item.get("CLASS_NAME")),
                    "chart": clean_text(item.get("CHART")),
                    "form_code_name": clean_text(item.get("FORM_CODE_NAME")),
                    "mix": clean_text(item.get("MIX")),
                    "main_ingr": clean_text(item.get("MAIN_INGR")),
                    "prohbt_content": prohbt_content,
                    "remark": clean_text(item.get("REMARK")),
                    "item_permit_date": parse_flexible_date(
                        item.get("ITEM_PERMIT_DATE")
                    ),
                    "change_date": parse_flexible_date(item.get("CHANGE_DATE")),
                }
            )
        else:
            rows.append(
                {
                    "rule_key": rule_key,
                    "type_name": clean_text(item.get("TYPE_NAME")),
                    "item_seq": item_seq,
                    "item_name": clean_text(item.get("ITEM_NAME")),
                    "entp_name": clean_text(item.get("ENTP_NAME")),
                    "etc_otc_name": clean_text(item.get("ETC_OTC_NAME")),
                    "class_code": clean_text(item.get("CLASS_CODE")),
                    "class_name": clean_text(item.get("CLASS_NAME")),
                    "chart": clean_text(item.get("CHART")),
                    "form_name": clean_text(item.get("FORM_NAME")),
                    "mix_type": clean_text(item.get("MIX_TYPE")),
                    "ingr_code": ingr_code,
                    "ingr_name": clean_text(item.get("INGR_NAME")),
                    "ingr_eng_name": clean_text(item.get("INGR_ENG_NAME")),
                    "ingr_eng_name_full": clean_text(item.get("INGR_ENG_NAME_FULL")),
                    "mix_ingr": clean_text(item.get("MIX_INGR")),
                    "main_ingr": clean_text(item.get("MAIN_INGR")),
                    "prohbt_content": prohbt_content,
                    "remark": clean_text(item.get("REMARK")),
                    "item_permit_date": parse_flexible_date(
                        item.get("ITEM_PERMIT_DATE")
                    ),
                    "notification_date": parse_flexible_date(
                        item.get("NOTIFICATION_DATE")
                    ),
                    "change_date": parse_flexible_date(item.get("CHANGE_DATE")),
                }
            )

    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows).drop_duplicates(subset=["rule_key"], keep="last")


def load_dur_spec(
    client: httpx.Client,
    spec: DurSpec,
    service_key: str,
    start_page: int = 1,
    max_pages: int | None = None,
    page_size: int = 100,
    delay: float = 0.05,
    flush_every: int = 10,
) -> int:
    print(
        f"[DUR-{spec.label}({spec.table_name}) 적재] 시작={start_page}, 페이지 크기={page_size}"
    )

    total_loaded = 0
    buffer: list[dict] = []

    total_count, first_items = fetch_page(
        client, spec.endpoint, service_key, start_page, page_size
    )
    total_pages = math.ceil(total_count / page_size) if total_count else 0
    if total_pages == 0:
        print("  조회된 데이터가 없습니다.")
        return 0

    end_page = (
        min(total_pages, start_page + max_pages - 1) if max_pages else total_pages
    )
    print(f"  전체: {total_count:,}건 ({start_page}~{end_page} / {total_pages} 페이지)")

    with BronzeWriter(spec.table_name, append=start_page > 1) as bronze:
        for page in range(start_page, end_page + 1):
            items = (
                first_items
                if page == start_page
                else fetch_page(client, spec.endpoint, service_key, page, page_size)[1]
            )
            if items:
                bronze.write_batch(items)
                buffer.extend(items)

            should_flush = ((page - start_page + 1) % flush_every == 0) or (
                page == end_page
            )
            if should_flush and buffer:
                df = transform_items(spec.code, buffer)
                upsert_dataframe(
                    df,
                    table_name=spec.table_name,
                    pk_columns=["rule_key"],
                )
                total_loaded += len(df)
                buffer.clear()
                print(
                    f"  진행률: [{page}/{end_page}] 페이지 완료 (누적 {total_loaded:,}건)"
                )

            if delay > 0 and page < end_page:
                time.sleep(delay)

    print(f"[DUR-{spec.label} 적재 완료] 총 {total_loaded:,}건")
    return total_loaded


def main() -> None:
    valid_codes = [s.code for s in DUR_SPECS]
    parser = argparse.ArgumentParser(
        description="식약처 DUR 품목 안전 규칙 7종 개별 테이블 ETL"
    )
    parser.add_argument(
        "--types",
        nargs="+",
        choices=valid_codes,
        default=None,
        help="특정 DUR 유형만 적재 (예: --types age pregnancy)",
    )
    parser.add_argument("--start-page", type=int, default=1)
    parser.add_argument("--max-pages", type=int, default=None)
    args = parser.parse_args()

    service_key = get_api_key()
    selected = (
        [s for s in DUR_SPECS if s.code in args.types] if args.types else DUR_SPECS
    )

    grand_total = 0
    with httpx.Client() as client:
        for spec in selected:
            grand_total += load_dur_spec(
                client,
                spec,
                service_key,
                start_page=args.start_page,
                max_pages=args.max_pages,
            )
    print(f"\n[DUR 전체 적재 완료] 총 {grand_total:,}건")


if __name__ == "__main__":
    main()
