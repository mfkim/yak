from __future__ import annotations

from dataclasses import replace

from fastapi.testclient import TestClient

from yak.api.core.config import get_api_settings
from yak.api.main import create_app


def _make_client() -> TestClient:
    cfg = replace(get_api_settings(), app_env="test")
    return TestClient(create_app(cfg))


def test_watchlist_updates_empty_scope_and_validation() -> None:
    with _make_client() as client:
        r_empty = client.post(
            "/api/v1/watchlist/updates",
            json={"scope": {}, "tab": "permits"},
        )
        assert r_empty.status_code == 200
        body = r_empty.json()
        assert body["permits"] == []
        assert body["pagination"]["total"] == 0
        assert body["counts"]["recent_permits_90d"] == 0

        # 한도(300건) 초과 시 422 검증
        r_over = client.post(
            "/api/v1/watchlist/updates",
            json={
                "scope": {"item_seqs": [f"20260{i:04d}" for i in range(301)]},
                "tab": "permits",
            },
        )
        assert r_over.status_code == 422
        assert r_over.json()["code"] == "VALIDATION_ERROR"


def test_watchlist_updates_filters_by_item_ingr_and_company() -> None:
    with _make_client() as client:
        # 실제 최근 허가 1건 + 최근 변경 1건 샘플 획득
        sample_perm = client.get("/api/v1/updates/permits?kind=permit&days=365&size=1")
        assert sample_perm.status_code == 200
        perm_items = sample_perm.json()["data"]
        assert len(perm_items) == 1
        seq = perm_items[0]["item_seq"]
        entp = perm_items[0]["entp_name"]

        # 1) 품목 기준 필터링
        r_perm = client.post(
            "/api/v1/watchlist/updates",
            json={
                "scope": {"item_seqs": [seq]},
                "tab": "permits",
                "kind": "permit",
                "days": 365,
                "size": 50,
            },
        )
        assert r_perm.status_code == 200
        bp = r_perm.json()
        assert any(i["item_seq"] == seq for i in bp["permits"])
        assert all(i["item_seq"] == seq for i in bp["permits"])

        # 2) 제약사 기준 필터링 (전체 4탭 동작 확인)
        for tab in ("permits", "changes", "pricing", "exclusivity"):
            r_tab = client.post(
                "/api/v1/watchlist/updates",
                json={
                    "scope": {"entp_names": [entp]},
                    "tab": tab,
                    "days": 365,
                    "horizon_months": 60,
                    "size": 10,
                },
            )
            assert r_tab.status_code == 200
            bt = r_tab.json()
            assert bt["tab"] == tab
            assert "counts" in bt
            assert "pagination" in bt


def test_watchlist_safety_filters_all_four_tabs() -> None:
    with _make_client() as client:
        # 실제 회수 건 1개 샘플 획득
        r_rec = client.get("/api/v1/recalls?active_only=false&size=1")
        assert r_rec.status_code == 200
        rec_items = r_rec.json()["data"]
        assert len(rec_items) == 1
        rec_seq = rec_items[0]["item_seq"]
        rec_entp = rec_items[0]["entp_name"]

        scope: dict[str, list[str]] = {}
        if rec_seq:
            scope["item_seqs"] = [rec_seq]
        if rec_entp:
            scope["entp_names"] = [rec_entp]

        r_w_rec = client.post(
            "/api/v1/watchlist/safety",
            json={
                "scope": scope,
                "tab": "recalls",
                "active_only": False,
                "size": 20,
            },
        )
        assert r_w_rec.status_code == 200
        br = r_w_rec.json()
        assert br["pagination"]["total"] >= 1
        assert "counts" in br

        for tab in ("supply-shortages", "admin-dispositions", "safety-letters"):
            r_tab = client.post(
                "/api/v1/watchlist/safety",
                json={
                    "scope": scope,
                    "tab": tab,
                    "active_only": False,
                    "recent_only": False,
                    "size": 10,
                },
            )
            assert r_tab.status_code == 200
            bt = r_tab.json()
            assert bt["tab"] == tab
            assert "counts" in bt
            assert "pagination" in bt
