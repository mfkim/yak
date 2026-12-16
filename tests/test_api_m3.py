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


def test_sections_and_organ_dosing(api_client: TestClient) -> None:
    r_all = api_client.get("/api/v1/drugs/200410090/sections")
    assert r_all.status_code == 200
    d = r_all.json()["data"]
    assert d["total"] >= 3
    assert set(d["counts_by_doc_type"].keys()) >= {"EE", "UD", "NB"}

    r_nb = api_client.get(
        "/api/v1/drugs/200410090/sections",
        params={"doc_type": "NB", "organ_only": "true"},
    )
    assert r_nb.status_code == 200
    nb_items = r_nb.json()["data"]["items"]
    assert len(nb_items) >= 1
    assert all(
        i["doc_type"] == "NB" and (i["has_renal_info"] or i["has_hepatic_info"])
        for i in nb_items
    )

    r_organ = api_client.get("/api/v1/drugs/200410090/organ-dosing")
    assert r_organ.status_code == 200
    od = r_organ.json()["data"]
    assert od["has_renal_info"] or od["has_hepatic_info"]
    assert len(od["items"]) >= 1
    assert len(od["fda_specific_populations"]) >= 1


def test_packages_and_price_history(api_client: TestClient) -> None:
    r_pkg = api_client.get("/api/v1/drugs/200410090/packages")
    assert r_pkg.status_code == 200
    pkg = r_pkg.json()["data"]
    assert pkg["total"] >= 1
    assert all(p["hira_pay_type_label"] for p in pkg["items"])

    r_ph = api_client.get("/api/v1/drugs/200410090/price-history")
    assert r_ph.status_code == 200
    ph = r_ph.json()["data"]
    assert ph["total"] >= 1
    assert "073400340" in ph["edi_codes"]

    r_ph_filtered = api_client.get(
        "/api/v1/drugs/200410090/price-history", params={"edi_code": "073400340"}
    )
    assert r_ph_filtered.status_code == 200
    assert all(
        i["edi_code"] == "073400340" for i in r_ph_filtered.json()["data"]["items"]
    )


def test_alternatives_two_tabs_savings_and_limit_guard(api_client: TestClient) -> None:
    # LIMIT 50 초과 차단 검증
    r_over = api_client.get("/api/v1/drugs/200410090/alternatives", params={"size": 51})
    assert r_over.status_code == 422
    assert r_over.json()["code"] == "VALIDATION_ERROR"

    # 동일성분 탭
    r_ingr = api_client.get(
        "/api/v1/drugs/200410090/alternatives",
        params={"group": "same_ingredient", "sort": "price_asc", "size": 10},
    )
    assert r_ingr.status_code == 200
    b_ingr = r_ingr.json()
    counts = b_ingr["counts"]
    assert counts["same_ingredient"] == counts["exact_ingr"] + counts["base_ingr"]
    assert counts["same_efficacy"] == counts["atc7"] + counts["atc4"]
    assert counts["total"] == counts["same_ingredient"] + counts["same_efficacy"]
    assert b_ingr["pagination"]["total"] == counts["same_ingredient"]
    assert len(b_ingr["data"]) >= 1
    assert all(i["tab_group"] == "same_ingredient" for i in b_ingr["data"])
    # 기준가(638원)보다 저렴한 제네릭의 30일 절감액 계산 확인
    cheaper = [
        i for i in b_ingr["data"] if i["price_diff"] is not None and i["price_diff"] < 0
    ]
    assert len(cheaper) >= 1
    assert cheaper[0]["monthly_saving_1x"] == -cheaper[0]["price_diff"] * 30
    assert cheaper[0]["monthly_saving_3x"] == -cheaper[0]["price_diff"] * 90

    # 동일약효 탭
    r_eff = api_client.get(
        "/api/v1/drugs/200410090/alternatives",
        params={"group": "same_efficacy", "size": 5},
    )
    assert r_eff.status_code == 200
    b_eff = r_eff.json()
    assert b_eff["pagination"]["total"] == b_eff["counts"]["same_efficacy"]
    assert all(i["tab_group"] == "same_efficacy" for i in b_eff["data"])


def test_dur_and_combo_drugs_with_limit_guard(api_client: TestClient) -> None:
    r_dur = api_client.get("/api/v1/drugs/200410090/dur")
    assert r_dur.status_code == 200
    dur = r_dur.json()["data"]
    assert dur["total_rules"] >= 1
    assert dur["total_combos"] >= 1
    assert "pregnancy" in dur["rule_counts_by_type"]

    # LIMIT 50 초과 차단 검증
    r_over = api_client.get(
        "/api/v1/drugs/200410090/dur/combo-drugs", params={"size": 51}
    )
    assert r_over.status_code == 422

    # 특정 병용금기 상대 성분(예: 첫 번째 combo의 target_ingr_code) 필터 검증
    target_code = dur["combos"][0]["target_ingr_code"]
    r_cd = api_client.get(
        "/api/v1/drugs/200410090/dur/combo-drugs",
        params={"target_ingr_code": target_code, "size": 10},
    )
    assert r_cd.status_code == 200
    cd_body = r_cd.json()
    assert all(i["target_ingr_code"] == target_code for i in cd_body["data"])


def test_diseases_in_result_search_and_recalls(api_client: TestClient) -> None:
    r_dis = api_client.get("/api/v1/drugs/200410090/diseases", params={"size": 10})
    assert r_dis.status_code == 200
    assert r_dis.json()["pagination"]["total"] >= 1

    # 결과 내 재검색 (상병명 '당뇨' 또는 코드 'E11')
    r_dis_q = api_client.get(
        "/api/v1/drugs/200410090/diseases", params={"q": "당뇨", "size": 10}
    )
    assert r_dis_q.status_code == 200
    dis_items = r_dis_q.json()["data"]
    assert len(dis_items) >= 1
    assert any(i["disease_code"] == "E11" for i in dis_items)

    # 품목별 회수 이력: 리피토정(없음) & 실제 활성 회수 완제의약품 1건(있음) 동시 검증
    r_rec0 = api_client.get("/api/v1/drugs/200410090/recalls")
    assert r_rec0.status_code == 200
    assert r_rec0.json()["data"]["has_active_recall"] is False

    active_recall_drugs = api_client.get(
        "/api/v1/drugs", params={"has_active_recall": "true", "size": 1}
    ).json()["data"]
    if active_recall_drugs:
        rec_seq = active_recall_drugs[0]["item_seq"]
        r_rec1 = api_client.get(f"/api/v1/drugs/{rec_seq}/recalls")
        assert r_rec1.status_code == 200
        assert r_rec1.json()["data"]["has_active_recall"] is True
        assert r_rec1.json()["data"]["total"] >= 1


def test_monographs_full_summary_only_attribution_and_404(
    api_client: TestClient,
) -> None:
    # 1) 전체 모드 (19섹션 아코디언 + 공식 NLM/OpenFDA 출처)
    r_full = api_client.get("/api/v1/drugs/200410090/monographs")
    assert r_full.status_code == 200
    body = r_full.json()["data"]
    assert body["summary_only"] is False
    assert body["total"] >= 1
    item = body["items"][0]
    assert item["monograph_key"] == "48A5M73Z4Q"
    assert item["fda_set_id"] is not None
    assert item["fda_effective_date"] is not None
    assert item["mapping"]["raw_ingr_norm"] == "atorvastatin calcium trihydrate"
    assert len(item["sections"]) >= 10
    assert "National Library of Medicine (NLM)" in body["attribution"]["nlm"]
    assert "not necessarily been verified by FDA" in body["attribution"]["openfda"]

    # 2) 경량 모드 (summary_only=true -> sections 비워 경량 반환)
    r_sum = api_client.get(
        "/api/v1/drugs/200410090/monographs", params={"summary_only": "true"}
    )
    assert r_sum.status_code == 200
    s_body = r_sum.json()["data"]
    assert s_body["summary_only"] is True
    assert s_body["items"][0]["sections"] == []

    # 3) 미존재 품목 404 일관성
    for path in (
        "/api/v1/drugs/999999999/sections",
        "/api/v1/drugs/999999999/alternatives",
        "/api/v1/drugs/999999999/dur",
        "/api/v1/drugs/999999999/monographs",
    ):
        r404 = api_client.get(path)
        assert r404.status_code == 404
        assert r404.json()["code"] == "DRUG_NOT_FOUND"
