from __future__ import annotations

import argparse
from typing import Any

from yak.db import UpsertStats
from yak.etl.runner import run_datagokr_full
from yak.utils import clean_str, parse_date, sha256_key

URL_RECALLS = (
    "https://apis.data.go.kr/1471000/"
    "MdcinRtrvlSleStpgeInfoService05/getMdcinRtrvlSleStpgeItem05"
)


def transform_recall(raw: dict[str, Any]) -> dict[str, Any] | None:
    item_seq = clean_str(raw.get("ITEM_SEQ"))
    item_name = clean_str(raw.get("PRDUCT"))
    entp_name = clean_str(raw.get("ENTRPS"))
    if not item_seq and not item_name:
        return None

    std_code_raw = clean_str(raw.get("STD_CD"))
    recall_reason = clean_str(raw.get("RTRVL_RESN"))
    lot_no = clean_str(raw.get("MNFCTUR_NO"))
    manufacture_date_raw = clean_str(raw.get("MNFCTUR_DT"))
    shelf_life_raw = clean_str(raw.get("USGPD"))
    package_unit = clean_str(raw.get("PACKNG_UNIT"))
    command_timestamp_raw = clean_str(raw.get("RTRVL_CMMND_DT"))
    command_date = parse_date(raw.get("RECALL_COMMAND_DATE")) or parse_date(
        command_timestamp_raw
    )
    open_end_date = parse_date(raw.get("OPEN_END_DATE"))

    recall_key = sha256_key(
        item_seq,
        item_name,
        entp_name,
        std_code_raw,
        lot_no,
        manufacture_date_raw,
        shelf_life_raw,
        package_unit,
        recall_reason,
        command_timestamp_raw,
        command_date.isoformat() if command_date else None,
        open_end_date.isoformat() if open_end_date else None,
    )
    return {
        "recall_key": recall_key,
        "item_seq": item_seq,
        "item_name": item_name,
        "entp_name": entp_name,
        "entp_address": clean_str(raw.get("ENTRPS_ADRES")),
        "biz_reg_no": clean_str(raw.get("BIZRNO")),
        "std_code_raw": std_code_raw,
        "recall_reason": recall_reason,
        "lot_no": lot_no,
        "manufacture_date_raw": manufacture_date_raw,
        "shelf_life_raw": shelf_life_raw,
        "package_unit": package_unit,
        "command_timestamp_raw": command_timestamp_raw,
        "command_date": command_date,
        "open_end_date": open_end_date,
        "remark": clean_str(raw.get("RM")),
    }


def sync_recalls(*, run_mode: str = "full", run_date: str | None = None) -> UpsertStats:
    return run_datagokr_full(
        source_name="mfds_drug_recalls",
        url=URL_RECALLS,
        pk_columns=["recall_key"],
        transform=transform_recall,
        run_mode=run_mode,
        run_date=run_date,
        log_every_pages=10,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="식약처 회수·판매중지 명령 ETL")
    parser.add_argument("--mode", choices=["full", "daily", "weekly"], default="full")
    parser.add_argument("--run-date", default=None, help="YYYYMMDD (기본: 오늘)")
    args = parser.parse_args()
    sync_recalls(run_mode=args.mode, run_date=args.run_date)


if __name__ == "__main__":
    main()
