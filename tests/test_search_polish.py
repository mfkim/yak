from __future__ import annotations

from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from yak.api.core.cache import CacheClient
from yak.api.core.config import get_api_settings
from yak.api.core.database import create_api_engine
from yak.api.main import create_app


class _LocalRedis:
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
def client():
    settings = replace(get_api_settings(), app_env="development")
    engine = create_api_engine(settings)
    app = create_app(settings)
    app.state.db_engine = engine
    app.state.cache = CacheClient(_LocalRedis(), version_local_ttl=0.0)  # type: ignore[arg-type]
    try:
        with TestClient(app) as c:
            yield c
    finally:
        engine.dispose()


def test_multi_token_and_search_across_columns(client: TestClient) -> None:
    d_tyl = client.get("/api/v1/drugs/202106092").json()["data"]
    entp_clean = (
        str(d_tyl.get("entp_name") or "").replace("(주)", "").replace("㈜", "").strip()
    )
    assert entp_clean

    # 성분명 + 업체명 공백 조합 검색 (단일 컬럼에는 함께 존재하지 않는 교차 어절)
    r_cross = client.get(
        "/api/v1/drugs",
        params={"q": f"아세트아미노펜 {entp_clean}", "size": 30},
    )
    assert r_cross.status_code == 200
    body = r_cross.json()
    assert body["pagination"]["total"] >= 1
    assert any(item["item_seq"] == "202106092" for item in body["data"])


def test_hira_ingr_code_and_flexible_atc_prefix_filters(client: TestClient) -> None:
    d_lip = client.get("/api/v1/drugs/200410090").json()["data"]
    ingr_code = d_lip["ingr_code"]
    atc_code = d_lip["atc_code"]
    assert ingr_code and len(ingr_code) == 9
    assert atc_code and len(atc_code) >= 5

    # 1) 9자리 주성분코드 필터 & 4자리 베이스코드 필터 & 일반 검색창(q) 직접 입력
    r_ic9 = client.get("/api/v1/drugs", params={"ingr_code": ingr_code, "size": 30})
    assert r_ic9.status_code == 200
    assert r_ic9.json()["pagination"]["total"] >= 1
    assert any(i["item_seq"] == "200410090" for i in r_ic9.json()["data"])

    r_ic4 = client.get("/api/v1/drugs", params={"ingr_code": ingr_code[:4], "size": 30})
    assert r_ic4.status_code == 200
    assert r_ic4.json()["pagination"]["total"] >= r_ic9.json()["pagination"]["total"]

    r_ic_q = client.get("/api/v1/drugs", params={"q": ingr_code, "size": 30})
    assert r_ic_q.status_code == 200
    assert any(i["item_seq"] == "200410090" for i in r_ic_q.json()["data"])

    # 2) ATC 코드 필터: 4자리(3단계 접두사) · 5자리(4단계) · 7자리(5단계 전체코드) 모두 지원 확인
    r_atc4char = client.get(
        "/api/v1/drugs", params={"atc_lvl4": atc_code[:4], "size": 20}
    )
    assert r_atc4char.status_code == 200
    assert r_atc4char.json()["pagination"]["total"] >= 10

    r_atc5char = client.get(
        "/api/v1/drugs", params={"atc_lvl4": atc_code[:5], "size": 20}
    )
    assert r_atc5char.status_code == 200
    assert r_atc5char.json()["pagination"]["total"] >= 10

    r_atc_full = client.get("/api/v1/drugs", params={"atc_lvl4": atc_code, "size": 50})
    assert r_atc_full.status_code == 200
    assert r_atc_full.json()["pagination"]["total"] >= 1
    assert all(i["atc_code"] == atc_code for i in r_atc_full.json()["data"])
