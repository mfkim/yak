from __future__ import annotations

from fastapi.testclient import TestClient

from yak.api.main import app
from yak.etl.ext_atc import transform_rxclass_atc


def test_transform_rxclass_atc_levels_and_invalid() -> None:
    l1 = transform_rxclass_atc({"classId": "n", "className": "NERVOUS SYSTEM"})
    assert l1 is not None
    assert l1["atc_code"] == "N"
    assert l1["atc_level"] == 1
    assert l1["parent_code"] is None

    l4 = transform_rxclass_atc({"classId": "N02BE", "className": "Anilides"})
    assert l4 is not None
    assert l4["atc_level"] == 4
    assert l4["parent_code"] == "N02B"

    assert transform_rxclass_atc({"classId": "N02BE51", "className": "skip"}) is None
    assert transform_rxclass_atc({"classId": "", "className": "empty"}) is None


def test_atc_hierarchy_full_5_levels_and_lowercase() -> None:
    with TestClient(app) as client:
        r = client.get("/api/v1/atc/c10aa05/hierarchy")
        assert r.status_code == 200
        d = r.json()["data"]
        assert d["atc_code"] == "C10AA05"
        assert d["atc_lvl4"] == "C10AA"
        assert d["exact_match"] is True
        assert [lv["atc_code"] for lv in d["levels"]] == [
            "C",
            "C10",
            "C10A",
            "C10AA",
            "C10AA05",
        ]
        assert d["levels"][-1]["is_current"] is True
        assert d["levels"][-1]["source_system"] == "HIRA_ATC"


def test_atc_hierarchy_variable_levels_and_non_hira_lvl5() -> None:
    with TestClient(app) as client:
        # Level 4 요청 (4단계 반환)
        r4 = client.get("/api/v1/atc/C10AA/hierarchy")
        assert r4.status_code == 200
        d4 = r4.json()["data"]
        assert d4["exact_match"] is True
        assert len(d4["levels"]) == 4
        assert d4["levels"][-1]["is_current"] is True

        # Level 2 요청 (2단계 반환, atc_lvl4는 None)
        r2 = client.get("/api/v1/atc/C10/hierarchy")
        assert r2.status_code == 200
        d2 = r2.json()["data"]
        assert d2["atc_lvl4"] is None
        assert len(d2["levels"]) == 2

        # 심평원 급여 목록 미등재 Level 5 -> 상위 4단계 정상 반환 (exact_match=False)
        for code, lvl4 in (("N02BE51", "N02BE"), ("G04BE08", "G04BE")):
            r_partial = client.get(f"/api/v1/atc/{code}/hierarchy")
            assert r_partial.status_code == 200
            dp = r_partial.json()["data"]
            assert dp["atc_code"] == code
            assert dp["atc_lvl4"] == lvl4
            assert dp["exact_match"] is False
            assert len(dp["levels"]) == 4


def test_atc_hierarchy_validation_and_not_found() -> None:
    with TestClient(app) as client:
        for bad in ("INVALID", "C1", "C10AA0", "1234567"):
            r_bad = client.get(f"/api/v1/atc/{bad}/hierarchy")
            assert r_bad.status_code == 400
            assert r_bad.json()["code"] == "INVALID_PARAMETER"

        for missing in ("Z99ZZ99", "C99ZZ99", "C99"):
            r_404 = client.get(f"/api/v1/atc/{missing}/hierarchy")
            assert r_404.status_code == 404
            assert r_404.json()["code"] == "ATC_NOT_FOUND"
