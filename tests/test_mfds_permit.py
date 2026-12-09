from __future__ import annotations

import datetime

import pytest
from sqlalchemy import text

from yak.db import get_engine, upsert_records
from yak.etl.mfds_permit import (
    transform_drug_detail,
    transform_main_ingr,
    transform_prmsn_list,
)


@pytest.fixture(autouse=True)
def cleanup_permit_test_rows():
    yield
    with get_engine().begin() as conn:
        conn.execute(
            text(
                "DELETE FROM src.mfds_drug_prmsn_list WHERE item_seq LIKE '__TEST_P_%'"
            )
        )
        conn.execute(
            text("DELETE FROM src.mfds_drugs WHERE item_seq LIKE '__TEST_P_%'")
        )
        conn.execute(
            text(
                "DELETE FROM src.mfds_drug_main_ingrs WHERE item_seq LIKE '__TEST_P_%'"
            )
        )


def test_transform_and_upsert_permit_three_tables() -> None:
    prmsn = transform_prmsn_list(
        {
            "ITEM_SEQ": "__TEST_P_001",
            "ITEM_NAME": "타이레놀정500밀리그람",
            "ITEM_PERMIT_DATE": "20261209",
            "SPCLTY_PBLC": "일반의약품",
            "PRDUCT_TYPE": "[01140]해열.진통.소염제",
            "ITEM_INGR_CNT": "1",
            "CANCEL_NAME": "정상",
        }
    )
    assert prmsn is not None
    assert prmsn["permit_date"] == datetime.date(2026, 12, 9)
    assert prmsn["main_ingr_count"] == 1

    detail = transform_drug_detail(
        {
            "ITEM_SEQ": "__TEST_P_001",
            "ITEM_NAME": "타이레놀정500밀리그람",
            "RARE_DRUG_YN": "N",
            "ITEM_PERMIT_DATE": "20261209",
            "DATA_PROTECT_START_DATE": "2026-12-01 00:00:00",
            "DATA_PROTECT_END_DATE": "2030-12-01 00:00:00",
            "EE_DOC_DATA": '<DOC><SECTION title="효능효과"><PARAGRAPH>감기로 인한 발열</PARAGRAPH></SECTION></DOC>',
            "CANCEL_NAME": "정상",
        }
    )
    assert detail is not None
    assert detail["is_rare_drug"] is False
    assert detail["data_protect_start_date"] == datetime.date(2026, 12, 1)
    assert detail["ee_doc_text"] == "효능효과\n감기로 인한 발열"

    ingr = transform_main_ingr(
        {
            "ITEM_SEQ": "__TEST_P_001",
            "PRDUCT": "타이레놀정500밀리그람",
            "ENTRPS": "한국얀센",
            "TAMT_SEQ": "1",
            "MTRAL_SN": "1",
            "MTRAL_CODE": "M040353",
            "MTRAL_NM": "아세트아미노펜",
            "QNT": "500",
            "INGD_UNIT_CD": "밀리그램",
        }
    )
    assert ingr is not None
    assert len(ingr["ingr_key"]) == 32

    assert (
        upsert_records("src", "mfds_drug_prmsn_list", [prmsn], ["item_seq"]).inserted
        == 1
    )
    assert upsert_records("src", "mfds_drugs", [detail], ["item_seq"]).inserted == 1
    assert (
        upsert_records("src", "mfds_drug_main_ingrs", [ingr], ["ingr_key"]).inserted
        == 1
    )
