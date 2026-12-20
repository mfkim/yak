from __future__ import annotations

from collections.abc import Iterator

import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient

from yak.api.main import create_app
from yak.api.services.manuf_normalizer import (
    clean_company_display_name,
    extract_core_consign_company,
    normalize_company_key,
    resolve_actual_manufacturer,
)
from yak.config import PROJECT_ROOT


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    load_dotenv(PROJECT_ROOT / ".env")
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def test_manufacturer_normalizer_merges_plants_and_filters_packaging() -> None:
    # 1) 법인격·공장명·중복 사명 표기가 하나의 정규화 키로 통합됨
    assert (
        normalize_company_key("주식회사제뉴원사이언스 세종 제 1공장")
        == normalize_company_key("(주)제뉴원사이언스")
        == "제뉴원사이언스"
    )
    assert (
        clean_company_display_name("(주)마더스제약 (주)마더스제약 제 1공장")
        == "마더스제약"
    )

    # 2) 단순 포장·시험 위탁 공정은 제외하고 핵심 제조 공정만 추출
    raw_tagged = "[일부공정위탁제조(포장)]한국패키징(주) [전공정위탁제조]대원제약(주)"
    assert extract_core_consign_company(raw_tagged) == "대원제약(주)"
    assert extract_core_consign_company("[포장]단순포장업체(주)") is None

    c_key, c_lbl, plant, is_consign = resolve_actual_manufacturer(
        entp_name="삼진제약(주)",
        bundle_manuf_name="(주)동구바이오제약 화성 제 1공장",
        consign_manufacturer=None,
        is_imported=False,
    )
    assert c_key == "동구바이오제약"
    assert c_lbl == "동구바이오제약"
    assert plant == "화성 제1공장"
    assert is_consign is True


def test_market_spectrum_and_cmo_filter_integration(client: TestClient) -> None:
    # 리피토정10mg(200410090, ingr_code=111501ATB: 120개 이상 경쟁 시장)
    r = client.get("/api/v1/drugs/200410090/market-spectrum")
    assert r.status_code == 200
    spec = r.json()["data"]
    assert spec["ingr_code"] == "111501ATB"
    assert spec["has_peer_market"] is True
    assert spec["active_drug_count"] >= 100
    assert spec["min_price"] <= spec["median_price"] <= spec["max_price"]
    assert len(spec["cmo_clusters"]) >= 3

    # 상위 CMO 클러스터 키로 대체약 필터링 시 전 품목이 해당 제조소 키와 일치함
    top_cmo = spec["cmo_clusters"][0]["cmo_key"]
    r_alt = client.get(
        "/api/v1/drugs/200410090/alternatives",
        params={"group": "same_ingredient", "cmo_key": top_cmo, "size": 30},
    )
    assert r_alt.status_code == 200
    alt_items = r_alt.json()["data"]
    assert len(alt_items) >= 2
    assert all(item["alt_cmo_key"] == top_cmo for item in alt_items)


def test_exclusivity_timeline_integration(client: TestClient) -> None:
    # 자료보호 지정 품목(202603808 하이디자임주: data_protect_end_date=2030-12-16)
    r_dp = client.get("/api/v1/drugs/202603808/exclusivity")
    if r_dp.status_code == 200:
        ex = r_dp.json()["data"]
        assert ex["has_any_exclusivity"] is True
        assert ex["overall_status"] == "protected"
        assert any(
            b["kind"] == "data_protection" and b["status"] == "active"
            for b in ex["barriers"]
        )

    # 특허 보유 오리지널(200410090 리피토정10mg) 조회 정상 동작 확인
    r_lip = client.get("/api/v1/drugs/200410090/exclusivity")
    assert r_lip.status_code == 200
    assert "barriers" in r_lip.json()["data"]
