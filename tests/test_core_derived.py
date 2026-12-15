from __future__ import annotations

import pytest
from sqlalchemy import text

from yak.db import get_engine, upsert_records
from yak.etl.link_drug_diseases import (
    build_disease_trie,
    match_diseases_in_text,
    sync_drug_disease_links,
)
from yak.etl.parse_mfds_text import sync_parsed_mfds_text


@pytest.fixture(autouse=True)
def cleanup_core_derived_test_rows():
    with get_engine().connect() as conn:
        max_run_id = conn.execute(
            text("SELECT COALESCE(MAX(run_id), 0) FROM ops.etl_run_logs")
        ).scalar_one()
        prev_wms = [
            dict(r)
            for r in conn.execute(
                text(
                    "SELECT source_name, schema_name, last_watermark, last_run_id, "
                    "       last_api_total, last_success_at "
                    "FROM ops.etl_watermarks "
                    "WHERE source_name IN ('parse_mfds_text', 'link_drug_diseases')"
                )
            )
            .mappings()
            .all()
        ]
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
                "WHERE source_name IN ('parse_mfds_text', 'link_drug_diseases') "
                "  AND last_run_id > :mid"
            ),
            {"mid": max_run_id},
        )
        for wm in prev_wms:
            conn.execute(
                text(
                    "INSERT INTO ops.etl_watermarks "
                    "  (source_name, schema_name, last_watermark, last_run_id, last_api_total, last_success_at) "
                    "VALUES (:source_name, :schema_name, :last_watermark, :last_run_id, :last_api_total, :last_success_at) "
                    "ON CONFLICT (source_name) DO UPDATE SET "
                    "  last_watermark = EXCLUDED.last_watermark, "
                    "  last_run_id = EXCLUDED.last_run_id, "
                    "  last_api_total = EXCLUDED.last_api_total, "
                    "  last_success_at = EXCLUDED.last_success_at"
                ),
                wm,
            )
        conn.execute(
            text("DELETE FROM ops.etl_run_logs WHERE run_id > :mid"),
            {"mid": max_run_id},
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
    assert stats1.inserted == 9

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

    drug_v2 = {
        **drug_v1,
        "nb_doc_text": "1. 경고\n일반 주의사항만 존재",
        "additives_raw": "유당수화물",
    }
    upsert_records("src", "mfds_drugs", [drug_v2], ["item_seq"])
    stats2 = sync_parsed_mfds_text(item_seqs=["__TEST_C_001"], run_mode="daily")
    assert stats2.deleted == 2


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


def test_link_drug_diseases_blocks_generic_ulcer_and_pathogen_false_positives() -> None:
    trie = build_disease_trie(
        [
            {
                "disease_code": "K25",
                "disease_kor_name": "위궤양",
                "synonyms_kor": None,
                "complete_flag": "Y",
            },
            {
                "disease_code": "K26",
                "disease_kor_name": "십이지장궤양",
                "synonyms_kor": None,
                "complete_flag": "Y",
            },
            {
                "disease_code": "H160",
                "disease_kor_name": "각막궤양",
                "synonyms_kor": "궤양 NOS | 중심각막궤양",
                "complete_flag": "Y",
            },
            {
                "disease_code": "I830",
                "disease_kor_name": "궤양을 동반한 하지의 정맥류",
                "synonyms_kor": "궤양, 또는 궤양성으로 명시된 I83.9에서의 모든 병태",
                "complete_flag": "Y",
            },
            {
                "disease_code": "J101",
                "disease_kor_name": "계절성 인플루엔자바이러스가 확인된, 기타 호흡기 증상을 동반한 인플루엔자",
                "synonyms_kor": "계절성 인플루엔자바이러스가 확인된, 인플루엔자",
                "complete_flag": "Y",
            },
            {
                "disease_code": "J111",
                "disease_kor_name": "바이러스가 확인되지 않은, 기타 호흡기증상을 동반한 인플루엔자",
                "synonyms_kor": "인플루엔자 NOS",
                "complete_flag": "Y",
            },
            {
                "disease_code": "J189",
                "disease_kor_name": "상세불명의 폐렴",
                "synonyms_kor": None,
                "complete_flag": "Y",
            },
            {
                "disease_code": "P236",
                "disease_kor_name": "기타 세균병원체로 인한 선천폐렴",
                "synonyms_kor": "인플루엔자균 | 폐렴간균",
                "complete_flag": "Y",
            },
        ]
    )

    # 1) 라베탄정: 위궤양·십이지장궤양만 매칭, 각막궤양(H160)·하지정맥류(I830) 차단
    ulcer_codes = {
        r["disease_code"]
        for r in match_diseases_in_text(
            "__UNIT_1", "위궤양, 십이지장궤양 및 소화성 궤양의 치료", trie
        )
    }
    assert ulcer_codes == {"K25", "K26"}

    # 2) 항생제 점안액: 유효균종(폐렴구균·인플루엔자균·헤모필루스·파라인플루엔자) 오매칭 차단
    abx_codes = {
        r["disease_code"]
        for r in match_diseases_in_text(
            "__UNIT_2",
            "유효균종: 폐렴구균, 폐렴간균, 인플루엔자균, 인플루엔자 간균, "
            "헤모필루스 인플루엔자, 파라인플루엔자 / 적응증: 각막궤양",
            trie,
        )
    }
    assert abx_codes == {"H160"}

    # 3) 실제 독감·폐렴 적응증은 정상 매칭 유지
    flu_codes = {
        r["disease_code"]
        for r in match_diseases_in_text(
            "__UNIT_3",
            "계절성 인플루엔자 A형 감염증 및 지역사회 획득 폐렴의 치료",
            trie,
        )
    }
    assert {"J101", "J111", "J189"} <= flu_codes


def test_link_drug_diseases_blocks_comma_modifiers_and_matches_dyslipidemia() -> None:
    trie = build_disease_trie(
        [
            {
                "disease_code": "E002",
                "disease_kor_name": "선천성 요오드결핍증후군, 혼합형",
                "synonyms_kor": None,
                "complete_flag": "Y",
            },
            {
                "disease_code": "F252",
                "disease_kor_name": "조현정동장애, 혼합형",
                "synonyms_kor": None,
                "complete_flag": "Y",
            },
            {
                "disease_code": "A319",
                "disease_kor_name": "상세불명의 마이코박테리아감염",
                "synonyms_kor": "비정형마이코박테륨증, 가족형, X연관",
                "complete_flag": "Y",
            },
            {
                "disease_code": "N951",
                "disease_kor_name": "폐경 및 여성의 갱년기 상태",
                "synonyms_kor": "폐경과 관련된, 홍조, 불면, 두통, 집중력 부족 등과 같은 증상",
                "complete_flag": "Y",
            },
            {
                "disease_code": "L6382",
                "disease_kor_name": "기타 원형 탈모증, 중증의",
                "synonyms_kor": None,
                "complete_flag": "Y",
            },
            {
                "disease_code": "T120",
                "disease_kor_name": "다리의 상세불명 부위의 골절, 폐쇄성",
                "synonyms_kor": None,
                "complete_flag": "Y",
            },
            {
                "disease_code": "E780",
                "disease_kor_name": "순수 고콜레스테롤혈증",
                "synonyms_kor": None,
                "complete_flag": "N",
            },
            {
                "disease_code": "E7800",
                "disease_kor_name": "가족성 고콜레스테롤혈증",
                "synonyms_kor": None,
                "complete_flag": "Y",
            },
            {
                "disease_code": "E782",
                "disease_kor_name": "혼합성 고지질혈증",
                "synonyms_kor": None,
                "complete_flag": "Y",
            },
            {
                "disease_code": "E785",
                "disease_kor_name": "상세불명의 고지질혈증",
                "synonyms_kor": None,
                "complete_flag": "Y",
            },
            {
                "disease_code": "I64",
                "disease_kor_name": "출혈 또는 경색증으로 명시되지 않은 뇌졸중",
                "synonyms_kor": "뇌혈관사고 NOS",
                "complete_flag": "Y",
            },
        ]
    )

    lipitor_ee = (
        "1. 심근경색증 및 뇌졸중에 대한 위험성 감소. "
        "2. 고지혈증: 원발성 고콜레스테롤혈증(이형접합 가족형 및 비가족형) 및 "
        "혼합형 이상지질혈증, 동형접합 가족형 고콜레스테롤혈증, 중증의 만성 폐쇄성 폐질환 및 두통"
    )
    matched = {
        r["disease_code"]
        for r in match_diseases_in_text("__UNIT_LIPITOR", lipitor_ee, trie)
    }
    assert {"E780", "E7800", "E782", "E785", "I64"} <= matched
    assert matched.isdisjoint({"E002", "F252", "A319", "N951", "L6382", "T120"})


def test_mfds_xml_table_sanitization_and_compound_disease_guards() -> None:
    from yak.utils import clean_mfds_xml

    raw_xml = (
        '<DOC><SECTION title="1. 경고">'
        '<PARAGRAPH tagName="p"><![CDATA[표 1. 연령대별 위험도]]></PARAGRAPH>'
        '<PARAGRAPH tagName="table"><![CDATA[<tbody>'
        "<tr><td><p>연령대</p></td><td><p>비고<script>alert(1)</script></p></td></tr>"
        "<tr><td><p>&lt;18</p></td><td><p>신장애(CrCl &lt; 30) 주의</p></td></tr>"
        "</tbody>]]></PARAGRAPH>"
        "</SECTION></DOC>"
    )
    cleaned_doc = clean_mfds_xml(raw_xml)
    assert cleaned_doc is not None
    assert "<table><tbody>" in cleaned_doc
    assert "<script>" not in cleaned_doc and "alert(1)" not in cleaned_doc

    upsert_records(
        "src",
        "mfds_drugs",
        [
            {
                "item_seq": "__TEST_C_003",
                "item_name": "테스트표보존정",
                "nb_doc_text": cleaned_doc,
            }
        ],
        ["item_seq"],
    )
    sync_parsed_mfds_text(item_seqs=["__TEST_C_003"], run_mode="daily")
    with get_engine().connect() as conn:
        sec = (
            conn.execute(
                text(
                    "SELECT content, content_html, has_renal_info "
                    "FROM gold.v_drug_sections WHERE item_seq = '__TEST_C_003'"
                )
            )
            .mappings()
            .one()
        )
        organ = (
            conn.execute(
                text(
                    "SELECT renal_snippet FROM gold.v_drug_organ_dosing "
                    "WHERE item_seq = '__TEST_C_003'"
                )
            )
            .mappings()
            .one()
        )
    assert sec["content_html"] is not None and "<table>" in sec["content_html"]
    assert "연령대 | 비고" in sec["content"]
    assert sec["has_renal_info"] is True and "CrCl < 30" in organ["renal_snippet"]

    trie = build_disease_trie(
        [
            {
                "disease_code": "E66",
                "disease_kor_name": "비만",
                "synonyms_kor": None,
                "complete_flag": "Y",
            },
            {
                "disease_code": "R60",
                "disease_kor_name": "수종",
                "synonyms_kor": None,
                "complete_flag": "Y",
            },
            {
                "disease_code": "B00",
                "disease_kor_name": "포진",
                "synonyms_kor": None,
                "complete_flag": "Y",
            },
            {
                "disease_code": "A16",
                "disease_kor_name": "결핵",
                "synonyms_kor": None,
                "complete_flag": "Y",
            },
            {
                "disease_code": "E780",
                "disease_kor_name": "순수 고콜레스테롤혈증",
                "synonyms_kor": None,
                "complete_flag": "Y",
            },
            {
                "disease_code": "E7800",
                "disease_kor_name": "가족성 고콜레스테롤혈증",
                "synonyms_kor": None,
                "complete_flag": "Y",
            },
            {
                "disease_code": "J30",
                "disease_kor_name": "비염",
                "synonyms_kor": None,
                "complete_flag": "Y",
            },
        ]
    )
    fp_codes = {
        r["disease_code"]
        for r in match_diseases_in_text(
            "__UNIT_BOUNDARY",
            "비만세포 안정화, 비만성 간질성 변화, 다발성 골수종, 세포진 검사, "
            "비결핵 항산균 및 항결핵제 병용, 비가족형 고콜레스테롤혈증, 알레르기비염",
            trie,
        )
    }
    assert fp_codes == {"E780", "J30"}
