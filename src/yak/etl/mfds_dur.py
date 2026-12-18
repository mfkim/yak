from __future__ import annotations

import argparse
import datetime
import time
from typing import Any

from yak.bronze import BronzeWriter
from yak.db import UpsertStats, soft_delete_missing, upsert_records
from yak.etl.runner import TransformFn, run_datagokr_full
from yak.http import create_http_client, fetch_datagokr_pages
from yak.ops import WapViolationError, etl_run
from yak.utils import clean_dur_text, clean_str, parse_date, sha256_key

_DUR_ITEM_BASE = "https://apis.data.go.kr/1471000/DURPrdlstInfoService03"
URL_DUR_COMBO = (
    "https://apis.data.go.kr/1471000/DURIrdntInfoService03/getUsjntTabooInfoList02"
)


def _make_basic_dur_transform(table_name: str) -> TransformFn:
    def _transform(raw: dict[str, Any]) -> dict[str, Any] | None:
        item_seq = clean_str(raw.get("ITEM_SEQ"))
        if not item_seq:
            return None
        type_name = clean_str(raw.get("TYPE_NAME"))
        ingr_code = clean_str(raw.get("INGR_CODE"))
        ingr_name = clean_str(raw.get("INGR_NAME"))
        mix_type = clean_str(raw.get("MIX_TYPE"))
        prohibit_content = clean_dur_text(raw.get("PROHBT_CONTENT"))
        remark = clean_str(raw.get("REMARK"))
        notice_date = parse_date(raw.get("NOTIFICATION_DATE"))
        change_date = parse_date(raw.get("CHANGE_DATE"))

        rule_key = sha256_key(
            table_name,
            item_seq,
            type_name,
            ingr_code,
            ingr_name,
            mix_type,
            prohibit_content,
            remark,
            notice_date.isoformat() if notice_date else None,
        )
        return {
            "rule_key": rule_key,
            "type_name": type_name,
            "item_seq": item_seq,
            "item_name": clean_str(raw.get("ITEM_NAME")),
            "entp_name": clean_str(raw.get("ENTP_NAME")),
            "etc_otc_name": clean_str(raw.get("ETC_OTC_NAME")),
            "class_code": clean_str(raw.get("CLASS_CODE")),
            "class_name": clean_str(raw.get("CLASS_NAME")),
            "appearance": clean_str(raw.get("CHART")),
            "form_name": clean_str(raw.get("FORM_NAME")),
            "mix_type": mix_type,
            "ingr_code": ingr_code,
            "ingr_name": ingr_name,
            "ingr_eng_name": clean_str(raw.get("INGR_ENG_NAME")),
            "ingr_eng_full_name": clean_str(raw.get("INGR_ENG_NAME_FULL")),
            "mix_ingr": clean_str(raw.get("MIX_INGR")),
            "main_ingr": clean_str(raw.get("MAIN_INGR")),
            "prohibit_content": prohibit_content,
            "remark": remark,
            "permit_date": parse_date(raw.get("ITEM_PERMIT_DATE")),
            "notice_date": notice_date,
            "change_date": change_date,
        }

    return _transform


def transform_dur_efficacy_dup(raw: dict[str, Any]) -> dict[str, Any] | None:
    item_seq = clean_str(raw.get("ITEM_SEQ"))
    if not item_seq:
        return None
    dur_seq = clean_str(raw.get("DUR_SEQ"))
    type_name = clean_str(raw.get("TYPE_NAME"))
    ingr_code = clean_str(raw.get("INGR_CODE"))
    ingr_name = clean_str(raw.get("INGR_NAME"))
    effect_group_name = clean_str(raw.get("EFFECT_NAME"))
    series_name = clean_str(raw.get("SERS_NAME"))
    prohibit_content = clean_dur_text(raw.get("PROHBT_CONTENT"))
    remark = clean_str(raw.get("REMARK"))
    notice_date = parse_date(raw.get("NOTIFICATION_DATE"))

    rule_key = sha256_key(
        "mfds_dur_efficacy_dup",
        dur_seq,
        item_seq,
        ingr_code,
        ingr_name,
        effect_group_name,
        series_name,
        prohibit_content,
        remark,
        notice_date.isoformat() if notice_date else None,
    )
    return {
        "rule_key": rule_key,
        "dur_seq": dur_seq,
        "type_name": type_name,
        "item_seq": item_seq,
        "item_name": clean_str(raw.get("ITEM_NAME")),
        "entp_name": clean_str(raw.get("ENTP_NAME")),
        "biz_reg_no": clean_str(raw.get("BIZRNO")),
        "etc_otc_code": clean_str(raw.get("ETC_OTC_CODE")),
        "etc_otc_name": clean_str(raw.get("ETC_OTC_NAME")),
        "class_code": clean_str(raw.get("CLASS_CODE")),
        "class_name": clean_str(raw.get("CLASS_NAME")),
        "appearance": clean_str(raw.get("CHART")),
        "form_code": clean_str(raw.get("FORM_CODE")),
        "form_code_name": clean_str(raw.get("FORM_CODE_NAME")),
        "form_name": clean_str(raw.get("FORM_NAME")),
        "mix_type": clean_str(raw.get("MIX")),
        "ingr_code": ingr_code,
        "ingr_name": ingr_name,
        "ingr_eng_name": clean_str(raw.get("INGR_ENG_NAME")),
        "ingr_eng_full_name": clean_str(raw.get("INGR_ENG_NAME_FULL")),
        "mix_ingr": clean_str(raw.get("MIX_INGR")),
        "main_ingr": clean_str(raw.get("MAIN_INGR")),
        "effect_group_name": effect_group_name,
        "series_name": series_name,
        "prohibit_content": prohibit_content,
        "remark": remark,
        "permit_date": parse_date(raw.get("ITEM_PERMIT_DATE")),
        "notice_date": notice_date,
        "change_date": parse_date(raw.get("CHANGE_DATE")),
    }


def transform_dur_split(raw: dict[str, Any]) -> dict[str, Any] | None:
    item_seq = clean_str(raw.get("ITEM_SEQ"))
    if not item_seq:
        return None
    type_name = clean_str(raw.get("TYPE_NAME"))
    form_code_name = clean_str(raw.get("FORM_CODE_NAME"))
    mix_type = clean_str(raw.get("MIX"))
    main_ingr = clean_str(raw.get("MAIN_INGR"))
    prohibit_content = clean_dur_text(raw.get("PROHBT_CONTENT"))
    remark = clean_str(raw.get("REMARK"))
    change_date = parse_date(raw.get("CHANGE_DATE"))

    rule_key = sha256_key(
        "mfds_dur_split",
        item_seq,
        type_name,
        form_code_name,
        mix_type,
        main_ingr,
        prohibit_content,
        remark,
    )
    return {
        "rule_key": rule_key,
        "type_name": type_name,
        "item_seq": item_seq,
        "item_name": clean_str(raw.get("ITEM_NAME")),
        "entp_name": clean_str(raw.get("ENTP_NAME")),
        "biz_reg_no": clean_str(raw.get("BIZRNO")),
        "etc_otc_name": clean_str(raw.get("ETC_OTC_NAME")),
        "class_code": clean_str(raw.get("CLASS_CODE")),
        "class_name": clean_str(raw.get("CLASS_NAME")),
        "appearance": clean_str(raw.get("CHART")),
        "form_code_name": form_code_name,
        "mix_type": mix_type,
        "main_ingr": main_ingr,
        "prohibit_content": prohibit_content,
        "remark": remark,
        "permit_date": parse_date(raw.get("ITEM_PERMIT_DATE")),
        "change_date": change_date,
    }


def transform_dur_combo(raw: dict[str, Any]) -> dict[str, Any] | None:
    ingr_code = clean_str(raw.get("INGR_CODE"))
    mixture_ingr_code = clean_str(raw.get("MIXTURE_INGR_CODE"))
    if not ingr_code or not mixture_ingr_code:
        return None
    mix_type = clean_str(raw.get("MIX_TYPE"))
    mix_ingr = clean_str(raw.get("MIX"))
    origin_raw = clean_str(raw.get("ORI"))
    mixture_mix_type = clean_str(raw.get("MIXTURE_MIX_TYPE"))
    mixture_mix_ingr = clean_str(raw.get("MIXTURE_MIX"))
    mixture_origin_raw = clean_str(raw.get("MIXTURE_ORI"))
    prohibit_content = clean_dur_text(raw.get("PROHBT_CONTENT"))
    remark = clean_str(raw.get("REMARK"))
    status_name = clean_str(raw.get("DEL_YN"))
    notice_date = parse_date(raw.get("NOTIFICATION_DATE"))

    combo_key = sha256_key(
        ingr_code,
        mixture_ingr_code,
        mix_type,
        mix_ingr,
        origin_raw,
        mixture_mix_type,
        mixture_mix_ingr,
        mixture_origin_raw,
        prohibit_content,
        remark,
        status_name,
        notice_date.isoformat() if notice_date else None,
    )
    return {
        "combo_key": combo_key,
        "type_name": clean_str(raw.get("TYPE_NAME")),
        "ingr_code": ingr_code,
        "ingr_kor_name": clean_str(raw.get("INGR_KOR_NAME")),
        "ingr_eng_name": clean_str(raw.get("INGR_ENG_NAME")),
        "mix_type": mix_type,
        "mix_ingr": mix_ingr,
        "origin_raw": origin_raw,
        "ingr_class": clean_str(raw.get("CLASS")),
        "mixture_ingr_code": mixture_ingr_code,
        "mixture_ingr_kor_name": clean_str(raw.get("MIXTURE_INGR_KOR_NAME")),
        "mixture_ingr_eng_name": clean_str(raw.get("MIXTURE_INGR_ENG_NAME")),
        "mixture_mix_type": mixture_mix_type,
        "mixture_mix_ingr": mixture_mix_ingr,
        "mixture_origin_raw": mixture_origin_raw,
        "mixture_class": clean_str(raw.get("MIXTURE_CLASS")),
        "prohibit_content": prohibit_content,
        "remark": remark,
        "status_name": status_name,
        "notice_date": notice_date,
    }


DUR_TARGETS: dict[str, tuple[str, str, list[str], TransformFn]] = {
    "age": (
        "mfds_dur_age",
        f"{_DUR_ITEM_BASE}/getSpcifyAgrdeTabooInfoList03",
        ["rule_key"],
        _make_basic_dur_transform("mfds_dur_age"),
    ),
    "pregnancy": (
        "mfds_dur_pregnancy",
        f"{_DUR_ITEM_BASE}/getPwnmTabooInfoList03",
        ["rule_key"],
        _make_basic_dur_transform("mfds_dur_pregnancy"),
    ),
    "elderly": (
        "mfds_dur_elderly",
        f"{_DUR_ITEM_BASE}/getOdsnAtentInfoList03",
        ["rule_key"],
        _make_basic_dur_transform("mfds_dur_elderly"),
    ),
    "dosage": (
        "mfds_dur_dosage",
        f"{_DUR_ITEM_BASE}/getCpctyAtentInfoList03",
        ["rule_key"],
        _make_basic_dur_transform("mfds_dur_dosage"),
    ),
    "duration": (
        "mfds_dur_duration",
        f"{_DUR_ITEM_BASE}/getMdctnPdAtentInfoList03",
        ["rule_key"],
        _make_basic_dur_transform("mfds_dur_duration"),
    ),
    "efficacy_dup": (
        "mfds_dur_efficacy_dup",
        f"{_DUR_ITEM_BASE}/getEfcyDplctInfoList03",
        ["rule_key"],
        transform_dur_efficacy_dup,
    ),
    "split": (
        "mfds_dur_split",
        f"{_DUR_ITEM_BASE}/getSeobangjeongPartitnAtentInfoList03",
        ["rule_key"],
        transform_dur_split,
    ),
    "combo": (
        "mfds_dur_ingr_combo",
        URL_DUR_COMBO,
        ["combo_key"],
        transform_dur_combo,
    ),
}


def sync_dur_target(
    target: str,
    *,
    run_mode: str = "full",
    run_date: str | None = None,
) -> UpsertStats:
    table_name, url, pk_columns, transform = DUR_TARGETS[target]
    return run_datagokr_full(
        source_name=table_name,
        url=url,
        pk_columns=pk_columns,
        transform=transform,
        run_mode=run_mode,
        run_date=run_date,
    )


_DUR_INGR_BASE = "https://apis.data.go.kr/1471000/DURIrdntInfoService03"
DUR_INGR_RULE_OPS: tuple[tuple[str, str], ...] = (
    ("pregnancy", f"{_DUR_INGR_BASE}/getPwnmTabooInfoList02"),
    ("dosage", f"{_DUR_INGR_BASE}/getCpctyAtentInfoList02"),
    ("duration", f"{_DUR_INGR_BASE}/getMdctnPdAtentInfoList02"),
    ("elderly", f"{_DUR_INGR_BASE}/getOdsnAtentInfoList02"),
    ("age", f"{_DUR_INGR_BASE}/getSpcifyAgrdeTabooInfoList02"),
    ("efficacy_dup", f"{_DUR_INGR_BASE}/getEfcyDplctInfoList02"),
)


def transform_dur_ingr_rule(
    dur_type: str, raw: dict[str, Any]
) -> dict[str, Any] | None:
    ingr_code = clean_str(raw.get("INGR_CODE"))
    if not ingr_code:
        return None
    dur_seq = clean_str(raw.get("DUR_SEQ"))
    type_name = clean_str(raw.get("TYPE_NAME"))
    ingr_name = clean_str(raw.get("INGR_NAME")) or clean_str(raw.get("INGR_KOR_NAME"))
    ingr_eng_name = clean_str(raw.get("INGR_ENG_NAME"))
    mix_type = clean_str(raw.get("MIX_TYPE"))
    mix_ingr = clean_str(raw.get("MIX_INGR"))
    ori_ingr = clean_str(raw.get("ORI_INGR")) or clean_str(raw.get("ORI"))
    class_name = clean_str(raw.get("CLASS_NAME")) or clean_str(raw.get("CLASS"))
    form_name = clean_str(raw.get("FORM_NAME"))
    grade = clean_str(raw.get("GRADE"))
    max_qty = clean_str(raw.get("MAX_QTY"))
    max_dosage_term = clean_str(raw.get("MAX_DOSAGE_TERM"))
    age_base = clean_str(raw.get("AGE_BASE"))
    effect_code = clean_str(raw.get("EFFECT_CODE"))
    series_name = clean_str(raw.get("SERS_NAME"))
    prohibit_content = clean_dur_text(raw.get("PROHBT_CONTENT"))
    remark = clean_str(raw.get("REMARK"))
    status_name = clean_str(raw.get("DEL_YN"))
    notice_date = parse_date(raw.get("NOTIFICATION_DATE"))

    rkey = sha256_key(
        dur_type,
        dur_seq,
        ingr_code,
        mix_type,
        form_name,
        grade,
        max_qty,
        max_dosage_term,
        age_base,
        effect_code,
        series_name,
        prohibit_content,
        remark,
        status_name,
        notice_date.isoformat() if notice_date else None,
    )
    return {
        "ingr_rule_key": rkey,
        "dur_type": dur_type,
        "dur_seq": dur_seq[:30] if dur_seq else None,
        "type_name": type_name[:50] if type_name else None,
        "ingr_code": ingr_code[:20],
        "ingr_name": ingr_name,
        "ingr_eng_name": ingr_eng_name,
        "mix_type": mix_type[:30] if mix_type else None,
        "mix_ingr": mix_ingr,
        "ori_ingr": ori_ingr,
        "class_name": class_name,
        "form_name": form_name,
        "grade": grade[:30] if grade else None,
        "max_qty": max_qty,
        "max_dosage_term": max_dosage_term[:100] if max_dosage_term else None,
        "age_base": age_base[:100] if age_base else None,
        "effect_code": effect_code,
        "series_name": series_name,
        "prohibit_content": prohibit_content,
        "remark": remark,
        "status_name": status_name[:20] if status_name else None,
        "notice_date": notice_date,
    }


def sync_dur_ingr_rules(
    *,
    run_mode: str = "full",
    run_date: str | None = None,
) -> UpsertStats:
    """식약처 DUR 성분정보 6개 오퍼레이션을 단일 테이블(src.mfds_dur_ingr_rules)에 통합 적재."""
    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    started = time.perf_counter()
    pk_columns = ["ingr_rule_key"]

    with (
        etl_run(
            "mfds_dur_ingr_rules",
            schema_name="src",
            run_mode=run_mode,
            watermark_to=today,
        ) as ctx,
        create_http_client(timeout=45.0) as client,
        BronzeWriter("mfds_dur_ingr_rules", mode="full", run_date=today) as bw,
    ):
        ctx.bronze_path = bw.relative_path
        buffer: list[dict[str, Any]] = []
        active_keys: set[tuple[Any, ...]] = set()
        combined_total = 0

        for dur_type, url in DUR_INGR_RULE_OPS:
            op_checked = False
            for _page_no, total_count, items in fetch_datagokr_pages(client, url):
                if not op_checked:
                    combined_total += total_count
                    op_checked = True
                for raw in items:
                    bw.write({"_dur_type": dur_type, **raw})
                    rec = transform_dur_ingr_rule(dur_type, raw)
                    if rec is None:
                        continue
                    k_tup = (rec["ingr_rule_key"],)
                    if k_tup in active_keys:
                        continue
                    active_keys.add(k_tup)
                    buffer.append(rec)

                if len(buffer) >= 1500:
                    ctx.stats.add(
                        upsert_records("src", "mfds_dur_ingr_rules", buffer, pk_columns)
                    )
                    buffer.clear()

        ctx.api_total_count = combined_total
        bw.api_total_count = combined_total
        ctx.assert_wap_safe(combined_total)

        if buffer:
            ctx.stats.add(
                upsert_records("src", "mfds_dur_ingr_rules", buffer, pk_columns)
            )
            buffer.clear()

        if combined_total > 0 and bw.record_count < int(combined_total * 0.95):
            raise WapViolationError(
                f"[수집 불완전] mfds_dur_ingr_rules: total={combined_total:,} vs 실수집={bw.record_count:,}"
            )

        if active_keys:
            ctx.stats.deleted = soft_delete_missing(
                "src", "mfds_dur_ingr_rules", pk_columns, active_keys
            )

        print(
            f"[mfds_dur_ingr_rules] 완료 ({time.perf_counter() - started:.1f}s) | "
            f"raw={bw.record_count:,}, valid={len(active_keys):,}, "
            f"ins={ctx.stats.inserted:,}, upd={ctx.stats.updated:,}, "
            f"unchg={ctx.stats.unchanged:,}, del={ctx.stats.deleted:,}"
        )
        return ctx.stats


def main() -> None:
    parser = argparse.ArgumentParser(
        description="식약처 DUR 8종(품목 7종 + 성분 병용금기 1종) ETL"
    )
    parser.add_argument(
        "--target",
        choices=[*DUR_TARGETS.keys(), "ingr_rules", "all"],
        default="all",
    )
    parser.add_argument("--mode", choices=["full", "weekly"], default="full")
    parser.add_argument("--run-date", default=None, help="YYYYMMDD (기본: 오늘)")
    args = parser.parse_args()

    if args.target == "ingr_rules":
        sync_dur_ingr_rules(run_mode=args.mode, run_date=args.run_date)
        return
    targets = list(DUR_TARGETS) if args.target == "all" else [args.target]
    for name in targets:
        sync_dur_target(name, run_mode=args.mode, run_date=args.run_date)
    if args.target == "all":
        sync_dur_ingr_rules(run_mode=args.mode, run_date=args.run_date)


if __name__ == "__main__":
    main()
