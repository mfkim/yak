from __future__ import annotations

import datetime

import pytest
from sqlalchemy import text

from yak.db import get_engine, upsert_records
from yak.etl.ext_monographs import (
    _is_valid_single_label,
    build_monograph_record,
    rebuild_drug_monograph_links,
    split_ingr_tokens,
    strip_salt,
)


@pytest.fixture(autouse=True)
def cleanup_ext_test_rows():
    with get_engine().connect() as conn:
        max_run_id = conn.execute(
            text("SELECT COALESCE(MAX(run_id), 0) FROM ops.etl_run_logs")
        ).scalar_one()
    yield
    with get_engine().begin() as conn:
        conn.execute(
            text(
                "DELETE FROM core.drug_monograph_links WHERE item_seq LIKE '__TEST_E_%'"
            )
        )
        conn.execute(
            text(
                "DELETE FROM src.ext_ingr_global_map WHERE raw_ingr_norm LIKE '__test_e_%'"
            )
        )
        conn.execute(
            text(
                "DELETE FROM src.ext_ingr_monographs WHERE monograph_key LIKE '__TEST_MONO_%'"
            )
        )
        conn.execute(
            text("DELETE FROM src.mfds_drugs WHERE item_seq LIKE '__TEST_E_%'")
        )
        conn.execute(
            text(
                "DELETE FROM ops.etl_watermarks "
                "WHERE source_name = 'drug_monograph_links' AND last_run_id > :mid"
            ),
            {"mid": max_run_id},
        )
        conn.execute(
            text("DELETE FROM ops.etl_run_logs WHERE run_id > :mid"),
            {"mid": max_run_id},
        )


def test_token_splitting_salt_stripping_and_label_scoring() -> None:
    tokens = split_ingr_tokens("Acetaminophen (USP) / Amlodipine Besylate | 5mg/mL")
    norms = [t[0] for t in tokens]
    assert "acetaminophen" in norms
    assert "amlodipine besylate" in norms
    assert strip_salt("amlodipine besylate") == "amlodipine"
    assert strip_salt("metformin hydrochloride") == "metformin"

    valid_label = {
        "set_id": "set-001",
        "id": "spl-001",
        "effective_time": "20261201",
        "openfda": {
            "product_type": ["HUMAN PRESCRIPTION DRUG"],
            "substance_name": ["ACETAMINOPHEN"],
            "generic_name": ["ACETAMINOPHEN"],
            "unii": ["__TEST_MONO_01"],
            "rxcui": ["161"],
            "route": ["ORAL"],
        },
        "mechanism_of_action": ["Inhibits prostaglandin synthesis."],
        "pharmacokinetics": ["Rapidly absorbed from the GI tract."],
    }
    combo_label = {
        "openfda": {
            "product_type": ["HUMAN PRESCRIPTION DRUG"],
            "generic_name": ["ACETAMINOPHEN AND CODEINE"],
            "substance_name": ["ACETAMINOPHEN", "CODEINE"],
        }
    }
    assert _is_valid_single_label(valid_label, {"acetaminophen"}) is True
    assert _is_valid_single_label(combo_label, {"acetaminophen"}) is False

    rec = build_monograph_record(
        valid_label,
        rxcui="161",
        rx_ingr_name="acetaminophen",
        rx_synonyms=["Paracetamol", "APAP"],
        fallback_name="acetaminophen",
    )
    assert rec["monograph_key"] == "__TEST_MONO_01"
    assert rec["fda_effective_date"] == datetime.date(2026, 12, 1)
    assert rec["section_score"] == 10


def test_monograph_upsert_and_link_rebuild() -> None:
    mono = {
        "monograph_key": "__TEST_MONO_99",
        "unii": "__TEST_MONO_99",
        "rxcui": "161",
        "canonical_name": "testacetaminophen",
        "fda_effective_date": datetime.date(2026, 12, 1),
        "is_single_ingredient_label": True,
        "section_score": 12,
    }
    gmap = {
        "raw_ingr_norm": "__test_e_acetaminophen",
        "raw_ingr_sample": "__Test_E_Acetaminophen",
        "drug_count": 1,
        "base_name_clean": "__test_e_acetaminophen",
        "rxcui": "161",
        "rx_ingr_name": "testacetaminophen",
        "unii": "__TEST_MONO_99",
        "monograph_key": "__TEST_MONO_99",
        "match_method": "RXNORM_IN",
        "status": "MATCHED",
    }
    drug = {
        "item_seq": "__TEST_E_001",
        "item_name": "테스트모노정",
        "main_ingr_eng": "__Test_E_Acetaminophen",
    }

    assert (
        upsert_records("src", "ext_ingr_monographs", [mono], ["monograph_key"]).inserted
        == 1
    )
    assert (
        upsert_records("src", "ext_ingr_global_map", [gmap], ["raw_ingr_norm"]).inserted
        == 1
    )
    assert upsert_records("src", "mfds_drugs", [drug], ["item_seq"]).inserted == 1

    s1 = rebuild_drug_monograph_links(item_seqs=["__TEST_E_001"], run_mode="daily")
    assert s1.inserted == 1

    # 주성분 변경 -> 기존 브릿지 자동 정리 확인
    upsert_records(
        "src",
        "mfds_drugs",
        [{**drug, "main_ingr_eng": "UnmappedIngredientXYZ"}],
        ["item_seq"],
    )
    s2 = rebuild_drug_monograph_links(item_seqs=["__TEST_E_001"], run_mode="daily")
    assert s2.deleted == 1


def test_strip_salt_formulation_suffixes_and_inorganic_guard() -> None:
    assert strip_salt("ascorbic acid coated") == "ascorbic acid"
    assert strip_salt("ibuprofen enteric coated") == "ibuprofen"
    assert strip_salt("acetaminophen granules") == "acetaminophen"
    assert strip_salt("tocopherol acetate powder") == "tocopherol"
    assert (
        strip_salt("anhydrous dibasic calcium phosphate")
        == "anhydrous dibasic calcium phosphate"
    )
    assert strip_salt("dibasic sodium phosphate") == "dibasic sodium phosphate"


def test_nih_proprietary_url_blocked_and_503_classified_as_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import httpx

    from yak.etl.ext_monographs import (
        RateLimiter,
        _assert_allowed_external_url,
        _fetch_token_worker,
    )

    with pytest.raises(ValueError, match="금지된 NIH 엔드포인트"):
        _assert_allowed_external_url(
            "https://rxnav.nlm.nih.gov/REST/rxcui/161/proprietary.json"
        )
    with pytest.raises(ValueError, match="금지된 NIH 엔드포인트"):
        _assert_allowed_external_url(
            "https://rxnav.nlm.nih.gov/REST/rxclass/allClasses.json"
        )

    def _boom_get(*_a: object, **_kw: object) -> httpx.Response:
        raise httpx.ConnectTimeout("simulated timeout")

    monkeypatch.setattr(httpx.Client, "get", _boom_get)
    map_rec, mono_rec, _raw = _fetch_token_worker(
        {
            "raw_ingr_norm": "__test_e_timeout",
            "raw_ingr_sample": "__Test_E_Timeout",
            "drug_count": 1,
            "base_name_clean": "__test_e_timeout",
        },
        rx_limiter=RateLimiter(0),
        fda_limiter=RateLimiter(0),
        openfda_api_key=None,
    )
    assert map_rec["status"] == "ERROR"
    assert mono_rec is None
