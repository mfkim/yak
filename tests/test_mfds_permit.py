from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import text

from yak.config import get_settings
from yak.db import get_engine, upsert_records
from yak.etl.mfds_permit import (
    _build_main_ingr_query_candidates,
    sync_main_ingrs_for_items,
    transform_drug_detail,
    transform_main_ingr,
    transform_prmsn_list,
)
from yak.http import ApiRequestError


@pytest.fixture(autouse=True)
def cleanup_permit_test_rows():
    with get_engine().connect() as conn:
        max_run_id = conn.execute(
            text("SELECT COALESCE(MAX(run_id), 0) FROM ops.etl_run_logs")
        ).scalar_one()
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
        conn.execute(
            text(
                "DELETE FROM ops.etl_watermarks "
                "WHERE source_name = 'mfds_drug_main_ingrs' AND last_run_id > :mid"
            ),
            {"mid": max_run_id},
        )
        conn.execute(
            text("DELETE FROM ops.etl_run_logs WHERE run_id > :mid"),
            {"mid": max_run_id},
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


def test_build_main_ingr_query_candidates_sanitizes_percent() -> None:
    cands = _build_main_ingr_query_candidates(
        "루스트라크림4%(히드로퀴논)", "주식회사제뉴원사이언스"
    )
    assert cands == [
        {"Prduct": "루스트라크림4", "Entrps": "주식회사제뉴원사이언스"},
        {"Prduct": "루스트라크림4"},
    ]


def test_sync_main_ingrs_for_items_sanitizes_and_falls_back_on_error(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    upsert_records(
        "src",
        "mfds_drugs",
        [
            {
                "item_seq": "__TEST_P_002",
                "item_name": "루스트라크림4%(히드로퀴논)",
                "entp_name": "테스트제약",
            }
        ],
        ["item_seq"],
    )

    seen_params: list[dict[str, Any]] = []

    def _mock_pages(
        _client: Any, _url: str, *, extra_params: dict[str, Any], **_kw: Any
    ):
        seen_params.append(dict(extra_params))
        if "Entrps" in extra_params:
            raise ApiRequestError("API 응답 오류 [01] System Error!!")
        yield (
            1,
            2,
            [
                {
                    "ITEM_SEQ": "__TEST_P_002",
                    "PRDUCT": "루스트라크림4%(히드로퀴논)",
                    "ENTRPS": "테스트제약",
                    "TAMT_SEQ": "1",
                    "MTRAL_SN": "1",
                    "MTRAL_CODE": "M040001",
                    "MTRAL_NM": "히드로퀴논",
                },
                {
                    "ITEM_SEQ": "__TEST_P_OTHER",
                    "PRDUCT": "루스트라크림4%다른약",
                    "ENTRPS": "다른제약",
                    "TAMT_SEQ": "1",
                    "MTRAL_SN": "1",
                    "MTRAL_CODE": "M040001",
                    "MTRAL_NM": "히드로퀴논",
                },
            ],
        )

    monkeypatch.setattr("yak.etl.mfds_permit.fetch_datagokr_pages", _mock_pages)
    monkeypatch.setenv("YAK_BRONZE_DIR", str(tmp_path))
    get_settings.cache_clear()
    try:
        stats = sync_main_ingrs_for_items(["__TEST_P_002"], run_date="20261210")
    finally:
        get_settings.cache_clear()

    assert seen_params == [
        {"Prduct": "루스트라크림4", "Entrps": "테스트제약"},
        {"Prduct": "루스트라크림4"},
    ]
    assert stats.inserted == 1
