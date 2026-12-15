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


def test_meta_filters_and_cache_hit(api_client: TestClient) -> None:
    r1 = api_client.get("/api/v1/meta/filters")
    assert r1.status_code == 200
    assert r1.headers.get("X-Cache") == "MISS"
    body1 = r1.json()
    assert body1["meta"]["cached"] is False
    counts = body1["data"]["counts"]
    assert counts["total_drugs"] >= 40_000
    assert (
        counts["active_permits"] + counts["inactive_permits"] == counts["total_drugs"]
    )

    options = body1["data"]["options"]
    assert set(options["etc_otc_names"]) >= {"전문의약품", "일반의약품"}
    assert "비급여" in options["pay_types"]
    assert "급여" in options["pay_types"]
    assert "정상" in options["cancel_statuses"]
    assert len(options["drug_shapes"]) >= 5

    r2 = api_client.get("/api/v1/meta/filters")
    assert r2.status_code == 200
    assert r2.headers.get("X-Cache") == "HIT"
    assert r2.json()["meta"]["cached"] is True


def test_drug_search_facets_pay_type_null_and_smart_mode(
    api_client: TestClient,
) -> None:
    # 1) 타이레놀 검색 -> 유통 중 / 유통 중지 Facet 정합성 검증
    res = api_client.get("/api/v1/drugs", params={"q": "타이레놀", "size": 10})
    assert res.status_code == 200
    body = res.json()
    facets = body["facets"]
    assert facets["total"] == facets["active_permit"] + facets["inactive_permit"]
    assert facets["active_permit"] >= 4
    assert body["pagination"]["total"] == facets["total"]
    assert body["data"][0]["main_ingr_summary"] is not None

    # 2) 비급여(DB pay_type IS NULL) + 일반(별칭) + 유통 중 필터 검증
    res_nonpay = api_client.get(
        "/api/v1/drugs",
        params={
            "q": "타이레놀",
            "etc_otc": "일반",
            "pay_type": "비급여",
            "is_active_permit": "true",
        },
    )
    assert res_nonpay.status_code == 200
    b_np = res_nonpay.json()
    assert b_np["pagination"]["total"] == b_np["facets"]["active_permit"]
    assert any(i["item_seq"] == "202106092" for i in b_np["data"])
    assert all(
        i["is_active_permit"] is True
        and i["etc_otc_name"] == "일반의약품"
        and i["pay_type"] is None
        and i["pay_type_label"] == "비급여"
        for i in b_np["data"]
    )

    # 3) 급여 필터 검증 -> 타이레놀8시간이알서방정(202200407) 포함
    res_pay = api_client.get(
        "/api/v1/drugs",
        params={"q": "타이레놀", "pay_type": "급여", "is_active_permit": "true"},
    )
    assert res_pay.status_code == 200
    assert any(i["item_seq"] == "202200407" for i in res_pay.json()["data"])

    # 4) smart 모드 질환명 검색: 일상어 동의어("고지혈증") & KCD 공식어("고혈압") 둘 다 검증
    res_smart_syn = api_client.get(
        "/api/v1/drugs", params={"q": "고지혈증", "mode": "smart", "size": 5}
    )
    assert res_smart_syn.status_code == 200
    assert res_smart_syn.json()["pagination"]["total"] >= 100

    res_smart_kcd = api_client.get(
        "/api/v1/drugs", params={"q": "고혈압", "mode": "smart", "size": 5}
    )
    assert res_smart_kcd.status_code == 200
    assert res_smart_kcd.json()["pagination"]["total"] >= 1000


def test_drug_autocomplete_and_validation(api_client: TestClient) -> None:
    r_short = api_client.get("/api/v1/drugs/autocomplete", params={"q": "리"})
    assert r_short.status_code == 422
    assert r_short.json()["code"] == "VALIDATION_ERROR"

    r_ok = api_client.get(
        "/api/v1/drugs/autocomplete", params={"q": "리피토", "limit": 5}
    )
    assert r_ok.status_code == 200
    items = r_ok.json()["data"]
    assert 1 <= len(items) <= 5
    assert any(i["item_seq"] == "200410090" for i in items)


def test_drug_detail_subtabs_and_not_found_negative_cache(
    api_client: TestClient,
) -> None:
    # 1) 리피토정10밀리그램 (200410090) 상세 종합 + 2회차 캐시 HIT
    r1 = api_client.get("/api/v1/drugs/200410090")
    assert r1.status_code == 200
    d = r1.json()["data"]
    assert d["item_seq"] == "200410090"
    assert d["pay_type"] == "급여"
    assert d["pay_type_label"] == "급여"
    assert d["max_price"] == 638
    assert d["tab_counts"]["main_ingr_count"] >= 1

    r2 = api_client.get("/api/v1/drugs/200410090")
    assert r2.status_code == 200
    assert r2.json()["meta"]["cached"] is True

    # 2) 낱알식별 (/ident)
    r_ident = api_client.get("/api/v1/drugs/200410090/ident")
    assert r_ident.status_code == 200
    assert r_ident.json()["data"]["item_seq"] == "200410090"

    # 3) 복약안내 (/easy-guide): 없는 품목(200410090 -> null) & 있는 품목(202106092 -> 본문) 둘 다 검증
    r_guide_none = api_client.get("/api/v1/drugs/200410090/easy-guide")
    assert r_guide_none.status_code == 200
    assert r_guide_none.json()["data"] is None

    r_guide_ok = api_client.get("/api/v1/drugs/202106092/easy-guide")
    assert r_guide_ok.status_code == 200
    assert r_guide_ok.json()["data"] is not None
    assert r_guide_ok.json()["data"]["item_seq"] == "202106092"

    # 4) 성분/원료표 (/ingredients): role='MAIN' / 'ADDITIVE' 정확 분리 확인
    r_ingr = api_client.get("/api/v1/drugs/200410090/ingredients")
    assert r_ingr.status_code == 200
    ingr_data = r_ingr.json()["data"]
    assert len(ingr_data["main_ingrs"]) >= 1
    assert len(ingr_data["materials"]) >= 1
    assert all(p["role"] == "MAIN" for p in ingr_data["parsed_main_ingrs"])
    assert all(p["role"] == "ADDITIVE" for p in ingr_data["additives"])

    # 5) 미존재 품목코드 -> 404 DRUG_NOT_FOUND + 2회차 Negative Cache
    for _ in range(2):
        r404 = api_client.get("/api/v1/drugs/999999999")
        assert r404.status_code == 404
        assert r404.json()["code"] == "DRUG_NOT_FOUND"

    r404_sub = api_client.get("/api/v1/drugs/999999999/ingredients")
    assert r404_sub.status_code == 404


def test_drug_by_code_and_compare(api_client: TestClient) -> None:
    # 1) 리피토정 실제 보험코드(073400340) 역조회
    r_code = api_client.get("/api/v1/drugs/by-code/073400340")
    assert r_code.status_code == 200
    body = r_code.json()["data"]
    assert body["matched_by"] == "edi"
    assert any(m["drug"]["item_seq"] == "200410090" for m in body["items"])

    # 2) 타이레놀정500 실제 보험코드(672300234) 역조회
    r_code2 = api_client.get("/api/v1/drugs/by-code/672300234")
    assert r_code2.status_code == 200
    assert any(
        m["drug"]["item_seq"] == "202106092" for m in r_code2.json()["data"]["items"]
    )

    r_code_404 = api_client.get("/api/v1/drugs/by-code/0000000000000")
    assert r_code_404.status_code == 404

    # 3) 다중 비교 (타이레놀정500 + 리피토정10)
    r_cmp = api_client.post(
        "/api/v1/drugs/compare", json={"item_seqs": ["202106092", "200410090"]}
    )
    assert r_cmp.status_code == 200
    cmp_items = r_cmp.json()["data"]["items"]
    assert [i["item_seq"] for i in cmp_items] == ["202106092", "200410090"]
    assert cmp_items[0]["pay_type_label"] == "비급여"
    assert cmp_items[1]["pay_type_label"] == "급여"

    # 4) 중복으로 1개만 남으면 400 INVALID_PARAMETER
    r_dup = api_client.post(
        "/api/v1/drugs/compare", json={"item_seqs": ["200410090", "200410090"]}
    )
    assert r_dup.status_code == 400
    assert r_dup.json()["code"] == "INVALID_PARAMETER"
