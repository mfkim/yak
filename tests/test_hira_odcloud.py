from __future__ import annotations

import datetime

import pytest
from sqlalchemy import text

from yak.db import get_engine, upsert_records
from yak.etl.hira_odcloud import (
    transform_atc_row,
    transform_disease_rows,
    transform_std_code_row,
)


@pytest.fixture(autouse=True)
def cleanup_odcloud_rows():
    yield
    with get_engine().begin() as conn:
        conn.execute(
            text("DELETE FROM src.hira_atc_master WHERE atc_code LIKE '__TEST%'")
        )
        conn.execute(
            text(
                "DELETE FROM src.hira_disease_master WHERE disease_code LIKE '__TEST_D%'"
            )
        )
        conn.execute(
            text(
                "DELETE FROM src.hira_std_code_master WHERE item_seq LIKE '__TEST_K_%'"
            )
        )


def test_hira_atc_and_disease_transform_and_upsert() -> None:
    atc = transform_atc_row(
        {
            "식약분류": "114",
            "주성분코드": "101301ATB",
            "제품코드": 998,
            "제품명": "테스트정",
            "업체명": "테스트제약",
            "ATC코드": "__TEST1",
            "ATC코드 명칭": "paracetamol",
        }
    )
    assert atc is not None
    assert atc["edi_code"] == "000000998"
    assert (
        upsert_records(
            "src", "hira_atc_master", [atc], ["edi_code", "atc_code"]
        ).inserted
        == 1
    )

    diseases = transform_disease_rows(
        [
            {
                "상병기호": "__TEST_D01",
                "한글명": "급성 비인두염",
                "영문명": "Acute nasopharyngitis",
                "완전코드구분": "Y",
                "주상병사용구분": "Y",
                "성별구분": None,
                "하한연령": None,
                "상한연령": None,
                "양한방구분": "양방",
                "법정감염병구분": None,
            },
            {
                "상병기호": "__TEST_D01",
                "한글명": "감기",
                "영문명": "Common cold",
                "완전코드구분": "Y",
                "주상병사용구분": "Y",
                "성별구분": "공통",
                "하한연령": None,
                "상한연령": None,
                "양한방구분": "양방",
                "법정감염병구분": None,
            },
        ]
    )
    assert len(diseases) == 1
    assert diseases[0]["synonyms_kor"] == "감기"
    assert (
        upsert_records(
            "src", "hira_disease_master", diseases, ["disease_code"]
        ).inserted
        == 1
    )


def test_hira_std_code_transform_safety_otc_and_upsert() -> None:
    rec = transform_std_code_row(
        {
            "표준코드": 8809999999993,
            "대표코드": 8809999999993,
            "품목기준코드": "__TEST_K_003",
            "한글상품명": "타이레놀무인API표준정",
            "업체명": "테스트제약",
            "약품규격": "500mg",
            "제품총수량": 8,
            "제형구분": "정제",
            "포장형태": "PTP",
            "전문일반구분": "일반의약품",
            "특수관리약품구분": "해당사항없음",
            "일반명코드(성분명코드)": "101301ATB",
            "국제표준코드(ATC코드)": "n02be01",
            "품목허가일자": "2026-12-01",
            "취소일자": None,
            "양도양수적용(공고)일자": None,
            "양도양수종료일자": None,
            "일련번호생략여부": "Y",
            "일련번호생략사유": "일반의약품",
            "의약품판독장비구분": "바코드",
            "제품코드(개정후)": None,
            "비고": "일반(안전상비)의약품",
        }
    )
    assert rec is not None
    assert rec["kd_barcode"] == "8809999999993"
    assert rec["edi_code"] == "999999999"
    assert rec["atc_code"] == "N02BE01"
    assert rec["is_safety_otc"] is True
    assert rec["is_special_drug"] is False
    assert rec["permit_date"] == datetime.date(2026, 12, 1)
    assert (
        upsert_records("src", "hira_std_code_master", [rec], ["kd_barcode"]).inserted
        == 1
    )
