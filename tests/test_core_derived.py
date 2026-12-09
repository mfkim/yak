from __future__ import annotations

import pytest
from sqlalchemy import text

from yak.db import get_engine, upsert_records
from yak.etl.link_drug_diseases import sync_drug_disease_links
from yak.etl.parse_mfds_text import sync_parsed_mfds_text


@pytest.fixture(autouse=True)
def cleanup_core_derived_test_rows():
    yield
    with get_engine().begin() as conn:
        conn.execute(
            text("DELETE FROM core.drug_sections WHERE item_seq LIKE '__TEST_C_%'")
        )
        conn.execute(
            text("DELETE FROM core.drug_ingredients WHERE item_seq LIKE '__TEST_C_%'")
        )
        conn.execute(
            text("DELETE FROM core.drug_materials WHERE item_seq LIKE '__TEST_C_%'")
        )
        conn.execute(
            text("DELETE FROM core.drug_disease_links WHERE item_seq LIKE '__TEST_C_%'")
        )
        conn.execute(
            text("DELETE FROM src.mfds_drugs WHERE item_seq LIKE '__TEST_C_%'")
        )
        conn.execute(
            text(
                "DELETE FROM src.hira_disease_master WHERE disease_code LIKE '__TEST_CD%'"
            )
        )
        conn.execute(
            text(
                "DELETE FROM ops.etl_watermarks "
                "WHERE source_name IN ('parse_mfds_text', 'link_drug_diseases')"
            )
        )
        conn.execute(
            text(
                "DELETE FROM ops.etl_run_logs "
                "WHERE source_name IN ('parse_mfds_text', 'link_drug_diseases')"
            )
        )


def test_parse_mfds_text_and_stale_pruning() -> None:
    drug_v1 = {
        "item_seq": "__TEST_C_001",
        "item_name": "테스트파싱정",
        "ee_doc_text": "급성 비인두염 및 편두통 완화",
        "ud_doc_text": "성인 1회 1정 복용",
        "nb_doc_text": (
            "1. 경고\n중증 간장애 환자는 투여에 신중해야 한다.\n"
            "2. 다음 환자에는 투여하지 말 것\n중증 신부전 및 혈액투석 환자"
        ),
        "main_ingr_kor": "[M040353]아세트아미노펜|[M040353]아세트아미노펜",
        "additives_raw": "유당수화물|스테아르산마그네슘",
        "material_raw": (
            "총량 : 1정중|성분명 : 아세트아미노펜|분량 : 500|단위 : 밀리그램|규격 : KP;"
            "총량 : 1정중|성분명 : 카페인무수물|분량 : 50|단위 : 밀리그램|규격 : KP"
        ),
    }
    upsert_records("src", "mfds_drugs", [drug_v1], ["item_seq"])

    stats1 = sync_parsed_mfds_text(item_seqs=["__TEST_C_001"], run_mode="daily")
    assert (
        stats1.inserted == 9
    )  # sections(4: EE,UD,NB1,NB2) + ingr(3: 1 MAIN + 2 ADD) + mat(2)

    with get_engine().connect() as conn:
        renal_cnt = conn.execute(
            text(
                "SELECT COUNT(*) FROM core.drug_sections "
                "WHERE item_seq = '__TEST_C_001' AND has_renal_info"
            )
        ).scalar_one()
        hepatic_cnt = conn.execute(
            text(
                "SELECT COUNT(*) FROM core.drug_sections "
                "WHERE item_seq = '__TEST_C_001' AND has_hepatic_info"
            )
        ).scalar_one()
    assert renal_cnt == 1 and hepatic_cnt == 1

    # 개정 시뮬레이션: NB가 1개 섹션으로 축소되고 첨가제 1종 제거
    drug_v2 = {
        **drug_v1,
        "nb_doc_text": "1. 경고\n일반 주의사항만 존재",
        "additives_raw": "유당수화물",
    }
    upsert_records("src", "mfds_drugs", [drug_v2], ["item_seq"])
    stats2 = sync_parsed_mfds_text(item_seqs=["__TEST_C_001"], run_mode="daily")
    assert stats2.deleted == 2  # NB 섹션 2번 + 제거된 첨가제 1건 정리


def test_link_drug_diseases_and_stale_pruning() -> None:
    upsert_records(
        "src",
        "hira_disease_master",
        [
            {
                "disease_code": "__TEST_CD1",
                "disease_kor_name": "급성 비인두염",
                "synonyms_kor": "감기",
                "alias_count": 1,
                "complete_flag": "Y",
            },
            {
                "disease_code": "__TEST_CD2",
                "disease_kor_name": "편두통",
                "synonyms_kor": None,
                "alias_count": 0,
                "complete_flag": "Y",
            },
        ],
        ["disease_code"],
    )
    upsert_records(
        "src",
        "mfds_drugs",
        [
            {
                "item_seq": "__TEST_C_002",
                "item_name": "테스트상병정",
                "ee_doc_text": "급성 비인두염과 편두통에 의한 통증 완화",
            }
        ],
        ["item_seq"],
    )

    s1 = sync_drug_disease_links(item_seqs=["__TEST_C_002"], run_mode="daily")
    assert s1.inserted >= 2

    # 효능효과에서 편두통 제거 -> 기존 링크 자동 정리 확인
    upsert_records(
        "src",
        "mfds_drugs",
        [
            {
                "item_seq": "__TEST_C_002",
                "item_name": "테스트상병정",
                "ee_doc_text": "급성 비인두염에 의한 발열 완화",
            }
        ],
        ["item_seq"],
    )
    s2 = sync_drug_disease_links(item_seqs=["__TEST_C_002"], run_mode="daily")
    assert s2.deleted >= 1
