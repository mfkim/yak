from __future__ import annotations

from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from yak.api.core.cache import CacheClient
from yak.api.core.config import get_api_settings
from yak.api.core.database import create_api_engine
from yak.api.main import create_app


class _InMemoryRedis:
    def __init__(self) -> None:
        self.store: dict[str, str] = {}

    def get(self, key: str) -> str | None:
        return self.store.get(key)

    def set(self, key: str, value: str, *, nx: bool = False) -> bool:
        if nx and key in self.store:
            return False
        self.store[key] = str(value)
        return True

    def setex(self, key: str, _ttl: int, value: str) -> bool:
        self.store[key] = str(value)
        return True

    def incr(self, key: str) -> int:
        cur = int(self.store.get(key, "0")) + 1
        self.store[key] = str(cur)
        return cur

    def ping(self) -> bool:
        return True

    def close(self) -> None:
        return None


@pytest.fixture(scope="module")
def api_client():
    base = get_api_settings()
    settings = replace(base, app_env="development")
    engine = create_api_engine(settings)
    app = create_app(settings)
    app.state.db_engine = engine
    app.state.cache = CacheClient(_InMemoryRedis(), version_local_ttl=0.0)  # type: ignore[arg-type]
    try:
        with TestClient(app) as client:
            yield client
    finally:
        engine.dispose()


def test_ident_search_shape_color_line_and_none(api_client: TestClient) -> None:
    r = api_client.get(
        "/api/v1/ident/search",
        params={"shape": "원형", "color": "하양", "line": "-", "size": 5},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["pagination"]["total"] > 0
    assert len(body["data"]) >= 1
    assert all(
        i["drug_shape"] == "원형" and (i["line_front"] == "-" or i["line_back"] == "-")
        for i in body["data"]
    )

    # 분할선 '없음' 필터 검증
    r_none = api_client.get(
        "/api/v1/ident/search",
        params={"shape": "타원형", "line": "없음", "size": 5},
    )
    assert r_none.status_code == 200
    assert all(
        i["line_front"] is None and i["line_back"] is None
        for i in r_none.json()["data"]
    )


def test_diseases_search_and_reverse_drug_lookup(api_client: TestClient) -> None:
    r_search = api_client.get(
        "/api/v1/diseases/search", params={"q": "당뇨", "size": 10}
    )
    assert r_search.status_code == 200
    items = r_search.json()["data"]
    assert len(items) >= 1
    assert any(i["disease_code"] == "E11" for i in items)

    r_drugs = api_client.get("/api/v1/diseases/E11/drugs", params={"size": 10})
    assert r_drugs.status_code == 200
    d_body = r_drugs.json()
    assert d_body["disease_code"] == "E11"
    assert d_body["pagination"]["total"] > 0
    assert len(d_body["data"]) >= 1

    r_404 = api_client.get("/api/v1/diseases/ZZ9999/drugs")
    assert r_404.status_code == 404
    assert r_404.json()["code"] == "DISEASE_NOT_FOUND"


def test_dur_multi_drug_check_combo_efficacy_and_same_ingr(
    api_client: TestClient,
) -> None:
    # 리피토정10(200410090) + 리피토정20(200410085: 동일성분/효능군중복) + 더마졸정(199101243: 병용금기)
    r = api_client.post(
        "/api/v1/dur/check",
        json={"item_seqs": ["200410090", "200410085", "199101243"]},
    )
    assert r.status_code == 200
    data = r.json()["data"]
    summary = data["summary"]
    assert summary["checked_count"] == 3
    assert summary["combo_alert_count"] >= 1
    assert summary["efficacy_dup_count"] >= 1
    assert summary["same_ingr_count"] >= 1
    assert summary["has_critical_alert"] is True

    # 1개만 남는 중복 요청 -> 400 INVALID_PARAMETER
    r_bad = api_client.post(
        "/api/v1/dur/check", json={"item_seqs": ["200410090", "200410090"]}
    )
    assert r_bad.status_code == 400
    assert r_bad.json()["code"] == "INVALID_PARAMETER"


def test_recalls_list_and_openapi_complete_surface(api_client: TestClient) -> None:
    r_rec = api_client.get("/api/v1/recalls", params={"active_only": "true", "size": 5})
    assert r_rec.status_code == 200
    body = r_rec.json()
    assert body["pagination"]["total"] > 0
    assert all(i["is_active"] is True for i in body["data"])

    # 전체 OpenAPI 경로 수 검증: /healthz, /readyz + /api/v1/* 46개 = 48개
    spec = api_client.get("/openapi.json").json()
    paths = set(spec["paths"].keys())
    v1_paths = {p for p in paths if p.startswith("/api/v1/")}
    assert len(v1_paths) == 46, (
        f"Expected 46 v1 paths, got {len(v1_paths)}: {sorted(v1_paths)}"
    )
    assert paths - v1_paths == {"/healthz", "/readyz"}
    assert all(
        removed not in p
        for p in v1_paths
        for removed in ("/nedrug-docs", "/production", "/change-history", "/atc/")
    )
    assert "/api/v1/drugs/resolve-codes" in v1_paths
    assert "/api/v1/drugs/{item_seq}/market-spectrum" in v1_paths
    assert "/api/v1/drugs/{item_seq}/exclusivity" in v1_paths
    assert "/api/v1/updates/summary" in v1_paths
    assert "/api/v1/companies" in v1_paths
    assert "/api/v1/watchlist/updates" in v1_paths
    assert "/api/v1/watchlist/safety" in v1_paths
