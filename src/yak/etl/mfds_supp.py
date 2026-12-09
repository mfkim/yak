from __future__ import annotations

import argparse
from typing import Any

from yak.db import UpsertStats
from yak.etl.runner import run_datagokr_full
from yak.utils import clean_html, clean_str, parse_date

URL_IDENTS = "https://apis.data.go.kr/1471000/MdcinGrnIdntfcInfoService03/getMdcinGrnIdntfcInfoList03"
URL_GUIDES = "https://apis.data.go.kr/1471000/DrbEasyDrugInfoService/getDrbEasyDrugList"
URL_BIOEQ = "https://apis.data.go.kr/1471000/MdcBioEqInfoService01/getMdcBioEqList01"
URL_COMP = (
    "https://apis.data.go.kr/1471000/MdcCompDrugInfoService04/getMdcCompDrugList04"
)


def transform_ident(raw: dict[str, Any]) -> dict[str, Any] | None:
    item_seq = clean_str(raw.get("ITEM_SEQ"))
    if not item_seq:
        return None
    return {
        "item_seq": item_seq,
        "item_name": clean_str(raw.get("ITEM_NAME")),
        "item_eng_name": clean_str(raw.get("ITEM_ENG_NAME")),
        "entp_seq": clean_str(raw.get("ENTP_SEQ")),
        "entp_name": clean_str(raw.get("ENTP_NAME")),
        "biz_reg_no": clean_str(raw.get("BIZRNO")),
        "appearance": clean_str(raw.get("CHART")),
        "image_url": clean_str(raw.get("ITEM_IMAGE")),
        "print_front": clean_str(raw.get("PRINT_FRONT")),
        "print_back": clean_str(raw.get("PRINT_BACK")),
        "drug_shape": clean_str(raw.get("DRUG_SHAPE")),
        "color_front": clean_str(raw.get("COLOR_CLASS1")),
        "color_back": clean_str(raw.get("COLOR_CLASS2")),
        "line_front": clean_str(raw.get("LINE_FRONT")),
        "line_back": clean_str(raw.get("LINE_BACK")),
        "length_long": clean_str(raw.get("LENG_LONG")),
        "length_short": clean_str(raw.get("LENG_SHORT")),
        "thickness": clean_str(raw.get("THICK")),
        "dosage_form_name": clean_str(raw.get("FORM_CODE_NAME")),
        "class_no": clean_str(raw.get("CLASS_NO")),
        "class_name": clean_str(raw.get("CLASS_NAME")),
        "etc_otc_name": clean_str(raw.get("ETC_OTC_NAME")),
        "mark_front_desc": clean_str(raw.get("MARK_CODE_FRONT_ANAL")),
        "mark_back_desc": clean_str(raw.get("MARK_CODE_BACK_ANAL")),
        "mark_front_img_url": clean_str(raw.get("MARK_CODE_FRONT_IMG")),
        "mark_back_img_url": clean_str(raw.get("MARK_CODE_BACK_IMG")),
        "mark_front_code": clean_str(raw.get("MARK_CODE_FRONT")),
        "mark_back_code": clean_str(raw.get("MARK_CODE_BACK")),
        "edi_code_raw": clean_str(raw.get("EDI_CODE")),
        "std_code_raw": clean_str(raw.get("STD_CD")),
        "permit_date": parse_date(raw.get("ITEM_PERMIT_DATE")),
        "image_regist_date": parse_date(raw.get("IMG_REGIST_TS")),
        "change_date": parse_date(raw.get("CHANGE_DATE")),
    }


def transform_guide(raw: dict[str, Any]) -> dict[str, Any] | None:
    item_seq = clean_str(raw.get("itemSeq"))
    if not item_seq:
        return None
    return {
        "item_seq": item_seq,
        "item_name": clean_str(raw.get("itemName")),
        "entp_name": clean_str(raw.get("entpName")),
        "biz_reg_no": clean_str(raw.get("bizrno")),
        "efficacy_text": clean_html(raw.get("efcyQesitm")),
        "usage_text": clean_html(raw.get("useMethodQesitm")),
        "warning_text": clean_html(raw.get("atpnWarnQesitm")),
        "precaution_text": clean_html(raw.get("atpnQesitm")),
        "interaction_text": clean_html(raw.get("intrcQesitm")),
        "side_effect_text": clean_html(raw.get("seQesitm")),
        "storage_text": clean_html(raw.get("depositMethodQesitm")),
        "image_url": clean_str(raw.get("itemImage")),
        "open_date": parse_date(raw.get("openDe")),
        "update_date": parse_date(raw.get("updateDe")),
    }


def transform_bioeq(raw: dict[str, Any]) -> dict[str, Any] | None:
    item_seq = clean_str(raw.get("ITEM_SEQ"))
    if not item_seq:
        return None
    return {
        "item_seq": item_seq,
        "item_name": clean_str(raw.get("ITEM_NAME")),
        "entp_name": clean_str(raw.get("ENTP_NAME")),
        "biz_reg_no": clean_str(raw.get("BIZRNO")),
        "ingr_kor_name": clean_str(raw.get("INGR_KOR_NAME")),
        "ingr_qty": clean_str(raw.get("INGR_QTY")),
        "dosage_form_name": clean_str(raw.get("SHAPE_CODE_NAME")),
        "notice_date": parse_date(raw.get("BIOEQ_PRODT_NOTICE_DATE")),
    }


def transform_comp(raw: dict[str, Any]) -> dict[str, Any] | None:
    item_seq = clean_str(raw.get("ITEM_SEQ"))
    if not item_seq:
        return None
    return {
        "item_seq": item_seq,
        "item_name": clean_str(raw.get("ITEM_NAME")),
        "entp_name": clean_str(raw.get("ENTP_NAME")),
        "biz_reg_no": clean_str(raw.get("BIZRNO")),
        "ingr_name": clean_str(raw.get("INGR_NAME")),
        "comp_drug_type": clean_str(raw.get("COMP_DRUG_GB_KOR")),
        "dosage_form_name": clean_str(raw.get("SHAPE_CODE_NAME")),
        "notice_date": parse_date(raw.get("BIOEQ_NOTICE_DATE")),
    }


def sync_idents(*, run_mode: str = "full", run_date: str | None = None) -> UpsertStats:
    return run_datagokr_full(
        source_name="mfds_drug_idents",
        url=URL_IDENTS,
        pk_columns=["item_seq"],
        transform=transform_ident,
        run_mode=run_mode,
        run_date=run_date,
    )


def sync_guides(*, run_mode: str = "full", run_date: str | None = None) -> UpsertStats:
    return run_datagokr_full(
        source_name="mfds_drug_guides",
        url=URL_GUIDES,
        pk_columns=["item_seq"],
        transform=transform_guide,
        run_mode=run_mode,
        run_date=run_date,
    )


def sync_bioeq(*, run_mode: str = "full", run_date: str | None = None) -> UpsertStats:
    return run_datagokr_full(
        source_name="mfds_drug_bioeq",
        url=URL_BIOEQ,
        pk_columns=["item_seq"],
        transform=transform_bioeq,
        run_mode=run_mode,
        run_date=run_date,
    )


def sync_comp(*, run_mode: str = "full", run_date: str | None = None) -> UpsertStats:
    return run_datagokr_full(
        source_name="mfds_drug_comp",
        url=URL_COMP,
        pk_columns=["item_seq"],
        transform=transform_comp,
        run_mode=run_mode,
        run_date=run_date,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="식약처 부가정보 4종(낱알·e약은요·생동·대조) ETL"
    )
    parser.add_argument(
        "--target",
        choices=["idents", "guides", "bioeq", "comp", "all"],
        default="all",
    )
    parser.add_argument("--mode", choices=["full", "weekly"], default="full")
    parser.add_argument("--run-date", default=None, help="YYYYMMDD (기본: 오늘)")
    args = parser.parse_args()

    dispatch = {
        "idents": sync_idents,
        "guides": sync_guides,
        "bioeq": sync_bioeq,
        "comp": sync_comp,
    }
    targets = list(dispatch) if args.target == "all" else [args.target]
    for name in targets:
        dispatch[name](run_mode=args.mode, run_date=args.run_date)


if __name__ == "__main__":
    main()
