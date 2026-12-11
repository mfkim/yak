from __future__ import annotations

import argparse
import datetime
import re
from collections.abc import Iterable
from typing import Any

from sqlalchemy import text

from yak.bronze import BronzeWriter
from yak.db import UpsertStats, get_engine, upsert_records
from yak.etl.runner import run_datagokr_full
from yak.http import ApiRequestError, create_http_client, fetch_datagokr_pages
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

_UNSAFE_QUERY_CHARS_RE = re.compile(r"[%'\";\\]")
_LEADING_TAG_RE = re.compile(r"^(?:\([^)]*\)|\[[^\]]*\])\s*")
_SHORT_SPLIT_RE = re.compile(r"[(\[%/,']")


def _build_main_ingr_query_candidates(
    item_name: str,
    entp_name: str | None,
) -> list[dict[str, str]]:
    """식약처 주성분 API(Prduct/Entrps) 안전 조회 파라미터 후보 생성."""
    safe_entp = (
        entp_name
        if entp_name and not _UNSAFE_QUERY_CHARS_RE.search(entp_name)
        else None
    )
    cleaned_lead = _LEADING_TAG_RE.sub("", item_name).strip()
    short_name = _SHORT_SPLIT_RE.split(cleaned_lead)[0].strip()

    name_candidates: list[str] = []
    for cand in (item_name, short_name):
        if (
            cand
            and len(cand) >= 2
            and not _UNSAFE_QUERY_CHARS_RE.search(cand)
            and cand not in name_candidates
        ):
            name_candidates.append(cand)

    params_list: list[dict[str, str]] = []
    if safe_entp:
        for name in name_candidates:
            params_list.append({"Prduct": name, "Entrps": safe_entp})
    for name in name_candidates:
        params_list.append({"Prduct": name})
    return params_list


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
    permit_lookback_days: int | None = None,
) -> tuple[UpsertStats, set[str]]:
    """일간 증분: 변경일자 구간(lookback_days) + 허가일자 일별 조회(기본 최소 7일) 합집합."""
    base_dt = (
        datetime.datetime.strptime(run_date, "%Y%m%d").date()
        if run_date
        else datetime.date.today()
    )
    end_ymd = base_dt.strftime("%Y%m%d")
    start_ymd = (base_dt - datetime.timedelta(days=lookback_days)).strftime("%Y%m%d")
    effective_permit_lookback = (
        max(lookback_days, 7) if permit_lookback_days is None else permit_lookback_days
    )
    permit_dates = [
        (base_dt - datetime.timedelta(days=d)).strftime("%Y%m%d")
        for d in range(effective_permit_lookback + 1)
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


def sync_drugs_list_diff(
    *,
    run_date: str | None = None,
    run_mode: str = "weekly",
    max_delete_candidates: int = 500,
    item_seqs: Iterable[str] | None = None,
) -> tuple[UpsertStats, set[str]]:
    """허가목록(mfds_drug_prmsn_list)과 허가상세(mfds_drugs) 차집합을 단건 동기화."""
    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    target_seqs: list[str] | None = None
    if item_seqs is not None:
        target_seqs = sorted(set(item_seqs))
        if not target_seqs:
            return UpsertStats(), set()

    pl_filter = "  AND pl.item_seq = ANY(:seqs) " if target_seqs is not None else ""
    d_filter = "  AND d.item_seq = ANY(:seqs) " if target_seqs is not None else ""
    q_params: dict[str, Any] = {"seqs": target_seqs} if target_seqs is not None else {}

    with get_engine().connect() as conn:
        upsert_candidates = [
            str(r[0])
            for r in conn.execute(
                text(
                    "SELECT pl.item_seq "
                    "FROM src.mfds_drug_prmsn_list pl "
                    "LEFT JOIN src.mfds_drugs d ON d.item_seq = pl.item_seq "
                    "WHERE NOT pl.is_deleted "
                    "  AND ( "
                    "      d.item_seq IS NULL "
                    "      OR d.is_deleted "
                    "      OR pl.cancel_status IS DISTINCT FROM d.cancel_status "
                    "      OR pl.cancel_date IS DISTINCT FROM d.cancel_date "
                    "  ) "
                    + pl_filter
                    + "ORDER BY pl.item_seq"
                ),
                q_params,
            ).all()
        ]
        delete_candidates = [
            str(r[0])
            for r in conn.execute(
                text(
                    "SELECT d.item_seq "
                    "FROM src.mfds_drugs d "
                    "LEFT JOIN src.mfds_drug_prmsn_list pl "
                    "  ON pl.item_seq = d.item_seq AND NOT pl.is_deleted "
                    "WHERE NOT d.is_deleted "
                    "  AND pl.item_seq IS NULL "
                    + d_filter
                    + "ORDER BY d.item_seq"
                ),
                q_params,
            ).all()
        ]

    if len(delete_candidates) > max_delete_candidates:
        print(
            f"  [경고] mfds_drugs list-diff 삭제 후보 {len(delete_candidates):,}건이 "
            f"안전 상한({max_delete_candidates:,})을 초과해 Soft Delete를 건너뜁니다."
        )
        delete_candidates = []

    if not upsert_candidates and not delete_candidates:
        print("[mfds_drugs list-diff] 목록↔상세 불일치 0건 — 동기화 생략")
        return UpsertStats(), set()

    touched_seqs: set[str] = set()
    records: list[dict[str, Any]] = []
    confirmed_deletes: list[str] = []
    pending_count = 0

    with (
        etl_run(
            "mfds_drugs",
            schema_name="src",
            run_mode=run_mode,
            watermark_to=today,
        ) as ctx,
        create_http_client(timeout=45.0) as client,
        BronzeWriter("mfds_drugs", mode="delta", run_date=today) as bw,
    ):
        ctx.bronze_path = bw.relative_path

        for seq in upsert_candidates:
            matched: list[dict[str, Any]] = []
            raws: list[dict[str, Any]] = []
            try:
                for _page_no, _total_count, raw_items in fetch_datagokr_pages(
                    client, URL_DRUG_DETAIL, extra_params={"item_seq": seq}
                ):
                    for raw in raw_items:
                        rec = transform_drug_detail(raw)
                        if rec is not None and rec["item_seq"] == seq:
                            raws.append(raw)
                            matched.append(rec)
            except ApiRequestError as err:
                print(
                    f"  [경고] mfds_drugs list-diff 단건 조회 실패 item_seq={seq} ({err})"
                )
                continue

            if matched:
                for raw in raws:
                    bw.write(raw)
                records.extend(matched)
                touched_seqs.add(seq)
            else:
                pending_count += 1
                print(
                    f"  [안내] mfds_drugs list-diff item_seq={seq}: 상세 API 미반영 대기"
                )

        for seq in delete_candidates:
            matched = []
            raws = []
            try:
                for _page_no, _total_count, raw_items in fetch_datagokr_pages(
                    client, URL_DRUG_DETAIL, extra_params={"item_seq": seq}
                ):
                    for raw in raw_items:
                        rec = transform_drug_detail(raw)
                        if rec is not None and rec["item_seq"] == seq:
                            raws.append(raw)
                            matched.append(rec)
            except ApiRequestError as err:
                print(
                    f"  [경고] mfds_drugs list-diff 삭제 재확인 실패 item_seq={seq} "
                    f"— 안전상 삭제 보류 ({err})"
                )
                continue

            if matched:
                for raw in raws:
                    bw.write(raw)
                records.extend(matched)
                touched_seqs.add(seq)
            else:
                confirmed_deletes.append(seq)

        ctx.api_total_count = len(records)
        bw.api_total_count = len(records)

        if records:
            ctx.stats.add(upsert_records("src", "mfds_drugs", records, ["item_seq"]))

        if confirmed_deletes:
            with get_engine().begin() as conn:
                res = conn.execute(
                    text(
                        "UPDATE src.mfds_drugs "
                        "SET is_deleted = TRUE, deleted_at = NOW(), updated_at = NOW() "
                        "WHERE NOT is_deleted AND item_seq = ANY(:seqs)"
                    ),
                    {"seqs": confirmed_deletes},
                )
                ctx.stats.deleted += res.rowcount or 0
            touched_seqs.update(confirmed_deletes)

        print(
            f"[mfds_drugs list-diff] 완료 | upsert_cand={len(upsert_candidates):,}, "
            f"del_cand={len(delete_candidates):,}, pending={pending_count:,}, "
            f"ins={ctx.stats.inserted:,}, upd={ctx.stats.updated:,}, "
            f"unchg={ctx.stats.unchanged:,}, del={ctx.stats.deleted:,}"
        )
        return ctx.stats, touched_seqs


def find_missing_main_ingr_items(
    *,
    lookback_days: int = 30,
    run_date: str | None = None,
) -> list[str]:
    """최근 lookback_days 이내 허가 품목 중 주성분 상세가 0건인 item_seq 조회."""
    base_dt = (
        datetime.datetime.strptime(run_date, "%Y%m%d").date()
        if run_date
        else datetime.date.today()
    )
    cutoff = base_dt - datetime.timedelta(days=lookback_days)

    with get_engine().connect() as conn:
        rows = conn.execute(
            text(
                "SELECT d.item_seq "
                "FROM src.mfds_drugs d "
                "WHERE NOT d.is_deleted "
                "  AND COALESCE(d.permit_date, d.first_seen_at::DATE) >= :cutoff "
                "  AND NOT EXISTS ( "
                "      SELECT 1 "
                "      FROM src.mfds_drug_main_ingrs mi "
                "      WHERE mi.item_seq = d.item_seq "
                "        AND NOT mi.is_deleted "
                "  ) "
                "ORDER BY d.item_seq"
            ),
            {"cutoff": cutoff},
        ).all()
    return [str(r[0]) for r in rows]


def sync_main_ingrs_for_items(
    item_seqs: Iterable[str],
    *,
    run_date: str | None = None,
    run_mode: str = "daily",
) -> UpsertStats:
    """증분·주간 백필 대상 품목의 주성분 상세를 Prduct/Entrps 안전 필터로 단건 동기화."""
    seqs = sorted(set(item_seqs))
    if not seqs:
        return UpsertStats()

    with get_engine().connect() as conn:
        target_rows = (
            conn.execute(
                text(
                    "SELECT item_seq, item_name, entp_name "
                    "FROM src.mfds_drugs "
                    "WHERE NOT is_deleted AND item_seq = ANY(:seqs) "
                    "ORDER BY item_seq"
                ),
                {"seqs": seqs},
            )
            .mappings()
            .all()
        )

    if not target_rows:
        return UpsertStats()

    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    records: list[dict[str, Any]] = []
    warn_items: list[str] = []

    with (
        etl_run(
            "mfds_drug_main_ingrs",
            schema_name="src",
            run_mode=run_mode,
            watermark_to=today,
        ) as ctx,
        create_http_client(timeout=45.0) as client,
        BronzeWriter("mfds_drug_main_ingrs", mode="delta", run_date=today) as bw,
    ):
        ctx.bronze_path = bw.relative_path
        for row in target_rows:
            seq = str(row["item_seq"])
            item_name = clean_str(row["item_name"])
            entp_name = clean_str(row["entp_name"])
            if not item_name:
                continue

            candidates = _build_main_ingr_query_candidates(item_name, entp_name)
            matched_for_seq = 0
            succeeded_query = False

            for extra in candidates:
                candidate_rows: list[dict[str, Any]] = []
                candidate_raws: list[dict[str, Any]] = []
                too_broad = False
                try:
                    for _page_no, total_count, raw_items in fetch_datagokr_pages(
                        client, URL_MAIN_INGRS, extra_params=extra
                    ):
                        if total_count > 500:
                            too_broad = True
                            break
                        for raw in raw_items:
                            candidate_raws.append(raw)
                            rec = transform_main_ingr(raw)
                            if rec is not None and rec["item_seq"] == seq:
                                candidate_rows.append(rec)
                except ApiRequestError as err:
                    print(
                        f"  [경고] mfds_drug_main_ingrs {run_mode} item_seq={seq} "
                        f"params={extra} 실패 -> 다음 후보 시도 ({err})"
                    )
                    continue

                if too_broad:
                    continue

                succeeded_query = True
                if candidate_rows:
                    for raw in candidate_raws:
                        bw.write(raw)
                    records.extend(candidate_rows)
                    matched_for_seq = len(candidate_rows)
                    break

            if not succeeded_query:
                warn_items.append(f"{seq}({item_name})")
                print(
                    f"  [경고] mfds_drug_main_ingrs {run_mode} item_seq={seq}({item_name}) "
                    "모든 조회 후보 실패 — 주간 전량 동기화 시 보정됨"
                )
            elif matched_for_seq == 0:
                print(
                    f"  [안내] mfds_drug_main_ingrs {run_mode} item_seq={seq}({item_name}): 주성분 행 없음"
                )

        ctx.api_total_count = len(records)
        bw.api_total_count = len(records)
        if records:
            ctx.stats.add(
                upsert_records("src", "mfds_drug_main_ingrs", records, ["ingr_key"])
            )
        print(
            f"[mfds_drug_main_ingrs {run_mode}] 완료 | items={len(target_rows):,}, "
            f"matched={len(records):,}, warned={len(warn_items)}, "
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
