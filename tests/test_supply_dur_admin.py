from __future__ import annotations

from dataclasses import replace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from yak.api.core.cache import CacheClient
from yak.api.core.config import get_api_settings
from yak.api.core.database import create_api_engine
from yak.api.main import create_app
from yak.db import get_engine


class _MemRedis:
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
    app.state.cache = CacheClient(_MemRedis(), version_local_ttl=0.0)  # type: ignore[arg-type]
    try:
        with TestClient(app) as c:
            yield c
    finally:
        engine.dispose()


def test_supply_shortages_and_admin_dispositions_endpoints(client: TestClient) -> None:
    # 1) 전체 공급부족 목록 API
    r_sh = client.get(
        "/api/v1/supply-shortages", params={"recent_only": "false", "size": 10}
    )
    assert r_sh.status_code == 200
    sh_body = r_sh.json()
    assert sh_body["pagination"]["total"] >= 500

    linked_item = next(
        (x for x in sh_body["data"] if x["has_drug_detail"] and x["item_seq"]), None
    )
    if linked_item:
        r_item_sh = client.get(
            f"/api/v1/drugs/{linked_item['item_seq']}/supply-shortages"
        )
        assert r_item_sh.status_code == 200
        assert r_item_sh.json()["data"]["total"] >= 1

    # 2) 전체 행정처분 목록 API (허가 의약품 연결 건 필터 검증)
    r_ad = client.get(
        "/api/v1/admin-dispositions",
        params={"active_only": "false", "drugs_only": "true", "size": 10},
    )
    assert r_ad.status_code == 200
    ad_body = r_ad.json()
    assert ad_body["pagination"]["total"] >= 10
    first_disp = ad_body["data"][0]
    assert first_disp["linked_drug_count"] >= 1
    target_seq = first_disp["linked_drugs"][0]["item_seq"]

    r_item_ad = client.get(f"/api/v1/drugs/{target_seq}/admin-dispositions")
    assert r_item_ad.status_code == 200
    assert r_item_ad.json()["data"]["total"] >= 1


def test_dur_ingr_quantitative_enrichment_and_supply_target_flag(
    client: TestClient,
) -> None:
    with get_engine().connect() as conn:
        sample_preg_seq = conn.execute(
            text(
                "SELECT item_seq FROM gold.v_drug_dur_details "
                "WHERE dur_type = 'pregnancy' AND preg_grade IS NOT NULL LIMIT 1"
            )
        ).scalar_one_or_none()
        sample_target_seq = conn.execute(
            text(
                "SELECT item_seq FROM gold.v_drug_master "
                "WHERE is_supply_report_target LIMIT 1"
            )
        ).scalar_one_or_none()

    assert sample_preg_seq is not None
    r_dur = client.get(f"/api/v1/drugs/{sample_preg_seq}/dur")
    assert r_dur.status_code == 200
    rules = r_dur.json()["data"]["rules"]
    assert any(r["preg_grade"] in {"1등급", "2등급"} for r in rules)

    assert sample_target_seq is not None
    r_det = client.get(f"/api/v1/drugs/{sample_target_seq}")
    assert r_det.status_code == 200
    sflags = r_det.json()["data"]["special_flags"]
    assert sflags["is_supply_report_target"] is True
    assert isinstance(sflags["supply_report_year"], int)


def test_dur_text_cleaning_and_combo_dedup_consistency(client: TestClient) -> None:
    from yak.utils import clean_dur_text

    assert (
        clean_dur_text("횡문근융해증, 근무력증, 동통 발생 가")
        == "횡문근융해증, 근무력증, 동통 발생 가능"
    )
    assert clean_dur_text("안전성 미확립HMG-CoA 환원효소저해제는") == (
        "안전성 미확립 · HMG-CoA 환원효소저해제는"
    )
    assert clean_dur_text("임부에 대한 안전성 미확립.") == "임부에 대한 안전성 미확립."

    # 프라바페닉스캡슐(202300635): 탭 카운트와 실제 DUR/특허 응답 건수 1:1 일치 및 상대 의약품 중복 0건 검증
    r_det = client.get("/api/v1/drugs/202300635")
    if r_det.status_code == 200:
        tc = r_det.json()["data"]["tab_counts"]
        r_dur = client.get("/api/v1/drugs/202300635/dur").json()["data"]
        assert tc["dur_rule_count"] == r_dur["total_rules"]
        assert tc["dur_combo_count"] == r_dur["total_combos"]
        pairs = [(c["base_ingr_code"], c["target_ingr_code"]) for c in r_dur["combos"]]
        assert len(pairs) == len(set(pairs))

        r_cd = client.get("/api/v1/drugs/202300635/dur/combo-drugs").json()
        target_seqs = [d["target_item_seq"] for d in r_cd["data"]]
        assert len(target_seqs) == len(set(target_seqs))

        r_pat = client.get("/api/v1/drugs/202300635/patents").json()["data"]
        assert tc["patent_count"] == r_pat["total"]
