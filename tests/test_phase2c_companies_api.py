from __future__ import annotations

from collections.abc import Iterator

import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient

from yak.api.main import create_app
from yak.config import PROJECT_ROOT


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    load_dotenv(PROJECT_ROOT / ".env")
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def test_companies_directory_and_identifier_resolution(client: TestClient) -> None:
    # 1) 디렉터리 목록 및 요약 통계 검증
    r_list = client.get("/api/v1/companies", params={"sort": "active_desc", "size": 5})
    assert r_list.status_code == 200
    body = r_list.json()
    assert body["summary"]["total_active_companies"] >= 500
    assert body["summary"]["cmo_provider_companies"] >= 50
    assert len(body["data"]) == 5

    # 2) 종근당(biz_reg_no=3128560679, 복수 entp_no 통합)을 사업자번호·원문명·정규화명 3가지로 조회 시 모두 동일 company_key로 귀결
    r_by_biz = client.get("/api/v1/companies/3128560679")
    r_by_raw = client.get("/api/v1/companies/(주)종근당")
    r_by_norm = client.get("/api/v1/companies/종근당")
    assert r_by_biz.status_code == 200
    assert r_by_raw.status_code == 200
    assert r_by_norm.status_code == 200

    ck = r_by_biz.json()["data"]["profile"]["company_key"]
    assert ck == "3128560679"
    assert r_by_raw.json()["data"]["profile"]["company_key"] == ck
    assert r_by_norm.json()["data"]["profile"]["company_key"] == ck

    detail = r_by_biz.json()["data"]
    pf = detail["portfolio"]
    assert pf["active_permit_count"] >= 500
    assert (
        pf["imported_count"]
        + pf["self_manufactured_count"]
        + pf["outsourced_manufactured_count"]
        == pf["active_permit_count"]
    )
    assert len(pf["top_therapeutic_classes"]) >= 3
    assert len(detail["yearly_permits"]) == 4


def test_cmo_specialist_report_and_drugs_scopes(client: TestClient) -> None:
    # 대표 수탁 전문 제약사(제뉴원사이언스) 조회 시 대규모 타사 수탁(CMO) 품목 및 고객사 집계 확인
    r_cmo = client.get("/api/v1/companies/제뉴원사이언스")
    assert r_cmo.status_code == 200
    cmo_data = r_cmo.json()["data"]
    cmo_sum = cmo_data["cmo_summary"]
    assert cmo_sum["cmo_client_drug_count"] >= 500
    assert cmo_sum["client_company_count"] >= 30
    assert len(cmo_sum["top_clients"]) >= 3

    ck = cmo_data["profile"]["company_key"]
    r_drugs = client.get(
        f"/api/v1/companies/{ck}/drugs",
        params={"scope": "cmo", "size": 10},
    )
    assert r_drugs.status_code == 200
    drugs_body = r_drugs.json()
    assert drugs_body["pagination"]["total"] == cmo_sum["cmo_client_drug_count"]
    assert len(drugs_body["data"]) == 10

    # 미존재 업체 조회 시 404 COMPANY_NOT_FOUND
    r_404 = client.get("/api/v1/companies/존재하지않는가상제약사99999")
    assert r_404.status_code == 404
    assert r_404.json()["code"] == "COMPANY_NOT_FOUND"
