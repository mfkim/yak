from __future__ import annotations

import pytest
from sqlalchemy import text

from yak.db import get_engine, upsert_records

_TEST_KEY_PREFIX = "deadbeef0000000000000000000000"


def _test_key(idx: int) -> str:
    return f"{_TEST_KEY_PREFIX}{idx:02d}"


def _refresh_combo_mvs() -> None:
    with get_engine().begin() as conn:
        conn.execute(text("REFRESH MATERIALIZED VIEW gold.mv_drug_dur_combo"))
        conn.execute(text("REFRESH MATERIALIZED VIEW gold.mv_dur_ingr_drugs"))


@pytest.fixture(autouse=True)
def cleanup_dur_combo_test_rows():
    yield
    with get_engine().begin() as conn:
        conn.execute(
            text("DELETE FROM src.mfds_dur_ingr_combo WHERE combo_key LIKE :pfx"),
            {"pfx": f"{_TEST_KEY_PREFIX}%"},
        )
        conn.execute(
            text("DELETE FROM src.mfds_drugs WHERE item_seq LIKE '__TEST_DUR_%'")
        )
    _refresh_combo_mvs()


def test_dur_combo_prevents_compound_origin_cross_contamination() -> None:
    # 합성 성분코드(D999*) · 원료코드(M999*)로 실데이터와 완전 격리
    # D999001: 심바스타틴(M999001), D999002: 메트포르민(M999002), D999003: 로수바스타틴(M999003)
    # D999004: 에제티미브(M999004, 복합 전용), M999005: 엠파글리플로진, M999006: 피타바스타틴
    # D999091: 이트라코나졸(M999091), D999092: 이오딕사놀(M999092), D999093: 푸시딘산(M999093)
    combo_rows = [
        {
            "combo_key": _test_key(1),
            "ingr_code": "D999001",
            "ingr_kor_name": "심바스타틴",
            "ingr_eng_name": "Simvastatin",
            "mix_type": "단일",
            "mix_ingr": "",
            "origin_raw": "[M999001]심바스타틴",
            "mixture_ingr_code": "D999091",
            "mixture_ingr_kor_name": "이트라코나졸",
            "mixture_ingr_eng_name": "Itraconazole",
            "mixture_mix_type": "단일",
            "mixture_mix_ingr": "",
            "mixture_origin_raw": "[M999091]이트라코나졸",
            "prohibit_content": "횡문근융해증",
            "status_name": "정상",
        },
        {
            "combo_key": _test_key(2),
            "ingr_code": "D999002",
            "ingr_kor_name": "메트포르민",
            "ingr_eng_name": "Metformin",
            "mix_type": "단일",
            "mix_ingr": "",
            "origin_raw": "[M999002]메트포르민",
            "mixture_ingr_code": "D999092",
            "mixture_ingr_kor_name": "이오딕사놀",
            "mixture_ingr_eng_name": "Iodixanol",
            "mixture_mix_type": "단일",
            "mixture_mix_ingr": "",
            "mixture_origin_raw": "[M999092]이오딕사놀",
            "prohibit_content": "유산산증",
            "status_name": "정상",
        },
        {
            "combo_key": _test_key(3),
            "ingr_code": "D999003",
            "ingr_kor_name": "로수바스타틴",
            "ingr_eng_name": "Rosuvastatin",
            "mix_type": "단일",
            "mix_ingr": "",
            "origin_raw": "[M999003]로수바스타틴",
            "mixture_ingr_code": "D999093",
            "mixture_ingr_kor_name": "푸시딘산",
            "mixture_ingr_eng_name": "Fusidic Acid",
            "mixture_mix_type": "단일",
            "mixture_mix_ingr": "",
            "mixture_origin_raw": "[M999093]푸시딘산",
            "prohibit_content": "근육병증",
            "status_name": "정상",
        },
        # 복합 규칙 1: 메트포르민 + 엠파글리플로진 (origin_raw에 엠파글리플로진 M코드 혼재)
        {
            "combo_key": _test_key(4),
            "ingr_code": "D999002",
            "ingr_kor_name": "메트포르민",
            "ingr_eng_name": "Metformin",
            "mix_type": "복합",
            "mix_ingr": "[D999005]Empagliflozin(엠파글리플로진)",
            "origin_raw": "[M999002]메트포르민/[M999005]엠파글리플로진",
            "mixture_ingr_code": "D999092",
            "mixture_ingr_kor_name": "이오딕사놀",
            "mixture_ingr_eng_name": "Iodixanol",
            "mixture_mix_type": "단일",
            "mixture_mix_ingr": "",
            "mixture_origin_raw": "[M999092]이오딕사놀",
            "prohibit_content": "유산산증",
            "status_name": "정상",
        },
        # 복합 규칙 2: 에제티미브(복합 전용) + 심바스타틴 -> 이트라코나졸
        {
            "combo_key": _test_key(5),
            "ingr_code": "D999004",
            "ingr_kor_name": "에제티미브",
            "ingr_eng_name": "Ezetimibe",
            "mix_type": "복합",
            "mix_ingr": "[D999001]Simvastatin(심바스타틴)",
            "origin_raw": "[M999004]에제티미브/[M999001]심바스타틴",
            "mixture_ingr_code": "D999091",
            "mixture_ingr_kor_name": "이트라코나졸",
            "mixture_ingr_eng_name": "Itraconazole",
            "mixture_mix_type": "단일",
            "mixture_mix_ingr": "",
            "mixture_origin_raw": "[M999091]이트라코나졸",
            "prohibit_content": "횡문근융해증",
            "status_name": "정상",
        },
        # 복합 규칙 3: 심바스타틴 + 에제티미브 (origin_raw에 에제티미브 M코드 혼재)
        {
            "combo_key": _test_key(6),
            "ingr_code": "D999001",
            "ingr_kor_name": "심바스타틴",
            "ingr_eng_name": "Simvastatin",
            "mix_type": "복합",
            "mix_ingr": "[D999004]Ezetimibe(에제티미브)",
            "origin_raw": "[M999001]심바스타틴/[M999004]에제티미브",
            "mixture_ingr_code": "D999091",
            "mixture_ingr_kor_name": "이트라코나졸",
            "mixture_ingr_eng_name": "Itraconazole",
            "mixture_mix_type": "단일",
            "mixture_mix_ingr": "",
            "mixture_origin_raw": "[M999091]이트라코나졸",
            "prohibit_content": "횡문근융해증",
            "status_name": "정상",
        },
    ]

    drug_rows = [
        {
            "item_seq": "__TEST_DUR_EMPA",
            "item_name": "테스트엠파론정",
            "main_ingr_kor": "[M999005]엠파글리플로진",
        },
        {
            "item_seq": "__TEST_DUR_EROZET",
            "item_name": "테스트에로젯정",
            "main_ingr_kor": "[M999006]피타바스타틴|[M999004]에제티미브",
        },
        {
            "item_seq": "__TEST_DUR_VYTORIN",
            "item_name": "테스트바이토린정",
            "main_ingr_kor": "[M999001]심바스타틴|[M999004]에제티미브",
        },
        {
            "item_seq": "__TEST_DUR_DUOWELL",
            "item_name": "테스트듀오웰에이정",
            "main_ingr_kor": "[M999007]텔미사르탄|[M999008]암로디핀|[M999003]로수바스타틴",
        },
    ]

    upsert_records("src", "mfds_dur_ingr_combo", combo_rows, ["combo_key"])
    upsert_records("src", "mfds_drugs", drug_rows, ["item_seq"])
    _refresh_combo_mvs()

    with get_engine().connect() as conn:
        rows = conn.execute(
            text(
                "SELECT item_seq, base_ingr_code, target_ingr_code "
                "FROM gold.mv_drug_dur_combo "
                "WHERE item_seq LIKE '__TEST_DUR_%'"
            )
        ).all()

    by_drug: dict[str, set[tuple[str, str]]] = {}
    for seq, base_code, target_code in rows:
        by_drug.setdefault(seq, set()).add((base_code, target_code))

    # 1) 엠파글리플로진 단일제 -> 메트포르민 오매핑 0건
    assert by_drug.get("__TEST_DUR_EMPA", set()) == set()
    # 2) 피타바스타틴+에제티미브 -> 심바스타틴 및 에제티미브+심바스타틴 규칙 오매핑 0건
    assert by_drug.get("__TEST_DUR_EROZET", set()) == set()
    # 3) 심바스타틴+에제티미브 실제 복합제 -> 심바스타틴 & 에제티미브 복합 규칙 모두 정상 매칭
    assert by_drug.get("__TEST_DUR_VYTORIN") == {
        ("D999001", "D999091"),
        ("D999004", "D999091"),
    }
    # 4) 텔미사르탄+암로디핀+로수바스타틴 -> 로수바스타틴 단일 규칙만 매칭
    assert by_drug.get("__TEST_DUR_DUOWELL") == {("D999003", "D999093")}
