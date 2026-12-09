from __future__ import annotations

import datetime

import pytest
from sqlalchemy import text

from yak.db import get_engine, upsert_records
from yak.etl.mfds_dur import DUR_TARGETS
from yak.etl.mfds_supp import (
    transform_bioeq,
    transform_comp,
    transform_guide,
    transform_ident,
)

_CLEANUP_ITEM_TABLES = (
    "mfds_drug_idents",
    "mfds_drug_guides",
    "mfds_drug_bioeq",
    "mfds_drug_comp",
    "mfds_dur_age",
    "mfds_dur_pregnancy",
    "mfds_dur_elderly",
    "mfds_dur_dosage",
    "mfds_dur_duration",
    "mfds_dur_efficacy_dup",
    "mfds_dur_split",
)


@pytest.fixture(autouse=True)
def cleanup_supp_dur_rows():
    yield
    with get_engine().begin() as conn:
        for tbl in _CLEANUP_ITEM_TABLES:
            conn.execute(
                text(f"DELETE FROM src.{tbl} WHERE item_seq LIKE '__TEST_S_%'")
            )
        conn.execute(
            text("DELETE FROM src.mfds_dur_ingr_combo WHERE ingr_code = '__TEST_D001'")
        )


def test_mfds_supp_4_tables_transform_and_upsert() -> None:
    ident = transform_ident(
        {
            "ITEM_SEQ": "__TEST_S_001",
            "ITEM_NAME": "테스트정",
            "DRUG_SHAPE": "원형",
            "COLOR_CLASS1": "하양",
            "ITEM_PERMIT_DATE": "20261209",
            "IMG_REGIST_TS": "20261201",
        }
    )
    guide = transform_guide(
        {
            "itemSeq": "__TEST_S_001",
            "itemName": "테스트정",
            "efcyQesitm": "<p>두통 및 발열에 사용합니다.</p>",
            "openDe": "2026-12-01 00:00:00",
        }
    )
    bioeq = transform_bioeq(
        {
            "ITEM_SEQ": "__TEST_S_001",
            "ITEM_NAME": "테스트정",
            "INGR_KOR_NAME": "아세트아미노펜",
            "BIOEQ_PRODT_NOTICE_DATE": "20261209",
        }
    )
    comp = transform_comp(
        {
            "ITEM_SEQ": "__TEST_S_001",
            "ITEM_NAME": "테스트정",
            "COMP_DRUG_GB_KOR": "대조약",
            "BIOEQ_NOTICE_DATE": "20261209",
        }
    )
    assert ident and guide and bioeq and comp
    assert guide["efficacy_text"] == "두통 및 발열에 사용합니다."
    assert guide["open_date"] == datetime.date(2026, 12, 1)

    assert (
        upsert_records("src", "mfds_drug_idents", [ident], ["item_seq"]).inserted == 1
    )
    assert (
        upsert_records("src", "mfds_drug_guides", [guide], ["item_seq"]).inserted == 1
    )
    assert upsert_records("src", "mfds_drug_bioeq", [bioeq], ["item_seq"]).inserted == 1
    assert upsert_records("src", "mfds_drug_comp", [comp], ["item_seq"]).inserted == 1


def test_mfds_dur_8_tables_transform_and_upsert() -> None:
    for key in ("age", "pregnancy", "elderly", "dosage", "duration"):
        tbl, _, pks, fn = DUR_TARGETS[key]
        rec = fn(
            {
                "ITEM_SEQ": "__TEST_S_001",
                "TYPE_NAME": f"테스트_{key}",
                "INGR_CODE": "D000001",
                "PROHBT_CONTENT": "주의 내용",
                "NOTIFICATION_DATE": "20261209",
            }
        )
        assert rec is not None and len(rec["rule_key"]) == 32
        assert upsert_records("src", tbl, [rec], pks).inserted == 1

    tbl_e, _, pks_e, fn_e = DUR_TARGETS["efficacy_dup"]
    rec_e = fn_e(
        {
            "DUR_SEQ": "1",
            "ITEM_SEQ": "__TEST_S_001",
            "TYPE_NAME": "효능군중복",
            "EFFECT_NAME": "해열진통소염제",
            "SERS_NAME": "NSAIDs",
        }
    )
    assert rec_e is not None
    assert upsert_records("src", tbl_e, [rec_e], pks_e).inserted == 1

    tbl_s, _, pks_s, fn_s = DUR_TARGETS["split"]
    rec_s = fn_s(
        {
            "ITEM_SEQ": "__TEST_S_001",
            "TYPE_NAME": "분할주의",
            "MAIN_INGR": "메트포르민",
            "PROHBT_CONTENT": "분할 복용 금지",
        }
    )
    assert rec_s is not None
    assert upsert_records("src", tbl_s, [rec_s], pks_s).inserted == 1

    tbl_c, _, pks_c, fn_c = DUR_TARGETS["combo"]
    rec_c = fn_c(
        {
            "TYPE_NAME": "병용금기",
            "INGR_CODE": "__TEST_D001",
            "MIXTURE_INGR_CODE": "__TEST_D002",
            "PROHBT_CONTENT": "횡문근융해증",
            "DEL_YN": "정상",
            "NOTIFICATION_DATE": "20261209",
        }
    )
    assert rec_c is not None and len(rec_c["combo_key"]) == 32
    assert upsert_records("src", tbl_c, [rec_c], pks_c).inserted == 1
