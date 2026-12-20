from __future__ import annotations

from collections.abc import Iterator

import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient

from yak.api.main import create_app
from yak.api.services.dispense_logic import (
    compute_ean13_check_digit,
    evaluate_dispense_signal,
    expand_code_candidates,
    parse_code_tokens,
)
from yak.config import PROJECT_ROOT


@pytest.fixture(scope="module")
def client() -> Iterator[TestClient]:
    load_dotenv(PROJECT_ROOT / ".env")
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


def test_gs1_and_emr_paste_code_parser() -> None:
    # 1) GS1-128 괄호형 · 박스 GTIN-14 EAN-13 검증번호 복원
    base_12 = "880641100270"
    kd_13 = base_12 + compute_ean13_check_digit(base_12)
    norm_a, cands_a, is_bc_a = expand_code_candidates(
        f"(01)0{kd_13}(17)281231(10)LOT99"
    )
    assert is_bc_a is True
    assert norm_a == kd_13
    assert kd_13 in cands_a

    # 박스 포장 지시자 '1'이 붙은 GTIN-14에서도 단위 13자리 바코드 후보가 복원됨
    _, cands_box, is_bc_box = expand_code_candidates(f"(01)1{base_12}6(17)270630")
    assert is_bc_box is True
    assert kd_13 in cands_box

    # 2) EMR 탭/공백 복사 줄 및 공백 포함 GS1-128 문자열에서 코드만 정확히 추출
    emr_paste = (
        "641100270\t아스피린프로텍트정100밀리그람\t1\t30\n"
        f"(01) 0{kd_13} (17) 281231 (10) A01\n"
        "W20280121, ZZ9999999"
    )
    tokens = parse_code_tokens(emr_paste)
    assert tokens == [
        "641100270",
        f"(01)0{kd_13}(17)281231(10)A01",
        "W20280121",
        "ZZ9999999",
    ]


def test_split_vs_crush_clinical_separation_unit() -> None:
    # 1) 분할선이 있는 서방정 또는 DUR '분할가능(부수지 말고)': 반알 분할은 주의 허용하되 가루 분쇄는 금기
    sig_half_ok = evaluate_dispense_signal(
        item_name="예시서방정500밀리그램",
        route="내복",
        form_name="서방형정제",
        line_front="-",
        line_back=None,
        has_dur_split=True,
        dur_split_rows=[
            {
                "prohibit_content": "분할가능",
                "remark": "전체 또는 1/2정을 복용시 씹거나 부수지 말고 그대로 삼켜야함",
            }
        ],
    )
    assert sig_half_ok.split_status == "caution"
    assert sig_half_ok.crush_status == "prohibit"

    # 2) 심평원 제형 분류명 '정제, 저작정'인 일반 정제가 일자 분할선('-')을 정확히 인식함
    sig_plain = evaluate_dispense_signal(
        item_name="알레바정(레바미피드)",
        route="내복",
        form_name="정제, 저작정",
        line_front=None,
        line_back="-",
        has_dur_split=False,
    )
    assert sig_plain.split_status == "scored"
    assert sig_plain.score_line_label == "분할선 (-)"
    assert sig_plain.crush_status == "none_flagged"
    assert not any("저작정" in r for r in sig_plain.reasons)


def test_resolve_codes_and_dur_dispense_signals_integration(
    client: TestClient,
) -> None:
    # 아스피린프로텍트정100mg 실제 포장 바코드 1건 조회
    r_pkg = client.get("/api/v1/drugs/200108429/packages")
    assert r_pkg.status_code == 200
    pkgs = r_pkg.json()["data"]["items"]
    kd_sample = next((p["kd_barcode"] for p in pkgs if p.get("kd_barcode")), None)
    assert kd_sample is not None

    # GS1-128 스캔 + 구 보험코드(W20280121 중복) + 서방정 품목코드(200802053) + 미인식 코드 일괄 요청
    raw_batch = (
        f"(01){kd_sample.zfill(14)}(17)281231(10)LOT1\nW20280121\n200802053\nZZ9999999"
    )
    r_res = client.post("/api/v1/drugs/resolve-codes", json={"raw_text": raw_batch})
    assert r_res.status_code == 200
    res_data = r_res.json()["data"]

    assert res_data["resolved_unique_count"] == 2
    assert res_data["duplicate_skipped_count"] == 1
    assert res_data["unresolved"] == ["ZZ9999999"]

    first = res_data["resolved"][0]
    assert first["item_seq"] == "200108429"
    assert first["matched_by"] == "barcode"
    assert first["dispense_signal"]["crush_status"] == "prohibit"
    assert first["dispense_signal"]["split_status"] == "prohibit"

    # 구 보험코드 단독 입력 시 legacy_edi 전환 매칭 확인
    r_leg = client.post("/api/v1/drugs/resolve-codes", json={"codes": ["W20280121"]})
    assert r_leg.status_code == 200
    leg_data = r_leg.json()["data"]
    assert leg_data["resolved_unique_count"] == 1
    assert leg_data["resolved"][0]["item_seq"] == "200108429"
    assert leg_data["resolved"][0]["matched_by"] == "legacy_edi"
    assert leg_data["resolved"][0]["legacy_from_edi"] == "W20280121"

    # 다제 DUR 점검 시 산제(분쇄) 불가 카운트 및 품목별 신호등 반환 확인
    r_dur = client.post(
        "/api/v1/dur/check",
        json={"item_seqs": ["200108429", "200802053"]},
    )
    assert r_dur.status_code == 200
    dur_data = r_dur.json()["data"]
    assert dur_data["summary"]["crush_prohibit_count"] >= 1
    assert all("dispense_signal" in d for d in dur_data["drugs"])

    # 상세 API 및 비교 API 신호등 필드 포함 확인
    r_dtl = client.get("/api/v1/drugs/200108429")
    assert r_dtl.status_code == 200
    assert r_dtl.json()["data"]["dispense_signal"]["crush_status"] == "prohibit"

    r_cmp = client.post(
        "/api/v1/drugs/compare",
        json={"item_seqs": ["200108429", "200802053"]},
    )
    assert r_cmp.status_code == 200
    assert all("dispense_signal" in i for i in r_cmp.json()["data"]["items"])


def test_autocomplete_code_lookup_and_real_split_cases(client: TestClient) -> None:
    # 1) 위쪽 자동완성 검색창에 보험코드(641100270) 입력 시에도 즉시 매칭
    r_ac = client.get("/api/v1/drugs/autocomplete", params={"q": "641100270"})
    assert r_ac.status_code == 200
    ac_items = r_ac.json()["data"]
    assert any(i["item_seq"] == "200108429" for i in ac_items)

    # 2) 실DB '반알만 가능 · 분쇄금기' 지속정(199500442 임듈지속정) 판정 검증
    r_imdur = client.get("/api/v1/drugs/199500442")
    if r_imdur.status_code == 200:
        sig = r_imdur.json()["data"]["dispense_signal"]
        assert sig["split_status"] == "caution"
        assert sig["crush_status"] == "prohibit"

    # 3) 실DB 십자(+) 분할선 품목(202103852 명도파정) 판정 검증
    r_plus = client.get("/api/v1/drugs/202103852")
    if r_plus.status_code == 200:
        sig_p = r_plus.json()["data"]["dispense_signal"]
        assert sig_p["split_status"] == "scored"
        assert sig_p["score_line_label"] == "분할선 (+)"
