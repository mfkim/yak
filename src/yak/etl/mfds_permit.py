from __future__ import annotations

import argparse
import datetime
from typing import Any

from yak.bronze import BronzeWriter
from yak.db import UpsertStats, upsert_records
from yak.etl.runner import run_datagokr_full
from yak.http import create_http_client, fetch_datagokr_pages
from yak.ops import etl_run
from yak.utils import (
    clean_mfds_xml,
    clean_str,
    parse_bool_yn,
    parse_date,
    parse_int,
    sha256_key,
)

_BASE = "https://apis.data.go.kr/1471000/DrugPrdtPrmsnInfoService08"
URL_PRMSN_LIST = f"{_BASE}/getDrugPrdtPrmsnInq08"
URL_DRUG_DETAIL = f"{_BASE}/getDrugPrdtPrmsnDtlInq08"
URL_MAIN_INGRS = f"{_BASE}/getDrugPrdtMcpnDtlInq08"


def transform_prmsn_list(raw: dict[str, Any]) -> dict[str, Any] | None:
    item_seq = clean_str(raw.get("ITEM_SEQ"))
    if not item_seq:
        return None
    ingr_cnt = parse_int(raw.get("ITEM_INGR_CNT"))
    if ingr_cnt is not None and ingr_cnt < 0:
        ingr_cnt = None
    return {
        "item_seq": item_seq,
        "item_name": clean_str(raw.get("ITEM_NAME")) or "(미기재)",
        "item_eng_name": clean_str(raw.get("ITEM_ENG_NAME")),
        "entp_name": clean_str(raw.get("ENTP_NAME")),
        "entp_eng_name": clean_str(raw.get("ENTP_ENG_NAME")),
        "entp_seq": clean_str(raw.get("ENTP_SEQ")),
        "entp_no": clean_str(raw.get("ENTP_NO")),
        "biz_reg_no": clean_str(raw.get("BIZRNO")),
        "permit_date": parse_date(raw.get("ITEM_PERMIT_DATE")),
        "industry_type": clean_str(raw.get("INDUTY")),
        "item_std_code": clean_str(raw.get("PRDLST_STDR_CODE")),
        "etc_otc_name": clean_str(raw.get("SPCLTY_PBLC")),
        "product_type": clean_str(raw.get("PRDUCT_TYPE")),
        "permit_no": clean_str(raw.get("PRDUCT_PRMISN_NO")),
        "main_ingr_eng": clean_str(raw.get("ITEM_INGR_NAME")),
        "main_ingr_count": ingr_cnt,
        "big_image_url": clean_str(raw.get("BIG_PRDT_IMG_URL")),
        "permit_kind_code": clean_str(raw.get("PERMIT_KIND_CODE")),
        "cancel_date": parse_date(raw.get("CANCEL_DATE")),
        "cancel_status": clean_str(raw.get("CANCEL_NAME")),
        "edi_code_raw": clean_str(raw.get("EDI_CODE")),
    }


def transform_drug_detail(raw: dict[str, Any]) -> dict[str, Any] | None:
    item_seq = clean_str(raw.get("ITEM_SEQ"))
    if not item_seq:
        return None
    return {
        "item_seq": item_seq,
        "item_name": clean_str(raw.get("ITEM_NAME")) or "(미기재)",
        "item_eng_name": clean_str(raw.get("ITEM_ENG_NAME")),
        "entp_name": clean_str(raw.get("ENTP_NAME")),
        "entp_eng_name": clean_str(raw.get("ENTP_ENG_NAME")),
        "entp_no": clean_str(raw.get("ENTP_NO")),
        "biz_reg_no": clean_str(raw.get("BIZRNO")),
        "consign_manufacturer": clean_str(raw.get("CNSGN_MANUF")),
        "etc_otc_code": clean_str(raw.get("ETC_OTC_CODE")),
        "permit_kind_name": clean_str(raw.get("PERMIT_KIND_NAME")),
        "product_category": clean_str(raw.get("MAKE_MATERIAL_FLAG")),
        "industry_type": clean_str(raw.get("INDUTY_TYPE")),
        "new_drug_class": clean_str(raw.get("NEWDRUG_CLASS_NAME")),
        "narcotic_kind": clean_str(raw.get("NARCOTIC_KIND_CODE")),
        "is_rare_drug": parse_bool_yn(raw.get("RARE_DRUG_YN")),
        "atc_code": clean_str(raw.get("ATC_CODE")),
        "cancel_status": clean_str(raw.get("CANCEL_NAME")),
        "permit_date": parse_date(raw.get("ITEM_PERMIT_DATE")),
        "cancel_date": parse_date(raw.get("CANCEL_DATE")),
        "change_date": parse_date(raw.get("CHANGE_DATE")),
        "reexam_target": clean_str(raw.get("REEXAM_TARGET")),
        "reexam_period": clean_str(raw.get("REEXAM_DATE")),
        "data_protect_start_date": parse_date(raw.get("DATA_PROTECT_START_DATE")),
        "data_protect_end_date": parse_date(raw.get("DATA_PROTECT_END_DATE")),
        "change_history": clean_str(raw.get("GBN_NAME")),
        "appearance": clean_str(raw.get("CHART")),
        "total_content": clean_str(raw.get("TOTAL_CONTENT")),
        "package_unit": clean_str(raw.get("PACK_UNIT")),
        "storage_method": clean_str(raw.get("STORAGE_METHOD")),
        "validity_period": clean_str(raw.get("VALID_TERM")),
        "material_raw": clean_str(raw.get("MATERIAL_NAME")),
        "main_ingr_kor": clean_str(raw.get("MAIN_ITEM_INGR")),
        "main_ingr_eng": clean_str(raw.get("MAIN_INGR_ENG")),
        "additives_raw": clean_str(raw.get("INGR_NAME")),
        "edi_code_raw": clean_str(raw.get("EDI_CODE")),
        "barcode_raw": clean_str(raw.get("BAR_CODE")),
        "ee_doc_url": clean_str(raw.get("EE_DOC_ID")),
        "ud_doc_url": clean_str(raw.get("UD_DOC_ID")),
        "nb_doc_url": clean_str(raw.get("NB_DOC_ID")),
        "insert_file_url": clean_str(raw.get("INSERT_FILE")),
        "ee_doc_text": clean_mfds_xml(raw.get("EE_DOC_DATA")),
        "ud_doc_text": clean_mfds_xml(raw.get("UD_DOC_DATA")),
        "nb_doc_text": clean_mfds_xml(raw.get("NB_DOC_DATA")),
        "pn_doc_text": clean_mfds_xml(raw.get("PN_DOC_DATA")),
    }


def transform_main_ingr(raw: dict[str, Any]) -> dict[str, Any] | None:
    item_seq = clean_str(raw.get("ITEM_SEQ"))
    if not item_seq:
        return None
    total_amount_seq = clean_str(raw.get("TAMT_SEQ"))
    material_seq = clean_str(raw.get("MTRAL_SN"))
    material_code = clean_str(raw.get("MTRAL_CODE"))
    material_name = clean_str(raw.get("MTRAL_NM"))
    quantity = clean_str(raw.get("QNT"))
    unit_name = clean_str(raw.get("INGD_UNIT_CD"))
    active_content_note = clean_str(raw.get("CPNT_CTNT_CONT"))

    ingr_key = sha256_key(
        item_seq,
        total_amount_seq,
        material_seq,
        material_code,
        material_name,
        quantity,
        unit_name,
        active_content_note,
    )
    return {
        "ingr_key": ingr_key,
        "item_seq": item_seq,
        "item_name": clean_str(raw.get("PRDUCT")),
        "entp_name": clean_str(raw.get("ENTRPS")),
        "entp_permit_no": clean_str(raw.get("ENTRPS_PRMISN_NO")),
        "biz_reg_no": clean_str(raw.get("BIZRNO")),
        "total_amount_seq": total_amount_seq,
        "material_seq": material_seq,
        "material_code": material_code,
        "material_name": material_name,
        "quantity": quantity,
        "unit_name": unit_name,
        "main_ingr_eng": clean_str(raw.get("MAIN_INGR_ENG")),
        "active_content_note": active_content_note,
    }


def sync_prmsn_list(
    *, run_mode: str = "full", run_date: str | None = None
) -> UpsertStats:
    return run_datagokr_full(
        source_name="mfds_drug_prmsn_list",
        url=URL_PRMSN_LIST,
        pk_columns=["item_seq"],
        transform=transform_prmsn_list,
        run_mode=run_mode,
        run_date=run_date,
        timeout=45.0,
    )


def sync_drugs_full(
    *, run_mode: str = "full", run_date: str | None = None
) -> UpsertStats:
    return run_datagokr_full(
        source_name="mfds_drugs",
        url=URL_DRUG_DETAIL,
        pk_columns=["item_seq"],
        transform=transform_drug_detail,
        run_mode=run_mode,
        run_date=run_date,
        timeout=90.0,
        flush_size=500,
        log_every_pages=25,
    )


def sync_drugs_daily(
    *,
    run_date: str | None = None,
    lookback_days: int = 2,
) -> tuple[UpsertStats, set[str]]:
    """일간 증분: 변경일자 구간(lookback_days) + 최근 허가일자 일별 조회 합집합."""
    base_dt = (
        datetime.datetime.strptime(run_date, "%Y%m%d").date()
        if run_date
        else datetime.date.today()
    )
    end_ymd = base_dt.strftime("%Y%m%d")
    start_ymd = (base_dt - datetime.timedelta(days=lookback_days)).strftime("%Y%m%d")
    permit_dates = [
        (base_dt - datetime.timedelta(days=d)).strftime("%Y%m%d")
        for d in range(lookback_days + 1)
    ]

    queries: list[tuple[str, dict[str, str]]] = [
        (
            f"change:{start_ymd}~{end_ymd}",
            {"start_change_date": start_ymd, "end_change_date": end_ymd},
        ),
        *[(f"permit:{ymd}", {"item_permit_date": ymd}) for ymd in permit_dates],
    ]

    touched_seqs: set[str] = set()
    records: list[dict[str, Any]] = []

    with (
        etl_run(
            "mfds_drugs",
            schema_name="src",
            run_mode="daily",
            watermark_from=start_ymd,
            watermark_to=end_ymd,
        ) as ctx,
        create_http_client(timeout=60.0) as client,
        BronzeWriter("mfds_drugs", mode="delta", run_date=end_ymd) as bw,
    ):
        ctx.bronze_path = bw.relative_path
        api_total_sum = 0

        for label, extra in queries:
            first = True
            for _page_no, total_count, raw_items in fetch_datagokr_pages(
                client, URL_DRUG_DETAIL, extra_params=extra
            ):
                if first:
                    api_total_sum += total_count
                    print(f"  [mfds_drugs daily] {label} -> totalCount={total_count:,}")
                    first = False
                for raw in raw_items:
                    bw.write(raw)
                    rec = transform_drug_detail(raw)
                    if rec is not None:
                        touched_seqs.add(rec["item_seq"])
                        records.append(rec)

        ctx.api_total_count = api_total_sum
        bw.api_total_count = api_total_sum
        if records:
            ctx.stats.add(upsert_records("src", "mfds_drugs", records, ["item_seq"]))

        print(
            f"[mfds_drugs daily] 완료 | touched={len(touched_seqs):,}, "
            f"ins={ctx.stats.inserted:,}, upd={ctx.stats.updated:,}, "
            f"unchg={ctx.stats.unchanged:,} | bronze={bw.relative_path}"
        )
        return ctx.stats, touched_seqs


def sync_main_ingrs_for_items(
    item_seqs: list[str] | set[str],
    *,
    run_date: str | None = None,
) -> UpsertStats:
    """일간 증분에서 변경된 품목(item_seq)의 주성분 상세만 단건 동기화."""
    seqs = sorted(set(item_seqs))
    if not seqs:
        return UpsertStats()

    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    records: list[dict[str, Any]] = []

    with (
        etl_run(
            "mfds_drug_main_ingrs",
            schema_name="src",
            run_mode="daily",
            watermark_to=today,
        ) as ctx,
        create_http_client(timeout=45.0) as client,
        BronzeWriter("mfds_drug_main_ingrs", mode="delta", run_date=today) as bw,
    ):
        ctx.bronze_path = bw.relative_path
        for seq in seqs:
            for _page_no, total_count, raw_items in fetch_datagokr_pages(
                client, URL_MAIN_INGRS, extra_params={"item_seq": seq}
            ):
                if total_count > 500:
                    raise RuntimeError(
                        f"[mfds_drug_main_ingrs daily] item_seq={seq} 필터가 무시됨 (totalCount={total_count:,})"
                    )
                for raw in raw_items:
                    bw.write(raw)
                    rec = transform_main_ingr(raw)
                    if rec is not None and rec["item_seq"] == seq:
                        records.append(rec)

        ctx.api_total_count = len(records)
        bw.api_total_count = len(records)
        if records:
            ctx.stats.add(
                upsert_records("src", "mfds_drug_main_ingrs", records, ["ingr_key"])
            )
        print(
            f"[mfds_drug_main_ingrs daily] 완료 | items={len(seqs):,}, "
            f"ins={ctx.stats.inserted:,}, upd={ctx.stats.updated:,}, unchg={ctx.stats.unchanged:,}"
        )
        return ctx.stats


def sync_main_ingrs_full(
    *, run_mode: str = "full", run_date: str | None = None
) -> UpsertStats:
    return run_datagokr_full(
        source_name="mfds_drug_main_ingrs",
        url=URL_MAIN_INGRS,
        pk_columns=["ingr_key"],
        transform=transform_main_ingr,
        run_mode=run_mode,
        run_date=run_date,
        timeout=60.0,
        flush_size=2000,
        log_every_pages=100,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="식약처 허가정보 3종(목록·상세·주성분) ETL"
    )
    parser.add_argument(
        "--target",
        choices=["prmsn_list", "drugs", "main_ingrs", "all"],
        default="all",
    )
    parser.add_argument("--mode", choices=["full", "daily"], default="full")
    parser.add_argument("--run-date", default=None, help="YYYYMMDD (기본: 오늘)")
    args = parser.parse_args()

    if args.mode == "daily":
        sync_drugs_daily(run_date=args.run_date)
        return

    if args.target in {"prmsn_list", "all"}:
        sync_prmsn_list(run_date=args.run_date)
    if args.target in {"drugs", "all"}:
        sync_drugs_full(run_date=args.run_date)
    if args.target in {"main_ingrs", "all"}:
        sync_main_ingrs_full(run_date=args.run_date)


if __name__ == "__main__":
    main()
