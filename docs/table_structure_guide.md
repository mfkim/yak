# yak 데이터베이스 테이블 구조 가이드

> **최종 동기화:** 2026-12-17 09:51:07 KST · PostgreSQL 18 실DB 카탈로그(`pg_catalog` · `pg_depend`) 검증 완료
> **구성 요약:** **4개 스키마(`ops` · `src` · `core` · `gold`)** 아래 **물리 테이블 37개 · Materialized View 5개 · 일반 뷰 28개(보조 5 + 서빙 23) — 총 70개 오브젝트**로 구성됩니다.

---

## 1. 4계층 스키마 역할 분리

| 스키마 | 오브젝트 수 | 구성 내역 | 핵심 역할 |
| --- | --- | --- | --- |
| `ops` | 테이블 2 | `etl_run_logs`, `etl_watermarks` | 배치 실행 감사 로그, 증분 워터마크, WAP 건수 급감 차단 |
| `src` | 테이블 28 | 식약처 21종 + 심평원 5종 + 해외 비독점 2종 | 정식 공공 REST API 원천 보관 (`row_hash` 차등 적재 · Soft Delete · SCD2) |
| `core` | 테이블 7 | 문단(표 HTML 보존)·성분·분량·계층형 대표 상병·모노그래프·안전성서한 브리지 | 비정형 허가원문 구조화 및 다대다 도메인 매핑 (Stale Pruning) |
| `gold` | 총 33개 | 보조 뷰 5 + 마트(MV) 5 + 서빙 뷰 23 | 공정 랭킹(`rank_score`) · 병용금기 · 묶음/특허/재평가/서한/상병 계층 사전 조인 (`yak_api` 읽기 전용 격리) |

---

## 2. 핵심 도메인 연결 설계

1. **기관 간 코드 브리지 (`src.hira_std_code_master`):** 심평원 약가마스터 의약품표준코드 API(최신 UDDI 자동 탐색)를 통해 식약처 `item_seq` · 13자리 표준바코드(`kd_barcode`) · 심평원 9자리 보험코드(`edi_code`) 및 편의점 안전상비의약품 여부(`is_safety_otc`)를 단일 무인 파이프라인으로 연결합니다.
2. **2단계 계층형 KCD 상병 매핑 (`core.drug_disease_links` + `gold.v_disease_master`):** 식약처 허가 효능·효과의 구 의학용어(류마티양 관절염, 골관절염, 월경곤란증 등)는 대표 상병코드로 정밀 복원하되 과잉 전개·임의 점수는 배제하고, 부위별 하위 세부 청구코드(`완전코드`)는 `gold.v_disease_master` 접두사 계층 조회로 실시간 연결합니다.
3. **공정 임상·유통 랭킹 (`mv_drug_master.rank_score`):** 국내 생산실적 편향 없이 정상 허가·급여·대조약·생동성·대체조제·낱알식별·e약은요·표준바코드 등 공식 신호만으로 정렬 우선순위를 산출합니다.
4. **식약처 XML 표(`<table>`) 보존 및 PDF 링크 정규화:** 허가상세 Open API XML 내 표 블록을 `nh3` 화이트리스트로 살균해 `core.drug_sections.content_html`에 보존하고, 구형 PDF 경로를 `/pbp/cmn/pdf/drb/{item_seq}/{DOC}`으로 정규화합니다.

---

## 3. `gold` 계층 실DB 의존성 매트릭스 (`pg_depend` 자동 추출 · 33개 오브젝트)

| 대상 오브젝트 (`gold.*`) | 유형 | 직접 참조 원천 (`pg_depend`) |
| --- | --- | --- |
| `gold.mv_drug_code_packages` | MATVIEW | `gold.v_hira_dgamt_latest`, `gold.v_hira_std_latest_codes` |
| `gold.mv_drug_dur_combo` | MATVIEW | `gold.v_dur_combo_bidirectional`, `src.mfds_drug_main_ingrs`, `src.mfds_drugs` |
| `gold.mv_drug_flags` | MATVIEW | `core.drug_disease_links`, `core.drug_ingredients`, `core.drug_monograph_links`, `core.drug_safety_letter_links`, `core.drug_sections`, `gold.mv_drug_dur_combo`, `src.mfds_drug_bundles`, `src.mfds_drug_domestic_patents`, `src.mfds_drug_patents`, `src.mfds_drug_recalls`, `src.mfds_drug_revaluations`, `src.mfds_drugs`, `src.mfds_safety_letters` |
| `gold.mv_drug_master` | MATVIEW | `gold.v_dur_rules_all`, `gold.v_hira_dgamt_latest`, `gold.v_hira_std_latest_codes`, `src.hira_atc_master`, `src.hira_ingr_master`, `src.mfds_drug_bioeq`, `src.mfds_drug_comp`, `src.mfds_drug_guides`, `src.mfds_drug_idents`, `src.mfds_drug_prmsn_list`, `src.mfds_drugs` |
| `gold.mv_dur_ingr_drugs` | MATVIEW | `gold.mv_drug_dur_combo` |
| `gold.v_disease_master` | VIEW | `src.hira_disease_master` |
| `gold.v_drug_alternatives` | VIEW | `gold.mv_drug_master`, `src.mfds_drug_bundles` |
| `gold.v_drug_bundles` | VIEW | `gold.mv_drug_master`, `src.mfds_drug_bundles` |
| `gold.v_drug_code_packages` | VIEW | `gold.mv_drug_code_packages` |
| `gold.v_drug_detail` | VIEW | `gold.v_drug_master`, `gold.v_hira_dgamt_latest`, `src.mfds_drug_bioeq`, `src.mfds_drug_comp`, `src.mfds_drug_prmsn_list`, `src.mfds_drugs` |
| `gold.v_drug_diseases` | VIEW | `core.drug_disease_links`, `src.hira_disease_master` |
| `gold.v_drug_dur_combo` | VIEW | `gold.mv_drug_dur_combo` |
| `gold.v_drug_dur_combo_drugs` | VIEW | `gold.mv_drug_dur_combo`, `gold.mv_drug_master`, `gold.mv_dur_ingr_drugs` |
| `gold.v_drug_dur_details` | VIEW | `gold.v_dur_rules_all` |
| `gold.v_drug_easy_guide` | VIEW | `src.mfds_drug_guides` |
| `gold.v_drug_ident` | VIEW | `src.mfds_drug_idents` |
| `gold.v_drug_ingredients` | VIEW | `core.drug_ingredients` |
| `gold.v_drug_main_ingrs` | VIEW | `src.mfds_drug_main_ingrs`, `src.mfds_drugs` |
| `gold.v_drug_master` | VIEW | `gold.mv_drug_flags`, `gold.mv_drug_master` |
| `gold.v_drug_materials` | VIEW | `core.drug_materials` |
| `gold.v_drug_monographs` | VIEW | `core.drug_monograph_links`, `core.ingr_monograph_summaries`, `src.ext_ingr_monographs` |
| `gold.v_drug_organ_dosing` | VIEW | `core.drug_sections` |
| `gold.v_drug_patents` | VIEW | `src.mfds_drug_domestic_patents`, `src.mfds_drug_patents` |
| `gold.v_drug_price_history` | VIEW | `src.hira_dgamt`, `src.hira_std_code_master`, `src.mfds_drugs` |
| `gold.v_drug_recalls` | VIEW | `src.mfds_drug_recalls` |
| `gold.v_drug_revaluations` | VIEW | `src.mfds_drug_revaluations` |
| `gold.v_drug_safety_letters` | VIEW | `core.drug_safety_letter_links`, `src.mfds_safety_letters` |
| `gold.v_drug_sections` | VIEW | `core.drug_sections` |
| `gold.v_dur_combo_bidirectional` | VIEW | `src.mfds_dur_ingr_combo` |
| `gold.v_dur_rules_all` | VIEW | `src.mfds_dur_age`, `src.mfds_dur_dosage`, `src.mfds_dur_duration`, `src.mfds_dur_efficacy_dup`, `src.mfds_dur_elderly`, `src.mfds_dur_pregnancy`, `src.mfds_dur_split` |
| `gold.v_hira_dgamt_latest` | VIEW | `src.hira_dgamt` |
| `gold.v_hira_std_latest_codes` | VIEW | `src.hira_std_code_master` |
| `gold.v_safety_letters` | VIEW | `src.mfds_safety_letters` |
