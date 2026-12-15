from __future__ import annotations

import datetime

import pytest
from sqlalchemy import text

from yak.db import get_engine, upsert_records
from yak.etl.hira_xml import transform_hira_dgamt, transform_hira_ingr
from yak.etl.mfds_recalls import transform_recall


@pytest.fixture(autouse=True)
def cleanup_recall_hira_rows():
    yield
    with get_engine().begin() as conn:
        conn.execute(
            text("DELETE FROM src.mfds_drug_recalls WHERE item_seq LIKE '__TEST_R_%'")
        )
        conn.execute(text("DELETE FROM src.hira_dgamt WHERE edi_code = '000000999'"))
        conn.execute(
            text("DELETE FROM src.hira_ingr_master WHERE ingr_code = '__TEST999'")
        )


def test_recall_and_hira_xml_transform_and_upsert() -> None:
    recall = transform_recall(
        {
            "ITEM_SEQ": "__TEST_R_001",
            "PRDUCT": "테스트회수정",
            "ENTRPS": "테스트제약",
            "RTRVL_RESN": "용출시험 부적합",
            "MNFCTUR_NO": "LOT2026A",
            "RTRVL_CMMND_DT": "20261201090000",
            "RECALL_COMMAND_DATE": "20261201",
            "OPEN_END_DATE": "20271201",
            "RM": "비고 테스트",
        }
    )
    assert recall is not None
    assert len(recall["recall_key"]) == 32
    assert recall["command_date"] == datetime.date(2026, 12, 1)
    assert recall["open_end_date"] == datetime.date(2027, 12, 1)
    assert (
        upsert_records("src", "mfds_drug_recalls", [recall], ["recall_key"]).inserted
        == 1
    )

    dgamt = transform_hira_dgamt(
        {
            "mdsCd": "999",
            "adtStaDd": "20261201",
            "itmNm": "테스트급여정",
            "mnfEntpNm": "테스트제약",
            "gnlNmCd": "101301ATB",
            "meftDivNo": "114",
            "mxCprc": "1,250",
            "payTpNm": "급여",
            "lprcEssAddcCuprc": "50",
            "sellEptDd": "20261215",
        }
    )
    assert dgamt is not None
    assert dgamt["edi_code"] == "000000999"
    assert dgamt["max_price"] == 1250
    assert dgamt["sell_expect_date"] == datetime.date(2026, 12, 15)
    assert (
        upsert_records(
            "src", "hira_dgamt", [dgamt], ["edi_code", "apply_start_date"]
        ).inserted
        == 1
    )

    ingr = transform_hira_ingr(
        {
            "gnlNmCd": "__TEST999",
            "gnlNm": "ibuprofen",
            "iqtyTxt": "400",
            "unit": "mg",
            "meftDivNo": "114",
            "divNm": "해열진통소염제",
        }
    )
    assert ingr is not None
    assert (
        upsert_records(
            "src",
            "hira_ingr_master",
            [ingr],
            ["ingr_code", "ingr_name", "quantity_text", "unit_name"],
        ).inserted
        == 1
    )


def test_recall_key_stable_when_command_timestamp_changes() -> None:
    from sqlalchemy import text

    from yak.db import get_engine, upsert_records
    from yak.etl.mfds_recalls import transform_recall

    base_raw = {
        "ITEM_SEQ": "__TEST_R_TS_001",
        "PRDUCT": "테스트회수품목",
        "ENTRPS": "테스트제약",
        "MNFCTUR_NO": "LOT-001",
        "RTRVL_RESN": "품질부적합",
        "RECALL_COMMAND_DATE": "20261120",
        "OPEN_END_DATE": "20291119",
    }
    rec_v1 = transform_recall({**base_raw, "RTRVL_CMMND_DT": None})
    rec_v2 = transform_recall({**base_raw, "RTRVL_CMMND_DT": "20261210000000"})
    assert rec_v1 is not None and rec_v2 is not None
    assert rec_v1["recall_key"] == rec_v2["recall_key"]

    try:
        st1 = upsert_records("src", "mfds_drug_recalls", [rec_v1], ["recall_key"])
        st2 = upsert_records("src", "mfds_drug_recalls", [rec_v2], ["recall_key"])
        assert st1.inserted == 1
        assert st2.inserted == 0
        assert st2.updated == 1
    finally:
        with get_engine().begin() as conn:
            conn.execute(
                text(
                    "DELETE FROM src.mfds_drug_recalls WHERE item_seq = '__TEST_R_TS_001'"
                )
            )
