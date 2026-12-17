# yak 전체 데이터베이스 테이블 명세서

> **생성 기준:** 2026-12-17 16:51:07 KST · PostgreSQL 18 실DB 카탈로그(`pg_catalog` · `pg_depend`) 자동 추출
> **구성:** `ops` (2) · `src` (32) · `core` (8) · `gold` (보조 5 + 마트 5 + 서빙 26 = 36) — **총 78개 오브젝트 (물리 테이블 42 + 마트 5 + 뷰 31)**
> **원천 원칙:** 수동 CSV·웹 크롤링·제3자 독점 라이선스 배제 — **정식 공공 REST API 무인 파이프라인**

---

## 1. 전체 오브젝트 인덱스 (78개)

| 스키마 | 오브젝트명 | 유형 | 컬럼 수 | 적재 건수 | 용량 | 역할 요약 |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `ops` | `etl_run_logs` | Table | 18 | 166 | 160 kB | ETL 수집·증분 워터마크·변경 건수·WAP 품질 검증 실행 이력 로그 |
| `ops` | `etl_watermarks` | Table | 7 | 35 | 72 kB | 소스별 증분 기준일(워터마크) 및 WAP 건수 급감 판정용 직전 성공 기준 테이블 |
| `src` | `ext_ingr_global_map` | Table | 16 | 3,872 | 1328 kB | 국내 영문 성분 토큰 ↔ 미국 NIH RxNorm / FDA UNII 정규화 매핑 브릿지 |
| `src` | `ext_ingr_monographs` | Table | 42 | 1,249 | 31 MB | 미국 FDA OpenFDA Drug Label (SPL) 단일 주성분 임상약리 모노그래프 원천 |
| `src` | `hira_atc_master` | Table | 16 | 21,967 | 7776 kB | 심평원 의약품 주성분별 ATC 코드 매핑 (odcloud 15118958) |
| `src` | `hira_dgamt` | Table | 24 | 94,433 | 30 MB | 심평원 약가기준정보 마스터 (15054445/getDgamtList, SCD Type 2 이력) |
| `src` | `hira_disease_master` | Table | 19 | 44,846 | 34 MB | 심평원 KCD 상병마스터 (odcloud 15067467, 동일 상병코드 동의어 병합) |
| `src` | `hira_ingr_master` | Table | 17 | 60,901 | 19 MB | 심평원 의약품 성분·약효 마스터 (15021027/getMajorCmpnNmCdList) |
| `src` | `hira_std_code_master` | Table | 30 | 312,086 | 143 MB | 심평원 약가마스터 의약품표준코드 REST API 원천 마스터 (식약처 item_seq ↔ 심평원 edi_code 공식 브리지) |
| `src` | `hira_supply_report_targets` | Table | 13 | 3,194 | 1368 kB | 심평원 생산·수입·공급중단 보고대상 의약품 지정 목록(공고연도·대표코드·품목기준코드) |
| `src` | `mfds_admin_dispositions` | Table | 16 | 514 | 456 kB | 식약처 의약품 등 행정처분 정보(위반법령·처분내용·처분확정일·공개종료일) |
| `src` | `mfds_drug_bioeq` | Table | 13 | 12,053 | 4192 kB | 식약처 생물학적동등성인정품목 (15058447/getMdcBioEqList01) |
| `src` | `mfds_drug_bundles` | Table | 24 | 16,270 | 11 MB | 식약처 묶음의약품(위수탁·공동생동 동일 제조소 대표품목 ↔ 위탁품목 매핑) |
| `src` | `mfds_drug_comp` | Table | 13 | 3,345 | 1176 kB | 식약처 대조약조회 마스터 (15058806/getMdcCompDrugList04) |
| `src` | `mfds_drug_domestic_patents` | Table | 15 | 6,039 | 3048 kB | 식약처 의약품 국내 특허현황(특허등록번호·특허등록일·특허권자) |
| `src` | `mfds_drug_guides` | Table | 19 | 4,740 | 12 MB | 식약처 의약품개요정보 e약은요 (15075057/getDrbEasyDrugList) |
| `src` | `mfds_drug_idents` | Table | 38 | 25,534 | 15 MB | 식약처 의약품 낱알식별 정보 (15057639/getMdcinGrnIdntfcInfoList03) |
| `src` | `mfds_drug_main_ingrs` | Table | 19 | 125,189 | 58 MB | 식약처 의약품 제품 주성분 상세 1:N (15095677/getDrugPrdtMcpnDtlInq08) |
| `src` | `mfds_drug_patents` | Table | 18 | 188,972 | 87 MB | 식약처 의약품 특허정보(특허번호·구분·발명명칭·특허권자·존속만료일) |
| `src` | `mfds_drug_prmsn_list` | Table | 26 | 42,689 | 22 MB | 식약처 의약품 제품 허가 목록 (15095677/getDrugPrdtPrmsnInq08) |
| `src` | `mfds_drug_recalls` | Table | 21 | 962 | 744 kB | 식약처 의약품 회수·판매중지 명령 (MdcinRtrvlSleStpgeInfoService05) |
| `src` | `mfds_drug_revaluations` | Table | 17 | 55,847 | 22 MB | 식약처 의약품 재평가 정보(문헌·생동·임상 재평가 연도 및 결과 공고일) |
| `src` | `mfds_drugs` | Table | 49 | 42,689 | 610 MB | 식약처 의약품 제품 허가정보 상세 (15095677/getDrugPrdtPrmsnDtlInq08) |
| `src` | `mfds_dur_age` | Table | 27 | 2,770 | 2128 kB | 식약처 DUR 특정연령대금기 (15059486/getSpcifyAgrdeTabooInfoList03) |
| `src` | `mfds_dur_dosage` | Table | 27 | 6,400 | 4360 kB | 식약처 DUR 용량주의 (15059486/getCpctyAtentInfoList03) |
| `src` | `mfds_dur_duration` | Table | 27 | 461 | 640 kB | 식약처 DUR 투여기간주의 (15059486/getMdctnPdAtentInfoList03) |
| `src` | `mfds_dur_efficacy_dup` | Table | 34 | 7,094 | 5968 kB | 식약처 DUR 효능군중복주의 (15059486/getEfcyDplctInfoList03) |
| `src` | `mfds_dur_elderly` | Table | 27 | 2,299 | 1568 kB | 식약처 DUR 노인주의 (15059486/getOdsnAtentInfoList03) |
| `src` | `mfds_dur_ingr_combo` | Table | 25 | 1,838 | 1504 kB | 식약처 DUR 성분 병용금기 (15056780/getUsjntTabooInfoList02) |
| `src` | `mfds_dur_ingr_rules` | Table | 27 | 3,136 | 2808 kB | 식약처 DUR 성분정보 6종(임부등급·1일최대용량·최대투여기간·연령기준·노인·효능군중복) 정형 규칙 |
| `src` | `mfds_dur_pregnancy` | Table | 27 | 15,791 | 13 MB | 식약처 DUR 임부금기 (15059486/getPwnmTabooInfoList03) |
| `src` | `mfds_dur_split` | Table | 22 | 2,193 | 1360 kB | 식약처 DUR 서방정분할주의 (15059486/getSeobangjeongPartitnAtentInfoList03) |
| `src` | `mfds_safety_letters` | Table | 17 | 322 | 448 kB | 식약처 의약품 안전성 서한·속보 원문 및 첨부파일 URL |
| `src` | `mfds_supply_shortages` | Table | 13 | 721 | 416 kB | 식약처 의약품 공급부족 보고 정보(품목기준코드·보고일자·표준코드 목록) |
| `core` | `drug_admin_disposition_links` | Table | 6 | 101 | 72 kB | 국내 허가 의약품(item_seq) ↔ 식약처 행정처분(adm_disps_seq) 다중 품목코드 분해 브리지 |
| `core` | `drug_disease_links` | Table | 8 | 149,137 | 61 MB | 식약처 허가 효능·효과 텍스트 기반 연관 KCD 상병코드 매핑 테이블 |
| `core` | `drug_ingredients` | Table | 8 | 391,539 | 124 MB | 식약처 허가 주성분·첨가제 및 원료코드(Mxxxxxx) 분리 파생 테이블 |
| `core` | `drug_materials` | Table | 11 | 94,069 | 23 MB | 식약처 원료약품 및 분량 원문(material_raw) 정형 파생 테이블 |
| `core` | `drug_monograph_links` | Table | 7 | 46,926 | 11 MB | 국내 품목(item_seq)과 OpenFDA 성분 모노그래프(src.ext_ingr_monographs) N:M 브릿지 |
| `core` | `drug_safety_letter_links` | Table | 7 | 20,696 | 4392 kB | 국내 품목(item_seq) ↔ 식약처 안전성 서한(letter_no) 제품명·주성분 매핑 브리지 |
| `core` | `drug_sections` | Table | 15 | 458,865 | 1138 MB | 식약처 허가 원문(EE/UD/NB/PN) 섹션 구조화 및 신·간장애 스니펫 파생 테이블 |
| `core` | `ingr_monograph_summaries` | Table | 6 | 0 | 88 kB | OpenFDA 성분 모노그래프 국문 구조화 요약 저장 테이블 (src 원천 계층과 분리) |
| `gold` | `mv_drug_code_packages` | Materialized View | 20 | 312,086 | 81 MB | gold.mv_drug_code_packages |
| `gold` | `mv_drug_dur_combo` | Materialized View | 12 | 280,827 | 113 MB | gold.mv_drug_dur_combo |
| `gold` | `mv_drug_flags` | Materialized View | 23 | 42,670 | 7448 kB | gold.mv_drug_flags |
| `gold` | `mv_drug_master` | Materialized View | 75 | 42,670 | 74 MB | gold.mv_drug_master |
| `gold` | `mv_dur_ingr_drugs` | Materialized View | 2 | 15,674 | 2112 kB | gold.mv_dur_ingr_drugs |
| `gold` | `v_admin_dispositions` | View | 14 | - | - | [서빙 뷰] 식약처 의약품 행정처분 전체 목록 및 연결 의약품 요약 |
| `gold` | `v_disease_master` | View | 13 | - | - | [보조 뷰] 심평원 KCD 상병마스터 활성 사전 뷰 (하위 세부코드 계층 조회용) |
| `gold` | `v_drug_admin_dispositions` | View | 13 | - | - | [서빙 뷰] 품목별 연관 식약처 의약품 행정처분 이력 |
| `gold` | `v_drug_alternatives` | View | 20 | - | - | gold.v_drug_alternatives |
| `gold` | `v_drug_bundles` | View | 17 | - | - | gold.v_drug_bundles |
| `gold` | `v_drug_code_packages` | View | 20 | - | - | gold.v_drug_code_packages |
| `gold` | `v_drug_detail` | View | 101 | - | - | gold.v_drug_detail |
| `gold` | `v_drug_diseases` | View | 11 | - | - | gold.v_drug_diseases |
| `gold` | `v_drug_dur_combo` | View | 12 | - | - | gold.v_drug_dur_combo |
| `gold` | `v_drug_dur_combo_drugs` | View | 17 | - | - | gold.v_drug_dur_combo_drugs |
| `gold` | `v_drug_dur_details` | View | 22 | - | - | gold.v_drug_dur_details |
| `gold` | `v_drug_easy_guide` | View | 13 | - | - | gold.v_drug_easy_guide |
| `gold` | `v_drug_ident` | View | 26 | - | - | gold.v_drug_ident |
| `gold` | `v_drug_ingredients` | View | 5 | - | - | gold.v_drug_ingredients |
| `gold` | `v_drug_main_ingrs` | View | 10 | - | - | gold.v_drug_main_ingrs |
| `gold` | `v_drug_master` | View | 97 | - | - | gold.v_drug_master |
| `gold` | `v_drug_materials` | View | 8 | - | - | gold.v_drug_materials |
| `gold` | `v_drug_monographs` | View | 41 | - | - | gold.v_drug_monographs |
| `gold` | `v_drug_organ_dosing` | View | 9 | - | - | gold.v_drug_organ_dosing |
| `gold` | `v_drug_patents` | View | 12 | - | - | gold.v_drug_patents |
| `gold` | `v_drug_price_history` | View | 15 | - | - | gold.v_drug_price_history |
| `gold` | `v_drug_recalls` | View | 13 | - | - | gold.v_drug_recalls |
| `gold` | `v_drug_revaluations` | View | 9 | - | - | gold.v_drug_revaluations |
| `gold` | `v_drug_safety_letters` | View | 13 | - | - | gold.v_drug_safety_letters |
| `gold` | `v_drug_sections` | View | 10 | - | - | gold.v_drug_sections |
| `gold` | `v_drug_supply_shortages` | View | 14 | - | - | [서빙 뷰] 식약처 의약품 공급부족 보고 이력 및 최근 1년 내 보고 여부 |
| `gold` | `v_dur_combo_bidirectional` | View | 18 | - | - | gold.v_dur_combo_bidirectional |
| `gold` | `v_dur_rules_all` | View | 18 | - | - | gold.v_dur_rules_all |
| `gold` | `v_hira_dgamt_latest` | View | 19 | - | - | gold.v_hira_dgamt_latest |
| `gold` | `v_hira_std_latest_codes` | View | 21 | - | - | gold.v_hira_std_latest_codes |
| `gold` | `v_safety_letters` | View | 12 | - | - | gold.v_safety_letters |

---

## `ops` 스키마 상세 (2개)

### `ops.etl_run_logs`

> **설명:** ETL 수집·증분 워터마크·변경 건수·WAP 품질 검증 실행 이력 로그
> **유형:** Table · **컬럼 수:** 18 · **적재 건수:** 166 · **용량:** 160 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `run_id` | `bigint` | PK | - | 64 |
| 2 | `schema_name` | `character varying(32)` | NOT NULL | - | src |
| 3 | `source_name` | `character varying(64)` | NOT NULL | - | hira_ingr_master |
| 4 | `run_mode` | `character varying(20)` | NOT NULL | - | full |
| 5 | `started_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 19:33:59.225652+09:00 |
| 6 | `finished_at` | `timestamp with time zone` | NULL | - | 2026-12-10 19:33:59.780494+09:00 |
| 7 | `duration_sec` | `numeric(10,2)` | NULL | - | 0.55 |
| 8 | `watermark_from` | `character varying(32)` | NULL | - | - |
| 9 | `watermark_to` | `character varying(32)` | NULL | - | 20261210 |
| 10 | `api_total_count` | `integer` | NULL | - | 0 |
| 11 | `rows_fetched` | `integer` | NOT NULL | - | 0 |
| 12 | `rows_inserted` | `integer` | NOT NULL | - | 0 |
| 13 | `rows_updated` | `integer` | NOT NULL | - | 0 |
| 14 | `rows_unchanged` | `integer` | NOT NULL | - | 0 |
| 15 | `rows_deleted` | `integer` | NOT NULL | - | 0 |
| 16 | `bronze_path` | `text` | NULL | - | full/20261210/hira_ingr_master.jsonl… |
| 17 | `status` | `character varying(20)` | NOT NULL | - | SUCCESS |
| 18 | `error_message` | `text` | NULL | - | - |

### `ops.etl_watermarks`

> **설명:** 소스별 증분 기준일(워터마크) 및 WAP 건수 급감 판정용 직전 성공 기준 테이블
> **유형:** Table · **컬럼 수:** 7 · **적재 건수:** 35 · **용량:** 72 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `source_name` | `character varying(64)` | PK | - | hira_atc_master |
| 2 | `schema_name` | `character varying(32)` | NOT NULL | - | src |
| 3 | `last_watermark` | `character varying(32)` | NULL | - | 20261210 |
| 4 | `last_run_id` | `bigint` | NULL | - | 65 |
| 5 | `last_api_total` | `integer` | NULL | - | 21998 |
| 6 | `last_success_at` | `timestamp with time zone` | NULL | - | 2026-12-10 19:34:06.301638+09:00 |
| 7 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 19:34:06.301638+09:00 |

---

## `src` 스키마 상세 (32개)

### `src.ext_ingr_global_map`

> **설명:** 국내 영문 성분 토큰 ↔ 미국 NIH RxNorm / FDA UNII 정규화 매핑 브릿지
> **유형:** Table · **컬럼 수:** 16 · **적재 건수:** 3,872 · **용량:** 1328 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `raw_ingr_norm` | `character varying(255)` | PK | 소문자·공백 정규화 원문 영문 성분 토큰 | hawthorn berry 60% ethanol extract |
| 2 | `raw_ingr_sample` | `text` | NOT NULL | - | Hawthorn Berry 60% Ethanol Extract |
| 3 | `drug_count` | `integer` | NOT NULL | - | 17 |
| 4 | `base_name_clean` | `text` | NULL | - | hawthorn berry 60% ethanol extract |
| 5 | `rxcui` | `character varying(20)` | NULL | - | - |
| 6 | `rx_ingr_name` | `text` | NULL | - | - |
| 7 | `unii` | `character varying(20)` | NULL | - | - |
| 8 | `monograph_key` | `character varying(255)` | NULL | - | - |
| 9 | `match_method` | `character varying(30)` | NULL | RXNORM_IN \| RXNORM_EXACT \| SALT_STRIPPED \| DIRECT | - |
| 10 | `status` | `character varying(20)` | NOT NULL | PENDING \| MATCHED \| NO_FDA_LABEL \| NOT_FOUND \| ERROR | NOT_FOUND |
| 11 | `error_message` | `text` | NULL | - | - |
| 12 | `row_hash` | `character varying(64)` | NOT NULL | - | 0cce0615d4d8b8c1886defc95899da767396… |
| 13 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 22:39:01.302081+09:00 |
| 14 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 23:08:50.625194+09:00 |
| 15 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 16 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.ext_ingr_monographs`

> **설명:** 미국 FDA OpenFDA Drug Label (SPL) 단일 주성분 임상약리 모노그래프 원천
> **유형:** Table · **컬럼 수:** 42 · **적재 건수:** 1,249 · **용량:** 31 MB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `monograph_key` | `character varying(255)` | PK | UNII 우선, 없으면 소문자 canonical_name | 786Z46389E |
| 2 | `unii` | `character varying(20)` | NULL | - | 786Z46389E |
| 3 | `rxcui` | `character varying(20)` | NULL | - | 235743 |
| 4 | `canonical_name` | `text` | NOT NULL | - | metformin hydrochloride |
| 5 | `synonyms` | `jsonb` | NULL | - | ['metFORMIN hydrochloride', 'METFORM… |
| 6 | `pharm_class_epc` | `jsonb` | NULL | - | - |
| 7 | `pharm_class_moa` | `jsonb` | NULL | - | - |
| 8 | `pharm_class_cs` | `jsonb` | NULL | - | - |
| 9 | `fda_set_id` | `character varying(64)` | NULL | - | 06ade2e1-5981-4e3d-b7e9-7ff083eb4551 |
| 10 | `fda_spl_id` | `character varying(64)` | NULL | - | 5ff27392-eab5-4971-e063-6394a90aed35 |
| 11 | `fda_effective_date` | `date` | NULL | 원천: effective_time (YYYYMMDD -> DATE 정형화) | 2026-11-10 |
| 12 | `fda_product_type` | `character varying(60)` | NULL | - | HUMAN PRESCRIPTION DRUG |
| 13 | `fda_brand_name` | `text` | NULL | - | Metformin HCl |
| 14 | `fda_generic_name` | `text` | NULL | - | METFORMIN HCL |
| 15 | `fda_route` | `jsonb` | NULL | - | ['ORAL'] |
| 16 | `is_single_ingredient_label` | `boolean` | NOT NULL | - | True |
| 17 | `section_score` | `smallint` | NOT NULL | 대표 라벨 섹션 충실도 점수 | 37 |
| 18 | `boxed_warning` | `text` | NULL | - | - |
| 19 | `description` | `text` | NULL | - | DESCRIPTION Metformin Hydrochloride … |
| 20 | `indications_and_usage` | `text` | NULL | - | INDICATIONS & USAGE Metformin Hydroc… |
| 21 | `dosage_and_administration` | `text` | NULL | - | DOSAGE & ADMINISTRATION There is no … |
| 22 | `contraindications` | `text` | NULL | - | CONTRAINDICATIONS Metformin Hydrochl… |
| 23 | `warnings_and_cautions` | `text` | NULL | - | - |
| 24 | `adverse_reactions` | `text` | NULL | - | ADVERSE REACTIONS In a US double-bli… |
| 25 | `drug_interactions` | `text` | NULL | - | DRUG INTERACTIONS (Clinical Evaluati… |
| 26 | `use_in_specific_populations` | `text` | NULL | - | - |
| 27 | `pregnancy` | `text` | NULL | - | PREGNANCY Teratogenic Effects: Pregn… |
| 28 | `pediatric_use` | `text` | NULL | - | PEDIATRIC USE The safety and effecti… |
| 29 | `geriatric_use` | `text` | NULL | - | GERIATRIC USE Controlled clinical st… |
| 30 | `overdosage` | `text` | NULL | - | OVERDOSAGE Overdose of metformin hyd… |
| 31 | `clinical_pharmacology` | `text` | NULL | - | CLINICAL PHARMACOLOGY Mechanism of A… |
| 32 | `mechanism_of_action` | `text` | NULL | - | - |
| 33 | `pharmacodynamics` | `text` | NULL | - | - |
| 34 | `pharmacokinetics` | `text` | NULL | - | - |
| 35 | `nonclinical_toxicology` | `text` | NULL | - | - |
| 36 | `clinical_studies` | `text` | NULL | - | - |
| 37 | `recent_major_changes` | `text` | NULL | - | - |
| 38 | `row_hash` | `character varying(64)` | NOT NULL | - | bbd189d546d4f3f3a48d07e8d6789033ea7d… |
| 39 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 22:40:52.749152+09:00 |
| 40 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 22:40:52.749152+09:00 |
| 41 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 42 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.hira_atc_master`

> **설명:** 심평원 의약품 주성분별 ATC 코드 매핑 (odcloud 15118958)
> **유형:** Table · **컬럼 수:** 16 · **적재 건수:** 21,967 · **용량:** 7776 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `edi_code` | `character varying(20)` | PK | 원천: 제품코드 (9자리 zfill 복원) | 645302132 |
| 2 | `atc_code` | `character varying(20)` | PK | 원천: ATC코드 (5자리 또는 7자리) | N05CC01 |
| 3 | `atc_name` | `text` | NULL | - | chloral hydrate |
| 4 | `ingr_code` | `character varying(20)` | NULL | - | 130830ASY |
| 5 | `meft_div_no` | `character varying(20)` | NULL | 원천: 식약분류 (3자리) | 112 |
| 6 | `item_name` | `text` | NULL | - | 포크랄시럽(포수클로랄)_(9.5g/95mL) |
| 7 | `entp_name` | `text` | NULL | - | 한림제약(주) |
| 8 | `atc_lvl1` | `character varying(1)` | GENERATED | - | N |
| 9 | `atc_lvl2` | `character varying(3)` | GENERATED | - | N05 |
| 10 | `atc_lvl3` | `character varying(4)` | GENERATED | - | N05C |
| 11 | `atc_lvl4` | `character varying(5)` | GENERATED | - | N05CC |
| 12 | `row_hash` | `character varying(64)` | NOT NULL | - | 8c7b1a5bdd632ef744798fb4489d8ca7698c… |
| 13 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 19:34:00.507368+09:00 |
| 14 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 19:34:00.507368+09:00 |
| 15 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 16 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.hira_dgamt`

> **설명:** 심평원 약가기준정보 마스터 (15054445/getDgamtList, SCD Type 2 이력)
> **유형:** Table · **컬럼 수:** 24 · **적재 건수:** 94,433 · **용량:** 30 MB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `edi_code` | `character varying(9)` | PK | 원천: mdsCd (9자리 제품코드, 앞자리 0 보존) | 073001760 |
| 2 | `apply_start_date` | `date` | PK | 원천: adtStaDd (적용시작일자) | 2026-07-01 |
| 3 | `item_name` | `text` | NOT NULL | 원천: itmNm (품목명) | 알파건정1마이크로그램(알파칼시돌)_(1㎍/1정) |
| 4 | `entp_name` | `text` | NULL | 원천: mnfEntpNm (제조업체명) | 건일바이오팜주식회사 |
| 5 | `ingr_code` | `character varying(20)` | NULL | 원천: gnlNmCd (9자리 주성분코드) | 104602ATB |
| 6 | `meft_div_no` | `character varying(10)` | NULL | 원천: meftDivNo (3자리 약효분류번호) | 311 |
| 7 | `route` | `character varying(20)` | NULL | 원천: injcPthNm (투여경로명) | 내복 |
| 8 | `spec` | `character varying(50)` | NULL | 원천: nomNm (규격명) | 1 |
| 9 | `unit` | `character varying(30)` | NULL | - | 정 |
| 10 | `max_price` | `bigint` | NULL | 원천: mxCprc (상한가) | 226 |
| 11 | `pay_type` | `character varying(20)` | NULL | 원천: payTpNm (급여구분명) | 급여 |
| 12 | `etc_otc` | `character varying(20)` | NULL | 원천: spcGnlTpNm (전문일반구분명) | 일반 |
| 13 | `subst_possible_type` | `character varying(30)` | NULL | 원천: sbstPsblTpNm (대체가능구분명) | - |
| 14 | `low_price_ess_type` | `character varying(30)` | NULL | 원천: lprcEssTpNm (저가필수구분명) | - |
| 15 | `low_price_ess_add_price` | `bigint` | NULL | 원천: lprcEssAddcCuprc (저가필수가산금액) | - |
| 16 | `opt_compound_type` | `character varying(50)` | NULL | 원천: optCpmdImplTpNm (임의조제구분) | - |
| 17 | `prev_edi_code` | `character varying(20)` | NULL | 원천: chgBfMdsCd (변경전 제품코드) | - |
| 18 | `next_edi_code` | `character varying(20)` | NULL | 원천: chgAfMdsCd (변경후 제품코드) | - |
| 19 | `sell_expect_date` | `date` | NULL | 원천: sellEptDd (판매예정일자) | - |
| 20 | `row_hash` | `character varying(64)` | NOT NULL | - | 57df9f1d466a6566372553a0b75a86728d2e… |
| 21 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 07:21:10.286117+09:00 |
| 22 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 07:21:10.286117+09:00 |
| 23 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 24 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.hira_disease_master`

> **설명:** 심평원 KCD 상병마스터 (odcloud 15067467, 동일 상병코드 동의어 병합)
> **유형:** Table · **컬럼 수:** 19 · **적재 건수:** 44,846 · **용량:** 34 MB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `disease_code` | `character varying(20)` | PK | 원천: 상병기호 (KCD 코드) | A00 |
| 2 | `disease_cat3` | `character varying(3)` | GENERATED | - | A00 |
| 3 | `disease_kor_name` | `text` | NOT NULL | 원천: 한글명 (대표명) | 콜레라 |
| 4 | `disease_eng_name` | `text` | NULL | 원천: 영문명 (대표명) | Cholera |
| 5 | `synonyms_kor` | `text` | NULL | 원천: 한글 동의어·포함용어 (\| 구분 병합) | - |
| 6 | `synonyms_eng` | `text` | NULL | 원천: 영문 동의어·포함용어 (\| 구분 병합) | - |
| 7 | `alias_count` | `integer` | NOT NULL | - | 0 |
| 8 | `complete_flag` | `character varying(10)` | NULL | 원천: 완전코드구분 | N |
| 9 | `main_disease_flag` | `character varying(20)` | NULL | 원천: 주상병사용구분 | - |
| 10 | `sex_type` | `character varying(20)` | NULL | - | - |
| 11 | `min_age` | `character varying(20)` | NULL | - | - |
| 12 | `max_age` | `character varying(20)` | NULL | - | - |
| 13 | `med_type` | `character varying(30)` | NULL | 원천: 양한방구분 | 양·한방 공통 |
| 14 | `infect_type` | `character varying(30)` | NULL | 원천: 법정감염병구분 | 제2급 |
| 15 | `row_hash` | `character varying(64)` | NOT NULL | - | 0993069f99b5c0df63865ad068f9c5148987… |
| 16 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 19:34:25.724196+09:00 |
| 17 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 19:34:25.724196+09:00 |
| 18 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 19 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.hira_ingr_master`

> **설명:** 심평원 의약품 성분·약효 마스터 (15021027/getMajorCmpnNmCdList)
> **유형:** Table · **컬럼 수:** 17 · **적재 건수:** 60,901 · **용량:** 19 MB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `ingr_code` | `character varying(20)` | PK | 원천: gnlNmCd (9자리 일반명코드) | 141638COM |
| 2 | `ingr_name` | `text` | PK | 원천: gnlNm (영문 일반명) | desoxymethasone |
| 3 | `quantity_text` | `text` | PK | 원천: iqtyTxt (함량, 공란은 빈문자열) | 12.5 |
| 4 | `unit_name` | `text` | PK | 원천: unit (단위, 공란은 빈문자열) | mg(2.5mg/g) |
| 5 | `meft_div_no` | `character varying(10)` | NULL | 원천: meftDivNo (3자리 복지부 약효분류번호) | 264 |
| 6 | `div_name` | `text` | NULL | 원천: divNm (약효분류명) | 진통·진양·수렴·소염제 |
| 7 | `route` | `text` | NULL | 원천: injcPthCdNm (투여경로) | 외용 |
| 8 | `form_name` | `text` | NULL | 원천: fomnTpCdNm (제형명) | 연고제 |
| 9 | `ingr_base_code` | `character varying(4)` | GENERATED | - | 1416 |
| 10 | `strength_code` | `character varying(2)` | GENERATED | - | 38 |
| 11 | `route_code` | `character varying(1)` | GENERATED | - | C |
| 12 | `form_code` | `character varying(2)` | GENERATED | - | OM |
| 13 | `row_hash` | `character varying(64)` | NOT NULL | - | 797e8a04b7b250ffda09e38289f6a83c6587… |
| 14 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 20:37:55.047431+09:00 |
| 15 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 20:37:55.047431+09:00 |
| 16 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 17 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.hira_std_code_master`

> **설명:** 심평원 약가마스터 의약품표준코드 REST API 원천 마스터 (식약처 item_seq ↔ 심평원 edi_code 공식 브리지)
> **유형:** Table · **컬럼 수:** 30 · **적재 건수:** 312,086 · **용량:** 143 MB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `kd_barcode` | `character varying(13)` | PK | - | 8806650000511 |
| 2 | `rep_kd_barcode` | `character varying(13)` | NULL | - | 8806650000504 |
| 3 | `edi_code` | `character varying(9)` | NOT NULL | - | 665000051 |
| 4 | `revised_edi_code` | `character varying(20)` | NULL | - | - |
| 5 | `item_seq` | `character varying(20)` | NULL | - | 200503021 |
| 6 | `std_name` | `text` | NOT NULL | - | 경보세포탁심나트륨주0.5그램(수출용) |
| 7 | `entp_name` | `text` | NULL | - | (주)경보제약 |
| 8 | `drug_spec` | `text` | NULL | - | 0.5그램 |
| 9 | `pack_total_qty` | `integer` | NULL | - | 1 |
| 10 | `form_name` | `character varying(100)` | NULL | - | 바이알 |
| 11 | `pack_form` | `text` | NULL | - | Vial |
| 12 | `etc_otc_name` | `character varying(30)` | NULL | - | 전문의약품 |
| 13 | `special_mgmt_type` | `character varying(60)` | NULL | - | 해당사항없음 |
| 14 | `is_safety_otc` | `boolean` | NOT NULL | - | False |
| 15 | `is_special_drug` | `boolean` | NOT NULL | - | False |
| 16 | `ingr_code` | `character varying(20)` | NULL | - | - |
| 17 | `atc_code` | `character varying(20)` | NULL | - | J01DD01 |
| 18 | `permit_date` | `date` | NULL | - | 2005-09-09 |
| 19 | `cancel_date` | `date` | NULL | - | 2024-07-08 |
| 20 | `transfer_start_date` | `date` | NULL | - | - |
| 21 | `transfer_end_date` | `date` | NULL | - | - |
| 22 | `is_serial_excluded` | `boolean` | NULL | - | False |
| 23 | `serial_excl_reason` | `text` | NULL | - | - |
| 24 | `reader_type_name` | `character varying(50)` | NULL | - | 바코드 |
| 25 | `remark` | `text` | NULL | - | - |
| 26 | `row_hash` | `character varying(64)` | NOT NULL | - | 2dffb5af4928dbbc9955997779bd0d8658a2… |
| 27 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-16 09:10:43.055932+09:00 |
| 28 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-16 09:10:43.055932+09:00 |
| 29 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 30 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.hira_supply_report_targets`

> **설명:** 심평원 생산·수입·공급중단 보고대상 의약품 지정 목록(공고연도·대표코드·품목기준코드)
> **유형:** Table · **컬럼 수:** 13 · **적재 건수:** 3,194 · **용량:** 1368 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `target_key` | `character varying(32)` | PK | - | 16889e54077bd40f253e461e78fa9129 |
| 2 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 | 202302331 |
| 3 | `rep_code` | `character varying(20)` | NULL | - | 8806587008208 |
| 4 | `item_name` | `text` | NULL | - | 소틱투정6밀리그램(듀크라바시티닙) |
| 5 | `entp_name` | `text` | NULL | - | (유)한국비엠에스제약 |
| 6 | `etc_otc_name` | `character varying(30)` | NULL | - | 전문 |
| 7 | `atc_code` | `character varying(20)` | NULL | - | L04AF07 |
| 8 | `announce_year` | `smallint` | NULL | 생산·수입·공급중단 보고대상 공고연도 | 2025 |
| 9 | `row_hash` | `character varying(64)` | NOT NULL | - | b6cc4d4f8ac7944a5b81e651d0437aa420ee… |
| 10 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-17 16:23:57.773987+09:00 |
| 11 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-17 16:23:57.773987+09:00 |
| 12 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 13 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_admin_dispositions`

> **설명:** 식약처 의약품 등 행정처분 정보(위반법령·처분내용·처분확정일·공개종료일)
> **유형:** Table · **컬럼 수:** 16 · **적재 건수:** 514 · **용량:** 456 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `adm_disps_seq` | `character varying(30)` | PK | 행정처분 일련번호 | 2022004415 |
| 2 | `entp_name` | `text` | NULL | - | 에버레이드주식회사 |
| 3 | `entp_addr` | `text` | NULL | - | 부산광역시 기장군 |
| 4 | `entp_no` | `character varying(30)` | NULL | - | 19710029 |
| 5 | `biz_reg_no` | `character varying(20)` | NULL | - | 6218118117 |
| 6 | `item_name_raw` | `text` | NULL | - | 그린그래스스프레이(에틸부틸아세틸아미노프로피오네이트),모기프리액(에… |
| 7 | `item_seq_raw` | `text` | NULL | - | 201508012,201603793,201707037 |
| 8 | `violated_law` | `text` | NULL | - | ○ 약사법 제31조 제4항 규정 위반 ○ 약사법 제76조 제1항 … |
| 9 | `disposition_detail` | `text` | NULL | - | 약사법 제76조제1항제2의3호 "거짓이나 그 밖의 부정한 방법으로… |
| 10 | `settle_date` | `date` | NULL | 처분확정일자 | 2022-12-09 |
| 11 | `open_end_date` | `date` | NULL | 공개종료일자 | 2027-12-08 |
| 12 | `row_hash` | `character varying(64)` | NOT NULL | - | 17d89cb619a455acd18eeedf831cca1b9cab… |
| 13 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-17 16:23:56.924062+09:00 |
| 14 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-17 16:23:56.924062+09:00 |
| 15 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 16 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_bioeq`

> **설명:** 식약처 생물학적동등성인정품목 (15058447/getMdcBioEqList01)
> **유형:** Table · **컬럼 수:** 13 · **적재 건수:** 12,053 · **용량:** 4192 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 199700180 |
| 2 | `item_name` | `text` | NULL | - | 크목실린건조시럽4:1(아목시실린:클라불란산칼륨)[수출명: 클루목스… |
| 3 | `entp_name` | `text` | NULL | - | (주)종근당 |
| 4 | `biz_reg_no` | `character varying(30)` | NULL | 원천: BIZRNO | 3128560679 |
| 5 | `ingr_kor_name` | `text` | NULL | - | 아목시실린·클라불란산칼륨(4:1) |
| 6 | `ingr_qty` | `text` | NULL | - | 27.031그램 |
| 7 | `dosage_form_name` | `text` | NULL | 원천: SHAPE_CODE_NAME | 건조시럽제, 산제 |
| 8 | `notice_date` | `date` | NULL | 원천: BIOEQ_PRODT_NOTICE_DATE | 2026-11-26 |
| 9 | `row_hash` | `character varying(64)` | NOT NULL | - | 4aa4d55ea8a45ed5f62b0cedf9c3e3e6438e… |
| 10 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 00:58:25.297260+09:00 |
| 11 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 00:58:25.297260+09:00 |
| 12 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 13 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_bundles`

> **설명:** 식약처 묶음의약품(위수탁·공동생동 동일 제조소 대표품목 ↔ 위탁품목 매핑)
> **유형:** Table · **컬럼 수:** 24 · **적재 건수:** 16,270 · **용량:** 11 MB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `bundle_key` | `character varying(32)` | PK | - | 8606b0bc0c929185a977f46c32cb25f9 |
| 2 | `trust_item_seq` | `character varying(20)` | NOT NULL | - | 198000058 |
| 3 | `trust_item_name` | `text` | NULL | - | 디페인정(디클로페낙나트륨) |
| 4 | `trust_main_ingr` | `text` | NULL | - | 디클로페낙나트륨 |
| 5 | `trust_qnt_list` | `text` | NULL | - | 25밀리그램 |
| 6 | `trust_entp_name` | `text` | NULL | - | 동광제약(주) |
| 7 | `trust_manuf` | `text` | NULL | - | 동광제약(주) 평택 제 1공장 |
| 8 | `trust_permit_date` | `date` | NULL | - | 1980-03-29 |
| 9 | `trust_ingr_code` | `character varying(20)` | NULL | - | 143504ATB |
| 10 | `trust_edi_code` | `character varying(20)` | NULL | - | 645901100 |
| 11 | `trust_atc_code` | `text` | NULL | - | M01AB05 (diclofenac) |
| 12 | `trust_cancel_status` | `character varying(30)` | NULL | - | 정상 |
| 13 | `cnsgn_item_seq` | `character varying(20)` | NOT NULL | - | 201602311 |
| 14 | `cnsgn_item_name` | `text` | NULL | - | 클로디펜정(디클로페낙나트륨) |
| 15 | `cnsgn_entp_name` | `text` | NULL | - | (주)에이프로젠바이오로직스 |
| 16 | `cnsgn_manuf` | `text` | NULL | - | 동광제약(주) 평택 제 1공장 |
| 17 | `cnsgn_permit_date` | `date` | NULL | - | 2016-04-25 |
| 18 | `cnsgn_edi_code` | `character varying(20)` | NULL | - | - |
| 19 | `cnsgn_cancel_status` | `character varying(30)` | NULL | - | 유효기간만료 |
| 20 | `row_hash` | `character varying(64)` | NOT NULL | - | a7ba2634a1f6339450974e7d6762402d9051… |
| 21 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-16 09:21:51.269053+09:00 |
| 22 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-16 09:21:51.269053+09:00 |
| 23 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 24 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_comp`

> **설명:** 식약처 대조약조회 마스터 (15058806/getMdcCompDrugList04)
> **유형:** Table · **컬럼 수:** 13 · **적재 건수:** 3,345 · **용량:** 1176 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 200103035 |
| 2 | `item_name` | `text` | NULL | - | 아크리움주사(아트라쿠륨베실산염) |
| 3 | `entp_name` | `text` | NULL | - | 명문제약(주) |
| 4 | `biz_reg_no` | `character varying(30)` | NULL | 원천: BIZRNO | 1248135615 |
| 5 | `ingr_name` | `text` | NULL | - | 아트라쿠륨베실산염 |
| 6 | `comp_drug_type` | `text` | NULL | 원천: COMP_DRUG_GB_KOR | - |
| 7 | `dosage_form_name` | `text` | NULL | 원천: SHAPE_CODE_NAME | 용액주사제 |
| 8 | `notice_date` | `date` | NULL | 원천: BIOEQ_NOTICE_DATE | 2026-10-30 |
| 9 | `row_hash` | `character varying(64)` | NOT NULL | - | 3e2297281c092b470a71ec82f411fc794ec0… |
| 10 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 07:19:27.348943+09:00 |
| 11 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 07:19:27.348943+09:00 |
| 12 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 13 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_domestic_patents`

> **설명:** 식약처 의약품 국내 특허현황(특허등록번호·특허등록일·특허권자)
> **유형:** Table · **컬럼 수:** 15 · **적재 건수:** 6,039 · **용량:** 3048 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `dom_patent_key` | `character varying(32)` | PK | - | 3b0eae9d1470754e1166b7b16f4db23b |
| 2 | `item_seq` | `character varying(20)` | NOT NULL | - | 199300319 |
| 3 | `item_name` | `text` | NULL | - | 큐록신정100밀리그램(발로플록사신) |
| 4 | `ingr_kor_name` | `text` | NULL | - | 발로플록사신 |
| 5 | `ingr_eng_name` | `text` | NULL | - | Balofloxacin |
| 6 | `entp_name` | `text` | NULL | - | 제이더블유중외제약(주) |
| 7 | `patentee` | `text` | NULL | - | 제이더블유중외제약 주**사 |
| 8 | `patent_no` | `character varying(60)` | NOT NULL | - | 10-0074758-0000 |
| 9 | `patent_no_norm` | `character varying(40)` | NULL | - | 100074758 |
| 10 | `patent_reg_date` | `date` | NULL | - | 1994-06-24 |
| 11 | `row_hash` | `character varying(64)` | NOT NULL | - | 37c4fc30aa356668c0a3214459e5f621b641… |
| 12 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-16 09:23:19.096217+09:00 |
| 13 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-16 09:23:19.096217+09:00 |
| 14 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 15 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_guides`

> **설명:** 식약처 의약품개요정보 e약은요 (15075057/getDrbEasyDrugList)
> **유형:** Table · **컬럼 수:** 19 · **적재 건수:** 4,740 · **용량:** 12 MB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 195700020 |
| 2 | `item_name` | `text` | NULL | - | 활명수 |
| 3 | `entp_name` | `text` | NULL | - | 동화약품(주) |
| 4 | `biz_reg_no` | `text` | NULL | 원천: bizrno | 1108100102 |
| 5 | `efficacy_text` | `text` | NULL | 원천: efcyQesitm (HTML 정제) | 이 약은 식욕감퇴(식욕부진), 위부팽만감, 소화불량, 과식, 체함… |
| 6 | `usage_text` | `text` | NULL | 원천: useMethodQesitm (HTML 정제) | 만 15세 이상 및 성인은 1회 1병(75 mL), 만 11세이상… |
| 7 | `warning_text` | `text` | NULL | 원천: atpnWarnQesitm (HTML 정제) | - |
| 8 | `precaution_text` | `text` | NULL | 원천: atpnQesitm (HTML 정제) | 만 3개월 미만의 젖먹이는 이 약을 복용하지 마십시오. 이 약을 … |
| 9 | `interaction_text` | `text` | NULL | 원천: intrcQesitm (HTML 정제) | - |
| 10 | `side_effect_text` | `text` | NULL | 원천: seQesitm (HTML 정제) | - |
| 11 | `storage_text` | `text` | NULL | 원천: depositMethodQesitm (HTML 정제) | 습기와 빛을 피해 실온에서 보관하십시오. 어린이의 손이 닿지 않는… |
| 12 | `image_url` | `text` | NULL | 원천: itemImage | - |
| 13 | `open_date` | `date` | NULL | 원천: openDe | 2021-01-29 |
| 14 | `update_date` | `date` | NULL | 원천: updateDe | 2024-05-09 |
| 15 | `row_hash` | `character varying(64)` | NOT NULL | - | 8cc24cc6bf68ee38278df8aae091dc4bbb91… |
| 16 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 00:58:06.280211+09:00 |
| 17 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 00:58:06.280211+09:00 |
| 18 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 19 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_idents`

> **설명:** 식약처 의약품 낱알식별 정보 (15057639/getMdcinGrnIdntfcInfoList03)
> **유형:** Table · **컬럼 수:** 38 · **적재 건수:** 25,534 · **용량:** 15 MB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 200808877 |
| 2 | `item_name` | `text` | NULL | - | 페라트라정2.5밀리그램(레트로졸) |
| 3 | `item_eng_name` | `text` | NULL | - | - |
| 4 | `entp_seq` | `text` | NULL | - | 19560004 |
| 5 | `entp_name` | `text` | NULL | - | (주)유한양행 |
| 6 | `biz_reg_no` | `text` | NULL | 원천: BIZRNO | 1188100601 |
| 7 | `appearance` | `text` | NULL | 원천: CHART | 어두운 황색의 원형 필름코팅정 |
| 8 | `image_url` | `text` | NULL | 원천: ITEM_IMAGE | https://nedrug.mfds.go.kr/pbp/cmn/it… |
| 9 | `print_front` | `text` | NULL | - | YH |
| 10 | `print_back` | `text` | NULL | - | LT |
| 11 | `drug_shape` | `text` | NULL | - | 원형 |
| 12 | `color_front` | `text` | NULL | 원천: COLOR_CLASS1 | 노랑 |
| 13 | `color_back` | `text` | NULL | 원천: COLOR_CLASS2 | - |
| 14 | `line_front` | `text` | NULL | - | - |
| 15 | `line_back` | `text` | NULL | - | - |
| 16 | `length_long` | `text` | NULL | 원천: LENG_LONG | 6.1 |
| 17 | `length_short` | `text` | NULL | 원천: LENG_SHORT | 6.1 |
| 18 | `thickness` | `text` | NULL | 원천: THICK | 3.5 |
| 19 | `dosage_form_name` | `text` | NULL | 원천: FORM_CODE_NAME | 필름코팅정 |
| 20 | `class_no` | `text` | NULL | - | 04210 |
| 21 | `class_name` | `text` | NULL | - | 항악성종양제 |
| 22 | `etc_otc_name` | `text` | NULL | - | 전문의약품 |
| 23 | `mark_front_desc` | `text` | NULL | 원천: MARK_CODE_FRONT_ANAL | - |
| 24 | `mark_back_desc` | `text` | NULL | 원천: MARK_CODE_BACK_ANAL | - |
| 25 | `mark_front_img_url` | `text` | NULL | 원천: MARK_CODE_FRONT_IMG | - |
| 26 | `mark_back_img_url` | `text` | NULL | 원천: MARK_CODE_BACK_IMG | - |
| 27 | `mark_front_code` | `text` | NULL | 원천: MARK_CODE_FRONT | - |
| 28 | `mark_back_code` | `text` | NULL | 원천: MARK_CODE_BACK | - |
| 29 | `edi_code_raw` | `text` | NULL | 원천: EDI_CODE | - |
| 30 | `std_code_raw` | `text` | NULL | 원천: STD_CD | 8806421038804,8806421038811,88064210… |
| 31 | `permit_date` | `date` | NULL | 원천: ITEM_PERMIT_DATE | 2008-08-20 |
| 32 | `image_regist_date` | `date` | NULL | 원천: IMG_REGIST_TS | 2010-04-29 |
| 33 | `change_date` | `date` | NULL | - | 2014-01-30 |
| 34 | `row_hash` | `character varying(64)` | NOT NULL | - | 660f91a1a18538ee4f7c6625ac6529993801… |
| 35 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 00:55:49.808629+09:00 |
| 36 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 00:55:49.808629+09:00 |
| 37 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 38 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_main_ingrs`

> **설명:** 식약처 의약품 제품 주성분 상세 1:N (15095677/getDrugPrdtMcpnDtlInq08)
> **유형:** Table · **컬럼 수:** 19 · **적재 건수:** 125,189 · **용량:** 58 MB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `ingr_key` | `character varying(32)` | PK | ETL 결정적 SHA-256[:32] 키 | 13fe1556a44a612352d97574c97f689e |
| 2 | `item_seq` | `character varying(20)` | NOT NULL | - | 195500005 |
| 3 | `item_name` | `text` | NULL | 원천: PRDUCT | 중외5%포도당생리식염액(수출명:5%Dextroseinnormals… |
| 4 | `entp_name` | `text` | NULL | 원천: ENTRPS | 제이더블유중외제약(주) |
| 5 | `entp_permit_no` | `character varying(30)` | NULL | 원천: ENTRPS_PRMISN_NO | 1302 |
| 6 | `biz_reg_no` | `character varying(20)` | NULL | 원천: BIZRNO | 1188102477 |
| 7 | `total_amount_seq` | `character varying(20)` | NULL | 원천: TAMT_SEQ | 1 |
| 8 | `material_seq` | `character varying(20)` | NULL | 원천: MTRAL_SN | 1 |
| 9 | `material_code` | `character varying(30)` | NULL | 원천: MTRAL_CODE (Mxxxxxx) | M040702 |
| 10 | `material_name` | `text` | NULL | 원천: MTRAL_NM | 포도당 |
| 11 | `quantity` | `text` | NULL | 원천: QNT | 50 |
| 12 | `unit_name` | `character varying(50)` | NULL | 원천: INGD_UNIT_CD | 그램 |
| 13 | `main_ingr_eng` | `text` | NULL | - | Glucose/Sodium Chloride |
| 14 | `active_content_note` | `text` | NULL | 원천: CPNT_CTNT_CONT | - |
| 15 | `row_hash` | `character varying(64)` | NOT NULL | - | 0dffa8e9a355dd81f3e93489b43bed935f38… |
| 16 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 00:46:56.185248+09:00 |
| 17 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 00:46:56.185248+09:00 |
| 18 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 19 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_patents`

> **설명:** 식약처 의약품 특허정보(특허번호·구분·발명명칭·특허권자·존속만료일)
> **유형:** Table · **컬럼 수:** 18 · **적재 건수:** 188,972 · **용량:** 87 MB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `patent_key` | `character varying(32)` | PK | - | 7cafb278d1d29e26cecc156244539c2d |
| 2 | `item_seq` | `character varying(20)` | NOT NULL | - | 202007464 |
| 3 | `item_name` | `text` | NULL | - | 레시노원주(디비닐설폰으로 가교결합된 히알루론산나트륨겔과 히알루론산… |
| 4 | `entp_name` | `text` | NULL | - | (주)유영제약 |
| 5 | `patent_no` | `character varying(60)` | NULL | - | 10-2758574 |
| 6 | `patent_no_norm` | `character varying(40)` | NULL | - | 102758574 |
| 7 | `page_category` | `character varying(40)` | NULL | - | 기타특허 |
| 8 | `patent_type` | `character varying(40)` | NULL | - | 제법 |
| 9 | `invention_title` | `text` | NULL | - | 생물의학적 적용을 위한 제어가능한 자기-어닐링 마이크로겔 입자 |
| 10 | `patentee` | `text` | NULL | - | 더 리전트 오* 더 유니버시티 오* 캘리포니아 |
| 11 | `patent_status` | `character varying(40)` | NULL | - | 등록 |
| 12 | `patent_end_date` | `date` | NULL | - | 2035-07-17 |
| 13 | `pms_end_date` | `date` | NULL | - | - |
| 14 | `row_hash` | `character varying(64)` | NOT NULL | - | ce7ccfedcb110f8921790bb95f6bd990f3d1… |
| 15 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-16 09:23:49.053261+09:00 |
| 16 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-16 09:23:49.053261+09:00 |
| 17 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 18 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_prmsn_list`

> **설명:** 식약처 의약품 제품 허가 목록 (15095677/getDrugPrdtPrmsnInq08)
> **유형:** Table · **컬럼 수:** 26 · **적재 건수:** 42,689 · **용량:** 22 MB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 195500005 |
| 2 | `item_name` | `text` | NOT NULL | - | 중외5%포도당생리식염액(수출명:5%Dextroseinnormals… |
| 3 | `item_eng_name` | `text` | NULL | - | Choongwae 5% Dextrose In Normal Sali… |
| 4 | `entp_name` | `text` | NULL | - | 제이더블유중외제약(주) |
| 5 | `entp_eng_name` | `text` | NULL | - | JW Pharmaceutical |
| 6 | `entp_seq` | `character varying(30)` | NULL | - | 19550004 |
| 7 | `entp_no` | `character varying(30)` | NULL | - | 1302 |
| 8 | `biz_reg_no` | `character varying(20)` | NULL | 원천: BIZRNO (사업자등록번호) | 1188102477 |
| 9 | `permit_date` | `date` | NULL | 원천: ITEM_PERMIT_DATE (품목허가일자) | 1955-04-12 |
| 10 | `industry_type` | `character varying(50)` | NULL | 원천: INDUTY (업종 구분) | 의약품 |
| 11 | `item_std_code` | `character varying(30)` | NULL | 원천: PRDLST_STDR_CODE (품목기준코드) | 195500005 |
| 12 | `etc_otc_name` | `character varying(30)` | NULL | 원천: SPCLTY_PBLC (전문/일반 구분) | 전문의약품 |
| 13 | `product_type` | `text` | NULL | 원천: PRDUCT_TYPE ([01140]해열.진통.소염제 등) | [03310]혈액대용제 |
| 14 | `permit_no` | `character varying(50)` | NULL | 원천: PRDUCT_PRMISN_NO (품목허가번호) | 792 |
| 15 | `main_ingr_eng` | `text` | NULL | 원천: ITEM_INGR_NAME (영문 주성분 목록) | Glucose/Sodium Chloride |
| 16 | `main_ingr_count` | `integer` | NULL | 원천: ITEM_INGR_CNT (주성분 개수) | 2 |
| 17 | `big_image_url` | `text` | NULL | 원천: BIG_PRDT_IMG_URL (큰 제품 이미지 URL) | - |
| 18 | `permit_kind_code` | `character varying(30)` | NULL | - | 신고 |
| 19 | `cancel_date` | `date` | NULL | - | - |
| 20 | `cancel_status` | `character varying(20)` | NULL | 원천: CANCEL_NAME (허가상태) | 정상 |
| 21 | `edi_code_raw` | `text` | NULL | 원천: EDI_CODE (원문 보험코드) | 644902212,644902220 |
| 22 | `row_hash` | `character varying(64)` | NOT NULL | - | 16c53da822627567a5f513ed51bdefaf123d… |
| 23 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-09 23:54:14.606468+09:00 |
| 24 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-09 23:54:14.606468+09:00 |
| 25 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 26 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_recalls`

> **설명:** 식약처 의약품 회수·판매중지 명령 (MdcinRtrvlSleStpgeInfoService05)
> **유형:** Table · **컬럼 수:** 21 · **적재 건수:** 962 · **용량:** 744 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `recall_key` | `character varying(32)` | PK | ETL 결정적 SHA-256[:32] 키 | 4b549ca94a08316952f47adad708cccf |
| 2 | `item_seq` | `character varying(20)` | NULL | - | 202600912 |
| 3 | `item_name` | `text` | NULL | 원천: PRDUCT | 제로가드덴탈형황사방역마스크(KF94)(대형,소형)(흰색,검정색) |
| 4 | `entp_name` | `text` | NULL | 원천: ENTRPS | 주식회사 제로가드 |
| 5 | `entp_address` | `text` | NULL | 원천: ENTRPS_ADRES | 충청북도 옥천군 |
| 6 | `biz_reg_no` | `character varying(30)` | NULL | 원천: BIZRNO | 3098703526 |
| 7 | `std_code_raw` | `text` | NULL | 원천: STD_CD | - |
| 8 | `recall_reason` | `text` | NULL | 원천: RTRVL_RESN | 분진포집효율 부적합 |
| 9 | `lot_no` | `text` | NULL | 원천: MNFCTUR_NO | ZM02 |
| 10 | `manufacture_date_raw` | `character varying(50)` | NULL | 원천: MNFCTUR_DT | 20260824 |
| 11 | `shelf_life_raw` | `text` | NULL | 원천: USGPD | - |
| 12 | `package_unit` | `text` | NULL | 원천: PACKNG_UNIT | 자사포장단위 |
| 13 | `command_timestamp_raw` | `character varying(20)` | NULL | 원천: RTRVL_CMMND_DT | - |
| 14 | `command_date` | `date` | NULL | 원천: RECALL_COMMAND_DATE (DATE 정형화) | 2026-11-27 |
| 15 | `open_end_date` | `date` | NULL | 원천: OPEN_END_DATE (DATE 정형화) | 2029-11-26 |
| 16 | `remark` | `text` | NULL | 원천: RM | - |
| 17 | `row_hash` | `character varying(64)` | NOT NULL | - | bbe79773375d6018df2aab018e704fc94371… |
| 18 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-11 21:31:31.730019+09:00 |
| 19 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-11 21:31:31.730019+09:00 |
| 20 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 21 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_revaluations`

> **설명:** 식약처 의약품 재평가 정보(문헌·생동·임상 재평가 연도 및 결과 공고일)
> **유형:** Table · **컬럼 수:** 17 · **적재 건수:** 55,847 · **용량:** 22 MB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `reval_key` | `character varying(32)` | PK | - | edcd0fc31362672bd25acc2645766dfe |
| 2 | `item_seq` | `character varying(20)` | NULL | - | - |
| 3 | `item_name` | `text` | NULL | - | 씨씨엔유캅셀(로무스틴) |
| 4 | `entp_name` | `text` | NULL | - | 한국벡스팜제약(주) |
| 5 | `entp_no` | `character varying(30)` | NULL | - | 4378 |
| 6 | `biz_reg_no` | `character varying(20)` | NULL | - | 2048160875 |
| 7 | `item_no` | `character varying(50)` | NULL | - | 1 |
| 8 | `class_name` | `text` | NULL | - | 항악성종양제 |
| 9 | `permit_date` | `date` | NULL | - | 2002-04-22 |
| 10 | `reeval_type` | `character varying(100)` | NULL | - | 문헌재평가 |
| 11 | `reeval_year` | `smallint` | NULL | - | 2007 |
| 12 | `result_date` | `date` | NULL | - | 2007-09-12 |
| 13 | `row_hash` | `character varying(64)` | NOT NULL | - | 7b0a723c0937399a8cffa3a4ed3b12142688… |
| 14 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-16 09:43:02.410414+09:00 |
| 15 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-16 09:43:02.410414+09:00 |
| 16 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 17 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drugs`

> **설명:** 식약처 의약품 제품 허가정보 상세 (15095677/getDrugPrdtPrmsnDtlInq08)
> **유형:** Table · **컬럼 수:** 49 · **적재 건수:** 42,689 · **용량:** 610 MB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 201603697 |
| 2 | `item_name` | `text` | NOT NULL | - | 이토라핀정(이토프리드염산염) |
| 3 | `item_eng_name` | `text` | NULL | - | Itorapin tablet(Itopride Hydrochlori… |
| 4 | `entp_name` | `text` | NULL | - | 에스피씨(주) |
| 5 | `entp_eng_name` | `text` | NULL | - | SPC CO., LTD |
| 6 | `entp_no` | `character varying(30)` | NULL | - | 2551 |
| 7 | `biz_reg_no` | `character varying(20)` | NULL | 원천: BIZRNO (사업자등록번호) | 1138137651 |
| 8 | `consign_manufacturer` | `text` | NULL | 원천: CNSGN_MANUF (위탁제조업체) | (주)한국비엠아이 |
| 9 | `etc_otc_code` | `character varying(20)` | NULL | - | 전문의약품 |
| 10 | `permit_kind_name` | `character varying(50)` | NULL | - | 허가 |
| 11 | `product_category` | `character varying(50)` | NULL | 원천: MAKE_MATERIAL_FLAG (완제의약품/원료의약품) | 완제의약품 |
| 12 | `industry_type` | `character varying(100)` | NULL | 원천: INDUTY_TYPE (업종 구분) | 의약품 |
| 13 | `new_drug_class` | `character varying(100)` | NULL | 원천: NEWDRUG_CLASS_NAME (신약 구분) | - |
| 14 | `narcotic_kind` | `character varying(100)` | NULL | 원천: NARCOTIC_KIND_CODE (마약/향정/한외마약) | - |
| 15 | `is_rare_drug` | `boolean` | NULL | 원천: RARE_DRUG_YN (Y->TRUE, N->FALSE, 공란->NULL) | - |
| 16 | `atc_code` | `character varying(20)` | NULL | - | A03FA07 |
| 17 | `cancel_status` | `character varying(20)` | NULL | 원천: CANCEL_NAME (정상/취하/유효기간만료/취소 등) | 유효기간만료 |
| 18 | `permit_date` | `date` | NULL | 원천: ITEM_PERMIT_DATE | 2016-06-21 |
| 19 | `cancel_date` | `date` | NULL | - | 2026-06-21 |
| 20 | `change_date` | `date` | NULL | - | - |
| 21 | `reexam_target` | `text` | NULL | - | - |
| 22 | `reexam_period` | `text` | NULL | 원천: REEXAM_DATE (재심사 기간 문자열) | - |
| 23 | `data_protect_start_date` | `date` | NULL | - | - |
| 24 | `data_protect_end_date` | `date` | NULL | - | - |
| 25 | `change_history` | `text` | NULL | 원천: GBN_NAME (변경이력 요약) | - |
| 26 | `appearance` | `text` | NULL | 원천: CHART (성상) | 흰색의 원형 필름코팅정제 |
| 27 | `total_content` | `text` | NULL | - | 1정(130mg)당 |
| 28 | `package_unit` | `text` | NULL | 원천: PACK_UNIT (포장단위) | 30정/병, 500정/병 |
| 29 | `storage_method` | `text` | NULL | - | 기밀용기, 실온(1~30℃)보관 |
| 30 | `validity_period` | `text` | NULL | 원천: VALID_TERM (유효기간) | 제조일로부터 36 개월 |
| 31 | `material_raw` | `text` | NULL | 원천: MATERIAL_NAME (원료약품 및 분량 원문) | 총량 : 1정(130mg)당\|성분명 : 이토프리드염산염\|분량 … |
| 32 | `main_ingr_kor` | `text` | NULL | 원천: MAIN_ITEM_INGR (주성분 한글 원문) | [M229415]이토프리드염산염 |
| 33 | `main_ingr_eng` | `text` | NULL | - | Itopride Hydrochloride |
| 34 | `additives_raw` | `text` | NULL | 원천: INGR_NAME (첨가제 원문) | [M040450]옥수수전분\|[M083947]콜로이드성이산화규소\… |
| 35 | `edi_code_raw` | `text` | NULL | 원천: EDI_CODE | - |
| 36 | `barcode_raw` | `text` | NULL | 원천: BAR_CODE | 8806697002608,8806697002615,88066970… |
| 37 | `ee_doc_url` | `text` | NULL | 원천: EE_DOC_ID (효능효과 PDF URL) | https://nedrug.mfds.go.kr/pbp/cmn/pd… |
| 38 | `ud_doc_url` | `text` | NULL | 원천: UD_DOC_ID (용법용량 PDF URL) | https://nedrug.mfds.go.kr/pbp/cmn/pd… |
| 39 | `nb_doc_url` | `text` | NULL | 원천: NB_DOC_ID (주의사항 PDF URL) | https://nedrug.mfds.go.kr/pbp/cmn/pd… |
| 40 | `insert_file_url` | `text` | NULL | 원천: INSERT_FILE (첨부문서 URL) | - |
| 41 | `ee_doc_text` | `text` | NULL | 원천: EE_DOC_DATA (XML 정제) | 기능성소화불량으로 인한 소화기증상(복부팽만, 상복부통, 식욕부진,… |
| 42 | `ud_doc_text` | `text` | NULL | 원천: UD_DOC_DATA (XML 정제) | ○ 성인 : 이토프리드염산염으로서 1회 50 mg을 1일 3회 식… |
| 43 | `nb_doc_text` | `text` | NULL | 원천: NB_DOC_DATA (XML 정제) | 1. 다음 환자에는 투여하지 말 것. 1) 이 약 또는 이 약의 … |
| 44 | `pn_doc_text` | `text` | NULL | 원천: PN_DOC_DATA (전문가용 문서 XML 정제) | - |
| 45 | `row_hash` | `character varying(64)` | NOT NULL | - | 244b1b0a9c9124b0b00f1926ed8705d075db… |
| 46 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 00:39:32.146621+09:00 |
| 47 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-16 09:10:36.499437+09:00 |
| 48 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 49 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_dur_age`

> **설명:** 식약처 DUR 특정연령대금기 (15059486/getSpcifyAgrdeTabooInfoList03)
> **유형:** Table · **컬럼 수:** 27 · **적재 건수:** 2,770 · **용량:** 2128 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | PK | - | 95a2a7ddba333cc5e27e102936675f68 |
| 2 | `type_name` | `text` | NULL | - | 특정연령대금기 |
| 3 | `item_seq` | `character varying(20)` | NOT NULL | - | 197100097 |
| 4 | `item_name` | `text` | NULL | - | 환인벤즈트로핀정(벤즈트로핀메실산염) |
| 5 | `entp_name` | `text` | NULL | - | 환인제약(주) |
| 6 | `etc_otc_name` | `text` | NULL | - | 전문의약품 |
| 7 | `class_code` | `text` | NULL | - | 01190 |
| 8 | `class_name` | `text` | NULL | - | 기타의 중추신경용약 |
| 9 | `appearance` | `text` | NULL | 원천: CHART | 백색의 원형정제 |
| 10 | `form_name` | `text` | NULL | - | 나정 |
| 11 | `mix_type` | `text` | NULL | - | 단일 |
| 12 | `ingr_code` | `text` | NULL | - | D000440 |
| 13 | `ingr_name` | `text` | NULL | - | 벤즈트로핀메실산염 |
| 14 | `ingr_eng_name` | `text` | NULL | - | Benztropine Mesylate |
| 15 | `ingr_eng_full_name` | `text` | NULL | 원천: INGR_ENG_NAME_FULL | Benztropine Mesylate(벤즈트로핀메실산염) |
| 16 | `mix_ingr` | `text` | NULL | - | - |
| 17 | `main_ingr` | `text` | NULL | - | [M247864]벤즈트로핀메실산염 |
| 18 | `prohibit_content` | `text` | NULL | 원천: PROHBT_CONTENT | 생명을 위협하는 경우를 제외하고는 3세 미만 소아에 사용하지 말 … |
| 19 | `remark` | `text` | NULL | - | - |
| 20 | `permit_date` | `date` | NULL | 원천: ITEM_PERMIT_DATE | 1971-02-02 |
| 21 | `notice_date` | `date` | NULL | 원천: NOTIFICATION_DATE | 2014-01-09 |
| 22 | `change_date` | `date` | NULL | - | 2013-11-27 |
| 23 | `row_hash` | `character varying(64)` | NOT NULL | - | e5b8246b299ecd8c72b1f2718d73419191e6… |
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 00:59:05.080187+09:00 |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 00:59:05.080187+09:00 |
| 26 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_dur_dosage`

> **설명:** 식약처 DUR 용량주의 (15059486/getCpctyAtentInfoList03)
> **유형:** Table · **컬럼 수:** 27 · **적재 건수:** 6,400 · **용량:** 4360 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | PK | - | 92882393d55caaabd41a4b27acb85b4e |
| 2 | `type_name` | `text` | NULL | - | 용량주의 |
| 3 | `item_seq` | `character varying(20)` | NOT NULL | - | 198600630 |
| 4 | `item_name` | `text` | NULL | - | 카프릴정12.5밀리그람(캅토프릴)수출명;Captolongtable… |
| 5 | `entp_name` | `text` | NULL | - | (주)보령 |
| 6 | `etc_otc_name` | `text` | NULL | - | 전문의약품 |
| 7 | `class_code` | `text` | NULL | - | 02140 |
| 8 | `class_name` | `text` | NULL | - | 혈압강하제 |
| 9 | `appearance` | `text` | NULL | - | 이 약은 흰색 원형정제이다. |
| 10 | `form_name` | `text` | NULL | - | 나정 |
| 11 | `mix_type` | `text` | NULL | - | 단일 |
| 12 | `ingr_code` | `text` | NULL | - | D000176 |
| 13 | `ingr_name` | `text` | NULL | - | 캅토프릴 |
| 14 | `ingr_eng_name` | `text` | NULL | - | Captopril |
| 15 | `ingr_eng_full_name` | `text` | NULL | - | Captopril(캅토프릴) |
| 16 | `mix_ingr` | `text` | NULL | - | - |
| 17 | `main_ingr` | `text` | NULL | - | [M081550]캅토프릴 |
| 18 | `prohibit_content` | `text` | NULL | - | - |
| 19 | `remark` | `text` | NULL | - | - |
| 20 | `permit_date` | `date` | NULL | - | 1986-12-22 |
| 21 | `notice_date` | `date` | NULL | - | 2013-07-03 |
| 22 | `change_date` | `date` | NULL | - | 2020-12-29 |
| 23 | `row_hash` | `character varying(64)` | NOT NULL | - | c7261b51716be1f39f3dcba6509ef93068e9… |
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 01:00:27.151069+09:00 |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 01:00:27.151069+09:00 |
| 26 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_dur_duration`

> **설명:** 식약처 DUR 투여기간주의 (15059486/getMdctnPdAtentInfoList03)
> **유형:** Table · **컬럼 수:** 27 · **적재 건수:** 461 · **용량:** 640 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | PK | - | c0758d862b77b1e3f1eeaaae482217c0 |
| 2 | `type_name` | `text` | NULL | - | 투여기간주의 |
| 3 | `item_seq` | `character varying(20)` | NOT NULL | - | 197200484 |
| 4 | `item_name` | `text` | NULL | - | 맥페란정(메토클로프라미드) |
| 5 | `entp_name` | `text` | NULL | - | 동화약품(주) |
| 6 | `etc_otc_name` | `text` | NULL | - | 전문의약품 |
| 7 | `class_code` | `text` | NULL | - | 02390 |
| 8 | `class_name` | `text` | NULL | - | 기타의 소화기관용약 |
| 9 | `appearance` | `text` | NULL | - | 흰색의 원형 필름코팅정 |
| 10 | `form_name` | `text` | NULL | - | 필름코팅정 |
| 11 | `mix_type` | `text` | NULL | - | 단일 |
| 12 | `ingr_code` | `text` | NULL | - | D000425 |
| 13 | `ingr_name` | `text` | NULL | - | 메토클로프라미드 |
| 14 | `ingr_eng_name` | `text` | NULL | - | Metoclopramide |
| 15 | `ingr_eng_full_name` | `text` | NULL | - | Metoclopramide(메토클로프라미드) |
| 16 | `mix_ingr` | `text` | NULL | - | - |
| 17 | `main_ingr` | `text` | NULL | - | [M050465]메토클로프라미드 |
| 18 | `prohibit_content` | `text` | NULL | - | - |
| 19 | `remark` | `text` | NULL | - | - |
| 20 | `permit_date` | `date` | NULL | - | 1972-02-10 |
| 21 | `notice_date` | `date` | NULL | - | 2015-03-31 |
| 22 | `change_date` | `date` | NULL | - | 2014-01-03 |
| 23 | `row_hash` | `character varying(64)` | NOT NULL | - | 9856fc3053f03010625e3863fe393e1084a8… |
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 01:00:54.994278+09:00 |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 01:00:54.994278+09:00 |
| 26 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_dur_efficacy_dup`

> **설명:** 식약처 DUR 효능군중복주의 (15059486/getEfcyDplctInfoList03)
> **유형:** Table · **컬럼 수:** 34 · **적재 건수:** 7,094 · **용량:** 5968 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | PK | - | ccd3958a088d09d995372599874f5feb |
| 2 | `dur_seq` | `text` | NULL | - | 2463 |
| 3 | `type_name` | `text` | NULL | - | 효능군중복 |
| 4 | `item_seq` | `character varying(20)` | NOT NULL | - | 199400486 |
| 5 | `item_name` | `text` | NULL | - | 에어탈정(아세클로페낙) |
| 6 | `entp_name` | `text` | NULL | - | (주)대웅제약 |
| 7 | `biz_reg_no` | `text` | NULL | 원천: BIZRNO | 1248601143 |
| 8 | `etc_otc_code` | `text` | NULL | - | 02 |
| 9 | `etc_otc_name` | `text` | NULL | - | 전문의약품 |
| 10 | `class_code` | `text` | NULL | - | 01140 |
| 11 | `class_name` | `text` | NULL | - | 해열.진통.소염제 |
| 12 | `appearance` | `text` | NULL | 원천: CHART | 흰색의 원형 필름코팅정제 |
| 13 | `form_code` | `text` | NULL | - | 010201 |
| 14 | `form_code_name` | `text` | NULL | - | 필름코팅정 |
| 15 | `form_name` | `text` | NULL | - | 필름코팅정 |
| 16 | `mix_type` | `text` | NULL | 원천: MIX | 단일 |
| 17 | `ingr_code` | `text` | NULL | - | D000739 |
| 18 | `ingr_name` | `text` | NULL | - | 아세클로페낙 |
| 19 | `ingr_eng_name` | `text` | NULL | - | Aceclofenac |
| 20 | `ingr_eng_full_name` | `text` | NULL | - | Aceclofenac(아세클로페낙) |
| 21 | `mix_ingr` | `text` | NULL | - | - |
| 22 | `main_ingr` | `text` | NULL | - | [M040359]아세클로페낙 |
| 23 | `effect_group_name` | `text` | NULL | 원천: EFFECT_NAME (효능군명) | 해열진통소염제 |
| 24 | `series_name` | `text` | NULL | 원천: SERS_NAME (계열명) | 비스테로이드성 소염제 |
| 25 | `prohibit_content` | `text` | NULL | 원천: PROHBT_CONTENT | - |
| 26 | `remark` | `text` | NULL | - | - |
| 27 | `permit_date` | `date` | NULL | 원천: ITEM_PERMIT_DATE | 1994-10-08 |
| 28 | `notice_date` | `date` | NULL | 원천: NOTIFICATION_DATE | 2012-08-31 |
| 29 | `change_date` | `date` | NULL | - | 2026-03-22 |
| 30 | `row_hash` | `character varying(64)` | NOT NULL | - | f4571244661e8dd4271ea2956ac93a864965… |
| 31 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 01:01:10.229671+09:00 |
| 32 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 01:01:10.229671+09:00 |
| 33 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 34 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_dur_elderly`

> **설명:** 식약처 DUR 노인주의 (15059486/getOdsnAtentInfoList03)
> **유형:** Table · **컬럼 수:** 27 · **적재 건수:** 2,299 · **용량:** 1568 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | PK | - | 118e3a25cd0aa07b14eb4ea2d5e1b5ae |
| 2 | `type_name` | `text` | NULL | - | 노인주의 |
| 3 | `item_seq` | `character varying(20)` | NOT NULL | - | 196000010 |
| 4 | `item_name` | `text` | NULL | - | 페니라민주사(클로르페니라민말레산염) |
| 5 | `entp_name` | `text` | NULL | - | (주)유한양행 |
| 6 | `etc_otc_name` | `text` | NULL | - | 전문의약품 |
| 7 | `class_code` | `text` | NULL | - | 01410 |
| 8 | `class_name` | `text` | NULL | - | 항히스타민제 |
| 9 | `appearance` | `text` | NULL | - | 무색 투명한 액이 충전된 앰플 |
| 10 | `form_name` | `text` | NULL | - | 용액주사제 |
| 11 | `mix_type` | `text` | NULL | - | 단일 |
| 12 | `ingr_code` | `text` | NULL | - | D000893 |
| 13 | `ingr_name` | `text` | NULL | - | 클로르페니라민 |
| 14 | `ingr_eng_name` | `text` | NULL | - | Chlorpheniramine |
| 15 | `ingr_eng_full_name` | `text` | NULL | - | Chlorpheniramine(클로르페니라민) |
| 16 | `mix_ingr` | `text` | NULL | - | [M223211]클로르페니라민말레산염 |
| 17 | `main_ingr` | `text` | NULL | - | [M223211]클로르페니라민말레산염 |
| 18 | `prohibit_content` | `text` | NULL | - | - |
| 19 | `remark` | `text` | NULL | - | - |
| 20 | `permit_date` | `date` | NULL | - | 1960-07-21 |
| 21 | `notice_date` | `date` | NULL | - | 2020-09-24 |
| 22 | `change_date` | `date` | NULL | - | 2014-05-21 |
| 23 | `row_hash` | `character varying(64)` | NOT NULL | - | 621ec5ddd6eeac7c0955f9eaa48f90adba5c… |
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 01:00:13.025499+09:00 |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 01:00:13.025499+09:00 |
| 26 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_dur_ingr_combo`

> **설명:** 식약처 DUR 성분 병용금기 (15056780/getUsjntTabooInfoList02)
> **유형:** Table · **컬럼 수:** 25 · **적재 건수:** 1,838 · **용량:** 1504 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `combo_key` | `character varying(32)` | PK | - | dad1e779b47fc2313937fd68a8a1fdc6 |
| 2 | `type_name` | `text` | NULL | - | 병용금기 |
| 3 | `ingr_code` | `character varying(20)` | NOT NULL | - | D000762 |
| 4 | `ingr_kor_name` | `text` | NULL | - | 이트라코나졸 |
| 5 | `ingr_eng_name` | `text` | NULL | - | Itraconazole |
| 6 | `mix_type` | `text` | NULL | - | 단일 |
| 7 | `mix_ingr` | `text` | NULL | 원천: MIX | - |
| 8 | `origin_raw` | `text` | NULL | 원천: ORI ([Mxxxxxx] 원료코드 목록) | [M083733]이트라코나졸제피과립/[M083734]이트라코나졸/… |
| 9 | `ingr_class` | `text` | NULL | 원천: CLASS | [06290]기타의 화학요법제 |
| 10 | `mixture_ingr_code` | `character varying(20)` | NOT NULL | - | D000027 |
| 11 | `mixture_ingr_kor_name` | `text` | NULL | - | 심바스타틴 |
| 12 | `mixture_ingr_eng_name` | `text` | NULL | - | Simvastatin |
| 13 | `mixture_mix_type` | `text` | NULL | - | 단일 |
| 14 | `mixture_mix_ingr` | `text` | NULL | 원천: MIXTURE_MIX | - |
| 15 | `mixture_origin_raw` | `text` | NULL | 원천: MIXTURE_ORI | [M089710]심바스타틴 |
| 16 | `mixture_class` | `text` | NULL | - | [02180]동맥경화용제 |
| 17 | `prohibit_content` | `text` | NULL | 원천: PROHBT_CONTENT | 횡문근융해증 |
| 18 | `remark` | `text` | NULL | - | - |
| 19 | `status_name` | `character varying(20)` | NULL | 원천: DEL_YN (정상/삭제) | 정상 |
| 20 | `notice_date` | `date` | NULL | 원천: NOTIFICATION_DATE | 2009-03-03 |
| 21 | `row_hash` | `character varying(64)` | NOT NULL | - | 7d4234dffa399281be59c8a8f40c2be35957… |
| 22 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 07:19:37.490696+09:00 |
| 23 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 07:19:37.490696+09:00 |
| 24 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 25 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_dur_ingr_rules`

> **설명:** 식약처 DUR 성분정보 6종(임부등급·1일최대용량·최대투여기간·연령기준·노인·효능군중복) 정형 규칙
> **유형:** Table · **컬럼 수:** 27 · **적재 건수:** 3,136 · **용량:** 2808 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `ingr_rule_key` | `character varying(32)` | PK | - | 1ab17f2bdbe60c7f9e080b3f4cc87bc6 |
| 2 | `dur_type` | `character varying(20)` | NOT NULL | DUR 규칙 구분(pregnancy/dosage/duration/elderly/age/efficacy_dup) | pregnancy |
| 3 | `dur_seq` | `character varying(30)` | NULL | - | 1893 |
| 4 | `type_name` | `character varying(50)` | NULL | - | 임부금기 |
| 5 | `ingr_code` | `character varying(20)` | NOT NULL | 식약처 DUR 성분코드(Dxxxxxx) | D000100 |
| 6 | `ingr_name` | `text` | NULL | - | 프로게스테론 |
| 7 | `ingr_eng_name` | `text` | NULL | - | Progesterone |
| 8 | `mix_type` | `character varying(30)` | NULL | - | 단일 |
| 9 | `mix_ingr` | `text` | NULL | - | - |
| 10 | `ori_ingr` | `text` | NULL | - | [M040719]프로게스테론/[M086429]미분화프로게스테론/[… |
| 11 | `class_name` | `text` | NULL | - | [02470]난포호르몬제 및 황체호르몬제 |
| 12 | `form_name` | `text` | NULL | - | 연질캡슐제, 현탁상/유화주사제/용액용분말주사제/서방성현탁액용분말주… |
| 13 | `grade` | `character varying(30)` | NULL | 임부금기 등급(1등급/2등급) | 1등급 |
| 14 | `max_qty` | `text` | NULL | 1일 최대 투여용량 기준 | - |
| 15 | `max_dosage_term` | `character varying(100)` | NULL | 최대 투여기간 기준 | - |
| 16 | `age_base` | `character varying(100)` | NULL | 특정연령대 금기 기준 연령 | - |
| 17 | `effect_code` | `text` | NULL | - | - |
| 18 | `series_name` | `text` | NULL | - | - |
| 19 | `prohibit_content` | `text` | NULL | - | 임부에 대한 안전성 미확립. |
| 20 | `remark` | `text` | NULL | - | 경구 |
| 21 | `status_name` | `character varying(20)` | NULL | - | 정상 |
| 22 | `notice_date` | `date` | NULL | - | 2008-12-11 |
| 23 | `row_hash` | `character varying(64)` | NOT NULL | - | 3afc7e371c8447719061b6f44d1befc7d174… |
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-17 16:23:10.101583+09:00 |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-17 16:23:10.101583+09:00 |
| 26 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_dur_pregnancy`

> **설명:** 식약처 DUR 임부금기 (15059486/getPwnmTabooInfoList03)
> **유형:** Table · **컬럼 수:** 27 · **적재 건수:** 15,791 · **용량:** 13 MB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | PK | - | 7b7ada739cd8d24853824b7d40c49050 |
| 2 | `type_name` | `text` | NULL | - | 임부금기 |
| 3 | `item_seq` | `character varying(20)` | NOT NULL | - | 197000102 |
| 4 | `item_name` | `text` | NULL | - | 대원아미노필린정(아미노필린수화물) |
| 5 | `entp_name` | `text` | NULL | - | 대원제약(주) |
| 6 | `etc_otc_name` | `text` | NULL | - | 전문의약품 |
| 7 | `class_code` | `text` | NULL | - | 02110 |
| 8 | `class_name` | `text` | NULL | - | 강심제 |
| 9 | `appearance` | `text` | NULL | - | 백색 또는 약간 황색의 정제(수출용 : 백색 또는 약간 황색의 타… |
| 10 | `form_name` | `text` | NULL | - | 나정 |
| 11 | `mix_type` | `text` | NULL | - | 단일 |
| 12 | `ingr_code` | `text` | NULL | - | D000145 |
| 13 | `ingr_name` | `text` | NULL | - | 아미노필린 |
| 14 | `ingr_eng_name` | `text` | NULL | - | Aminophylline |
| 15 | `ingr_eng_full_name` | `text` | NULL | - | Aminophylline(아미노필린) |
| 16 | `mix_ingr` | `text` | NULL | - | - |
| 17 | `main_ingr` | `text` | NULL | - | [M223100]아미노필린수화물 |
| 18 | `prohibit_content` | `text` | NULL | - | 동물실험에서 기형발생 보고 및 신생아 구토, 신경과민 가능(테오필… |
| 19 | `remark` | `text` | NULL | - | - |
| 20 | `permit_date` | `date` | NULL | - | 1970-02-11 |
| 21 | `notice_date` | `date` | NULL | - | 2013-07-12 |
| 22 | `change_date` | `date` | NULL | - | 2020-09-03 |
| 23 | `row_hash` | `character varying(64)` | NOT NULL | - | a45d3b9ffe1a4ce1f3208bc8ae2c2a95303d… |
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 00:59:14.724266+09:00 |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 00:59:14.724266+09:00 |
| 26 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_dur_split`

> **설명:** 식약처 DUR 서방정분할주의 (15059486/getSeobangjeongPartitnAtentInfoList03)
> **유형:** Table · **컬럼 수:** 22 · **적재 건수:** 2,193 · **용량:** 1360 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | PK | - | b18d780975a4ab30a655d84bed17f99d |
| 2 | `type_name` | `text` | NULL | - | 분할주의 |
| 3 | `item_seq` | `character varying(20)` | NOT NULL | - | 197100081 |
| 4 | `item_name` | `text` | NULL | - | 키모랄에스정 |
| 5 | `entp_name` | `text` | NULL | - | (주)에이프로젠바이오로직스 |
| 6 | `biz_reg_no` | `text` | NULL | 원천: BIZRNO | 2188100518 |
| 7 | `etc_otc_name` | `text` | NULL | - | 일반의약품 |
| 8 | `class_code` | `text` | NULL | - | 03950 |
| 9 | `class_name` | `text` | NULL | - | 효소제제 |
| 10 | `appearance` | `text` | NULL | 원천: CHART | 내수용 : 연녹색의 원형 장용성 필름코팅정, 수출용 : 적색의 원… |
| 11 | `form_code_name` | `text` | NULL | - | 장용성필름코팅정 |
| 12 | `mix_type` | `text` | NULL | 원천: MIX | 복합 |
| 13 | `main_ingr` | `text` | NULL | - | [M051649]결정트립신/[M095415]브로멜라인/[M0954… |
| 14 | `prohibit_content` | `text` | NULL | 원천: PROHBT_CONTENT | 분할불가 |
| 15 | `remark` | `text` | NULL | - | - |
| 16 | `permit_date` | `date` | NULL | 원천: ITEM_PERMIT_DATE | - |
| 17 | `change_date` | `date` | NULL | - | 2021-06-29 |
| 18 | `row_hash` | `character varying(64)` | NOT NULL | - | 098e638c7a1dad9aee663a398d43aa65b3c1… |
| 19 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 01:02:10.686940+09:00 |
| 20 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 01:02:10.686940+09:00 |
| 21 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 22 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_safety_letters`

> **설명:** 식약처 의약품 안전성 서한·속보 원문 및 첨부파일 URL
> **유형:** Table · **컬럼 수:** 17 · **적재 건수:** 322 · **용량:** 448 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `letter_no` | `character varying(30)` | PK | - | 517 |
| 2 | `title` | `text` | NOT NULL | - | 의약품 안전성 서한 배포 알림 |
| 3 | `notice_no` | `character varying(60)` | NULL | - | - |
| 4 | `div_code` | `character varying(20)` | NULL | - | 01 |
| 5 | `div_name` | `character varying(50)` | NULL | - | 안전성서한 |
| 6 | `notice_date` | `date` | NULL | - | 2026-11-10 |
| 7 | `open_start_date` | `date` | NULL | - | 2026-11-10 |
| 8 | `summary` | `text` | NULL | - | - |
| 9 | `content` | `text` | NULL | - | 1. 미국 식품의약품국(FDA)에서 발표한 글루카곤유사펩타이드-1… |
| 10 | `action_detail` | `text` | NULL | - | - |
| 11 | `dept_name` | `character varying(100)` | NULL | - | 의약품안전과 |
| 12 | `attach_file_url` | `text` | NULL | - | https://nedrug.mfds.go.kr/cmn/edms/d… |
| 13 | `row_hash` | `character varying(64)` | NOT NULL | - | 96ffa9d3170b2f3dc6440cefe0417bdf53e8… |
| 14 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-16 09:20:36.116394+09:00 |
| 15 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-16 09:20:36.116394+09:00 |
| 16 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 17 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_supply_shortages`

> **설명:** 식약처 의약품 공급부족 보고 정보(품목기준코드·보고일자·표준코드 목록)
> **유형:** Table · **컬럼 수:** 13 · **적재 건수:** 721 · **용량:** 416 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `shortage_key` | `character varying(32)` | PK | - | eead28c8c62aa91ad9594ccdf13eca5e |
| 2 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 | 201201278 |
| 3 | `item_name` | `text` | NULL | - | 비사진나잘스프레이(덱스판테놀) |
| 4 | `entp_name` | `text` | NULL | - | 동아제약(주) |
| 5 | `biz_reg_no` | `character varying(20)` | NULL | - | 2048100130 |
| 6 | `std_codes_raw` | `text` | NULL | 연관 표준바코드·보험코드 원문 목록 | 8806265001705,8806425067602,88062650… |
| 7 | `report_date` | `date` | NULL | 공급부족 보고일자 | 2024-07-10 |
| 8 | `report_date_raw` | `character varying(30)` | NULL | - | 20240710 |
| 9 | `row_hash` | `character varying(64)` | NOT NULL | - | 1a62f5e3c9a11887052278c298c07ade132f… |
| 10 | `first_seen_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-17 16:23:51.972015+09:00 |
| 11 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-17 16:23:51.972015+09:00 |
| 12 | `is_deleted` | `boolean` | NOT NULL | - | False |
| 13 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

---

## `core` 스키마 상세 (8개)

### `core.drug_admin_disposition_links`

> **설명:** 국내 허가 의약품(item_seq) ↔ 식약처 행정처분(adm_disps_seq) 다중 품목코드 분해 브리지
> **유형:** Table · **컬럼 수:** 6 · **적재 건수:** 101 · **용량:** 72 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 198501421 |
| 2 | `adm_disps_seq` | `character varying(30)` | PK | - | 2026006175 |
| 3 | `match_type` | `character varying(20)` | NOT NULL | - | ITEM_SEQ |
| 4 | `row_hash` | `character varying(64)` | NULL | - | 0eb3975a75fc2a120457f2f31f33c1d31f2a… |
| 5 | `loaded_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-17 16:23:57.168131+09:00 |
| 6 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-17 16:23:57.168131+09:00 |

### `core.drug_disease_links`

> **설명:** 식약처 허가 효능·효과 텍스트 기반 연관 KCD 상병코드 매핑 테이블
> **유형:** Table · **컬럼 수:** 8 · **적재 건수:** 149,137 · **용량:** 61 MB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 201801782 |
| 2 | `disease_code` | `character varying(20)` | PK | - | G30 |
| 3 | `matched_term` | `text` | NOT NULL | - | 알츠하이머형 치매 |
| 4 | `match_source` | `character varying(10)` | NOT NULL | - | SYNONYM |
| 5 | `match_score` | `smallint` | NOT NULL | - | 108 |
| 6 | `row_hash` | `character varying(64)` | NULL | - | 73ad15ea67198157d1b582dd77f28dbb073c… |
| 7 | `loaded_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-16 17:23:18.147565+09:00 |
| 8 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-16 17:23:18.147565+09:00 |

### `core.drug_ingredients`

> **설명:** 식약처 허가 주성분·첨가제 및 원료코드(Mxxxxxx) 분리 파생 테이블
> **유형:** Table · **컬럼 수:** 8 · **적재 건수:** 391,539 · **용량:** 124 MB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 195700007 |
| 2 | `role` | `character varying(10)` | PK | - | MAIN |
| 3 | `raw_code` | `character varying(20)` | PK | - | M040534 |
| 4 | `ingr_name` | `text` | PK | - | 주사용수 |
| 5 | `display_order` | `smallint` | NOT NULL | - | 1 |
| 6 | `row_hash` | `character varying(64)` | NULL | - | dc581b14edbe8bb3b02c602e600ea4e0c22b… |
| 7 | `loaded_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 21:22:02.097689+09:00 |
| 8 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 21:22:02.097689+09:00 |

### `core.drug_materials`

> **설명:** 식약처 원료약품 및 분량 원문(material_raw) 정형 파생 테이블
> **유형:** Table · **컬럼 수:** 11 · **적재 건수:** 94,069 · **용량:** 23 MB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 195700007 |
| 2 | `seq_no` | `smallint` | PK | - | 1 |
| 3 | `total_qty` | `text` | NULL | - | - |
| 4 | `ingr_name` | `text` | NOT NULL | - | 주사용수 |
| 5 | `amount` | `character varying(100)` | NULL | - | . |
| 6 | `unit` | `character varying(100)` | NULL | - | 밀리리터 |
| 7 | `standard` | `character varying(100)` | NULL | - | KP |
| 8 | `ingr_info` | `text` | NULL | - | - |
| 9 | `row_hash` | `character varying(64)` | NULL | - | 3a7989f8f01c07d609dc0e5e80d139339719… |
| 10 | `loaded_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 21:22:02.097689+09:00 |
| 11 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 21:22:02.097689+09:00 |

### `core.drug_monograph_links`

> **설명:** 국내 품목(item_seq)과 OpenFDA 성분 모노그래프(src.ext_ingr_monographs) N:M 브릿지
> **유형:** Table · **컬럼 수:** 7 · **적재 건수:** 46,926 · **용량:** 11 MB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 202603763 |
| 2 | `monograph_key` | `character varying(255)` | PK | - | 3A3U0GI71G |
| 3 | `raw_ingr_norm` | `character varying(255)` | NOT NULL | - | magnesium oxide |
| 4 | `display_order` | `smallint` | NOT NULL | - | 1 |
| 5 | `row_hash` | `character varying(64)` | NULL | - | 5d26e0104e98500f0b58460bf8bdb96f64cf… |
| 6 | `loaded_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-11 21:14:49.384988+09:00 |
| 7 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-11 21:14:49.384988+09:00 |

### `core.drug_safety_letter_links`

> **설명:** 국내 품목(item_seq) ↔ 식약처 안전성 서한(letter_no) 제품명·주성분 매핑 브리지
> **유형:** Table · **컬럼 수:** 7 · **적재 건수:** 20,696 · **용량:** 4392 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 201402285 |
| 2 | `letter_no` | `character varying(30)` | PK | - | 405 |
| 3 | `matched_term` | `text` | NOT NULL | - | 리포빈주 |
| 4 | `match_type` | `character varying(20)` | NOT NULL | - | ITEM_NAME |
| 5 | `row_hash` | `character varying(64)` | NULL | - | 4f6f657c31ff2159df010b866af22ac7204e… |
| 6 | `loaded_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-16 09:50:25.100752+09:00 |
| 7 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-16 09:50:25.100752+09:00 |

### `core.drug_sections`

> **설명:** 식약처 허가 원문(EE/UD/NB/PN) 섹션 구조화 및 신·간장애 스니펫 파생 테이블
> **유형:** Table · **컬럼 수:** 15 · **적재 건수:** 458,865 · **용량:** 1138 MB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 201103928 |
| 2 | `doc_type` | `character varying(10)` | PK | - | EE |
| 3 | `section_seq` | `smallint` | PK | - | 1 |
| 4 | `section_code` | `character varying(30)` | NOT NULL | - | EFFICACY |
| 5 | `section_group` | `character varying(10)` | NOT NULL | - | SUMMARY |
| 6 | `section_title` | `text` | NOT NULL | - | 효능·효과 |
| 7 | `content` | `text` | NOT NULL | - | 임신기간이 34주 미만인 조산아에서 혈역학적으로 유의한 동맥관 개… |
| 8 | `has_renal_info` | `boolean` | NOT NULL | - | False |
| 9 | `has_hepatic_info` | `boolean` | NOT NULL | - | False |
| 10 | `renal_snippet` | `text` | NULL | - | - |
| 11 | `hepatic_snippet` | `text` | NULL | - | - |
| 12 | `row_hash` | `character varying(64)` | NULL | - | 750d24cfeef54b9afaf8164a7fa19533f957… |
| 13 | `loaded_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-10 21:22:59.281285+09:00 |
| 14 | `updated_at` | `timestamp with time zone` | NOT NULL | - | 2026-12-16 09:46:45.892804+09:00 |
| 15 | `content_html` | `text` | NULL | 식약처 공식 XML 표(<table>) nh3 살균 HTML (표 포함 섹션 전용) | - |

### `core.ingr_monograph_summaries`

> **설명:** OpenFDA 성분 모노그래프 국문 구조화 요약 저장 테이블 (src 원천 계층과 분리)
> **유형:** Table · **컬럼 수:** 6 · **적재 건수:** 0 · **용량:** 88 kB

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `monograph_key` | `character varying(255)` | PK | - | - |
| 2 | `summary_kor` | `jsonb` | NOT NULL | - | - |
| 3 | `model_name` | `character varying(64)` | NULL | - | - |
| 4 | `row_hash` | `character varying(64)` | NULL | - | - |
| 5 | `loaded_at` | `timestamp with time zone` | NOT NULL | - | - |
| 6 | `updated_at` | `timestamp with time zone` | NOT NULL | - | - |

---

## `gold` 스키마 상세 (36개)

### `gold.mv_drug_code_packages`

> **설명:** gold.mv_drug_code_packages
> **유형:** Materialized View · **컬럼 수:** 20 · **적재 건수:** 312,086 · **용량:** 81 MB
> **의존 원천 (`pg_depend`):** `gold.v_hira_dgamt_latest`, `gold.v_hira_std_latest_codes`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 200503021 |
| 2 | `kd_barcode` | `character varying(13)` | NULL | - | 8806650000511 |
| 3 | `rep_kd_barcode` | `character varying(13)` | NULL | - | 8806650000504 |
| 4 | `edi_code` | `character varying(9)` | NULL | - | 665000051 |
| 5 | `std_name` | `text` | NULL | - | 경보세포탁심나트륨주0.5그램(수출용) |
| 6 | `drug_spec` | `text` | NULL | - | 0.5그램 |
| 7 | `pack_total_qty` | `integer` | NULL | - | 1 |
| 8 | `pack_form` | `text` | NULL | - | Vial |
| 9 | `hira_pay_type` | `character varying(20)` | NULL | - | 삭제 |
| 10 | `hira_max_price` | `bigint` | NULL | - | - |
| 11 | `hira_spec` | `character varying(50)` | NULL | - | 1 |
| 12 | `hira_unit` | `character varying(30)` | NULL | - | 병 |
| 13 | `subst_possible_type` | `character varying(30)` | NULL | - | - |
| 14 | `sell_expect_date` | `date` | NULL | - | - |
| 15 | `low_price_ess_type` | `character varying(30)` | NULL | - | - |
| 16 | `special_mgmt_type` | `character varying(60)` | NULL | - | 해당사항없음 |
| 17 | `is_safety_otc` | `boolean` | NULL | - | False |
| 18 | `is_special_drug` | `boolean` | NULL | - | False |
| 19 | `apply_start_date` | `date` | NULL | - | 2018-03-01 |
| 20 | `apply_end_date` | `date` | NULL | - | 2024-07-08 |

### `gold.mv_drug_dur_combo`

> **설명:** gold.mv_drug_dur_combo
> **유형:** Materialized View · **컬럼 수:** 12 · **적재 건수:** 280,827 · **용량:** 113 MB
> **의존 원천 (`pg_depend`):** `gold.v_dur_combo_bidirectional`, `src.mfds_drug_main_ingrs`, `src.mfds_drugs`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 195700013 |
| 2 | `item_name` | `text` | NULL | - | 제일에페드린염산염주사액4% |
| 3 | `combo_key` | `character varying(32)` | NULL | - | 0c14a0d81866bd69163067d5152a1619 |
| 4 | `base_ingr_code` | `character varying(20)` | NULL | - | D000155 |
| 5 | `base_ingr_kor_name` | `text` | NULL | - | 에페드린 |
| 6 | `target_ingr_code` | `character varying(20)` | NULL | - | D000429 |
| 7 | `target_ingr_kor_name` | `text` | NULL | - | 모클로베미드 |
| 8 | `target_ingr_eng_name` | `text` | NULL | - | Moclobemide |
| 9 | `target_class` | `text` | NULL | - | [01170]정신신경용제 |
| 10 | `prohibit_content` | `text` | NULL | - | 고혈압, 빈맥 유발 |
| 11 | `remark` | `text` | NULL | - | - |
| 12 | `notice_date` | `date` | NULL | - | 2008-04-01 |

### `gold.mv_drug_flags`

> **설명:** gold.mv_drug_flags
> **유형:** Materialized View · **컬럼 수:** 23 · **적재 건수:** 42,670 · **용량:** 7448 kB
> **의존 원천 (`pg_depend`):** `core.drug_admin_disposition_links`, `core.drug_disease_links`, `core.drug_ingredients`, `core.drug_monograph_links`, `core.drug_safety_letter_links`, `core.drug_sections`, `gold.mv_drug_dur_combo`, `src.hira_std_code_master`, `src.hira_supply_report_targets`, `src.mfds_admin_dispositions`, `src.mfds_drug_bundles`, `src.mfds_drug_domestic_patents`, `src.mfds_drug_patents`, `src.mfds_drug_recalls`, `src.mfds_drug_revaluations`, `src.mfds_drugs`, `src.mfds_safety_letters`, `src.mfds_supply_shortages`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 201603697 |
| 2 | `recall_count` | `integer` | NULL | - | 0 |
| 3 | `has_active_recall` | `boolean` | NULL | - | False |
| 4 | `latest_recall_date` | `date` | NULL | - | - |
| 5 | `has_renal_info` | `boolean` | NULL | - | False |
| 6 | `has_hepatic_info` | `boolean` | NULL | - | True |
| 7 | `parsed_main_ingr_count` | `integer` | NULL | - | 1 |
| 8 | `additive_count` | `integer` | NULL | - | 6 |
| 9 | `dur_combo_count` | `integer` | NULL | - | 0 |
| 10 | `disease_link_count` | `integer` | NULL | - | 4 |
| 11 | `monograph_count` | `integer` | NULL | - | 0 |
| 12 | `has_monograph` | `boolean` | NULL | - | False |
| 13 | `bundle_count` | `integer` | NULL | - | 12 |
| 14 | `patent_count` | `integer` | NULL | - | 0 |
| 15 | `reval_count` | `integer` | NULL | - | 0 |
| 16 | `safety_letter_count` | `integer` | NULL | - | 0 |
| 17 | `supply_shortage_count` | `integer` | NULL | - | 0 |
| 18 | `has_recent_supply_shortage` | `boolean` | NULL | - | False |
| 19 | `latest_supply_shortage_date` | `date` | NULL | - | - |
| 20 | `is_supply_report_target` | `boolean` | NULL | - | False |
| 21 | `supply_report_year` | `smallint` | NULL | - | - |
| 22 | `admin_disposition_count` | `integer` | NULL | - | 0 |
| 23 | `has_active_admin_disposition` | `boolean` | NULL | - | False |

### `gold.mv_drug_master`

> **설명:** gold.mv_drug_master
> **유형:** Materialized View · **컬럼 수:** 75 · **적재 건수:** 42,670 · **용량:** 74 MB
> **의존 원천 (`pg_depend`):** `gold.v_dur_rules_all`, `gold.v_hira_dgamt_latest`, `gold.v_hira_std_latest_codes`, `src.hira_atc_master`, `src.hira_ingr_master`, `src.mfds_drug_bioeq`, `src.mfds_drug_comp`, `src.mfds_drug_guides`, `src.mfds_drug_idents`, `src.mfds_drug_prmsn_list`, `src.mfds_drugs`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 201603697 |
| 2 | `item_name` | `text` | NULL | - | 이토라핀정(이토프리드염산염) |
| 3 | `item_eng_name` | `text` | NULL | - | Itorapin tablet(Itopride Hydrochlori… |
| 4 | `entp_name` | `text` | NULL | - | 에스피씨(주) |
| 5 | `entp_eng_name` | `text` | NULL | - | SPC CO., LTD |
| 6 | `etc_otc_name` | `text` | NULL | - | 전문의약품 |
| 7 | `cancel_status` | `character varying(20)` | NULL | - | 유효기간만료 |
| 8 | `is_active_permit` | `boolean` | NULL | - | False |
| 9 | `permit_date` | `date` | NULL | - | 2016-06-21 |
| 10 | `cancel_date` | `date` | NULL | - | 2026-06-21 |
| 11 | `change_date` | `date` | NULL | - | - |
| 12 | `is_rare_drug` | `boolean` | NULL | - | False |
| 13 | `appearance` | `text` | NULL | - | 흰색의 원형 필름코팅정제 |
| 14 | `package_unit` | `text` | NULL | - | 30정/병, 500정/병 |
| 15 | `storage_method` | `text` | NULL | - | 기밀용기, 실온(1~30℃)보관 |
| 16 | `validity_period` | `text` | NULL | - | 제조일로부터 36 개월 |
| 17 | `main_ingr_kor` | `text` | NULL | - | [M229415]이토프리드염산염 |
| 18 | `main_ingr_eng` | `text` | NULL | - | Itopride Hydrochloride |
| 19 | `main_ingr_count` | `integer` | NULL | - | 1 |
| 20 | `edi_code` | `character varying` | NULL | - | 669700261 |
| 21 | `pay_type` | `character varying(20)` | NULL | - | - |
| 22 | `max_price` | `bigint` | NULL | - | - |
| 23 | `price_apply_date` | `date` | NULL | - | - |
| 24 | `hira_spec` | `character varying(50)` | NULL | - | - |
| 25 | `hira_unit` | `character varying(30)` | NULL | - | - |
| 26 | `subst_possible_type` | `character varying(30)` | NULL | - | - |
| 27 | `edi_count` | `integer` | NULL | - | 3 |
| 28 | `barcode_count` | `integer` | NULL | - | 3 |
| 29 | `ingr_code` | `character varying` | NULL | - | - |
| 30 | `ingr_base_code` | `text` | NULL | - | - |
| 31 | `kfdc_class_no` | `text` | NULL | - | 02390 |
| 32 | `meft_div_no` | `text` | NULL | - | 239 |
| 33 | `class_name` | `text` | NULL | - | 기타의 소화기관용약 |
| 34 | `route` | `character varying` | NULL | - | - |
| 35 | `form_name` | `text` | NULL | - | - |
| 36 | `hira_ingr_summary` | `text` | NULL | - | - |
| 37 | `atc_code` | `text` | NULL | - | A03FA07 |
| 38 | `atc_lvl4` | `text` | NULL | - | A03FA |
| 39 | `atc_name` | `text` | NULL | - | - |
| 40 | `item_image` | `text` | NULL | - | - |
| 41 | `has_pill_ident` | `boolean` | NULL | - | False |
| 42 | `drug_shape` | `text` | NULL | - | - |
| 43 | `color_front` | `text` | NULL | - | - |
| 44 | `color_back` | `text` | NULL | - | - |
| 45 | `print_front` | `text` | NULL | - | - |
| 46 | `print_back` | `text` | NULL | - | - |
| 47 | `line_front` | `text` | NULL | - | - |
| 48 | `line_back` | `text` | NULL | - | - |
| 49 | `length_long` | `text` | NULL | - | - |
| 50 | `length_short` | `text` | NULL | - | - |
| 51 | `thickness` | `text` | NULL | - | - |
| 52 | `has_easy_guide` | `boolean` | NULL | - | False |
| 53 | `is_bioeq` | `boolean` | NULL | - | False |
| 54 | `is_comp_drug` | `boolean` | NULL | - | False |
| 55 | `consign_manufacturer` | `text` | NULL | - | (주)한국비엠아이 |
| 56 | `permit_kind_name` | `character varying(50)` | NULL | - | 허가 |
| 57 | `product_category` | `character varying(50)` | NULL | - | 완제의약품 |
| 58 | `industry_type` | `character varying(100)` | NULL | - | 의약품 |
| 59 | `new_drug_class` | `character varying(100)` | NULL | - | - |
| 60 | `narcotic_kind` | `character varying(100)` | NULL | - | - |
| 61 | `is_narcotic` | `boolean` | NULL | - | False |
| 62 | `is_new_drug` | `boolean` | NULL | - | False |
| 63 | `is_imported` | `boolean` | NULL | - | False |
| 64 | `has_pn_doc` | `boolean` | NULL | - | False |
| 65 | `dur_rule_count` | `integer` | NULL | - | 0 |
| 66 | `dur_type_codes` | `text[]` | NULL | - | [] |
| 67 | `dur_type_names` | `text[]` | NULL | - | [] |
| 68 | `has_dur_pregnancy` | `boolean` | NULL | - | False |
| 69 | `has_dur_age` | `boolean` | NULL | - | False |
| 70 | `has_dur_elderly` | `boolean` | NULL | - | False |
| 71 | `has_dur_dosage` | `boolean` | NULL | - | False |
| 72 | `has_dur_duration` | `boolean` | NULL | - | False |
| 73 | `has_dur_efficacy_dup` | `boolean` | NULL | - | False |
| 74 | `has_dur_split` | `boolean` | NULL | - | False |
| 75 | `rank_score` | `double precision` | NULL | - | 1.0 |

### `gold.mv_dur_ingr_drugs`

> **설명:** gold.mv_dur_ingr_drugs
> **유형:** Materialized View · **컬럼 수:** 2 · **적재 건수:** 15,674 · **용량:** 2112 kB
> **의존 원천 (`pg_depend`):** `gold.mv_drug_dur_combo`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `dur_ingr_code` | `character varying(20)` | NULL | - | D000373 |
| 2 | `item_seq` | `character varying(20)` | NULL | - | 201803806 |

### `gold.v_admin_dispositions`

> **설명:** [서빙 뷰] 식약처 의약품 행정처분 전체 목록 및 연결 의약품 요약
> **유형:** View · **컬럼 수:** 14 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `core.drug_admin_disposition_links`, `src.mfds_admin_dispositions`, `src.mfds_drugs`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `adm_disps_seq` | `character varying(30)` | NULL | - | 2022004415 |
| 2 | `entp_name` | `text` | NULL | - | 에버레이드주식회사 |
| 3 | `entp_addr` | `text` | NULL | - | 부산광역시 기장군 |
| 4 | `entp_no` | `character varying(30)` | NULL | - | 19710029 |
| 5 | `biz_reg_no` | `character varying(20)` | NULL | - | 6218118117 |
| 6 | `item_name_raw` | `text` | NULL | - | 그린그래스스프레이(에틸부틸아세틸아미노프로피오네이트),모기프리액(에… |
| 7 | `item_seq_raw` | `text` | NULL | - | 201508012,201603793,201707037 |
| 8 | `violated_law` | `text` | NULL | - | ○ 약사법 제31조 제4항 규정 위반 ○ 약사법 제76조 제1항 … |
| 9 | `disposition_detail` | `text` | NULL | - | 약사법 제76조제1항제2의3호 "거짓이나 그 밖의 부정한 방법으로… |
| 10 | `settle_date` | `date` | NULL | - | 2022-12-09 |
| 11 | `open_end_date` | `date` | NULL | - | 2027-12-08 |
| 12 | `is_active` | `boolean` | NULL | - | True |
| 13 | `linked_drug_count` | `integer` | NULL | - | 0 |
| 14 | `linked_drugs` | `jsonb` | NULL | - | [] |

### `gold.v_disease_master`

> **설명:** [보조 뷰] 심평원 KCD 상병마스터 활성 사전 뷰 (하위 세부코드 계층 조회용)
> **유형:** View · **컬럼 수:** 13 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `src.hira_disease_master`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `disease_code` | `character varying(20)` | NULL | - | A00 |
| 2 | `disease_cat3` | `character varying(3)` | NULL | - | A00 |
| 3 | `disease_kor_name` | `text` | NULL | - | 콜레라 |
| 4 | `disease_eng_name` | `text` | NULL | - | Cholera |
| 5 | `synonyms_kor` | `text` | NULL | - | - |
| 6 | `synonyms_eng` | `text` | NULL | - | - |
| 7 | `complete_flag` | `character varying(10)` | NULL | - | N |
| 8 | `main_disease_flag` | `character varying(20)` | NULL | - | - |
| 9 | `sex_type` | `character varying(20)` | NULL | - | - |
| 10 | `min_age` | `character varying(20)` | NULL | - | - |
| 11 | `max_age` | `character varying(20)` | NULL | - | - |
| 12 | `med_type` | `character varying(30)` | NULL | - | 양·한방 공통 |
| 13 | `infect_type` | `character varying(30)` | NULL | - | 제2급 |

### `gold.v_drug_admin_dispositions`

> **설명:** [서빙 뷰] 품목별 연관 식약처 의약품 행정처분 이력
> **유형:** View · **컬럼 수:** 13 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `core.drug_admin_disposition_links`, `src.mfds_admin_dispositions`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 198501421 |
| 2 | `match_type` | `character varying(20)` | NULL | - | ITEM_SEQ |
| 3 | `adm_disps_seq` | `character varying(30)` | NULL | - | 2026006175 |
| 4 | `entp_name` | `text` | NULL | - | 명문제약(주) |
| 5 | `entp_addr` | `text` | NULL | - | 경기도 성남시 분당구 |
| 6 | `entp_no` | `character varying(30)` | NULL | - | 19660002 |
| 7 | `biz_reg_no` | `character varying(20)` | NULL | - | 1248135615 |
| 8 | `item_name_raw` | `text` | NULL | - | 세레보린주250밀리그람(시티콜린)(수출용),명문메토카르바몰1그람주… |
| 9 | `violated_law` | `text` | NULL | - | ○ ｢약사법｣ 제33조 및 ｢의약품 재평가 실시에 관한 규정(고시… |
| 10 | `disposition_detail` | `text` | NULL | - | 해당품목 판매업무정지 2개월(2026. 8. 14. ~ 2026.… |
| 11 | `settle_date` | `date` | NULL | - | 2026-08-10 |
| 12 | `open_end_date` | `date` | NULL | - | 2027-01-13 |
| 13 | `is_active` | `boolean` | NULL | - | True |

### `gold.v_drug_alternatives`

> **설명:** gold.v_drug_alternatives
> **유형:** View · **컬럼 수:** 20 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `gold.mv_drug_master`, `src.mfds_drug_bundles`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `source_item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 2 | `alt_type` | `text` | NULL | - | SAME_INGR_EXACT |
| 3 | `match_key` | `character varying` | NULL | - | 111501ATB |
| 4 | `alt_item_seq` | `character varying(20)` | NULL | - | 201902690 |
| 5 | `alt_item_name` | `text` | NULL | - | 뉴피토정10밀리그램(아토르바스타틴칼슘수화물) |
| 6 | `alt_entp_name` | `text` | NULL | - | (주)라이트팜텍 |
| 7 | `alt_etc_otc_name` | `text` | NULL | - | 전문의약품 |
| 8 | `alt_edi_code` | `character varying` | NULL | - | 690300910 |
| 9 | `alt_pay_type` | `character varying(20)` | NULL | - | 급여 |
| 10 | `alt_max_price` | `bigint` | NULL | - | 564 |
| 11 | `alt_ingr_code` | `character varying` | NULL | - | 111501ATB |
| 12 | `alt_atc_code` | `text` | NULL | - | C10AA05 |
| 13 | `alt_item_image` | `text` | NULL | - | https://nedrug.mfds.go.kr/pbp/cmn/it… |
| 14 | `alt_is_bioeq` | `boolean` | NULL | - | True |
| 15 | `alt_is_comp_drug` | `boolean` | NULL | - | False |
| 16 | `source_max_price` | `bigint` | NULL | - | 638 |
| 17 | `price_diff` | `bigint` | NULL | - | -74 |
| 18 | `alt_hira_ingr_summary` | `text` | NULL | - | atorvastatin calcium (as atorvastati… |
| 19 | `alt_rank_score` | `double precision` | NULL | - | 21.5 |
| 20 | `alt_is_same_bundle` | `boolean` | NULL | - | False |

### `gold.v_drug_bundles`

> **설명:** gold.v_drug_bundles
> **유형:** View · **컬럼 수:** 17 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `gold.mv_drug_master`, `src.mfds_drug_bundles`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `cluster_trust_seq` | `character varying(20)` | NULL | - | 200909125 |
| 2 | `member_item_seq` | `character varying(20)` | NULL | - | 200909125 |
| 3 | `member_role` | `text` | NULL | - | TRUST |
| 4 | `manuf_name` | `text` | NULL | - | 제일약품(주) 용인 제 1공장 |
| 5 | `trust_main_ingr` | `text` | NULL | - | 리스페리돈 |
| 6 | `member_item_name` | `text` | NULL | - | 리소페린정1mg(리스페리돈) |
| 7 | `member_entp_name` | `text` | NULL | - | 제일약품(주) |
| 8 | `member_etc_otc_name` | `text` | NULL | - | 전문의약품 |
| 9 | `member_edi_code` | `character varying` | NULL | - | 645403330 |
| 10 | `member_pay_type` | `character varying(20)` | NULL | - | 급여 |
| 11 | `member_max_price` | `bigint` | NULL | - | 340 |
| 12 | `member_permit_date` | `date` | NULL | - | 2009-12-24 |
| 13 | `member_cancel_status` | `character varying` | NULL | - | 정상 |
| 14 | `member_is_active_permit` | `boolean` | NULL | - | True |
| 15 | `member_is_bioeq` | `boolean` | NULL | - | True |
| 16 | `member_is_comp_drug` | `boolean` | NULL | - | False |
| 17 | `member_item_image` | `text` | NULL | - | https://nedrug.mfds.go.kr/pbp/cmn/it… |

### `gold.v_drug_code_packages`

> **설명:** gold.v_drug_code_packages
> **유형:** View · **컬럼 수:** 20 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `gold.mv_drug_code_packages`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 200503021 |
| 2 | `kd_barcode` | `character varying(13)` | NULL | - | 8806650000511 |
| 3 | `rep_kd_barcode` | `character varying(13)` | NULL | - | 8806650000504 |
| 4 | `edi_code` | `character varying(9)` | NULL | - | 665000051 |
| 5 | `std_name` | `text` | NULL | - | 경보세포탁심나트륨주0.5그램(수출용) |
| 6 | `drug_spec` | `text` | NULL | - | 0.5그램 |
| 7 | `pack_total_qty` | `integer` | NULL | - | 1 |
| 8 | `pack_form` | `text` | NULL | - | Vial |
| 9 | `hira_pay_type` | `character varying(20)` | NULL | - | 삭제 |
| 10 | `hira_max_price` | `bigint` | NULL | - | - |
| 11 | `hira_spec` | `character varying(50)` | NULL | - | 1 |
| 12 | `hira_unit` | `character varying(30)` | NULL | - | 병 |
| 13 | `subst_possible_type` | `character varying(30)` | NULL | - | - |
| 14 | `sell_expect_date` | `date` | NULL | - | - |
| 15 | `low_price_ess_type` | `character varying(30)` | NULL | - | - |
| 16 | `special_mgmt_type` | `character varying(60)` | NULL | - | 해당사항없음 |
| 17 | `is_safety_otc` | `boolean` | NULL | - | False |
| 18 | `is_special_drug` | `boolean` | NULL | - | False |
| 19 | `apply_start_date` | `date` | NULL | - | 2018-03-01 |
| 20 | `apply_end_date` | `date` | NULL | - | 2024-07-08 |

### `gold.v_drug_detail`

> **설명:** gold.v_drug_detail
> **유형:** View · **컬럼 수:** 101 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `gold.v_drug_master`, `gold.v_hira_dgamt_latest`, `src.mfds_drug_bioeq`, `src.mfds_drug_comp`, `src.mfds_drug_prmsn_list`, `src.mfds_drugs`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 200800318 |
| 2 | `item_name` | `text` | NULL | - | 오스테론정(리세드론산나트륨) |
| 3 | `item_eng_name` | `text` | NULL | - | Osteron tab. |
| 4 | `entp_name` | `text` | NULL | - | 화일약품(주) |
| 5 | `entp_eng_name` | `text` | NULL | - | hwail pharam.co., ltd. |
| 6 | `entp_no` | `character varying(30)` | NULL | - | 2014 |
| 7 | `biz_reg_no` | `character varying(20)` | NULL | - | 1248127624 |
| 8 | `permit_no` | `character varying(50)` | NULL | - | 5020 |
| 9 | `etc_otc_name` | `text` | NULL | - | 전문의약품 |
| 10 | `cancel_status` | `character varying(20)` | NULL | - | 정상 |
| 11 | `is_active_permit` | `boolean` | NULL | - | True |
| 12 | `permit_date` | `date` | NULL | - | 2008-01-08 |
| 13 | `cancel_date` | `date` | NULL | - | - |
| 14 | `change_date` | `date` | NULL | - | 2022-02-23 |
| 15 | `is_rare_drug` | `boolean` | NULL | - | False |
| 16 | `appearance` | `text` | NULL | - | 엷은 오렌지색의 타원형 필름코팅 정제 |
| 17 | `total_content` | `text` | NULL | - | 1정(247.0mg)  중 |
| 18 | `package_unit` | `text` | NULL | - | 4정/PTP |
| 19 | `storage_method` | `text` | NULL | - | 밀폐용기, 실온(1~30℃)보관 |
| 20 | `validity_period` | `text` | NULL | - | 제조일로부터 36 개월 |
| 21 | `change_history` | `text` | NULL | - | 제품명, 2022-02-23/사용상주의사항변경(부작용포함), 20… |
| 22 | `reexam_target` | `text` | NULL | - | - |
| 23 | `reexam_period` | `text` | NULL | - | - |
| 24 | `data_protect_start_date` | `date` | NULL | - | - |
| 25 | `data_protect_end_date` | `date` | NULL | - | - |
| 26 | `ee_doc_url` | `text` | NULL | - | https://nedrug.mfds.go.kr/pbp/cmn/pd… |
| 27 | `ud_doc_url` | `text` | NULL | - | https://nedrug.mfds.go.kr/pbp/cmn/pd… |
| 28 | `nb_doc_url` | `text` | NULL | - | https://nedrug.mfds.go.kr/pbp/cmn/pd… |
| 29 | `insert_file_url` | `text` | NULL | - | - |
| 30 | `main_ingr_kor` | `text` | NULL | - | [M099562]리세드론산나트륨 |
| 31 | `main_ingr_eng` | `text` | NULL | - | Risedronate Sodium |
| 32 | `main_ingr_count` | `integer` | NULL | - | 1 |
| 33 | `edi_code` | `character varying` | NULL | - | 684500260 |
| 34 | `pay_type` | `character varying(20)` | NULL | - | 급여 |
| 35 | `max_price` | `bigint` | NULL | - | 4308 |
| 36 | `price_apply_date` | `date` | NULL | - | 2023-09-05 |
| 37 | `hira_spec` | `character varying(50)` | NULL | - | 1 |
| 38 | `hira_unit` | `character varying(30)` | NULL | - | 정 |
| 39 | `subst_possible_type` | `character varying(30)` | NULL | - | 생동성시험 |
| 40 | `sell_expect_date` | `date` | NULL | - | - |
| 41 | `low_price_ess_type` | `character varying(30)` | NULL | - | - |
| 42 | `low_price_ess_add_price` | `bigint` | NULL | - | - |
| 43 | `opt_compound_type` | `character varying(50)` | NULL | - | - |
| 44 | `edi_count` | `integer` | NULL | - | 1 |
| 45 | `barcode_count` | `integer` | NULL | - | 2 |
| 46 | `ingr_code` | `character varying` | NULL | - | 442302ATB |
| 47 | `ingr_base_code` | `text` | NULL | - | 4423 |
| 48 | `kfdc_class_no` | `text` | NULL | - | 03990 |
| 49 | `meft_div_no` | `text` | NULL | - | 399 |
| 50 | `class_name` | `text` | NULL | - | 따로 분류되지 않는 대사성 의약품 |
| 51 | `route` | `character varying` | NULL | - | 내복 |
| 52 | `form_name` | `text` | NULL | - | 정제,저작정 |
| 53 | `hira_ingr_summary` | `text` | NULL | - | risedronate sodium 35mg |
| 54 | `atc_code` | `text` | NULL | - | M05BA07 |
| 55 | `atc_lvl4` | `text` | NULL | - | M05BA |
| 56 | `atc_name` | `text` | NULL | - | risedronic acid |
| 57 | `item_image` | `text` | NULL | - | https://nedrug.mfds.go.kr/pbp/cmn/it… |
| 58 | `big_image_url` | `text` | NULL | - | https://nedrug.mfds.go.kr/pbp/cmn/it… |
| 59 | `has_pill_ident` | `boolean` | NULL | - | True |
| 60 | `has_easy_guide` | `boolean` | NULL | - | False |
| 61 | `is_bioeq` | `boolean` | NULL | - | True |
| 62 | `bioeq_notice_date` | `date` | NULL | - | 2009-03-06 |
| 63 | `is_comp_drug` | `boolean` | NULL | - | False |
| 64 | `comp_drug_type` | `text` | NULL | - | - |
| 65 | `comp_notice_date` | `date` | NULL | - | - |
| 66 | `consign_manufacturer` | `text` | NULL | - | 안국약품(주) |
| 67 | `permit_kind_name` | `character varying(50)` | NULL | - | 신고 |
| 68 | `product_category` | `character varying(50)` | NULL | - | 완제의약품 |
| 69 | `industry_type` | `character varying(100)` | NULL | - | 의약품 |
| 70 | `new_drug_class` | `character varying(100)` | NULL | - | - |
| 71 | `narcotic_kind` | `character varying(100)` | NULL | - | - |
| 72 | `is_narcotic` | `boolean` | NULL | - | False |
| 73 | `is_new_drug` | `boolean` | NULL | - | False |
| 74 | `is_imported` | `boolean` | NULL | - | False |
| 75 | `has_pn_doc` | `boolean` | NULL | - | True |
| 76 | `dur_rule_count` | `integer` | NULL | - | 1 |
| 77 | `dur_type_codes` | `text[]` | NULL | - | ['pregnancy'] |
| 78 | `dur_type_names` | `text[]` | NULL | - | ['임부금기'] |
| 79 | `recall_count` | `integer` | NULL | - | 0 |
| 80 | `has_active_recall` | `boolean` | NULL | - | False |
| 81 | `latest_recall_date` | `date` | NULL | - | - |
| 82 | `has_renal_info` | `boolean` | NULL | - | True |
| 83 | `has_hepatic_info` | `boolean` | NULL | - | True |
| 84 | `parsed_main_ingr_count` | `integer` | NULL | - | 1 |
| 85 | `additive_count` | `integer` | NULL | - | 5 |
| 86 | `dur_combo_count` | `integer` | NULL | - | 0 |
| 87 | `disease_link_count` | `integer` | NULL | - | 1 |
| 88 | `monograph_count` | `integer` | NULL | - | 1 |
| 89 | `has_monograph` | `boolean` | NULL | - | True |
| 90 | `bundle_count` | `integer` | NULL | - | 17 |
| 91 | `patent_count` | `integer` | NULL | - | 0 |
| 92 | `reval_count` | `integer` | NULL | - | 2 |
| 93 | `safety_letter_count` | `integer` | NULL | - | 0 |
| 94 | `supply_shortage_count` | `integer` | NULL | - | 0 |
| 95 | `has_recent_supply_shortage` | `boolean` | NULL | - | False |
| 96 | `latest_supply_shortage_date` | `date` | NULL | - | - |
| 97 | `is_supply_report_target` | `boolean` | NULL | - | False |
| 98 | `supply_report_year` | `smallint` | NULL | - | - |
| 99 | `admin_disposition_count` | `integer` | NULL | - | 0 |
| 100 | `has_active_admin_disposition` | `boolean` | NULL | - | False |
| 101 | `rank_score` | `double precision` | NULL | - | 21.5 |

### `gold.v_drug_diseases`

> **설명:** gold.v_drug_diseases
> **유형:** View · **컬럼 수:** 11 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `core.drug_disease_links`, `src.hira_disease_master`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 201801782 |
| 2 | `disease_code` | `character varying(20)` | NULL | - | G30 |
| 3 | `disease_cat3` | `character varying(3)` | NULL | - | G30 |
| 4 | `disease_kor_name` | `text` | NULL | - | 알츠하이머병 |
| 5 | `disease_eng_name` | `text` | NULL | - | Alzheimer’s disease |
| 6 | `matched_term` | `text` | NULL | - | 알츠하이머형 치매 |
| 7 | `match_source` | `character varying(10)` | NULL | - | SYNONYM |
| 8 | `match_score` | `smallint` | NULL | - | 108 |
| 9 | `complete_flag` | `character varying(10)` | NULL | - | N |
| 10 | `main_disease_flag` | `character varying(20)` | NULL | - | - |
| 11 | `infect_type` | `character varying(30)` | NULL | - | - |

### `gold.v_drug_dur_combo`

> **설명:** gold.v_drug_dur_combo
> **유형:** View · **컬럼 수:** 12 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `gold.mv_drug_dur_combo`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 195700013 |
| 2 | `item_name` | `text` | NULL | - | 제일에페드린염산염주사액4% |
| 3 | `combo_key` | `character varying(32)` | NULL | - | 0c14a0d81866bd69163067d5152a1619 |
| 4 | `base_ingr_code` | `character varying(20)` | NULL | - | D000155 |
| 5 | `base_ingr_kor_name` | `text` | NULL | - | 에페드린 |
| 6 | `target_ingr_code` | `character varying(20)` | NULL | - | D000429 |
| 7 | `target_ingr_kor_name` | `text` | NULL | - | 모클로베미드 |
| 8 | `target_ingr_eng_name` | `text` | NULL | - | Moclobemide |
| 9 | `target_class` | `text` | NULL | - | [01170]정신신경용제 |
| 10 | `prohibit_content` | `text` | NULL | - | 고혈압, 빈맥 유발 |
| 11 | `remark` | `text` | NULL | - | - |
| 12 | `notice_date` | `date` | NULL | - | 2008-04-01 |

### `gold.v_drug_dur_combo_drugs`

> **설명:** gold.v_drug_dur_combo_drugs
> **유형:** View · **컬럼 수:** 17 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `gold.mv_drug_dur_combo`, `gold.mv_drug_master`, `gold.mv_dur_ingr_drugs`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `source_item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 2 | `target_item_seq` | `character varying(20)` | NULL | - | 199000035 |
| 3 | `target_item_name` | `text` | NULL | - | 안타나졸크림(케토코나졸)(수출용) |
| 4 | `target_entp_name` | `text` | NULL | - | 신풍제약(주) |
| 5 | `target_etc_otc_name` | `text` | NULL | - | 일반의약품 |
| 6 | `target_edi_code` | `character varying` | NULL | - | 648502622 |
| 7 | `target_pay_type` | `character varying(20)` | NULL | - | 삭제 |
| 8 | `target_max_price` | `bigint` | NULL | - | - |
| 9 | `target_item_image` | `text` | NULL | - | - |
| 10 | `base_ingr_code` | `character varying(20)` | NULL | - | D000455 |
| 11 | `base_ingr_kor_name` | `text` | NULL | - | 아토르바스타틴 |
| 12 | `target_ingr_code` | `character varying(20)` | NULL | - | D000769 |
| 13 | `target_ingr_kor_name` | `text` | NULL | - | 케토코나졸 |
| 14 | `target_ingr_eng_name` | `text` | NULL | - | Ketoconazole |
| 15 | `target_class` | `text` | NULL | - | [02650]기생성 피부질환용제/[06290]기타의 화학요법제/[… |
| 16 | `prohibit_content` | `text` | NULL | - | 근육병증 |
| 17 | `notice_date` | `date` | NULL | - | 2009-03-03 |

### `gold.v_drug_dur_details`

> **설명:** gold.v_drug_dur_details
> **유형:** View · **컬럼 수:** 22 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `gold.v_dur_rules_all`, `src.mfds_dur_ingr_rules`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | NULL | - | 95a2a7ddba333cc5e27e102936675f68 |
| 2 | `item_seq` | `character varying(20)` | NULL | - | 197100097 |
| 3 | `dur_type` | `text` | NULL | - | age |
| 4 | `type_name` | `text` | NULL | - | 특정연령대금기 |
| 5 | `ingr_code` | `text` | NULL | - | D000440 |
| 6 | `ingr_name` | `text` | NULL | - | 벤즈트로핀메실산염 |
| 7 | `ingr_eng_name` | `text` | NULL | - | Benztropine Mesylate |
| 8 | `form_name` | `text` | NULL | - | 나정 |
| 9 | `mix_type` | `text` | NULL | - | 단일 |
| 10 | `mix_ingr` | `text` | NULL | - | - |
| 11 | `main_ingr` | `text` | NULL | - | [M247864]벤즈트로핀메실산염 |
| 12 | `effect_group_name` | `text` | NULL | - | - |
| 13 | `series_name` | `text` | NULL | - | - |
| 14 | `preg_grade` | `character varying(30)` | NULL | - | - |
| 15 | `max_qty` | `text` | NULL | - | - |
| 16 | `max_dosage_term` | `character varying(100)` | NULL | - | - |
| 17 | `age_base` | `character varying(100)` | NULL | - | 3세 미만 |
| 18 | `prohibit_content` | `text` | NULL | - | 생명을 위협하는 경우를 제외하고는 3세 미만 소아에 사용하지 말 … |
| 19 | `remark` | `text` | NULL | - | - |
| 20 | `permit_date` | `date` | NULL | - | 1971-02-02 |
| 21 | `notice_date` | `date` | NULL | - | 2014-01-09 |
| 22 | `change_date` | `date` | NULL | - | 2013-11-27 |

### `gold.v_drug_easy_guide`

> **설명:** gold.v_drug_easy_guide
> **유형:** View · **컬럼 수:** 13 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `src.mfds_drug_guides`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 195700020 |
| 2 | `item_name` | `text` | NULL | - | 활명수 |
| 3 | `entp_name` | `text` | NULL | - | 동화약품(주) |
| 4 | `efficacy_text` | `text` | NULL | - | 이 약은 식욕감퇴(식욕부진), 위부팽만감, 소화불량, 과식, 체함… |
| 5 | `usage_text` | `text` | NULL | - | 만 15세 이상 및 성인은 1회 1병(75 mL), 만 11세이상… |
| 6 | `warning_text` | `text` | NULL | - | - |
| 7 | `precaution_text` | `text` | NULL | - | 만 3개월 미만의 젖먹이는 이 약을 복용하지 마십시오. 이 약을 … |
| 8 | `interaction_text` | `text` | NULL | - | - |
| 9 | `side_effect_text` | `text` | NULL | - | - |
| 10 | `storage_text` | `text` | NULL | - | 습기와 빛을 피해 실온에서 보관하십시오. 어린이의 손이 닿지 않는… |
| 11 | `image_url` | `text` | NULL | - | - |
| 12 | `open_date` | `date` | NULL | - | 2021-01-29 |
| 13 | `update_date` | `date` | NULL | - | 2024-05-09 |

### `gold.v_drug_ident`

> **설명:** gold.v_drug_ident
> **유형:** View · **컬럼 수:** 26 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `src.mfds_drug_idents`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 200808877 |
| 2 | `appearance` | `text` | NULL | - | 어두운 황색의 원형 필름코팅정 |
| 3 | `image_url` | `text` | NULL | - | https://nedrug.mfds.go.kr/pbp/cmn/it… |
| 4 | `print_front` | `text` | NULL | - | YH |
| 5 | `print_back` | `text` | NULL | - | LT |
| 6 | `drug_shape` | `text` | NULL | - | 원형 |
| 7 | `color_front` | `text` | NULL | - | 노랑 |
| 8 | `color_back` | `text` | NULL | - | - |
| 9 | `line_front` | `text` | NULL | - | - |
| 10 | `line_back` | `text` | NULL | - | - |
| 11 | `length_long` | `text` | NULL | - | 6.1 |
| 12 | `length_short` | `text` | NULL | - | 6.1 |
| 13 | `thickness` | `text` | NULL | - | 3.5 |
| 14 | `dosage_form_name` | `text` | NULL | - | 필름코팅정 |
| 15 | `class_no` | `text` | NULL | - | 04210 |
| 16 | `class_name` | `text` | NULL | - | 항악성종양제 |
| 17 | `etc_otc_name` | `text` | NULL | - | 전문의약품 |
| 18 | `mark_front_desc` | `text` | NULL | - | - |
| 19 | `mark_back_desc` | `text` | NULL | - | - |
| 20 | `mark_front_img_url` | `text` | NULL | - | - |
| 21 | `mark_back_img_url` | `text` | NULL | - | - |
| 22 | `mark_front_code` | `text` | NULL | - | - |
| 23 | `mark_back_code` | `text` | NULL | - | - |
| 24 | `permit_date` | `date` | NULL | - | 2008-08-20 |
| 25 | `image_regist_date` | `date` | NULL | - | 2010-04-29 |
| 26 | `change_date` | `date` | NULL | - | 2014-01-30 |

### `gold.v_drug_ingredients`

> **설명:** gold.v_drug_ingredients
> **유형:** View · **컬럼 수:** 5 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `core.drug_ingredients`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 195700007 |
| 2 | `role` | `character varying(10)` | NULL | - | MAIN |
| 3 | `raw_code` | `character varying(20)` | NULL | - | M040534 |
| 4 | `ingr_name` | `text` | NULL | - | 주사용수 |
| 5 | `display_order` | `smallint` | NULL | - | 1 |

### `gold.v_drug_main_ingrs`

> **설명:** gold.v_drug_main_ingrs
> **유형:** View · **컬럼 수:** 10 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `src.mfds_drug_main_ingrs`, `src.mfds_drugs`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `ingr_key` | `character varying(32)` | NULL | - | 13fe1556a44a612352d97574c97f689e |
| 2 | `item_seq` | `character varying(20)` | NULL | - | 195500005 |
| 3 | `total_amount_seq` | `character varying(20)` | NULL | - | 1 |
| 4 | `material_seq` | `character varying(20)` | NULL | - | 1 |
| 5 | `material_code` | `character varying(30)` | NULL | - | M040702 |
| 6 | `material_name` | `text` | NULL | - | 포도당 |
| 7 | `quantity` | `text` | NULL | - | 50 |
| 8 | `unit_name` | `character varying(50)` | NULL | - | 그램 |
| 9 | `main_ingr_eng` | `text` | NULL | - | Glucose/Sodium Chloride |
| 10 | `active_content_note` | `text` | NULL | - | - |

### `gold.v_drug_master`

> **설명:** gold.v_drug_master
> **유형:** View · **컬럼 수:** 97 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `gold.mv_drug_flags`, `gold.mv_drug_master`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 201603697 |
| 2 | `item_name` | `text` | NULL | - | 이토라핀정(이토프리드염산염) |
| 3 | `item_eng_name` | `text` | NULL | - | Itorapin tablet(Itopride Hydrochlori… |
| 4 | `entp_name` | `text` | NULL | - | 에스피씨(주) |
| 5 | `entp_eng_name` | `text` | NULL | - | SPC CO., LTD |
| 6 | `etc_otc_name` | `text` | NULL | - | 전문의약품 |
| 7 | `cancel_status` | `character varying(20)` | NULL | - | 유효기간만료 |
| 8 | `is_active_permit` | `boolean` | NULL | - | False |
| 9 | `permit_date` | `date` | NULL | - | 2016-06-21 |
| 10 | `cancel_date` | `date` | NULL | - | 2026-06-21 |
| 11 | `change_date` | `date` | NULL | - | - |
| 12 | `is_rare_drug` | `boolean` | NULL | - | False |
| 13 | `appearance` | `text` | NULL | - | 흰색의 원형 필름코팅정제 |
| 14 | `package_unit` | `text` | NULL | - | 30정/병, 500정/병 |
| 15 | `storage_method` | `text` | NULL | - | 기밀용기, 실온(1~30℃)보관 |
| 16 | `validity_period` | `text` | NULL | - | 제조일로부터 36 개월 |
| 17 | `main_ingr_kor` | `text` | NULL | - | [M229415]이토프리드염산염 |
| 18 | `main_ingr_eng` | `text` | NULL | - | Itopride Hydrochloride |
| 19 | `main_ingr_count` | `integer` | NULL | - | 1 |
| 20 | `edi_code` | `character varying` | NULL | - | 669700261 |
| 21 | `pay_type` | `character varying(20)` | NULL | - | - |
| 22 | `max_price` | `bigint` | NULL | - | - |
| 23 | `price_apply_date` | `date` | NULL | - | - |
| 24 | `hira_spec` | `character varying(50)` | NULL | - | - |
| 25 | `hira_unit` | `character varying(30)` | NULL | - | - |
| 26 | `subst_possible_type` | `character varying(30)` | NULL | - | - |
| 27 | `edi_count` | `integer` | NULL | - | 3 |
| 28 | `barcode_count` | `integer` | NULL | - | 3 |
| 29 | `ingr_code` | `character varying` | NULL | - | - |
| 30 | `ingr_base_code` | `text` | NULL | - | - |
| 31 | `kfdc_class_no` | `text` | NULL | - | 02390 |
| 32 | `meft_div_no` | `text` | NULL | - | 239 |
| 33 | `class_name` | `text` | NULL | - | 기타의 소화기관용약 |
| 34 | `route` | `character varying` | NULL | - | - |
| 35 | `form_name` | `text` | NULL | - | - |
| 36 | `hira_ingr_summary` | `text` | NULL | - | - |
| 37 | `atc_code` | `text` | NULL | - | A03FA07 |
| 38 | `atc_lvl4` | `text` | NULL | - | A03FA |
| 39 | `atc_name` | `text` | NULL | - | - |
| 40 | `item_image` | `text` | NULL | - | - |
| 41 | `has_pill_ident` | `boolean` | NULL | - | False |
| 42 | `drug_shape` | `text` | NULL | - | - |
| 43 | `color_front` | `text` | NULL | - | - |
| 44 | `color_back` | `text` | NULL | - | - |
| 45 | `print_front` | `text` | NULL | - | - |
| 46 | `print_back` | `text` | NULL | - | - |
| 47 | `line_front` | `text` | NULL | - | - |
| 48 | `line_back` | `text` | NULL | - | - |
| 49 | `length_long` | `text` | NULL | - | - |
| 50 | `length_short` | `text` | NULL | - | - |
| 51 | `thickness` | `text` | NULL | - | - |
| 52 | `has_easy_guide` | `boolean` | NULL | - | False |
| 53 | `is_bioeq` | `boolean` | NULL | - | False |
| 54 | `is_comp_drug` | `boolean` | NULL | - | False |
| 55 | `consign_manufacturer` | `text` | NULL | - | (주)한국비엠아이 |
| 56 | `permit_kind_name` | `character varying(50)` | NULL | - | 허가 |
| 57 | `product_category` | `character varying(50)` | NULL | - | 완제의약품 |
| 58 | `industry_type` | `character varying(100)` | NULL | - | 의약품 |
| 59 | `new_drug_class` | `character varying(100)` | NULL | - | - |
| 60 | `narcotic_kind` | `character varying(100)` | NULL | - | - |
| 61 | `is_narcotic` | `boolean` | NULL | - | False |
| 62 | `is_new_drug` | `boolean` | NULL | - | False |
| 63 | `is_imported` | `boolean` | NULL | - | False |
| 64 | `has_pn_doc` | `boolean` | NULL | - | False |
| 65 | `dur_rule_count` | `integer` | NULL | - | 0 |
| 66 | `dur_type_codes` | `text[]` | NULL | - | [] |
| 67 | `dur_type_names` | `text[]` | NULL | - | [] |
| 68 | `has_dur_pregnancy` | `boolean` | NULL | - | False |
| 69 | `has_dur_age` | `boolean` | NULL | - | False |
| 70 | `has_dur_elderly` | `boolean` | NULL | - | False |
| 71 | `has_dur_dosage` | `boolean` | NULL | - | False |
| 72 | `has_dur_duration` | `boolean` | NULL | - | False |
| 73 | `has_dur_efficacy_dup` | `boolean` | NULL | - | False |
| 74 | `has_dur_split` | `boolean` | NULL | - | False |
| 75 | `recall_count` | `integer` | NULL | - | 0 |
| 76 | `has_active_recall` | `boolean` | NULL | - | False |
| 77 | `latest_recall_date` | `date` | NULL | - | - |
| 78 | `has_renal_info` | `boolean` | NULL | - | False |
| 79 | `has_hepatic_info` | `boolean` | NULL | - | True |
| 80 | `parsed_main_ingr_count` | `integer` | NULL | - | 1 |
| 81 | `additive_count` | `integer` | NULL | - | 6 |
| 82 | `dur_combo_count` | `integer` | NULL | - | 0 |
| 83 | `disease_link_count` | `integer` | NULL | - | 4 |
| 84 | `monograph_count` | `integer` | NULL | - | 0 |
| 85 | `has_monograph` | `boolean` | NULL | - | False |
| 86 | `bundle_count` | `integer` | NULL | - | 12 |
| 87 | `patent_count` | `integer` | NULL | - | 0 |
| 88 | `reval_count` | `integer` | NULL | - | 0 |
| 89 | `safety_letter_count` | `integer` | NULL | - | 0 |
| 90 | `supply_shortage_count` | `integer` | NULL | - | 0 |
| 91 | `has_recent_supply_shortage` | `boolean` | NULL | - | False |
| 92 | `latest_supply_shortage_date` | `date` | NULL | - | - |
| 93 | `is_supply_report_target` | `boolean` | NULL | - | False |
| 94 | `supply_report_year` | `smallint` | NULL | - | - |
| 95 | `admin_disposition_count` | `integer` | NULL | - | 0 |
| 96 | `has_active_admin_disposition` | `boolean` | NULL | - | False |
| 97 | `rank_score` | `double precision` | NULL | - | 1.0 |

### `gold.v_drug_materials`

> **설명:** gold.v_drug_materials
> **유형:** View · **컬럼 수:** 8 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `core.drug_materials`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 195700007 |
| 2 | `seq_no` | `smallint` | NULL | - | 1 |
| 3 | `total_qty` | `text` | NULL | - | - |
| 4 | `ingr_name` | `text` | NULL | - | 주사용수 |
| 5 | `amount` | `character varying(100)` | NULL | - | . |
| 6 | `unit` | `character varying(100)` | NULL | - | 밀리리터 |
| 7 | `standard` | `character varying(100)` | NULL | - | KP |
| 8 | `ingr_info` | `text` | NULL | - | - |

### `gold.v_drug_monographs`

> **설명:** gold.v_drug_monographs
> **유형:** View · **컬럼 수:** 41 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `core.drug_monograph_links`, `core.ingr_monograph_summaries`, `src.ext_ingr_monographs`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 202603763 |
| 2 | `display_order` | `smallint` | NULL | - | 1 |
| 3 | `raw_ingr_norm` | `character varying(255)` | NULL | - | magnesium oxide |
| 4 | `monograph_key` | `character varying(255)` | NULL | - | 3A3U0GI71G |
| 5 | `unii` | `character varying(20)` | NULL | - | 3A3U0GI71G |
| 6 | `rxcui` | `character varying(20)` | NULL | - | 6582 |
| 7 | `canonical_name` | `text` | NULL | - | magnesium oxide |
| 8 | `synonyms` | `jsonb` | NULL | - | ['magnesium oxide', 'MAGNESIUM OXIDE… |
| 9 | `pharm_class_epc` | `jsonb` | NULL | - | - |
| 10 | `pharm_class_moa` | `jsonb` | NULL | - | - |
| 11 | `pharm_class_cs` | `jsonb` | NULL | - | - |
| 12 | `fda_set_id` | `character varying(64)` | NULL | - | 0bb322a5-fb92-14de-e063-6294a90a4c1b |
| 13 | `fda_effective_date` | `date` | NULL | - | 2026-10-26 |
| 14 | `fda_product_type` | `character varying(60)` | NULL | - | HUMAN OTC DRUG |
| 15 | `fda_brand_name` | `text` | NULL | - | Magnesium Oxide |
| 16 | `fda_generic_name` | `text` | NULL | - | MAGNESIUM OXIDE |
| 17 | `fda_route` | `jsonb` | NULL | - | ['ORAL'] |
| 18 | `is_single_ingredient_label` | `boolean` | NULL | - | True |
| 19 | `section_score` | `smallint` | NULL | - | 6 |
| 20 | `boxed_warning` | `text` | NULL | - | - |
| 21 | `description` | `text` | NULL | - | - |
| 22 | `indications_and_usage` | `text` | NULL | - | USES relieves acid indigestion upset… |
| 23 | `dosage_and_administration` | `text` | NULL | - | DIRECTIONS Antacid Directions: take … |
| 24 | `contraindications` | `text` | NULL | - | - |
| 25 | `warnings_and_cautions` | `text` | NULL | - | - |
| 26 | `adverse_reactions` | `text` | NULL | - | - |
| 27 | `drug_interactions` | `text` | NULL | - | - |
| 28 | `use_in_specific_populations` | `text` | NULL | - | - |
| 29 | `pregnancy` | `text` | NULL | - | - |
| 30 | `pediatric_use` | `text` | NULL | - | - |
| 31 | `geriatric_use` | `text` | NULL | - | - |
| 32 | `overdosage` | `text` | NULL | - | - |
| 33 | `clinical_pharmacology` | `text` | NULL | - | - |
| 34 | `mechanism_of_action` | `text` | NULL | - | - |
| 35 | `pharmacodynamics` | `text` | NULL | - | - |
| 36 | `pharmacokinetics` | `text` | NULL | - | - |
| 37 | `nonclinical_toxicology` | `text` | NULL | - | - |
| 38 | `clinical_studies` | `text` | NULL | - | - |
| 39 | `recent_major_changes` | `text` | NULL | - | - |
| 40 | `summary_kor` | `jsonb` | NULL | - | - |
| 41 | `summary_model_name` | `character varying(64)` | NULL | - | - |

### `gold.v_drug_organ_dosing`

> **설명:** gold.v_drug_organ_dosing
> **유형:** View · **컬럼 수:** 9 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `core.drug_sections`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 201103928 |
| 2 | `doc_type` | `character varying(10)` | NULL | - | NB |
| 3 | `section_seq` | `smallint` | NULL | - | 3 |
| 4 | `section_code` | `character varying(30)` | NULL | - | ADVERSE_REACTION |
| 5 | `section_title` | `text` | NULL | - | 이상반응 |
| 6 | `has_renal_info` | `boolean` | NULL | - | True |
| 7 | `renal_snippet` | `text` | NULL | - | 흔치 않음 : 급성 신부전 |
| 8 | `has_hepatic_info` | `boolean` | NULL | - | False |
| 9 | `hepatic_snippet` | `text` | NULL | - | - |

### `gold.v_drug_patents`

> **설명:** gold.v_drug_patents
> **유형:** View · **컬럼 수:** 12 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `src.mfds_drug_domestic_patents`, `src.mfds_drug_patents`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `record_key` | `character varying` | NULL | - | ab1618b45e843f9340ee503b6134e1d3 |
| 2 | `item_seq` | `character varying(20)` | NULL | - | 200907580 |
| 3 | `patent_no` | `character varying` | NULL | - | 10-0328769 |
| 4 | `page_category` | `character varying(40)` | NULL | - | 제품특허 |
| 5 | `patent_type` | `character varying(40)` | NULL | - | 기타 |
| 6 | `invention_title` | `text` | NULL | - | 에리스로포이에틴유사체 |
| 7 | `patentee` | `text` | NULL | - | 암젠 케이-에이, 인*. |
| 8 | `patent_status` | `character varying(40)` | NULL | - | 소멸 |
| 9 | `patent_reg_date` | `date` | NULL | - | 2002-03-05 |
| 10 | `patent_end_date` | `date` | NULL | - | 2015-11-17 |
| 11 | `pms_end_date` | `date` | NULL | - | - |
| 12 | `is_active_patent` | `boolean` | NULL | - | False |

### `gold.v_drug_price_history`

> **설명:** gold.v_drug_price_history
> **유형:** View · **컬럼 수:** 15 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `src.hira_dgamt`, `src.hira_std_code_master`, `src.mfds_drugs`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 198800141 |
| 2 | `edi_code` | `character varying(9)` | NULL | - | 643301340 |
| 3 | `apply_start_date` | `date` | NULL | - | 2013-05-01 |
| 4 | `pay_type` | `character varying(20)` | NULL | - | 삭제 |
| 5 | `max_price` | `bigint` | NULL | - | 0 |
| 6 | `spec` | `character varying(50)` | NULL | - | 1 |
| 7 | `unit` | `character varying(30)` | NULL | - | 병 |
| 8 | `etc_otc` | `character varying(20)` | NULL | - | 전문 |
| 9 | `subst_possible_type` | `character varying(30)` | NULL | - | - |
| 10 | `prev_edi_code` | `character varying(20)` | NULL | - | A01204831 |
| 11 | `next_edi_code` | `character varying(20)` | NULL | - | - |
| 12 | `hira_item_name` | `text` | NULL | - | 세피라드주0.5그람(세프피라미드나트륨) |
| 13 | `sell_expect_date` | `date` | NULL | - | - |
| 14 | `low_price_ess_type` | `character varying(30)` | NULL | - | - |
| 15 | `low_price_ess_add_price` | `bigint` | NULL | - | 0 |

### `gold.v_drug_recalls`

> **설명:** gold.v_drug_recalls
> **유형:** View · **컬럼 수:** 13 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `src.mfds_drug_recalls`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `recall_key` | `character varying(32)` | NULL | - | 4b549ca94a08316952f47adad708cccf |
| 2 | `item_seq` | `character varying(20)` | NULL | - | 202600912 |
| 3 | `item_name` | `text` | NULL | - | 제로가드덴탈형황사방역마스크(KF94)(대형,소형)(흰색,검정색) |
| 4 | `entp_name` | `text` | NULL | - | 주식회사 제로가드 |
| 5 | `recall_reason` | `text` | NULL | - | 분진포집효율 부적합 |
| 6 | `lot_no` | `text` | NULL | - | ZM02 |
| 7 | `manufacture_date_raw` | `character varying(50)` | NULL | - | 20260824 |
| 8 | `shelf_life_raw` | `text` | NULL | - | - |
| 9 | `package_unit` | `text` | NULL | - | 자사포장단위 |
| 10 | `command_date` | `date` | NULL | - | 2026-11-27 |
| 11 | `open_end_date` | `date` | NULL | - | 2029-11-26 |
| 12 | `is_active` | `boolean` | NULL | - | True |
| 13 | `remark` | `text` | NULL | - | - |

### `gold.v_drug_revaluations`

> **설명:** gold.v_drug_revaluations
> **유형:** View · **컬럼 수:** 9 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `src.mfds_drug_revaluations`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `reval_key` | `character varying(32)` | NULL | - | ec23f12742b48a8f489afc18c6089c5e |
| 2 | `item_seq` | `character varying(20)` | NULL | - | 199800889 |
| 3 | `reeval_year` | `smallint` | NULL | - | 2007 |
| 4 | `reeval_type` | `character varying(100)` | NULL | - | 생동재평가 |
| 5 | `result_date` | `date` | NULL | - | - |
| 6 | `class_name` | `text` | NULL | - | 기타의 화학요법제 |
| 7 | `item_name` | `text` | NULL | - | 삼아아시클로버정 |
| 8 | `entp_name` | `text` | NULL | - | 삼아제약(주) |
| 9 | `permit_date` | `date` | NULL | - | 1998-09-29 |

### `gold.v_drug_safety_letters`

> **설명:** gold.v_drug_safety_letters
> **유형:** View · **컬럼 수:** 13 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `core.drug_safety_letter_links`, `src.mfds_safety_letters`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 201402285 |
| 2 | `matched_term` | `text` | NULL | - | 리포빈주 |
| 3 | `match_type` | `character varying(20)` | NULL | - | ITEM_NAME |
| 4 | `letter_no` | `character varying(30)` | NULL | - | 405 |
| 5 | `title` | `text` | NULL | - | 필수인지질성물질 함유 주사제(리포빈주사]에 대한 안전성서한 및 부… |
| 6 | `notice_no` | `character varying(60)` | NULL | - | 9340 |
| 7 | `div_name` | `character varying(50)` | NULL | - | 안전성서한 |
| 8 | `notice_date` | `date` | NULL | - | 2010-12-13 |
| 9 | `summary` | `text` | NULL | - | - |
| 10 | `content` | `text` | NULL | - | 1. 우리 청에서는 허가사항의 적응증인 "간경변에 의한 간성혼수 … |
| 11 | `action_detail` | `text` | NULL | - | - |
| 12 | `dept_name` | `character varying(100)` | NULL | - | 바이오생약국 한약정책과 |
| 13 | `attach_file_url` | `text` | NULL | - | https://nedrug.mfds.go.kr/cmn/edms/d… |

### `gold.v_drug_sections`

> **설명:** gold.v_drug_sections
> **유형:** View · **컬럼 수:** 10 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `core.drug_sections`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 201103928 |
| 2 | `doc_type` | `character varying(10)` | NULL | - | EE |
| 3 | `section_seq` | `smallint` | NULL | - | 1 |
| 4 | `section_code` | `character varying(30)` | NULL | - | EFFICACY |
| 5 | `section_group` | `character varying(10)` | NULL | - | SUMMARY |
| 6 | `section_title` | `text` | NULL | - | 효능·효과 |
| 7 | `content` | `text` | NULL | - | 임신기간이 34주 미만인 조산아에서 혈역학적으로 유의한 동맥관 개… |
| 8 | `content_html` | `text` | NULL | - | - |
| 9 | `has_renal_info` | `boolean` | NULL | - | False |
| 10 | `has_hepatic_info` | `boolean` | NULL | - | False |

### `gold.v_drug_supply_shortages`

> **설명:** [서빙 뷰] 식약처 의약품 공급부족 보고 이력 및 최근 1년 내 보고 여부
> **유형:** View · **컬럼 수:** 14 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `gold.v_drug_master`, `src.mfds_supply_shortages`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `shortage_key` | `character varying(32)` | NULL | - | eead28c8c62aa91ad9594ccdf13eca5e |
| 2 | `item_seq` | `character varying(20)` | NULL | - | 201201278 |
| 3 | `item_name` | `text` | NULL | - | 비사진나잘스프레이(덱스판테놀) |
| 4 | `entp_name` | `text` | NULL | - | 동아제약(주) |
| 5 | `biz_reg_no` | `character varying(20)` | NULL | - | 2048100130 |
| 6 | `std_codes_raw` | `text` | NULL | - | 8806265001705,8806425067602,88062650… |
| 7 | `report_date` | `date` | NULL | - | 2024-07-10 |
| 8 | `is_recent` | `boolean` | NULL | - | False |
| 9 | `has_drug_detail` | `boolean` | NULL | - | True |
| 10 | `is_active_permit` | `boolean` | NULL | - | True |
| 11 | `etc_otc_name` | `text` | NULL | - | 일반의약품 |
| 12 | `pay_type` | `character varying(20)` | NULL | - | - |
| 13 | `max_price` | `bigint` | NULL | - | - |
| 14 | `bundle_count` | `integer` | NULL | - | 0 |

### `gold.v_dur_combo_bidirectional`

> **설명:** gold.v_dur_combo_bidirectional
> **유형:** View · **컬럼 수:** 18 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `src.mfds_dur_ingr_combo`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `combo_key` | `character varying(32)` | NULL | - | bafbbc1d1132675cd5b4e8d8845f145c |
| 2 | `base_ingr_code` | `character varying(20)` | NULL | - | D000003 |
| 3 | `base_ingr_kor_name` | `text` | NULL | - | 넬피나비어 |
| 4 | `base_ingr_eng_name` | `text` | NULL | - | Nelfinavir |
| 5 | `base_origin_raw` | `text` | NULL | - | [M088546]메실산넬피나비어 |
| 6 | `base_class` | `text` | NULL | - | [06290]기타의 화학요법제 |
| 7 | `target_ingr_code` | `character varying(20)` | NULL | - | D000007 |
| 8 | `target_ingr_kor_name` | `text` | NULL | - | 미다졸람 |
| 9 | `target_ingr_eng_name` | `text` | NULL | - | Midazolam |
| 10 | `target_origin_raw` | `text` | NULL | - | [M088434]미다졸람/[M222760]미다졸람 |
| 11 | `target_class` | `text` | NULL | - | [01120]최면진정제 |
| 12 | `prohibit_content` | `text` | NULL | - | 진정작용의 증가 및 연장, 호흡저하판막심장병 위험 |
| 13 | `remark` | `text` | NULL | - | - |
| 14 | `notice_date` | `date` | NULL | - | 2010-05-25 |
| 15 | `base_mix_type` | `text` | NULL | - | 단일 |
| 16 | `base_mix_ingr` | `text` | NULL | - | - |
| 17 | `target_mix_type` | `text` | NULL | - | 단일 |
| 18 | `target_mix_ingr` | `text` | NULL | - | - |

### `gold.v_dur_rules_all`

> **설명:** gold.v_dur_rules_all
> **유형:** View · **컬럼 수:** 18 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `src.mfds_dur_age`, `src.mfds_dur_dosage`, `src.mfds_dur_duration`, `src.mfds_dur_efficacy_dup`, `src.mfds_dur_elderly`, `src.mfds_dur_pregnancy`, `src.mfds_dur_split`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | NULL | - | 95a2a7ddba333cc5e27e102936675f68 |
| 2 | `dur_type` | `text` | NULL | - | age |
| 3 | `item_seq` | `character varying(20)` | NULL | - | 197100097 |
| 4 | `type_name` | `text` | NULL | - | 특정연령대금기 |
| 5 | `ingr_code` | `text` | NULL | - | D000440 |
| 6 | `ingr_name` | `text` | NULL | - | 벤즈트로핀메실산염 |
| 7 | `ingr_eng_name` | `text` | NULL | - | Benztropine Mesylate |
| 8 | `form_name` | `text` | NULL | - | 나정 |
| 9 | `mix_type` | `text` | NULL | - | 단일 |
| 10 | `mix_ingr` | `text` | NULL | - | - |
| 11 | `main_ingr` | `text` | NULL | - | [M247864]벤즈트로핀메실산염 |
| 12 | `effect_group_name` | `text` | NULL | - | - |
| 13 | `series_name` | `text` | NULL | - | - |
| 14 | `prohibit_content` | `text` | NULL | - | 생명을 위협하는 경우를 제외하고는 3세 미만 소아에 사용하지 말 … |
| 15 | `remark` | `text` | NULL | - | - |
| 16 | `permit_date` | `date` | NULL | - | 1971-02-02 |
| 17 | `notice_date` | `date` | NULL | - | 2014-01-09 |
| 18 | `change_date` | `date` | NULL | - | 2013-11-27 |

### `gold.v_hira_dgamt_latest`

> **설명:** gold.v_hira_dgamt_latest
> **유형:** View · **컬럼 수:** 19 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `src.hira_dgamt`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `edi_code` | `character varying(9)` | NULL | - | 050100010 |
| 2 | `apply_start_date` | `date` | NULL | - | 2026-01-01 |
| 3 | `item_name` | `text` | NULL | - | 아셀렉스캡슐2밀리그램(폴마콕시브)_(2mg/1캡슐) |
| 4 | `entp_name` | `text` | NULL | - | 크리스탈지노믹스(주) |
| 5 | `ingr_code` | `character varying(20)` | NULL | - | 636401ACH |
| 6 | `meft_div_no` | `character varying(10)` | NULL | - | 114 |
| 7 | `route` | `character varying(20)` | NULL | - | 내복 |
| 8 | `spec` | `character varying(50)` | NULL | - | 1 |
| 9 | `unit` | `character varying(30)` | NULL | - | 캡슐 |
| 10 | `max_price` | `bigint` | NULL | - | 469 |
| 11 | `pay_type` | `character varying(20)` | NULL | - | 급여 |
| 12 | `etc_otc` | `character varying(20)` | NULL | - | 전문 |
| 13 | `subst_possible_type` | `character varying(30)` | NULL | - | - |
| 14 | `low_price_ess_type` | `character varying(30)` | NULL | - | - |
| 15 | `low_price_ess_add_price` | `bigint` | NULL | - | - |
| 16 | `opt_compound_type` | `character varying(50)` | NULL | - | - |
| 17 | `prev_edi_code` | `character varying(20)` | NULL | - | - |
| 18 | `next_edi_code` | `character varying(20)` | NULL | - | - |
| 19 | `sell_expect_date` | `date` | NULL | - | - |

### `gold.v_hira_std_latest_codes`

> **설명:** gold.v_hira_std_latest_codes
> **유형:** View · **컬럼 수:** 21 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `src.hira_std_code_master`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `kd_barcode` | `character varying(13)` | NULL | - | 8806650000511 |
| 2 | `rep_kd_barcode` | `character varying(13)` | NULL | - | 8806650000504 |
| 3 | `edi_code` | `character varying(9)` | NULL | - | 665000051 |
| 4 | `revised_edi_code` | `character varying(20)` | NULL | - | - |
| 5 | `item_seq` | `character varying(20)` | NULL | - | 200503021 |
| 6 | `std_name` | `text` | NULL | - | 경보세포탁심나트륨주0.5그램(수출용) |
| 7 | `entp_name` | `text` | NULL | - | (주)경보제약 |
| 8 | `drug_spec` | `text` | NULL | - | 0.5그램 |
| 9 | `pack_total_qty` | `integer` | NULL | - | 1 |
| 10 | `form_name` | `character varying(100)` | NULL | - | 바이알 |
| 11 | `pack_form` | `text` | NULL | - | Vial |
| 12 | `etc_otc_name` | `character varying(30)` | NULL | - | 전문의약품 |
| 13 | `special_mgmt_type` | `character varying(60)` | NULL | - | 해당사항없음 |
| 14 | `is_safety_otc` | `boolean` | NULL | - | False |
| 15 | `is_special_drug` | `boolean` | NULL | - | False |
| 16 | `ingr_code` | `character varying(20)` | NULL | - | - |
| 17 | `atc_code` | `character varying(20)` | NULL | - | J01DD01 |
| 18 | `permit_date` | `date` | NULL | - | 2005-09-09 |
| 19 | `cancel_date` | `date` | NULL | - | 2024-07-08 |
| 20 | `transfer_start_date` | `date` | NULL | - | - |
| 21 | `transfer_end_date` | `date` | NULL | - | - |

### `gold.v_safety_letters`

> **설명:** gold.v_safety_letters
> **유형:** View · **컬럼 수:** 12 · **적재 건수:** - · **용량:** -
> **의존 원천 (`pg_depend`):** `src.mfds_safety_letters`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| ---: | --- | --- | --- | --- | --- |
| 1 | `letter_no` | `character varying(30)` | NULL | - | 517 |
| 2 | `title` | `text` | NULL | - | 의약품 안전성 서한 배포 알림 |
| 3 | `notice_no` | `character varying(60)` | NULL | - | - |
| 4 | `div_code` | `character varying(20)` | NULL | - | 01 |
| 5 | `div_name` | `character varying(50)` | NULL | - | 안전성서한 |
| 6 | `notice_date` | `date` | NULL | - | 2026-11-10 |
| 7 | `open_start_date` | `date` | NULL | - | 2026-11-10 |
| 8 | `summary` | `text` | NULL | - | - |
| 9 | `content` | `text` | NULL | - | 1. 미국 식품의약품국(FDA)에서 발표한 글루카곤유사펩타이드-1… |
| 10 | `action_detail` | `text` | NULL | - | - |
| 11 | `dept_name` | `character varying(100)` | NULL | - | 의약품안전과 |
| 12 | `attach_file_url` | `text` | NULL | - | https://nedrug.mfds.go.kr/cmn/edms/d… |
