from __future__ import annotations

import argparse
from typing import Any

from yak.db import UpsertStats
from yak.etl.runner import TransformFn, run_datagokr_full
from yak.utils import clean_str, parse_date, sha256_key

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
        prohibit_content = clean_str(raw.get("PROHBT_CONTENT"))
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
    prohibit_content = clean_str(raw.get("PROHBT_CONTENT"))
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
    prohibit_content = clean_str(raw.get("PROHBT_CONTENT"))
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
    prohibit_content = clean_str(raw.get("PROHBT_CONTENT"))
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


def main() -> None:
    parser = argparse.ArgumentParser(
        description="식약처 DUR 8종(품목 7종 + 성분 병용금기 1종) ETL"
    )
    parser.add_argument(
        "--target",
        choices=[*DUR_TARGETS.keys(), "all"],
        default="all",
    )
    parser.add_argument("--mode", choices=["full", "weekly"], default="full")
    parser.add_argument("--run-date", default=None, help="YYYYMMDD (기본: 오늘)")
    args = parser.parse_args()

    targets = list(DUR_TARGETS) if args.target == "all" else [args.target]
    for name in targets:
        sync_dur_target(name, run_mode=args.mode, run_date=args.run_date)


if __name__ == "__main__":
    main()
