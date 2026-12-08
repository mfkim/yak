from __future__ import annotations

import hashlib
import math
import time

import httpx
import pandas as pd

from yak.bronze import BronzeWriter
from yak.db import clean_str_series, upsert_dataframe
from yak.etl.odcloud import get_service_key

API_URL = (
    "https://apis.data.go.kr/1471000/"
    "MdcinRtrvlSleStpgeInfoService05/getMdcinRtrvlSleStpgeItem05"
)

FIELD_MAP = {
    "ITEM_SEQ": "item_seq",
    "PRDUCT": "prduct",
    "ENTRPS": "entrps",
    "ENTRPS_ADRES": "entrps_adres",
    "BIZRNO": "bizrno",
    "STD_CD": "std_cd",
    "RTRVL_RESN": "rtrvl_resn",
    "MNFCTUR_NO": "mnfctur_no",
    "MNFCTUR_DT": "mnfctur_dt",
    "USGPD": "usgpd",
    "PACKNG_UNIT": "packng_unit",
    "RTRVL_CMMND_DT": "rtrvl_cmmnd_dt",
    "RECALL_COMMAND_DATE": "recall_command_date",
    "OPEN_END_DATE": "open_end_date",
    "RM": "rm",
}

KEY_COLUMNS = (
    "item_seq",
    "prduct",
    "mnfctur_no",
    "recall_command_date",
    "rtrvl_cmmnd_dt",
    "rtrvl_resn",
)


def _unwrap_items(raw_items: object) -> list[dict]:
    if not raw_items:
        return []
    if isinstance(raw_items, dict):
        raw_items = raw_items.get("item", [])
        if isinstance(raw_items, dict):
            raw_items = [raw_items]
    if not isinstance(raw_items, list):
        return []

    rows: list[dict] = []
    for entry in raw_items:
        if isinstance(entry, dict) and isinstance(entry.get("item"), dict):
            rows.append(entry["item"])
        elif isinstance(entry, dict):
            rows.append(entry)
    return rows


def fetch_page(
    client: httpx.Client,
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
            resp = client.get(API_URL, params=params, timeout=30.0)
            resp.raise_for_status()
            payload = resp.json()
            body = payload.get("body") or payload.get("response", {}).get("body") or {}
            total_count = int(body.get("totalCount") or 0)
            rows = _unwrap_items(body.get("items"))
            return total_count, rows
        except (httpx.HTTPError, ValueError) as err:
            last_err = err
            if attempt < max_retries:
                wait_sec = 1.5 * attempt
                print(
                    f"  [경고] page {page_no} 실패 ({err}) -> {wait_sec:.1f}초 후 재시도 "
                    f"({attempt}/{max_retries})"
                )
                time.sleep(wait_sec)
    raise RuntimeError(f"page {page_no} 최종 실패: {last_err}") from last_err


def _make_recall_key(row: pd.Series) -> str:
    joined = "|".join("" if pd.isna(row[c]) else str(row[c]) for c in KEY_COLUMNS)
    return hashlib.md5(joined.encode("utf-8")).hexdigest()


def transform_recalls(rows: list[dict]) -> pd.DataFrame:
    if not rows:
        return pd.DataFrame(columns=["recall_key", *FIELD_MAP.values()])

    df = pd.DataFrame(rows)
    for src_col in FIELD_MAP:
        if src_col not in df.columns:
            df[src_col] = None

    df = df[list(FIELD_MAP.keys())].rename(columns=FIELD_MAP)
    for col in df.columns:
        df[col] = clean_str_series(df[col])

    df["recall_key"] = df.apply(_make_recall_key, axis=1)
    return df.drop_duplicates(subset=["recall_key"], keep="last")


def load_mfds_recalls(num_of_rows: int = 100, delay: float = 0.05) -> int:
    service_key = get_service_key()
    print("[MFDS 의약품 회수·판매중지 API 적재]")

    all_rows: list[dict] = []
    with httpx.Client() as client, BronzeWriter("mfds_drug_recalls") as bronze:
        total_count, first_rows = fetch_page(
            client, service_key, page_no=1, num_of_rows=num_of_rows
        )
        total_pages = math.ceil(total_count / num_of_rows) if total_count else 0
        if total_pages == 0:
            print("  조회된 데이터가 없습니다.")
            return 0

        print(
            f"  전체: {total_count:,}건 ({total_pages} 페이지, numOfRows={num_of_rows})"
        )
        bronze.write_batch(first_rows)
        all_rows.extend(first_rows)

        for page_no in range(2, total_pages + 1):
            _, rows = fetch_page(
                client, service_key, page_no=page_no, num_of_rows=num_of_rows
            )
            bronze.write_batch(rows)
            all_rows.extend(rows)
            if delay > 0 and page_no < total_pages:
                time.sleep(delay)

    df = transform_recalls(all_rows)
    print(f"  원본 {len(all_rows):,}행 -> 정제 후 {len(df):,}행")

    loaded = upsert_dataframe(
        df,
        table_name="mfds_drug_recalls",
        pk_columns=["recall_key"],
        chunk_size=1000,
    )
    print(f"[MFDS 회수·판매중지 적재 완료] 총 {loaded:,}건")
    return loaded


def main() -> None:
    load_mfds_recalls()


if __name__ == "__main__":
    main()
