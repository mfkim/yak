from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from sqlalchemy import text

from yak.api.main import app
from yak.api.services.additive_radar import (
    CAUTION_ADDITIVE_SPECS,
    detect_additive_caution_codes,
)
from yak.api.services.dispense_logic import evaluate_dispense_signal
from yak.db import get_engine
from yak.ops import send_ops_alert

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_dispense_logic_oral_tablets_not_misclassified_as_non_oral() -> None:
    """도네페질정·프로질정·반젤리스정·디멘페질정 등 경구 정제가 비경구(질정/젤리)로 오분류되지 않아야 함."""
    oral_cases = [
        ("네오페질정10밀리그램(도네페질염산염수화물)", "내복", "정제,저작정"),
        ("프로질정(세프프로질수화물)", "내복", "정제,저작정"),
        ("마스질정(클레마스틴푸마르산염)", "내복", "정제,저작정"),
        ("프로비질정200밀리그램(모다피닐)", "내복", "정제,저작정"),
        ("반젤리스정20밀리그램(에스오메프라졸마그네슘삼수화물)", "내복", "정제,저작정"),
        # 투여경로가 비어 있는 도네페질정
        ("디멘페질정5밀리그램(도네페질염산염수화물)", "", "필름코팅정"),
    ]
    for name, route, form in oral_cases:
        sig = evaluate_dispense_signal(item_name=name, route=route, form_name=form)
        assert sig.is_oral_solid is True, f"{name} should be oral solid"
        assert sig.crush_label != "비경구", f"{name} misclassified as non-oral"


def test_dispense_logic_genuine_vaginal_tablets_remain_non_oral() -> None:
    """실제 질정 품목은 투여경로 유무와 무관하게 비경구로 유지되어야 함."""
    vaginal_cases = [
        ("카네스텐1질정(클로트리마졸)", "외용", "정제,저작정"),
        ("카네스텐질정(클로트리마졸)", "", "질정"),
        ("루티너스질정(프로게스테론)", "", "정"),
        ("지노프로질정", "외용", "정제,저작정"),
    ]
    for name, route, form in vaginal_cases:
        sig = evaluate_dispense_signal(item_name=name, route=route, form_name=form)
        assert sig.is_oral_solid is False, f"{name} should be non-oral"
        assert sig.crush_label == "비경구"


def test_dispense_logic_liquids_powders_and_jellies_vs_suspension_tablets() -> None:
    """현탁액·현탁용분말·산제·과립·경구젤리는 원제형 산제·액제로, 현탁정은 경구 정제로 구분."""
    powder_liquid_cases = [
        ("네스티칼현탁액(폴리스티렌설폰산칼슘)", "내복", "현탁액제,현탁액용정제,현탁액용산제"),
        ("삼진플루현탁용분말6mg/mL(오셀타미비르인산염)", "내복", "현탁액제,현탁액용정제,현탁액용산제"),
        ("포타겔현탁액(디옥타헤드랄스멕타이트)", "내복", "현탁액제,현탁액용정제,현탁액용산제"),
        ("정우오적산산(단미엑스혼합제)", "", "산제"),
        ("정장생과립(바실루스리케니포르미스균)", "내복", "과립제,세립"),
        ("아가메이트젤리(폴리스티렌설폰산칼슘)", "내복", "크림제,겔제,젤리"),
        ("헤파겔액(L-아스파르트산-L-오르니틴)", "내복", "크림제,겔제,젤리"),
    ]
    for name, route, form in powder_liquid_cases:
        sig = evaluate_dispense_signal(item_name=name, route=route, form_name=form)
        assert sig.crush_status == "already_powder_liquid", f"{name} -> {sig}"

    # 실제 현탁정은 경구 정제로 유지
    susp_tab = evaluate_dispense_signal(
        item_name="카모딕스현탁정250밀리그람(아목시실린·클라불란산칼륨(4:1))",
        route="내복",
        form_name="현탁액제,현탁액용정제,현탁액용산제",
    )
    assert susp_tab.is_oral_solid is True
    assert susp_tab.crush_status == "none_flagged"

    # 구강붕해필름(ODF) 문구 정확성
    odf = evaluate_dispense_signal(
        item_name="실데나필구강붕해필름50밀리그램",
        route="내복",
        form_name="구강용해필름",
    )
    assert odf.crush_status == "caution"
    assert any("구강붕해필름" in r for r in odf.reasons)


def test_additive_radar_variants_negative_controls_and_sql_parity() -> None:
    """식약처 원문 표기 변형(솔비톨·파라하이드록시벤조에이트·타르섹소 등) 감지 및 SQL 1:1 일치 검증."""
    assert "sorbitol_fructose" in detect_additive_caution_codes("솔비톨스페샬글리세린블렌드")
    assert "sorbitol_fructose" in detect_additive_caution_codes("디솔비톨")
    assert "sorbitol_fructose" in detect_additive_caution_codes("솔비톨액(결정화)")
    assert "benzoate_paraben" in detect_additive_caution_codes("메틸파라하이드록시벤조에이트")
    assert "benzoate_paraben" in detect_additive_caution_codes("배산벤조산")
    assert "benzoate_paraben" in detect_additive_caution_codes(
        "디옥틸호박산유황나트륨과안식향산나트륨혼합물"
    )
    assert "tar_color" in detect_additive_caution_codes("식약청인정타르섹소")

    # 비관련 성분 오탐 방지 (Negative Controls)
    for safe_name in (
        "적색산화철",
        "황색산화철",
        "타르타르산",
        "폴리소르베이트80",
        "소르비탄모노올레에이트",
        "벤조페논-3",
        "데나토늄벤조에이트",
        "라우릴황산나트륨",
    ):
        assert detect_additive_caution_codes(safe_name) == [], f"FP on {safe_name}"

    # Python 규칙과 sql/06_gold_serving.sql 정규식 1:1 동기화 검증
    gold_sql = (PROJECT_ROOT / "sql" / "06_gold_serving.sql").read_text(encoding="utf-8")
    for spec in CAUTION_ADDITIVE_SPECS:
        expected_fragment = f"ingr_name ~* '{spec.pattern.pattern}') THEN '{spec.code}'"
        assert expected_fragment in gold_sql, (
            f"additive_radar '{spec.code}' regex out of sync with sql/06_gold_serving.sql"
        )


def test_meta_filters_exposes_source_freshness_dates() -> None:
    """/api/v1/meta/filters가 허가·약가·회수·공급부족·안전성서한 최신 기준일을 모두 반환."""
    with TestClient(app) as client:
        resp = client.get("/api/v1/meta/filters")
        assert resp.status_code == 200
        data = resp.json()["data"]
        for key in (
            "latest_permit_date",
            "latest_change_date",
            "latest_price_apply_date",
            "latest_recall_date",
            "latest_shortage_date",
            "latest_safety_letter_date",
        ):
            assert key in data, f"missing freshness key: {key}"
            assert data[key] is not None, f"expected non-null {key} on populated DB"


def test_core_drug_sections_has_no_broken_html_tags_or_entities() -> None:
    """core.drug_sections에 미정제 HTML 태그(<p>, <div>, <br>)나 XML 엔티티(&amp;, &nbsp;)가 없어야 함."""
    engine = get_engine()
    with engine.connect() as conn:
        cnt = conn.execute(
            text(
                """
                SELECT COUNT(*)
                FROM core.drug_sections
                WHERE content ~* '</?(p|div|br|span|table|tr|td|th|article|section|paragraph|doc)\\b'
                   OR content ~ '&(amp|lt|gt|quot|nbsp|#\\d+);'
                """
            )
        ).scalar_one()
    assert int(cnt) == 0


def test_send_ops_alert_formats_and_fails_open() -> None:
    """Webhook 알림은 미설정 시 no-op, Slack/Discord 페이로드 분기, 장애 시 Fail-Open 동작."""
    assert send_ops_alert("test", "msg", webhook_url="") is False

    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None

    with patch("yak.ops.httpx.post", return_value=mock_resp) as mock_post:
        ok = send_ops_alert(
            "WAP 차단",
            "건수 급감",
            level="warning",
            source="mfds_drugs",
            run_mode="weekly",
            webhook_url="https://hooks.slack.com/services/T00/B00/XXX",
        )
        assert ok is True
        _, kwargs = mock_post.call_args
        assert "text" in kwargs["json"]
        assert "WAP 차단" in kwargs["json"]["text"]

    with patch("yak.ops.httpx.post", return_value=mock_resp) as mock_post:
        ok = send_ops_alert(
            "배치 실패",
            "RuntimeError",
            webhook_url="https://discord.com/api/webhooks/123/abc",
        )
        assert ok is True
        _, kwargs = mock_post.call_args
        assert "content" in kwargs["json"]

    with patch("yak.ops.httpx.post", side_effect=RuntimeError("network down")):
        assert (
            send_ops_alert(
                "배치 실패",
                "RuntimeError",
                webhook_url="https://hooks.slack.com/services/T00/B00/XXX",
            )
            is False
        )
