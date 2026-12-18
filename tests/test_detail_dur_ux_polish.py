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


def test_aspirin_protect_dur_enrichment_hero_summary_and_alternatives_filter(
    client: TestClient,
) -> None:
    with get_engine().connect() as conn:
        asp_seq = conn.execute(
            text(
                "SELECT item_seq FROM gold.v_drug_master "
                "WHERE item_name LIKE '아스피린프로텍트정100%' LIMIT 1"
            )
        ).scalar_one_or_none()
    assert asp_seq is not None

    # 1) 상세 히어로에 핵심 효능 요약(efficacy_summary) 및 성상(appearance) 반환 확인
    r_det = client.get(f"/api/v1/drugs/{asp_seq}")
    assert r_det.status_code == 200
    det = r_det.json()["data"]
    assert det["efficacy_summary"] and len(det["efficacy_summary"]) >= 10
    assert det["efficacy_source"] in {"easy_guide", "permit_ee"}
    assert det["appearance"]

    # 2) DUR 규칙에 빈 본문이나 '-' 성분명이 없고, 분할주의(장용정) 설명이 명확히 보강되었는지 확인
    r_dur = client.get(f"/api/v1/drugs/{asp_seq}/dur")
    assert r_dur.status_code == 200
    rules = r_dur.json()["data"]["rules"]
    assert len(rules) >= 2
    for rule in rules:
        assert rule["ingr_name"] and rule["ingr_name"] != "-"
        assert rule["prohibit_content"] and len(rule["prohibit_content"]) >= 15

    # 3) 병용금기 상대 의약품에 투여경로(target_route)가 포함되고 내수 급여 품목이 수출용보다 먼저 정렬되는지 확인
    r_cd = client.get(f"/api/v1/drugs/{asp_seq}/dur/combo-drugs", params={"size": 30})
    assert r_cd.status_code == 200
    cd_items = r_cd.json()["data"]
    assert len(cd_items) >= 5
    assert any(item["target_route"] in {"내복", "주사", "외용"} for item in cd_items)
    export_flags = ["수출용" in item["target_item_name"] for item in cd_items]
    assert export_flags == sorted(export_flags)

    # 4) 대체약 결과 내 검색 필터(q) 동작 및 pagination 정합성 확인
    r_alt_all = client.get(f"/api/v1/drugs/{asp_seq}/alternatives")
    assert r_alt_all.status_code == 200
    all_total = r_alt_all.json()["pagination"]["total"]
    assert all_total > 10

    r_alt_q = client.get(f"/api/v1/drugs/{asp_seq}/alternatives", params={"q": "보령"})
    assert r_alt_q.status_code == 200
    q_body = r_alt_q.json()
    assert 0 < q_body["pagination"]["total"] < all_total
    assert all(
        "보령" in (i["alt_item_name"] + " " + (i["alt_entp_name"] or ""))
        for i in q_body["data"]
    )


def test_price_history_legacy_chain_and_easy_guide_dedup(client: TestClient) -> None:
    from yak.utils import clean_dur_text

    assert (
        clean_dur_text('"배제될 수 없음.동물실험에서 생식독성 나타남."')
        == "배제될 수 없음. 동물실험에서 생식독성 나타남."
    )
    assert (
        clean_dur_text("methotrexate (1週에 15mg 이상 투여시)")
        == "methotrexate (1주에 15mg 이상 투여시)"
    )

    # 1) 아스피린프로텍트정(200108429) 병용금기 remark('1주에 15mg 이상 투여시') 노출 확인
    r_dur = client.get("/api/v1/drugs/200108429/dur")
    assert r_dur.status_code == 200
    combos = r_dur.json()["data"]["combos"]
    mtx_combo = next(
        (c for c in combos if "메토트렉세이트" in (c["target_ingr_kor_name"] or "")),
        None,
    )
    assert mtx_combo is not None
    assert mtx_combo["remark"] and "1주에 15mg 이상" in mtx_combo["remark"]

    # 2) 약가 이력: 0원/삭제 구 코드(W20280121)는 시계열 표(items)에서 분리되어 code_transitions로 요약됨
    r_ph = client.get("/api/v1/drugs/200108429/price-history")
    assert r_ph.status_code == 200
    ph = r_ph.json()["data"]
    assert ph["total"] == 1
    assert ph["edi_codes"] == ["641100270"]
    assert ph["latest_edi_code"] == "641100270"
    assert ph["latest_max_price"] == 77
    assert ph["subst_possible_label"] == "가능 · 생동 대조약"
    assert any(
        t["from_edi_code"] == "W20280121" and t["to_edi_code"] == "641100270"
        for t in ph["code_transitions"]
    )
    for row in ph["items"]:
        assert row["prev_edi_code"] != row["edi_code"]
        assert row["next_edi_code"] != row["edi_code"]

    # 3) e약은요 연속 중복 구절 제거 확인
    r_eg = client.get("/api/v1/drugs/200108429/easy-guide")
    assert r_eg.status_code == 200
    side_txt = r_eg.json()["data"]["side_effect_text"] or ""
    assert (
        "식욕부진, 가슴쓰림, 위통, 구역, 구토, 식욕부진, 가슴쓰림, 위통, 구역, 구토"
        not in side_txt
    )
    assert "식욕부진, 가슴쓰림, 위통, 구역, 구토" in side_txt


def test_search_exposes_route_and_form_name_with_single_image_contract(
    client: TestClient,
) -> None:
    # 1) 검색 응답에 제형(form_name)·투여경로(route)가 포함되어 모노톤 아이콘 폴백이 동작하는지 확인
    r_inj = client.get("/api/v1/drugs", params={"q": "생리식염주사액", "size": 5})
    assert r_inj.status_code == 200
    inj_items = r_inj.json()["data"]
    assert len(inj_items) >= 1
    assert any(
        (i.get("route") == "주사") or ("주사" in (i.get("form_name") or ""))
        for i in inj_items
    )

    # 2) 상세 응답은 단일 대표 이미지 계약(item_image/big_image_url) 유지 (다중 갤러리 필드 제거 확인)
    r_detail = client.get("/api/v1/drugs/200108429")
    assert r_detail.status_code == 200
    detail = r_detail.json()["data"]
    assert detail["item_image"]
    assert "image_gallery" not in detail


def test_price_history_excludes_superseded_zero_direct_edi(
    client: TestClient,
) -> None:
    # direct_edi_map에 구 코드(648900250, 삭제·0원)가 함께 존재하더라도 현행(073400340)으로 전환된 0원 행은 표에서 분리
    r_search = client.get("/api/v1/drugs", params={"q": "073400340", "size": 1})
    assert r_search.status_code == 200
    items = r_search.json()["data"]
    if not items:
        return
    item_seq = items[0]["item_seq"]

    r_ph = client.get(f"/api/v1/drugs/{item_seq}/price-history")
    assert r_ph.status_code == 200
    ph = r_ph.json()["data"]
    assert ph["latest_edi_code"] == "073400340"
    assert all(row["edi_code"] != "648900250" for row in ph["items"])
    matched = [
        t
        for t in ph["code_transitions"]
        if t["from_edi_code"] == "648900250" and t["to_edi_code"] == "073400340"
    ]
    assert len(matched) == 1
    assert matched[0]["deleted_date"] is not None
