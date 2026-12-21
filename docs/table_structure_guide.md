# yak 데이터베이스 테이블 구조 가이드

<!-- SYNC:META:START -->
> **최종 동기화:** 2026-12-21 12:06:48 KST · PostgreSQL 18 실DB 카탈로그(`pg_catalog` · `pg_depend`) 검증 완료
> **구성 요약:** **4개 스키마(`ops` 2 · `src` 32 · `core` 8 · `gold` 36) — 총 78개 오브젝트(물리 테이블 42 + Materialized View 5 + 일반 뷰 31)**
<!-- SYNC:META:END -->

## 1. 4계층 아키텍처 및 핵심 설계 원칙

| 계층 | 역할 | 적재·갱신 정책 |
| --- | --- | --- |
| `ops` | ETL 실행 감사(`etl_run_logs`), 워터마크·WAP 기준(`etl_watermarks`) | 파이프라인 자동 기록 |
| `src` | 식약처·심평원·해외(RxNorm/openFDA) 원천 1:1 정형 저장 | SHA-256 `row_hash` 차등 Upsert, 일반 마스터 Soft Delete, `hira_dgamt` SCD Type 2 이력 누적 |
| `core` | 비정형 허가 XML 파싱, KCD-8 최장일치 Trie 상병 매핑, 안전성 서한·행정처분·FDA 모노그래프 브리지 | `pg_temp` 대조 Stale Pruning |
| `gold` | 보조 뷰 + 5대 Materialized View + `yak_api` 읽기 전용 서빙 뷰(`v_*`) | 2단계 `REFRESH MATERIALIZED VIEW CONCURRENTLY` + Redis `yak:cache:ver` O(1) 무효화 |

### 5대 이기종 조인 키 & 서빙 최적화 규칙

- **조인 허브 체인:** `item_seq`(식약처 9자리 품목기준코드) ↔ `hira_std_code_master`(`kd_barcode` 13자리 · `edi_code` 9자리) ↔ `hira_dgamt`(`prev_edi_code` 구 보험코드 전환 포함) / `hira_atc_master` ↔ `ingr_code`(심평원 9자리 주성분코드 · `Mxxxxxx` 원료코드 · `Dxxxxxx` DUR 성분코드) ↔ `disease_code`(KCD-8) / `monograph_key`(FDA)
- **팬아웃 방지 및 주의 첨가제 사전 집계:** 1:N 하위 건수·리스크 플래그와 식약처 주요 주의 첨가제 8종 코드 배열(`caution_additive_codes`)은 `gold.mv_drug_flags`에 사전 집계하고, 상세 1:1 결합은 `LATERAL ... LIMIT 1` 또는 `DISTINCT ON`으로 보장합니다.
- **안심 대체조제 · 묶음 리스크 직결:** `gold.v_drug_alternatives` 및 `gold.v_drug_bundles`는 `gold.mv_drug_flags`와 결합되어 활성 회수·최근 1년 공급부족·대체조제 구분·첨가제 등재 건수 및 주의 첨가제 배열을 조인 팬아웃 없이 즉시 필터링합니다.
- **약가 이력 푸시다운:** `gold.v_drug_price_history`는 `NOT MATERIALIZED` CTE + `CROSS JOIN LATERAL` 구조로 `WHERE item_seq = :seq` 조건을 인덱스로 즉시 푸시다운합니다.
- **Phase 2 집계·변동 쿼리 마트 승격:** 제약사·CMO 집계(`/companies/*`) 및 독점권·변동 현황(`/updates/*`)이 1GB 원문 테이블 조인 뷰(`v_drug_detail`)를 풀스캔하지 않도록 `entp_no`, `biz_reg_no`, `data_protect_start_date`, `data_protect_end_date`를 `gold.mv_drug_master`에 승격하고 `cancel_date`, `change_date`, `price_apply_date`, `BTRIM(entp_name)`, `data_protect_end_date` B-tree 인덱스를 구성합니다.
- **마트 2단계 무중단 갱신 순서:** PostgreSQL Advisory Lock(`pg_try_advisory_lock`) 하에 Step 1(`mv_drug_master`, `mv_drug_dur_combo`, `mv_drug_code_packages`) 완료 후 Step 2(`mv_dur_ingr_drugs`, `mv_drug_flags`) 실행.

<!-- SYNC:GOLD_DEPS:START -->
## 2. `gold` 계층 실DB 의존성 매트릭스 (`pg_depend` 자동 추출 · 36개 오브젝트)

| 대상 오브젝트 (`gold.*`) | 유형 | 직접 참조 원천 (`pg_depend`) |
| --- | --- | --- |
| `gold.mv_drug_code_packages` | MATVIEW | `gold.v_hira_dgamt_latest`, `gold.v_hira_std_latest_codes` |
| `gold.mv_drug_dur_combo` | MATVIEW | `gold.v_dur_combo_bidirectional`, `src.mfds_drug_main_ingrs`, `src.mfds_drugs` |
| `gold.mv_drug_flags` | MATVIEW | `core.drug_admin_disposition_links`, `core.drug_disease_links`, `core.drug_ingredients`, `core.drug_monograph_links`, `core.drug_safety_letter_links`, `core.drug_sections`, `gold.mv_drug_dur_combo`, `src.hira_std_code_master`, `src.hira_supply_report_targets`, `src.mfds_admin_dispositions`, `src.mfds_drug_bundles`, `src.mfds_drug_domestic_patents`, `src.mfds_drug_patents`, `src.mfds_drug_recalls`, `src.mfds_drug_revaluations`, `src.mfds_drugs`, `src.mfds_safety_letters`, `src.mfds_supply_shortages` |
| `gold.mv_drug_master` | MATVIEW | `gold.v_dur_rules_all`, `gold.v_hira_dgamt_latest`, `gold.v_hira_std_latest_codes`, `src.hira_atc_master`, `src.hira_ingr_master`, `src.mfds_drug_bioeq`, `src.mfds_drug_comp`, `src.mfds_drug_guides`, `src.mfds_drug_idents`, `src.mfds_drug_prmsn_list`, `src.mfds_drugs` |
| `gold.mv_dur_ingr_drugs` | MATVIEW | `gold.mv_drug_dur_combo` |
| `gold.v_admin_dispositions` | VIEW | `core.drug_admin_disposition_links`, `src.mfds_admin_dispositions`, `src.mfds_drugs` |
| `gold.v_disease_master` | VIEW | `src.hira_disease_master` |
| `gold.v_drug_admin_dispositions` | VIEW | `core.drug_admin_disposition_links`, `src.mfds_admin_dispositions` |
| `gold.v_drug_alternatives` | VIEW | `gold.mv_drug_flags`, `gold.mv_drug_master`, `src.mfds_drug_bundles` |
| `gold.v_drug_bundles` | VIEW | `gold.mv_drug_flags`, `gold.mv_drug_master`, `src.mfds_drug_bundles` |
| `gold.v_drug_code_packages` | VIEW | `gold.mv_drug_code_packages` |
| `gold.v_drug_detail` | VIEW | `gold.v_drug_master`, `gold.v_hira_dgamt_latest`, `src.mfds_drug_bioeq`, `src.mfds_drug_comp`, `src.mfds_drug_prmsn_list`, `src.mfds_drugs` |
| `gold.v_drug_diseases` | VIEW | `core.drug_disease_links`, `src.hira_disease_master` |
| `gold.v_drug_dur_combo` | VIEW | `gold.mv_drug_dur_combo` |
| `gold.v_drug_dur_combo_drugs` | VIEW | `gold.mv_drug_dur_combo`, `gold.mv_drug_master`, `gold.mv_dur_ingr_drugs` |
| `gold.v_drug_dur_details` | VIEW | `gold.v_dur_rules_all`, `src.mfds_dur_ingr_rules` |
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
| `gold.v_drug_supply_shortages` | VIEW | `gold.v_drug_master`, `src.mfds_supply_shortages` |
| `gold.v_dur_combo_bidirectional` | VIEW | `src.mfds_dur_ingr_combo` |
| `gold.v_dur_rules_all` | VIEW | `src.mfds_dur_age`, `src.mfds_dur_dosage`, `src.mfds_dur_duration`, `src.mfds_dur_efficacy_dup`, `src.mfds_dur_elderly`, `src.mfds_dur_pregnancy`, `src.mfds_dur_split` |
| `gold.v_hira_dgamt_latest` | VIEW | `src.hira_dgamt` |
| `gold.v_hira_std_latest_codes` | VIEW | `src.hira_std_code_master` |
| `gold.v_safety_letters` | VIEW | `src.mfds_safety_letters` |
<!-- SYNC:GOLD_DEPS:END -->
