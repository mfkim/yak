from __future__ import annotations

from collections.abc import Iterator
from datetime import date

import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient

from yak.api.main import create_app
from yak.api.services.updates_service import parse_change_history
from yak.config import PROJECT_ROOT
from yak.utils import clean_dur_text, normalize_dur_units


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    load_dotenv(PROJECT_ROOT / ".env")
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def test_parse_change_history_preserves_internal_slashes() -> None:
    raw = (
        "용법/용량 변경, 2026-12-17/"
        "효능·효과, 2026-12-17/"
        "사용상주의사항변경(부작용포함), 2025-11-10/"
        "저장방법 및 사용(유효)기간, 2022-04-29/제품명"
    )
    events = parse_change_history(raw)
    assert len(events) == 5
    assert events[0].raw_label == "용법/용량 변경"
    assert events[0].category == "dosage"
    assert events[0].change_date == date(2026, 12, 17)
    assert events[1].category == "efficacy"
    assert events[2].category_label == "주의사항(부작용)"
    assert events[3].category == "storage"
    assert events[4].change_date is None


def test_dur_dosage_unit_normalization() -> None:
    assert (
        normalize_dur_units("메트포르민염산염 2,000밀리그램")
        == "메트포르민염산염 2,000mg"
    )
    assert (
        clean_dur_text(
            "1일 최대 투여량(아세트아미노펜 4,000밀리그램(4그램))을 초과 금지"
        )
        == "1일 최대 투여량(아세트아미노펜 4,000mg(4g))을 초과 금지"
    )


def test_updates_endpoints_integration(client: TestClient) -> None:
    r_sum = client.get("/api/v1/updates/summary")
    assert r_sum.status_code == 200
    s_data = r_sum.json()["data"]
    assert s_data["recent_permits_90d"] >= 1
    assert s_data["expiring_exclusivity_36m"] >= 1

    r_perm = client.get(
        "/api/v1/updates/permits", params={"kind": "permit", "days": 90, "size": 5}
    )
    assert r_perm.status_code == 200
    assert len(r_perm.json()["data"]) >= 1

    r_chg = client.get(
        "/api/v1/updates/changes",
        params={"days": 30, "category": "precaution", "size": 5},
    )
    assert r_chg.status_code == 200
    chg_items = r_chg.json()["data"]
    assert len(chg_items) >= 1
    assert all(len(i["timeline"]) >= 1 for i in chg_items)

    r_prc = client.get("/api/v1/updates/pricing", params={"days": 120, "size": 5})
    assert r_prc.status_code == 200
    assert len(r_prc.json()["recent_apply_dates"]) >= 1

    r_exc = client.get(
        "/api/v1/updates/exclusivity",
        params={"horizon_months": 60, "unentered_only": True, "size": 5},
    )
    assert r_exc.status_code == 200
    exc_items = r_exc.json()["data"]
    assert len(exc_items) >= 1
    assert all(i["same_ingr_peer_count"] == 0 for i in exc_items)
