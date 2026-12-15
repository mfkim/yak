from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import MetaData, Table, text

from yak.config import get_settings
from yak.db import get_engine, upsert_records
from yak.etl.mfds_permit import (
    _build_main_ingr_query_candidates,
    find_missing_main_ingr_items,
    sync_drugs_daily,
    sync_drugs_list_diff,
    sync_main_ingrs_for_items,
    transform_drug_detail,
    transform_main_ingr,
    transform_prmsn_list,
)
from yak.http import ApiRequestError

_WATCHED_WATERMARKS = ("mfds_drugs", "mfds_drug_main_ingrs")


@pytest.fixture(autouse=True)
def cleanup_permit_test_rows():
    engine = get_engine()
    wm_table = Table("etl_watermarks", MetaData(), schema="ops", autoload_with=engine)
    with engine.connect() as conn:
        max_run_id = conn.execute(
            text("SELECT COALESCE(MAX(run_id), 0) FROM ops.etl_run_logs")
        ).scalar_one()
        saved_watermarks = [
            dict(r)
            for r in conn.execute(
                wm_table.select().where(wm_table.c.source_name.in_(_WATCHED_WATERMARKS))
            )
            .mappings()
            .all()
        ]
    yield
    with engine.begin() as conn:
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
            wm_table.delete().where(wm_table.c.source_name.in_(_WATCHED_WATERMARKS))
        )
        if saved_watermarks:
            conn.execute(wm_table.insert(), saved_watermarks)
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


def test_sync_drugs_daily_extends_permit_lookback_to_7_days(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    seen_params: list[dict[str, Any]] = []

    def _mock_pages(
        _client: Any, _url: str, *, extra_params: dict[str, Any], **_kw: Any
    ):
        seen_params.append(dict(extra_params))
        yield (1, 0, [])

    monkeypatch.setattr("yak.etl.mfds_permit.fetch_datagokr_pages", _mock_pages)
    monkeypatch.setenv("YAK_BRONZE_DIR", str(tmp_path))
    get_settings.cache_clear()
    try:
        _stats, touched = sync_drugs_daily(run_date="20261210", lookback_days=2)
    finally:
        get_settings.cache_clear()

    assert touched == set()
    assert seen_params[0] == {
        "start_change_date": "20261208",
        "end_change_date": "20261210",
    }
    permit_days = [p["item_permit_date"] for p in seen_params[1:]]
    assert permit_days == [
        "20261210",
        "20261209",
        "20261208",
        "20261207",
        "20261206",
        "20261205",
        "20261204",
        "20261203",
    ]


def test_sync_drugs_list_diff_handles_missing_drift_and_verified_delete(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    # A: 목록에만 있는 지연 신약 (__TEST_P_D1)
    # B: 목록과 상세의 cancel_status 불일치 (__TEST_P_D2)
    # C-1: 목록에서 사라지고 상세 API도 0건 -> Soft Delete (__TEST_P_D3)
    # C-2: 목록에서 사라졌으나 상세 API에는 여전히 존재 -> 보존 (__TEST_P_D4)
    upsert_records(
        "src",
        "mfds_drug_prmsn_list",
        [
            {
                "item_seq": "__TEST_P_D1",
                "item_name": "지연신약",
                "cancel_status": "정상",
            },
            {
                "item_seq": "__TEST_P_D2",
                "item_name": "취하약",
                "cancel_status": "취하",
                "cancel_date": datetime.date(2026, 12, 9),
            },
        ],
        ["item_seq"],
    )
    upsert_records(
        "src",
        "mfds_drugs",
        [
            {"item_seq": "__TEST_P_D2", "item_name": "취하약", "cancel_status": "정상"},
            {"item_seq": "__TEST_P_D3", "item_name": "소멸약", "cancel_status": "정상"},
            {"item_seq": "__TEST_P_D4", "item_name": "유지약", "cancel_status": "정상"},
        ],
        ["item_seq"],
    )

    api_responses: dict[str, list[dict[str, Any]]] = {
        "__TEST_P_D1": [
            {"ITEM_SEQ": "__TEST_P_D1", "ITEM_NAME": "지연신약", "CANCEL_NAME": "정상"}
        ],
        "__TEST_P_D2": [
            {
                "ITEM_SEQ": "__TEST_P_D2",
                "ITEM_NAME": "취하약",
                "CANCEL_NAME": "취하",
                "CANCEL_DATE": "20261209",
            }
        ],
        "__TEST_P_D3": [],
        "__TEST_P_D4": [
            {"ITEM_SEQ": "__TEST_P_D4", "ITEM_NAME": "유지약", "CANCEL_NAME": "정상"}
        ],
    }

    def _mock_pages(
        _client: Any, _url: str, *, extra_params: dict[str, Any], **_kw: Any
    ):
        seq = extra_params["item_seq"]
        items = api_responses[seq]
        yield (1, len(items), items)

    monkeypatch.setattr("yak.etl.mfds_permit.fetch_datagokr_pages", _mock_pages)
    monkeypatch.setenv("YAK_BRONZE_DIR", str(tmp_path))
    get_settings.cache_clear()
    try:
        stats, touched = sync_drugs_list_diff(
            run_date="20261210",
            item_seqs=list(api_responses.keys()),
        )
    finally:
        get_settings.cache_clear()

    assert stats.inserted == 1
    assert stats.updated == 1
    assert stats.deleted == 1
    assert touched == {"__TEST_P_D1", "__TEST_P_D2", "__TEST_P_D3", "__TEST_P_D4"}

    with get_engine().connect() as conn:
        rows = {
            r["item_seq"]: r
            for r in conn.execute(
                text(
                    "SELECT item_seq, cancel_status, cancel_date, is_deleted "
                    "FROM src.mfds_drugs WHERE item_seq LIKE '__TEST_P_D%'"
                )
            )
            .mappings()
            .all()
        }

    assert rows["__TEST_P_D1"]["is_deleted"] is False
    assert rows["__TEST_P_D2"]["cancel_status"] == "취하"
    assert rows["__TEST_P_D2"]["cancel_date"] == datetime.date(2026, 12, 9)
    assert rows["__TEST_P_D3"]["is_deleted"] is True
    assert rows["__TEST_P_D4"]["is_deleted"] is False


def test_find_missing_main_ingr_items_filters_recent_zero_ingrs() -> None:
    upsert_records(
        "src",
        "mfds_drugs",
        [
            {
                "item_seq": "__TEST_P_M1",
                "item_name": "최근주성분없음",
                "permit_date": datetime.date(2026, 12, 5),
            },
            {
                "item_seq": "__TEST_P_M2",
                "item_name": "최근주성분있음",
                "permit_date": datetime.date(2026, 12, 5),
            },
            {
                "item_seq": "__TEST_P_M3",
                "item_name": "오래된품목",
                "permit_date": datetime.date(2025, 1, 1),
            },
        ],
        ["item_seq"],
    )
    ingr = transform_main_ingr(
        {
            "ITEM_SEQ": "__TEST_P_M2",
            "PRDUCT": "최근주성분있음",
            "MTRAL_CODE": "M040353",
            "MTRAL_NM": "아세트아미노펜",
        }
    )
    assert ingr is not None
    upsert_records("src", "mfds_drug_main_ingrs", [ingr], ["ingr_key"])

    found = set(find_missing_main_ingr_items(lookback_days=30, run_date="20261210"))
    assert "__TEST_P_M1" in found
    assert "__TEST_P_M2" not in found
    assert "__TEST_P_M3" not in found


def test_normalize_mfds_doc_url_rewrites_legacy_pdfdownload() -> None:
    from yak.utils import normalize_mfds_doc_url

    assert (
        normalize_mfds_doc_url(
            "HTTPS://NEDRUG.MFDS.GO.KR/PBP/CMN/PDFDOWNLOAD/200101317/EE"
        )
        == "https://nedrug.mfds.go.kr/pbp/cmn/pdf/drb/200101317/EE"
    )
    assert (
        normalize_mfds_doc_url(
            "http://nedrug.mfds.go.kr/pbp/cmn/pdfDownload/200410090/nb"
        )
        == "https://nedrug.mfds.go.kr/pbp/cmn/pdf/drb/200410090/NB"
    )
    detail = transform_drug_detail(
        {
            "ITEM_SEQ": "200101317",
            "ITEM_NAME": "테스트품목",
            "EE_DOC_ID": "HTTPS://NEDRUG.MFDS.GO.KR/PBP/CMN/PDFDOWNLOAD/200101317/EE",
            "UD_DOC_ID": "HTTPS://NEDRUG.MFDS.GO.KR/PBP/CMN/PDFDOWNLOAD/200101317/UD",
            "NB_DOC_ID": "HTTPS://NEDRUG.MFDS.GO.KR/PBP/CMN/PDFDOWNLOAD/200101317/NB",
        }
    )
    assert detail is not None
    assert (
        detail["ee_doc_url"] == "https://nedrug.mfds.go.kr/pbp/cmn/pdf/drb/200101317/EE"
    )
    assert (
        detail["ud_doc_url"] == "https://nedrug.mfds.go.kr/pbp/cmn/pdf/drb/200101317/UD"
    )
    assert (
        detail["nb_doc_url"] == "https://nedrug.mfds.go.kr/pbp/cmn/pdf/drb/200101317/NB"
    )
