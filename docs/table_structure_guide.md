# yak 데이터베이스 테이블 구조 완벽 가이드

> **최종 동기화:** 2026-12-15 22:46:00 KST · PostgreSQL 18 실DB 카탈로그(`pg_catalog` · `pg_depend`) 검증 완료
> **한 줄 요약:** **4개 스키마(`ops` · `src` · `core` · `gold`)** 아래 **물리 테이블 31개 · Materialized View 5개 · 일반 뷰 22개(보조 4 + 서빙 18) — 총 58개 오브젝트**로 구성됩니다.

---

## 1. 전체 4계층 아키텍처 요약

| 스키마 | 오브젝트 수 | 공통 감사 컬럼 | 핵심 역할 |
| --- | --- | --- | --- |
| `ops` | 테이블 2 | `started_at`, `finished_at`, `updated_at` | 배치 실행 이력, 증분 워터마크, WAP 급감 가드 |
| `src` | 테이블 23 | `row_hash`, `first_seen_at`, `updated_at`, `is_deleted`, `deleted_at` | 정식 공공데이터 정형 보관 (`row_hash` Zero-WAL 차등 적재) |
| `core` | 테이블 6 | `row_hash`, `loaded_at`, `updated_at` | 식약처 XML 원문(표 HTML 보존) 문단·성분·분량 분해 및 KCD 상병·FDA 모노그래프 연결 |
| `gold` | 보조 4 + 마트 5 + 서빙 18 | 스냅샷 뷰/마트 | 공정 임상·유통 랭킹(`rank_score`) 및 병용금기 사전 조인 후 FastAPI(`yak_api`) 읽기 전용 서빙 |

---

## 2. 핵심 설계 포인트

1. **5대 조인 키:** `item_seq`(식약처 허브) ↔ `kpis_standard_codes`(`kd_barcode` · `edi_code` 브리지) ↔ `edi_code`(심평원 약가·ATC) ↔ `ingr_code`/`[Mxxxxxx]`/`Dxxxxxx`(대체약 및 병용금기 역매핑) ↔ `disease_code`/`monograph_key`.
2. **공정 임상·유통 랭킹 (`rank_score`):** 국내 생산실적 편향 없이 정상 허가·급여·대조약·생동성·대체조제·낱알식별·e약은요·표준바코드 보유 신호로 국산 제네릭과 수입 오리지널 의약품을 공정하게 정렬합니다.
3. **식약처 공식 XML 표(`<table>`) 보존 및 PDF URL 정규화:** 허가상세 XML 내 `<PARAGRAPH tagName="table">`을 `nh3`로 살균해 `core.drug_sections.content_html`에 보존하고, 구형 대문자 다운로드 URL(`/PBP/CMN/PDFDOWNLOAD/...`)을 현행 `/pbp/cmn/pdf/drb/{item_seq}/{EE|UD|NB}`로 정규화합니다.

---

## 3. `gold` 계층 실DB 의존성 매트릭스 (`pg_depend` 자동 추출 · 27개 오브젝트)

| 대상 오브젝트 (`gold.*`) | 유형 | 직접 참조 원천 (`pg_depend`) |
| --- | --- | --- |
| `gold.mv_drug_code_packages` | MATVIEW | `gold.v_hira_dgamt_latest`, `gold.v_kpis_latest_codes` |
| `gold.mv_drug_dur_combo` | MATVIEW | `gold.v_dur_combo_bidirectional`, `src.mfds_drug_main_ingrs`, `src.mfds_drugs` |
| `gold.mv_drug_flags` | MATVIEW | `core.drug_disease_links`, `core.drug_ingredients`, `core.drug_monograph_links`, `core.drug_sections`, `gold.mv_drug_dur_combo`, `src.mfds_drug_recalls`, `src.mfds_drugs` |
| `gold.mv_drug_master` | MATVIEW | `gold.v_dur_rules_all`, `gold.v_hira_dgamt_latest`, `src.hira_atc_master`, `src.hira_ingr_master`, `src.kpis_standard_codes`, `src.mfds_drug_bioeq`, `src.mfds_drug_comp`, `src.mfds_drug_guides`, `src.mfds_drug_idents`, `src.mfds_drug_prmsn_list`, `src.mfds_drugs` |
| `gold.mv_dur_ingr_drugs` | MATVIEW | `gold.mv_drug_dur_combo` |
| `gold.v_drug_alternatives` | VIEW | `gold.mv_drug_master` |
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
| `gold.v_drug_price_history` | VIEW | `src.hira_dgamt`, `src.kpis_standard_codes` |
| `gold.v_drug_recalls` | VIEW | `src.mfds_drug_recalls` |
| `gold.v_drug_sections` | VIEW | `core.drug_sections` |
| `gold.v_dur_combo_bidirectional` | VIEW | `src.mfds_dur_ingr_combo` |
| `gold.v_dur_rules_all` | VIEW | `src.mfds_dur_age`, `src.mfds_dur_dosage`, `src.mfds_dur_duration`, `src.mfds_dur_efficacy_dup`, `src.mfds_dur_elderly`, `src.mfds_dur_pregnancy`, `src.mfds_dur_split` |
| `gold.v_hira_dgamt_latest` | VIEW | `src.hira_dgamt` |
| `gold.v_kpis_latest_codes` | VIEW | `src.kpis_standard_codes` |
