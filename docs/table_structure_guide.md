# yak 데이터베이스 테이블 구조 가이드

> **최종 동기화:** 2026-12-17 16:51:07 KST · PostgreSQL 18 실DB 카탈로그(`pg_catalog` · `pg_depend`) 검증 완료
> **구성 요약:** **4개 스키마(`ops` 2 · `src` 32 · `core` 8 · `gold` 36) — 총 78개 오브젝트(물리 테이블 42 + Materialized View 5 + 일반 뷰 31)**

## `gold` 계층 실DB 의존성 매트릭스 (`pg_depend` 자동 추출 · 36개 오브젝트)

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
| `gold.v_drug_alternatives` | VIEW | `gold.mv_drug_master`, `src.mfds_drug_bundles` |
| `gold.v_drug_bundles` | VIEW | `gold.mv_drug_master`, `src.mfds_drug_bundles` |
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
