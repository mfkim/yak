from __future__ import annotations

import datetime
from pathlib import Path

import pytest
from sqlalchemy import text

from yak.db import get_engine, upsert_records
from yak.etl.hira_odcloud import transform_atc_row, transform_disease_rows
from yak.etl.kpis_std import iter_kpis_csv_records


@pytest.fixture(autouse=True)
def cleanup_odcloud_kpis_rows():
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
            text("DELETE FROM src.kpis_standard_codes WHERE item_seq LIKE '__TEST_K_%'")
        )


def test_hira_atc_and_disease_transform_and_upsert() -> None:
    atc = transform_atc_row(
        {
            "식약분류": "114",
            "주성분코드": "101301ATB",
            "제품코드": 998,  # odcloud 정수 앞자리 0 탈락 시뮬레이션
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

    with get_engine().connect() as conn:
        lvl4 = conn.execute(
            text("SELECT atc_lvl4 FROM src.hira_atc_master WHERE atc_code = '__TEST1'")
        ).scalar_one()
    assert lvl4 == "__TES"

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
    d0 = diseases[0]
    assert d0["disease_kor_name"] == "급성 비인두염"
    assert d0["synonyms_kor"] == "감기"
    assert d0["synonyms_eng"] == "Common cold"
    assert d0["alias_count"] == 1
    assert d0["sex_type"] == "공통"
    assert (
        upsert_records(
            "src", "hira_disease_master", diseases, ["disease_code"]
        ).inserted
        == 1
    )

    with get_engine().connect() as conn:
        cat3 = conn.execute(
            text(
                "SELECT disease_cat3 FROM src.hira_disease_master WHERE disease_code = '__TEST_D01'"
            )
        ).scalar_one()
    assert cat3 == "__T"


def test_kpis_csv_streaming_and_upsert(tmp_path: Path) -> None:
    header = (
        "표준코드,표준코드명칭,적용개시일자,적용종료일자,양도개시일자,양도종료일자,"
        "포장내제품총수량,상한가,급여/비급여구분,안전상비의약품여부,일반/전문구분,"
        "퇴장방지/저가/방사선여부,품목기준코드,식약처취소일자,일련번호제외여부코드,"
        "일련번호제외사유코드,의약품판독장비구분코드\r\n"
    )
    title_csv = tmp_path / "StdCdListTitle.csv"
    title_csv.write_bytes(header.encode("cp949"))

    row1 = "8809999999991,테스트표준정 500mg,20261201,99991231,,,10,1200,0,N,2,N,__TEST_K_001,,,,\r\n"
    row_dup = "8809999999991,중복무시행,20261201,99991231,,,10,9999,0,N,2,N,__TEST_K_001,,,,\r\n"
    data_csv = tmp_path / "StdCdList.csv"
    data_csv.write_text(header + row1 + row_dup, encoding="utf-8-sig")

    records = list(iter_kpis_csv_records(data_csv, title_csv))
    assert len(records) == 1
    rec = records[0]
    assert rec["edi_code"] == "999999999"
    assert rec["apply_start_date"] == datetime.date(2026, 12, 1)
    assert rec["apply_end_date"] == datetime.date(9999, 12, 31)
    assert rec["pack_total_qty"] == 10
    assert rec["max_price"] == 1200
    assert rec["is_safety_otc"] is False
    assert (
        upsert_records(
            "src", "kpis_standard_codes", records, ["kd_barcode", "apply_start_date"]
        ).inserted
        == 1
    )


def test_kpis_cp949_data_csv_autodetect(tmp_path: Path) -> None:
    header = (
        "표준코드,표준코드명칭,적용개시일자,적용종료일자,양도개시일자,양도종료일자,"
        "포장내제품총수량,상한가,급여/비급여구분,안전상비의약품여부,일반/전문구분,"
        "퇴장방지/저가/방사선여부,품목기준코드,식약처취소일자,일련번호제외여부코드,"
        "일련번호제외사유코드,의약품판독장비구분코드\r\n"
    )
    title_csv = tmp_path / "StdCdListTitle.csv"
    title_csv.write_bytes(header.encode("cp949"))

    row_cp949 = "8809999999992,한글CP949표준정,20261201,99991231,,,30,850,0,Y,1,N,__TEST_K_002,,,,\r\n"
    data_csv = tmp_path / "StdCdList.csv"
    data_csv.write_bytes((header + row_cp949).encode("cp949"))

    recs = list(iter_kpis_csv_records(data_csv, title_csv))
    assert len(recs) == 1
    assert recs[0]["std_name"] == "한글CP949표준정"
    assert recs[0]["is_safety_otc"] is True
