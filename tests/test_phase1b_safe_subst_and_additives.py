from __future__ import annotations

from collections.abc import Iterator

import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient

from yak.api.main import create_app
from yak.api.services.additive_radar import (
    detect_additive_caution_codes,
    summarize_caution_additives,
)
from yak.config import PROJECT_ROOT


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    load_dotenv(PROJECT_ROOT / ".env")
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def test_additive_radar_zero_false_positives_unit() -> None:
    # 1) 실제 주의 첨가제 정확 감지
    assert detect_additive_caution_codes("유당수화물") == ["lactose"]
    assert detect_additive_caution_codes("셀락토오스80") == ["lactose"]
    assert detect_additive_caution_codes("락토오스일수화물") == ["lactose"]
    assert detect_additive_caution_codes("아스파탐") == ["aspartame"]
    assert detect_additive_caution_codes("황색5호알루미늄레이크") == ["tar_color"]
    assert detect_additive_caution_codes("메틸파라벤") == ["benzoate_paraben"]
    assert detect_additive_caution_codes("파리옥시벤조산프로필") == ["benzoate_paraben"]
    assert detect_additive_caution_codes("피로아황산나트륨") == ["sulfite"]
    assert detect_additive_caution_codes("벤잘코늄염화물액 (50%)") == ["benzalkonium"]
    assert detect_additive_caution_codes("벤질알코올") == ["benzyl_alcohol"]
    assert detect_additive_caution_codes("D-소르비톨액 70%") == ["sorbitol_fructose"]

    # 2) 실DB 주요 유사 명칭 오탐(False Positive) 0건 보장
    for non_caution in (
        "프락토올리고당",
        "갈락토오스",
        "락토페린농축물",
        "타르타르산",
        "황색산화철",
        "적색산화철",
        "치자청색소",
        "카라멜색소",
        "폴리소르베이트80",
        "모노올레산소르비탄",
        "라우릴황산나트륨",
        "벤조트리아졸",
        "벤조페논-3",
        "스테아르산마그네슘",
    ):
        assert detect_additive_caution_codes(non_caution) == [], (
            f"False positive: {non_caution}"
        )

    summary = summarize_caution_additives(
        ["스테아르산마그네슘", "유당수화물", "황색4호", "타르타르산"]
    )
    assert [s["code"] for s in summary] == ["lactose", "tar_color"]


def test_safe_substitution_and_additive_exclusion_integration(
    client: TestClient,
) -> None:
    # 1) 아스피린프로텍트정100mg(200108429) 안심 대체조제 필터 검증
    r_safe = client.get(
        "/api/v1/drugs/200108429/alternatives",
        params={"group": "same_ingredient", "safe_subst_only": True, "size": 30},
    )
    assert r_safe.status_code == 200
    body = r_safe.json()
    assert (
        body["counts"]["safe_subst_total"] == len(body["data"])
        or body["counts"]["safe_subst_total"] > 0
    )

    for item in body["data"]:
        assert item["alt_type"] == "SAME_INGR_EXACT"
        assert item["alt_pay_type"] == "급여"
        assert item["alt_is_safe_subst"] is True
        assert item["alt_has_active_recall"] is False
        assert item["alt_has_recent_supply_shortage"] is False

    # 2) 유당 제외 필터 적용 시: 반환 품목 전량이 원문 첨가제 등재 품목(alt_has_additive_data=True)이며 lactose 미포함
    r_no_lac = client.get(
        "/api/v1/drugs/200108429/alternatives",
        params={
            "group": "same_ingredient",
            "exclude_additives": "lactose",
            "size": 50,
        },
    )
    assert r_no_lac.status_code == 200
    for item in r_no_lac.json()["data"]:
        assert item["alt_has_additive_data"] is True
        assert "lactose" not in item["alt_caution_additive_codes"]

    # 3) 잘못된 첨가제 코드 요청 시 400 에러 방어
    r_bad = client.get(
        "/api/v1/drugs/200108429/alternatives",
        params={"exclude_additives": "unknown_excipient"},
    )
    assert r_bad.status_code == 400

    # 4) 성분·FDA 탭용 /ingredients API 주의 첨가제 레이더 필드 확인
    r_ingr = client.get("/api/v1/drugs/200400840/ingredients")
    assert r_ingr.status_code == 200
    ingr_data = r_ingr.json()["data"]
    assert "has_additive_data" in ingr_data
    assert isinstance(ingr_data["caution_additives"], list)
