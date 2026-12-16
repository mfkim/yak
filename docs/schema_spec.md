# yak 전체 데이터베이스 테이블 명세서

> **생성 기준:** 2026-12-16 00:35:31 KST · PostgreSQL 18 실DB 카탈로그(`pg_catalog` · `pg_depend`) 자동 추출
> **구성:** `ops` (2) · `src` (28) · `core` (7) · `gold` (보조 4 + 마트 5 + 서빙 23 = 32) — **총 69개 오브젝트**
> **원천 원칙:** 수동 CSV·웹 크롤링·제3자 독점 라이선스 0건 — **100% 정식 공공 REST API 무인 파이프라인**

---

## 1. 계층 흐름 요약

```mermaid
flowchart LR
    OPS["ops (2)<br/>감사 · 워터마크"] -.-> SRC["src (28)<br/>정식 공공 API 원천"]
    OPS -.-> CORE["core (7)<br/>표/문단 파싱 · 상병/FDA/서한 매핑"]
    SRC --> CORE --> GOLD["gold (32)<br/>보조 4 → 마트 5 → 서빙 23"]
    SRC --> GOLD --> API["FastAPI 서비스 (29 v1 APIs + 2 System)"]
```

## 2. 전체 오브젝트 인덱스 (69개)

| 스키마 | 오브젝트명 | 유형 | 컬럼 수 | 적재 건수 | 용량 | 역할 요약 |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `ops` | `etl_run_logs` | Table | 18 | 143 | 144 kB | ETL 수집·증분 워터마크·변경 건수·WAP 품질 검증 실행 이력 로그 |
| `ops` | `etl_watermarks` | Table | 7 | 30 | 72 kB | 소스별 증분 기준일(워터마크) 및 WAP 건수 급감 판정용 직전 성공 기준 테이블 |
| `src` | `ext_ingr_global_map` | Table | 16 | 3,872 | 1568 kB | 국내 영문 성분 토큰 ↔ 미국 NIH RxNorm / FDA UNII 정규화 매핑 브릿지 |
| `src` | `ext_ingr_monographs` | Table | 42 | 1,249 | 31 MB | 미국 FDA OpenFDA Drug Label (SPL) 단일 주성분 임상약리 모노그래프 원천 |
| `src` | `hira_atc_master` | Table | 16 | 21,967 | 8160 kB | 심평원 의약품 주성분별 WHO ATC 코드 매핑 (odcloud 15118958) |
| `src` | `hira_dgamt` | Table | 24 | 94,433 | 31 MB | 심평원 약가기준정보 마스터 (15054445/getDgamtList, SCD Type 2 이력) |
| `src` | `hira_disease_master` | Table | 19 | 44,846 | 45 MB | 심평원 KCD 상병마스터 (odcloud 15067467, 동일 상병코드 동의어 병합) |
| `src` | `hira_ingr_master` | Table | 17 | 60,901 | 19 MB | 심평원 의약품 성분·약효 마스터 (15021027/getMajorCmpnNmCdList) |
| `src` | `hira_std_code_master` | Table | 30 | 312,086 | 142 MB | 심평원 약가마스터 의약품표준코드 REST API 원천 마스터 (식약처 item_seq ↔ 심평원 edi_code 공식 브리지) |
| `src` | `mfds_drug_bioeq` | Table | 13 | 12,053 | 4240 kB | 식약처 생물학적동등성인정품목 (15058447/getMdcBioEqList01) |
| `src` | `mfds_drug_bundles` | Table | 24 | 16,271 | 11 MB | 식약처 묶음의약품(위수탁·공동생동 동일 제조소 대표품목 ↔ 위탁품목 매핑) |
| `src` | `mfds_drug_comp` | Table | 13 | 3,345 | 1200 kB | 식약처 대조약조회 마스터 (15058806/getMdcCompDrugList04) |
| `src` | `mfds_drug_domestic_patents` | Table | 15 | 6,038 | 3048 kB | 식약처 의약품 국내 특허현황(특허등록번호·특허등록일·특허권자) |
| `src` | `mfds_drug_guides` | Table | 19 | 4,740 | 12 MB | 식약처 의약품개요정보 e약은요 (15075057/getDrbEasyDrugList) |
| `src` | `mfds_drug_idents` | Table | 38 | 25,534 | 15 MB | 식약처 의약품 낱알식별 정보 (15057639/getMdcinGrnIdntfcInfoList03) |
| `src` | `mfds_drug_main_ingrs` | Table | 19 | 125,189 | 60 MB | 식약처 의약품 제품 주성분 상세 1:N (15095677/getDrugPrdtMcpnDtlInq08) |
| `src` | `mfds_drug_patents` | Table | 18 | 188,972 | 87 MB | 식약처 의약품 특허정보(특허번호·구분·발명명칭·특허권자·존속만료일) |
| `src` | `mfds_drug_prmsn_list` | Table | 26 | 42,689 | 22 MB | 식약처 의약품 제품 허가 목록 (15095677/getDrugPrdtPrmsnInq08) |
| `src` | `mfds_drug_recalls` | Table | 21 | 962 | 736 kB | 식약처 의약품 회수·판매중지 명령 (MdcinRtrvlSleStpgeInfoService05) |
| `src` | `mfds_drug_revaluations` | Table | 17 | 55,847 | 22 MB | 식약처 의약품 재평가 정보(문헌·생동·임상 재평가 연도 및 결과 공고일) |
| `src` | `mfds_drugs` | Table | 49 | 42,689 | 1005 MB | 식약처 의약품 제품 허가정보 상세 (15095677/getDrugPrdtPrmsnDtlInq08) |
| `src` | `mfds_dur_age` | Table | 27 | 2,770 | 2208 kB | 식약처 DUR 특정연령대금기 (15059486/getSpcifyAgrdeTabooInfoList03) |
| `src` | `mfds_dur_dosage` | Table | 27 | 6,400 | 4592 kB | 식약처 DUR 용량주의 (15059486/getCpctyAtentInfoList03) |
| `src` | `mfds_dur_duration` | Table | 27 | 461 | 424 kB | 식약처 DUR 투여기간주의 (15059486/getMdctnPdAtentInfoList03) |
| `src` | `mfds_dur_efficacy_dup` | Table | 34 | 7,094 | 5936 kB | 식약처 DUR 효능군중복주의 (15059486/getEfcyDplctInfoList03) |
| `src` | `mfds_dur_elderly` | Table | 27 | 2,299 | 1640 kB | 식약처 DUR 노인주의 (15059486/getOdsnAtentInfoList03) |
| `src` | `mfds_dur_ingr_combo` | Table | 25 | 1,838 | 1544 kB | 식약처 DUR 성분 병용금기 (15056780/getUsjntTabooInfoList02) |
| `src` | `mfds_dur_pregnancy` | Table | 27 | 15,791 | 13 MB | 식약처 DUR 임부금기 (15059486/getPwnmTabooInfoList03) |
| `src` | `mfds_dur_split` | Table | 22 | 2,193 | 1360 kB | 식약처 DUR 서방정분할주의 (15059486/getSeobangjeongPartitnAtentInfoList03) |
| `src` | `mfds_safety_letters` | Table | 17 | 322 | 448 kB | 식약처 의약품 안전성 서한·속보 원문 및 첨부파일 URL |
| `core` | `drug_disease_links` | Table | 8 | 167,779 | 51 MB | 식약처 허가 효능·효과 텍스트 기반 연관 KCD 상병코드 매핑 테이블 |
| `core` | `drug_ingredients` | Table | 8 | 391,539 | 142 MB | 식약처 허가 주성분·첨가제 및 원료코드(Mxxxxxx) 분리 파생 테이블 |
| `core` | `drug_materials` | Table | 11 | 94,069 | 24 MB | 식약처 원료약품 및 분량 원문(material_raw) 정형 파생 테이블 |
| `core` | `drug_monograph_links` | Table | 7 | 46,926 | 13 MB | 국내 품목(item_seq)과 OpenFDA 성분 모노그래프(src.ext_ingr_monographs) N:M 브릿지 |
| `core` | `drug_safety_letter_links` | Table | 7 | 20,696 | 4296 kB | 국내 품목(item_seq) ↔ 식약처 안전성 서한(letter_no) 제품명·주성분 매핑 브리지 |
| `core` | `drug_sections` | Table | 15 | 484,893 | 1278 MB | 식약처 허가 원문(EE/UD/NB/PN) 섹션 구조화 및 신·간장애 스니펫 파생 테이블 |
| `core` | `ingr_monograph_summaries` | Table | 6 | 0 | 16 kB | OpenFDA 성분 모노그래프 국문 구조화 요약 저장 테이블 (src 원천 계층과 분리) |
| `gold` | `mv_drug_code_packages` | Materialized View | 20 | 312,086 | 81 MB | gold.mv_drug_code_packages |
| `gold` | `mv_drug_dur_combo` | Materialized View | 12 | 280,827 | 113 MB | gold.mv_drug_dur_combo |
| `gold` | `mv_drug_flags` | Materialized View | 16 | 42,670 | 6696 kB | gold.mv_drug_flags |
| `gold` | `mv_drug_master` | Materialized View | 75 | 42,670 | 73 MB | gold.mv_drug_master |
| `gold` | `mv_dur_ingr_drugs` | Materialized View | 2 | 15,674 | 2112 kB | gold.mv_dur_ingr_drugs |
| `gold` | `v_drug_alternatives` | View | 20 | - | - | gold.v_drug_alternatives |
| `gold` | `v_drug_bundles` | View | 17 | - | - | [서빙 뷰] 식약처 묶음의약품(위수탁·동일 제조소 쌍둥이약 클러스터) |
| `gold` | `v_drug_code_packages` | View | 20 | - | - | gold.v_drug_code_packages |
| `gold` | `v_drug_detail` | View | 94 | - | - | gold.v_drug_detail |
| `gold` | `v_drug_diseases` | View | 11 | - | - | gold.v_drug_diseases |
| `gold` | `v_drug_dur_combo` | View | 12 | - | - | gold.v_drug_dur_combo |
| `gold` | `v_drug_dur_combo_drugs` | View | 17 | - | - | gold.v_drug_dur_combo_drugs |
| `gold` | `v_drug_dur_details` | View | 17 | - | - | gold.v_drug_dur_details |
| `gold` | `v_drug_easy_guide` | View | 13 | - | - | gold.v_drug_easy_guide |
| `gold` | `v_drug_ident` | View | 26 | - | - | gold.v_drug_ident |
| `gold` | `v_drug_ingredients` | View | 5 | - | - | gold.v_drug_ingredients |
| `gold` | `v_drug_main_ingrs` | View | 10 | - | - | gold.v_drug_main_ingrs |
| `gold` | `v_drug_master` | View | 90 | - | - | gold.v_drug_master |
| `gold` | `v_drug_materials` | View | 8 | - | - | gold.v_drug_materials |
| `gold` | `v_drug_monographs` | View | 41 | - | - | gold.v_drug_monographs |
| `gold` | `v_drug_organ_dosing` | View | 9 | - | - | gold.v_drug_organ_dosing |
| `gold` | `v_drug_patents` | View | 12 | - | - | [서빙 뷰] 품목별 식약처 등재특허 · 국내 특허현황 및 존속만료일 통합 |
| `gold` | `v_drug_price_history` | View | 15 | - | - | gold.v_drug_price_history |
| `gold` | `v_drug_recalls` | View | 13 | - | - | gold.v_drug_recalls |
| `gold` | `v_drug_revaluations` | View | 9 | - | - | [서빙 뷰] 품목별 식약처 의약품 재평가(문헌·생동·임상) 결과 이력 |
| `gold` | `v_drug_safety_letters` | View | 13 | - | - | [서빙 뷰] 품목별 연관 식약처 의약품 안전성 서한·속보 |
| `gold` | `v_drug_sections` | View | 10 | - | - | gold.v_drug_sections |
| `gold` | `v_dur_combo_bidirectional` | View | 18 | - | - | gold.v_dur_combo_bidirectional |
| `gold` | `v_dur_rules_all` | View | 17 | - | - | gold.v_dur_rules_all |
| `gold` | `v_hira_dgamt_latest` | View | 19 | - | - | gold.v_hira_dgamt_latest |
| `gold` | `v_hira_std_latest_codes` | View | 21 | - | - | [보조 뷰] 심평원 약가마스터 의약품표준코드(kd_barcode) 활성 스냅샷 |
| `gold` | `v_safety_letters` | View | 12 | - | - | [서빙 뷰] 식약처 의약품 안전성 서한·속보 전체 목록 |

---

## `ops` 스키마 상세 (2개)

### `ops.etl_run_logs`

> **설명:** ETL 수집·증분 워터마크·변경 건수·WAP 품질 검증 실행 이력 로그
> **유형:** Table · **컬럼 수:** 18 · **적재 건수:** 143 · **용량:** 144 kB · **PK:** `run_id`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `run_id` | `bigint` | PK | - | 64 |
| 2 | `schema_name` | `character varying(32)` | NOT NULL | 기본: 'src'::character varying | src |
| 3 | `source_name` | `character varying(64)` | NOT NULL | - | hira_ingr_master |
| 4 | `run_mode` | `character varying(20)` | NOT NULL | 기본: 'full'::character varying | full |
| 5 | `started_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 19:33:59.225652+09:00 |
| 6 | `finished_at` | `timestamp with time zone` | NULL | - | 2026-12-10 19:33:59.780494+09:00 |
| 7 | `duration_sec` | `numeric(10,2)` | NULL | - | 0.55 |
| 8 | `watermark_from` | `character varying(32)` | NULL | - | - |
| 9 | `watermark_to` | `character varying(32)` | NULL | - | 20261210 |
| 10 | `api_total_count` | `integer` | NULL | - | 0 |
| 11 | `rows_fetched` | `integer` | NOT NULL | 기본: 0 | 0 |
| 12 | `rows_inserted` | `integer` | NOT NULL | 기본: 0 | 0 |
| 13 | `rows_updated` | `integer` | NOT NULL | 기본: 0 | 0 |
| 14 | `rows_unchanged` | `integer` | NOT NULL | 기본: 0 | 0 |
| 15 | `rows_deleted` | `integer` | NOT NULL | 기본: 0 | 0 |
| 16 | `bronze_path` | `text` | NULL | - | full/20261210/hira_ingr_master.jsonl… |
| 17 | `status` | `character varying(20)` | NOT NULL | 기본: 'RUNNING'::character varying | SUCCESS |
| 18 | `error_message` | `text` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_etl_logs_counts` | CHECK | `CHECK (rows_fetched >= 0 AND rows_inserted >= 0 AND rows_updated >= 0 AND rows_unchanged >= 0 AND rows_deleted >= 0 AND (api_total_count IS NULL OR api_total_co…` |
| `ck_etl_logs_mode` | CHECK | `CHECK (run_mode::text = ANY (ARRAY['full'::character varying, 'daily'::character varying, 'weekly'::character varying, 'monthly'::character varying, 'external':…` |
| `ck_etl_logs_running` | CHECK | `CHECK ((status::text = 'RUNNING'::text) = (finished_at IS NULL))` |
| `ck_etl_logs_schema` | CHECK | `CHECK (schema_name::text = ANY (ARRAY['ops'::character varying, 'src'::character varying, 'core'::character varying, 'gold'::character varying]::text[]))` |
| `ck_etl_logs_status` | CHECK | `CHECK (status::text = ANY (ARRAY['RUNNING'::character varying, 'SUCCESS'::character varying, 'FAILED'::character varying, 'ROLLED_BACK'::character varying]::tex…` |
| `ck_etl_logs_time` | CHECK | `CHECK (finished_at IS NULL OR finished_at >= started_at)` |
| `etl_run_logs_pkey` | PK | `PRIMARY KEY (run_id)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `etl_run_logs_pkey` | PK | BTREE | `CREATE UNIQUE INDEX etl_run_logs_pkey ON ops.etl_run_logs USING btree (run_id)` |
| `idx_etl_run_logs_last_success` | INDEX | BTREE | `CREATE INDEX idx_etl_run_logs_last_success ON ops.etl_run_logs USING btree (source_name, finished_at DESC) WHERE status::text = 'SUCCESS'::text` |
| `idx_etl_run_logs_source_started` | INDEX | BTREE | `CREATE INDEX idx_etl_run_logs_source_started ON ops.etl_run_logs USING btree (source_name, started_at DESC)` |
| `idx_etl_run_logs_started` | INDEX | BTREE | `CREATE INDEX idx_etl_run_logs_started ON ops.etl_run_logs USING btree (started_at DESC)` |

### `ops.etl_watermarks`

> **설명:** 소스별 증분 기준일(워터마크) 및 WAP 건수 급감 판정용 직전 성공 기준 테이블
> **유형:** Table · **컬럼 수:** 7 · **적재 건수:** 30 · **용량:** 72 kB · **PK:** `source_name`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `source_name` | `character varying(64)` | PK | - | mfds_safety_letters |
| 2 | `schema_name` | `character varying(32)` | NOT NULL | 기본: 'src'::character varying | src |
| 3 | `last_watermark` | `character varying(32)` | NULL | - | 20261216 |
| 4 | `last_run_id` | `bigint` | NULL | - | 447 |
| 5 | `last_api_total` | `integer` | NULL | - | 322 |
| 6 | `last_success_at` | `timestamp with time zone` | NULL | - | 2026-12-16 00:19:26.565480+09:00 |
| 7 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-16 00:19:26.565480+09:00 |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_etl_wm_api_total` | CHECK | `CHECK (last_api_total IS NULL OR last_api_total >= 0)` |
| `ck_etl_wm_schema` | CHECK | `CHECK (schema_name::text = ANY (ARRAY['ops'::character varying, 'src'::character varying, 'core'::character varying, 'gold'::character varying]::text[]))` |
| `etl_watermarks_last_run_id_fkey` | FK | `FOREIGN KEY (last_run_id) REFERENCES ops.etl_run_logs(run_id) ON DELETE SET NULL` |
| `etl_watermarks_pkey` | PK | `PRIMARY KEY (source_name)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `etl_watermarks_pkey` | PK | BTREE | `CREATE UNIQUE INDEX etl_watermarks_pkey ON ops.etl_watermarks USING btree (source_name)` |
| `idx_etl_watermarks_last_run_id` | INDEX | BTREE | `CREATE INDEX idx_etl_watermarks_last_run_id ON ops.etl_watermarks USING btree (last_run_id) WHERE last_run_id IS NOT NULL` |

---

## `src` 스키마 상세 (28개)

### `src.ext_ingr_global_map`

> **설명:** 국내 영문 성분 토큰 ↔ 미국 NIH RxNorm / FDA UNII 정규화 매핑 브릿지
> **유형:** Table · **컬럼 수:** 16 · **적재 건수:** 3,872 · **용량:** 1568 kB · **PK:** `raw_ingr_norm`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `raw_ingr_norm` | `character varying(255)` | PK | 소문자·공백 정규화 원문 영문 성분 토큰 | hawthorn berry 60% ethanol extract |
| 2 | `raw_ingr_sample` | `text` | NOT NULL | - | Hawthorn Berry 60% Ethanol Extract |
| 3 | `drug_count` | `integer` | NOT NULL | 기본: 0 | 17 |
| 4 | `base_name_clean` | `text` | NULL | - | hawthorn berry 60% ethanol extract |
| 5 | `rxcui` | `character varying(20)` | NULL | - | - |
| 6 | `rx_ingr_name` | `text` | NULL | - | - |
| 7 | `unii` | `character varying(20)` | NULL | - | - |
| 8 | `monograph_key` | `character varying(255)` | NULL | - | - |
| 9 | `match_method` | `character varying(30)` | NULL | RXNORM_IN \| RXNORM_EXACT \| SALT_STRIPPED \| DIRECT | - |
| 10 | `status` | `character varying(20)` | NOT NULL | PENDING \| MATCHED \| NO_FDA_LABEL \| NOT_FOUND \| ERROR (기본: 'PENDING'::charact… | NOT_FOUND |
| 11 | `error_message` | `text` | NULL | - | - |
| 12 | `row_hash` | `character varying(64)` | NOT NULL | - | 0cce0615d4d8b8c1886defc95899da767396… |
| 13 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 22:39:01.302081+09:00 |
| 14 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 23:08:50.625194+09:00 |
| 15 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 16 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_ext_ingr_global_map_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_ext_ingr_global_map_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `ck_ext_map_drug_count` | CHECK | `CHECK (drug_count >= 0)` |
| `ck_ext_map_method` | CHECK | `CHECK (match_method IS NULL OR (match_method::text = ANY (ARRAY['RXNORM_IN'::character varying, 'RXNORM_EXACT'::character varying, 'SALT_STRIPPED'::character va…` |
| `ck_ext_map_status` | CHECK | `CHECK (status::text = ANY (ARRAY['PENDING'::character varying, 'MATCHED'::character varying, 'NO_FDA_LABEL'::character varying, 'NOT_FOUND'::character varying, …` |
| `ext_ingr_global_map_pkey` | PK | `PRIMARY KEY (raw_ingr_norm)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `ext_ingr_global_map_pkey` | PK | BTREE | `CREATE UNIQUE INDEX ext_ingr_global_map_pkey ON src.ext_ingr_global_map USING btree (raw_ingr_norm)` |
| `idx_ext_map_mono_key` | INDEX | BTREE | `CREATE INDEX idx_ext_map_mono_key ON src.ext_ingr_global_map USING btree (monograph_key) WHERE monograph_key IS NOT NULL` |
| `idx_ext_map_status` | INDEX | BTREE | `CREATE INDEX idx_ext_map_status ON src.ext_ingr_global_map USING btree (status, drug_count DESC)` |
| `idx_ext_map_unii` | INDEX | BTREE | `CREATE INDEX idx_ext_map_unii ON src.ext_ingr_global_map USING btree (unii) WHERE unii IS NOT NULL` |

### `src.ext_ingr_monographs`

> **설명:** 미국 FDA OpenFDA Drug Label (SPL) 단일 주성분 임상약리 모노그래프 원천
> **유형:** Table · **컬럼 수:** 42 · **적재 건수:** 1,249 · **용량:** 31 MB · **PK:** `monograph_key`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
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
| 16 | `is_single_ingredient_label` | `boolean` | NOT NULL | 기본: false | True |
| 17 | `section_score` | `smallint` | NOT NULL | 대표 라벨 섹션 충실도 점수 (기본: 0) | 37 |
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
| 39 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 22:40:52.749152+09:00 |
| 40 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 22:40:52.749152+09:00 |
| 41 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 42 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_ext_ingr_monographs_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_ext_ingr_monographs_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `ck_ext_mono_score` | CHECK | `CHECK (section_score >= 0)` |
| `ext_ingr_monographs_pkey` | PK | `PRIMARY KEY (monograph_key)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `ext_ingr_monographs_pkey` | PK | BTREE | `CREATE UNIQUE INDEX ext_ingr_monographs_pkey ON src.ext_ingr_monographs USING btree (monograph_key)` |
| `idx_ext_mono_name_trgm` | INDEX | GIN | `CREATE INDEX idx_ext_mono_name_trgm ON src.ext_ingr_monographs USING gin (canonical_name gin_trgm_ops)` |
| `idx_ext_mono_rxcui` | INDEX | BTREE | `CREATE INDEX idx_ext_mono_rxcui ON src.ext_ingr_monographs USING btree (rxcui) WHERE rxcui IS NOT NULL` |
| `idx_ext_mono_unii` | INDEX | BTREE | `CREATE INDEX idx_ext_mono_unii ON src.ext_ingr_monographs USING btree (unii) WHERE unii IS NOT NULL` |

### `src.hira_atc_master`

> **설명:** 심평원 의약품 주성분별 WHO ATC 코드 매핑 (odcloud 15118958)
> **유형:** Table · **컬럼 수:** 16 · **적재 건수:** 21,967 · **용량:** 8160 kB · **PK:** `atc_code`, `edi_code`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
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
| 13 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 19:34:00.507368+09:00 |
| 14 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 19:34:00.507368+09:00 |
| 15 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 16 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_hira_atc_master_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_hira_atc_master_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `hira_atc_master_pkey` | PK | `PRIMARY KEY (edi_code, atc_code)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `hira_atc_master_pkey` | PK | BTREE | `CREATE UNIQUE INDEX hira_atc_master_pkey ON src.hira_atc_master USING btree (edi_code, atc_code)` |
| `idx_hira_atc_code` | INDEX | BTREE | `CREATE INDEX idx_hira_atc_code ON src.hira_atc_master USING btree (atc_code)` |
| `idx_hira_atc_ingr` | INDEX | BTREE | `CREATE INDEX idx_hira_atc_ingr ON src.hira_atc_master USING btree (ingr_code) WHERE ingr_code IS NOT NULL` |
| `idx_hira_atc_lvl4` | INDEX | BTREE | `CREATE INDEX idx_hira_atc_lvl4 ON src.hira_atc_master USING btree (atc_lvl4)` |

### `src.hira_dgamt`

> **설명:** 심평원 약가기준정보 마스터 (15054445/getDgamtList, SCD Type 2 이력)
> **유형:** Table · **컬럼 수:** 24 · **적재 건수:** 94,433 · **용량:** 31 MB · **PK:** `apply_start_date`, `edi_code`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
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
| 21 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 07:21:10.286117+09:00 |
| 22 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 07:21:10.286117+09:00 |
| 23 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 24 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_hira_dgamt_add_price` | CHECK | `CHECK (low_price_ess_add_price IS NULL OR low_price_ess_add_price >= 0)` |
| `ck_hira_dgamt_max_price` | CHECK | `CHECK (max_price IS NULL OR max_price >= 0)` |
| `ck_hira_dgamt_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_hira_dgamt_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `hira_dgamt_pkey` | PK | `PRIMARY KEY (edi_code, apply_start_date)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `hira_dgamt_pkey` | PK | BTREE | `CREATE UNIQUE INDEX hira_dgamt_pkey ON src.hira_dgamt USING btree (edi_code, apply_start_date)` |
| `idx_hira_dgamt_apply_date` | INDEX | BTREE | `CREATE INDEX idx_hira_dgamt_apply_date ON src.hira_dgamt USING btree (apply_start_date DESC)` |
| `idx_hira_dgamt_ingr` | INDEX | BTREE | `CREATE INDEX idx_hira_dgamt_ingr ON src.hira_dgamt USING btree (ingr_code) WHERE ingr_code IS NOT NULL` |
| `idx_hira_dgamt_pay_type` | INDEX | BTREE | `CREATE INDEX idx_hira_dgamt_pay_type ON src.hira_dgamt USING btree (pay_type)` |

### `src.hira_disease_master`

> **설명:** 심평원 KCD 상병마스터 (odcloud 15067467, 동일 상병코드 동의어 병합)
> **유형:** Table · **컬럼 수:** 19 · **적재 건수:** 44,846 · **용량:** 45 MB · **PK:** `disease_code`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `disease_code` | `character varying(20)` | PK | 원천: 상병기호 (KCD 코드) | A00 |
| 2 | `disease_cat3` | `character varying(3)` | GENERATED | - | A00 |
| 3 | `disease_kor_name` | `text` | NOT NULL | 원천: 한글명 (대표명) | 콜레라 |
| 4 | `disease_eng_name` | `text` | NULL | 원천: 영문명 (대표명) | Cholera |
| 5 | `synonyms_kor` | `text` | NULL | 원천: 한글 동의어·포함용어 (\| 구분 병합) | - |
| 6 | `synonyms_eng` | `text` | NULL | 원천: 영문 동의어·포함용어 (\| 구분 병합) | - |
| 7 | `alias_count` | `integer` | NOT NULL | 기본: 0 | 0 |
| 8 | `complete_flag` | `character varying(10)` | NULL | 원천: 완전코드구분 | N |
| 9 | `main_disease_flag` | `character varying(20)` | NULL | 원천: 주상병사용구분 | - |
| 10 | `sex_type` | `character varying(20)` | NULL | - | - |
| 11 | `min_age` | `character varying(20)` | NULL | - | - |
| 12 | `max_age` | `character varying(20)` | NULL | - | - |
| 13 | `med_type` | `character varying(30)` | NULL | 원천: 양한방구분 | 양·한방 공통 |
| 14 | `infect_type` | `character varying(30)` | NULL | 원천: 법정감염병구분 | 제2급 |
| 15 | `row_hash` | `character varying(64)` | NOT NULL | - | 0993069f99b5c0df63865ad068f9c5148987… |
| 16 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 19:34:25.724196+09:00 |
| 17 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 19:34:25.724196+09:00 |
| 18 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 19 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_hira_disease_aliases` | CHECK | `CHECK (alias_count >= 0)` |
| `ck_hira_disease_master_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_hira_disease_master_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `hira_disease_master_pkey` | PK | `PRIMARY KEY (disease_code)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `hira_disease_master_pkey` | PK | BTREE | `CREATE UNIQUE INDEX hira_disease_master_pkey ON src.hira_disease_master USING btree (disease_code)` |
| `idx_hira_disease_cat3` | INDEX | BTREE | `CREATE INDEX idx_hira_disease_cat3 ON src.hira_disease_master USING btree (disease_cat3)` |
| `idx_hira_disease_eng_trgm` | INDEX | GIN | `CREATE INDEX idx_hira_disease_eng_trgm ON src.hira_disease_master USING gin (disease_eng_name gin_trgm_ops)` |
| `idx_hira_disease_kor_trgm` | INDEX | GIN | `CREATE INDEX idx_hira_disease_kor_trgm ON src.hira_disease_master USING gin (disease_kor_name gin_trgm_ops)` |
| `idx_hira_disease_syn_trgm` | INDEX | GIN | `CREATE INDEX idx_hira_disease_syn_trgm ON src.hira_disease_master USING gin (synonyms_kor gin_trgm_ops)` |

### `src.hira_ingr_master`

> **설명:** 심평원 의약품 성분·약효 마스터 (15021027/getMajorCmpnNmCdList)
> **유형:** Table · **컬럼 수:** 17 · **적재 건수:** 60,901 · **용량:** 19 MB · **PK:** `ingr_code`, `ingr_name`, `quantity_text`, `unit_name`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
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
| 14 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 20:37:55.047431+09:00 |
| 15 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 20:37:55.047431+09:00 |
| 16 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 17 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_hira_ingr_master_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_hira_ingr_master_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `hira_ingr_master_pkey` | PK | `PRIMARY KEY (ingr_code, ingr_name, quantity_text, unit_name)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `hira_ingr_master_pkey` | PK | BTREE | `CREATE UNIQUE INDEX hira_ingr_master_pkey ON src.hira_ingr_master USING btree (ingr_code, ingr_name, quantity_text, unit_name)` |
| `idx_hira_ingr_base_code` | INDEX | BTREE | `CREATE INDEX idx_hira_ingr_base_code ON src.hira_ingr_master USING btree (ingr_base_code)` |
| `idx_hira_ingr_meft_div` | INDEX | BTREE | `CREATE INDEX idx_hira_ingr_meft_div ON src.hira_ingr_master USING btree (meft_div_no)` |

### `src.hira_std_code_master`

> **설명:** 심평원 약가마스터 의약품표준코드 REST API 원천 마스터 (식약처 item_seq ↔ 심평원 edi_code 공식 브리지)
> **유형:** Table · **컬럼 수:** 30 · **적재 건수:** 312,086 · **용량:** 142 MB · **PK:** `kd_barcode`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `kd_barcode` | `character varying(13)` | PK | - | 8800734003405 |
| 2 | `rep_kd_barcode` | `character varying(13)` | NULL | - | 8800734003405 |
| 3 | `edi_code` | `character varying(9)` | NOT NULL | - | 073400340 |
| 4 | `revised_edi_code` | `character varying(20)` | NULL | - | 073400340 |
| 5 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 6 | `std_name` | `text` | NOT NULL | - | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 7 | `entp_name` | `text` | NULL | - | 비아트리스코리아(주) |
| 8 | `drug_spec` | `text` | NULL | - | 10밀리그램 |
| 9 | `pack_total_qty` | `integer` | NULL | - | 0 |
| 10 | `form_name` | `character varying(100)` | NULL | - | - |
| 11 | `pack_form` | `text` | NULL | - | - |
| 12 | `etc_otc_name` | `character varying(30)` | NULL | - | 전문의약품 |
| 13 | `special_mgmt_type` | `character varying(60)` | NULL | - | 해당사항없음 |
| 14 | `is_special_drug` | `boolean` | NOT NULL | 기본: false | False |
| 15 | `ingr_code` | `character varying(20)` | NULL | - | 111501ATB |
| 16 | `atc_code` | `character varying(20)` | NULL | - | C10AA05 |
| 17 | `permit_date` | `date` | NULL | - | 2004-11-25 |
| 18 | `cancel_date` | `date` | NULL | - | - |
| 19 | `transfer_start_date` | `date` | NULL | - | 2022-03-31 |
| 20 | `transfer_end_date` | `date` | NULL | - | 9999-12-31 |
| 21 | `is_serial_excluded` | `boolean` | NULL | - | False |
| 22 | `serial_excl_reason` | `text` | NULL | - | - |
| 23 | `reader_type_name` | `character varying(50)` | NULL | - | 바코드 |
| 24 | `remark` | `text` | NULL | - | - |
| 25 | `row_hash` | `character varying(64)` | NOT NULL | - | 8f83be9832f3eba48e501e874a5fff11cc7d… |
| 26 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-15 23:11:03.708635+09:00 |
| 27 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-15 23:11:03.708635+09:00 |
| 28 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 29 | `deleted_at` | `timestamp with time zone` | NULL | - | - |
| 30 | `is_safety_otc` | `boolean` | NOT NULL | 기본: false | False |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_hira_std_code_pack_qty` | CHECK | `CHECK (pack_total_qty IS NULL OR pack_total_qty >= 0)` |
| `ck_hira_std_code_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_hira_std_code_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `hira_std_code_master_pkey` | PK | `PRIMARY KEY (kd_barcode)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `hira_std_code_master_pkey` | PK | BTREE | `CREATE UNIQUE INDEX hira_std_code_master_pkey ON src.hira_std_code_master USING btree (kd_barcode)` |
| `idx_hira_std_code_edi` | INDEX | BTREE | `CREATE INDEX idx_hira_std_code_edi ON src.hira_std_code_master USING btree (edi_code) WHERE NOT is_deleted` |
| `idx_hira_std_code_ingr` | INDEX | BTREE | `CREATE INDEX idx_hira_std_code_ingr ON src.hira_std_code_master USING btree (ingr_code) WHERE ingr_code IS NOT NULL AND NOT is_deleted` |
| `idx_hira_std_code_item_seq` | INDEX | BTREE | `CREATE INDEX idx_hira_std_code_item_seq ON src.hira_std_code_master USING btree (item_seq) WHERE item_seq IS NOT NULL AND NOT is_deleted` |

### `src.mfds_drug_bioeq`

> **설명:** 식약처 생물학적동등성인정품목 (15058447/getMdcBioEqList01)
> **유형:** Table · **컬럼 수:** 13 · **적재 건수:** 12,053 · **용량:** 4240 kB · **PK:** `item_seq`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 199700180 |
| 2 | `item_name` | `text` | NULL | - | 크목실린건조시럽4:1(아목시실린:클라불란산칼륨)[수출명: 클루목스… |
| 3 | `entp_name` | `text` | NULL | - | (주)종근당 |
| 4 | `biz_reg_no` | `character varying(30)` | NULL | 원천: BIZRNO | 3128560679 |
| 5 | `ingr_kor_name` | `text` | NULL | - | 아목시실린·클라불란산칼륨(4:1) |
| 6 | `ingr_qty` | `text` | NULL | - | 27.031그램 |
| 7 | `dosage_form_name` | `text` | NULL | 원천: SHAPE_CODE_NAME | 건조시럽제, 산제 |
| 8 | `notice_date` | `date` | NULL | 원천: BIOEQ_PRODT_NOTICE_DATE | 2026-11-26 |
| 9 | `row_hash` | `character varying(64)` | NOT NULL | - | 4aa4d55ea8a45ed5f62b0cedf9c3e3e6438e… |
| 10 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 00:58:25.297260+09:00 |
| 11 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 00:58:25.297260+09:00 |
| 12 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 13 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mfds_drug_bioeq_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_mfds_drug_bioeq_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `mfds_drug_bioeq_pkey` | PK | `PRIMARY KEY (item_seq)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `mfds_drug_bioeq_pkey` | PK | BTREE | `CREATE UNIQUE INDEX mfds_drug_bioeq_pkey ON src.mfds_drug_bioeq USING btree (item_seq)` |
| `idx_mfds_bioeq_notice_date` | INDEX | BTREE | `CREATE INDEX idx_mfds_bioeq_notice_date ON src.mfds_drug_bioeq USING btree (notice_date DESC)` |

### `src.mfds_drug_bundles`

> **설명:** 식약처 묶음의약품(위수탁·공동생동 동일 제조소 대표품목 ↔ 위탁품목 매핑)
> **유형:** Table · **컬럼 수:** 24 · **적재 건수:** 16,271 · **용량:** 11 MB · **PK:** `bundle_key`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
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
| 21 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-16 00:19:36.365906+09:00 |
| 22 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-16 00:19:36.365906+09:00 |
| 23 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 24 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mfds_bundles_key_hex` | CHECK | `CHECK (bundle_key::text ~ '^[0-9a-f]{32}$'::text)` |
| `ck_mfds_bundles_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_mfds_bundles_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `mfds_drug_bundles_pkey` | PK | `PRIMARY KEY (bundle_key)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `mfds_drug_bundles_pkey` | PK | BTREE | `CREATE UNIQUE INDEX mfds_drug_bundles_pkey ON src.mfds_drug_bundles USING btree (bundle_key)` |
| `idx_mfds_bundles_cnsgn` | INDEX | BTREE | `CREATE INDEX idx_mfds_bundles_cnsgn ON src.mfds_drug_bundles USING btree (cnsgn_item_seq) WHERE NOT is_deleted` |
| `idx_mfds_bundles_trust` | INDEX | BTREE | `CREATE INDEX idx_mfds_bundles_trust ON src.mfds_drug_bundles USING btree (trust_item_seq) WHERE NOT is_deleted` |

### `src.mfds_drug_comp`

> **설명:** 식약처 대조약조회 마스터 (15058806/getMdcCompDrugList04)
> **유형:** Table · **컬럼 수:** 13 · **적재 건수:** 3,345 · **용량:** 1200 kB · **PK:** `item_seq`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 200410090 |
| 2 | `item_name` | `text` | NULL | - | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 3 | `entp_name` | `text` | NULL | - | 비아트리스코리아(주) |
| 4 | `biz_reg_no` | `character varying(30)` | NULL | 원천: BIZRNO | 3158601434 |
| 5 | `ingr_name` | `text` | NULL | - | 아토르바스타틴칼슘삼수화물 |
| 6 | `comp_drug_type` | `text` | NULL | 원천: COMP_DRUG_GB_KOR | 생동대조약 |
| 7 | `dosage_form_name` | `text` | NULL | 원천: SHAPE_CODE_NAME | 필름코팅정 |
| 8 | `notice_date` | `date` | NULL | 원천: BIOEQ_NOTICE_DATE | 2002-11-22 |
| 9 | `row_hash` | `character varying(64)` | NOT NULL | - | b0861f7a6ce25d047e61a0d66bd346423c08… |
| 10 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 07:19:31.824072+09:00 |
| 11 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 07:19:31.824072+09:00 |
| 12 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 13 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mfds_drug_comp_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_mfds_drug_comp_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `mfds_drug_comp_pkey` | PK | `PRIMARY KEY (item_seq)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `mfds_drug_comp_pkey` | PK | BTREE | `CREATE UNIQUE INDEX mfds_drug_comp_pkey ON src.mfds_drug_comp USING btree (item_seq)` |
| `idx_mfds_comp_notice_date` | INDEX | BTREE | `CREATE INDEX idx_mfds_comp_notice_date ON src.mfds_drug_comp USING btree (notice_date DESC)` |

### `src.mfds_drug_domestic_patents`

> **설명:** 식약처 의약품 국내 특허현황(특허등록번호·특허등록일·특허권자)
> **유형:** Table · **컬럼 수:** 15 · **적재 건수:** 6,038 · **용량:** 3048 kB · **PK:** `dom_patent_key`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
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
| 12 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-16 00:20:10.386949+09:00 |
| 13 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-16 00:20:10.386949+09:00 |
| 14 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 15 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mfds_dom_patents_key_hex` | CHECK | `CHECK (dom_patent_key::text ~ '^[0-9a-f]{32}$'::text)` |
| `ck_mfds_dom_patents_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_mfds_dom_patents_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `mfds_drug_domestic_patents_pkey` | PK | `PRIMARY KEY (dom_patent_key)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `mfds_drug_domestic_patents_pkey` | PK | BTREE | `CREATE UNIQUE INDEX mfds_drug_domestic_patents_pkey ON src.mfds_drug_domestic_patents USING btree (dom_patent_key)` |
| `idx_mfds_dom_patents_item` | INDEX | BTREE | `CREATE INDEX idx_mfds_dom_patents_item ON src.mfds_drug_domestic_patents USING btree (item_seq, patent_no_norm) WHERE NOT is_deleted` |

### `src.mfds_drug_guides`

> **설명:** 식약처 의약품개요정보 e약은요 (15075057/getDrbEasyDrugList)
> **유형:** Table · **컬럼 수:** 19 · **적재 건수:** 4,740 · **용량:** 12 MB · **PK:** `item_seq`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 197900277 |
| 2 | `item_name` | `text` | NULL | - | 게보린정(수출명:돌로린정) |
| 3 | `entp_name` | `text` | NULL | - | 삼진제약(주) |
| 4 | `biz_reg_no` | `text` | NULL | 원천: bizrno | 1248531621 |
| 5 | `efficacy_text` | `text` | NULL | 원천: efcyQesitm (HTML 정제) | 이 약은 두통, 치통, 발치(이를 뽑음)후 동통(통증), 인후(목… |
| 6 | `usage_text` | `text` | NULL | 원천: useMethodQesitm (HTML 정제) | 성인은 1회 1정 1일 3회까지 공복시를 피해 복용합니다. 복용간… |
| 7 | `warning_text` | `text` | NULL | 원천: atpnWarnQesitm (HTML 정제) | 매일 세잔 이상 정기적 음주자가 이 약 또는 다른 해열진통제를 복… |
| 8 | `precaution_text` | `text` | NULL | 원천: atpnQesitm (HTML 정제) | 이 약에 과민증 또는 경험자, 다른 해열진통제(비스테로이드성 소염… |
| 9 | `interaction_text` | `text` | NULL | 원천: intrcQesitm (HTML 정제) | 아세트아미노펜을 포함하는 다른 제품, 바르비탈계 약물, 삼환계 항… |
| 10 | `side_effect_text` | `text` | NULL | 원천: seQesitm (HTML 정제) | 쇽 증상(호흡곤란, 온몸이 붉어짐, 혈관부기, 두드러기 등), 천… |
| 11 | `storage_text` | `text` | NULL | 원천: depositMethodQesitm (HTML 정제) | 습기와 빛을 피해 실온에서 보관하십시오. 어린이의 손이 닿지 않는… |
| 12 | `image_url` | `text` | NULL | 원천: itemImage | https://nedrug.mfds.go.kr/pbp/cmn/it… |
| 13 | `open_date` | `date` | NULL | 원천: openDe | 2020-12-24 |
| 14 | `update_date` | `date` | NULL | 원천: updateDe | 2026-10-23 |
| 15 | `row_hash` | `character varying(64)` | NOT NULL | - | 724977d95b8ecef15324bf3e86cd66d77c4d… |
| 16 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 00:58:06.280211+09:00 |
| 17 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 00:58:06.280211+09:00 |
| 18 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 19 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mfds_drug_guides_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_mfds_drug_guides_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `mfds_drug_guides_pkey` | PK | `PRIMARY KEY (item_seq)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `mfds_drug_guides_pkey` | PK | BTREE | `CREATE UNIQUE INDEX mfds_drug_guides_pkey ON src.mfds_drug_guides USING btree (item_seq)` |
| `idx_mfds_guides_update_date` | INDEX | BTREE | `CREATE INDEX idx_mfds_guides_update_date ON src.mfds_drug_guides USING btree (update_date DESC)` |

### `src.mfds_drug_idents`

> **설명:** 식약처 의약품 낱알식별 정보 (15057639/getMdcinGrnIdntfcInfoList03)
> **유형:** Table · **컬럼 수:** 38 · **적재 건수:** 25,534 · **용량:** 15 MB · **PK:** `item_seq`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 200410090 |
| 2 | `item_name` | `text` | NULL | - | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 3 | `item_eng_name` | `text` | NULL | - | Lipitor Tab. 10mg |
| 4 | `entp_seq` | `text` | NULL | - | 2021005633 |
| 5 | `entp_name` | `text` | NULL | - | 비아트리스코리아(주) |
| 6 | `biz_reg_no` | `text` | NULL | 원천: BIZRNO | 3158601434 |
| 7 | `appearance` | `text` | NULL | 원천: CHART | 흰색의 원형 필름코팅정 |
| 8 | `image_url` | `text` | NULL | 원천: ITEM_IMAGE | https://nedrug.mfds.go.kr/pbp/cmn/it… |
| 9 | `print_front` | `text` | NULL | - | ATV |
| 10 | `print_back` | `text` | NULL | - | 10 |
| 11 | `drug_shape` | `text` | NULL | - | 원형 |
| 12 | `color_front` | `text` | NULL | 원천: COLOR_CLASS1 | 하양 |
| 13 | `color_back` | `text` | NULL | 원천: COLOR_CLASS2 | - |
| 14 | `line_front` | `text` | NULL | - | - |
| 15 | `line_back` | `text` | NULL | - | - |
| 16 | `length_long` | `text` | NULL | 원천: LENG_LONG | 5.5 |
| 17 | `length_short` | `text` | NULL | 원천: LENG_SHORT | 5.5 |
| 18 | `thickness` | `text` | NULL | 원천: THICK | 3.5 |
| 19 | `dosage_form_name` | `text` | NULL | 원천: FORM_CODE_NAME | 필름코팅정 |
| 20 | `class_no` | `text` | NULL | - | 02180 |
| 21 | `class_name` | `text` | NULL | - | 동맥경화용제 |
| 22 | `etc_otc_name` | `text` | NULL | - | 전문의약품 |
| 23 | `mark_front_desc` | `text` | NULL | 원천: MARK_CODE_FRONT_ANAL | - |
| 24 | `mark_back_desc` | `text` | NULL | 원천: MARK_CODE_BACK_ANAL | - |
| 25 | `mark_front_img_url` | `text` | NULL | 원천: MARK_CODE_FRONT_IMG | - |
| 26 | `mark_back_img_url` | `text` | NULL | 원천: MARK_CODE_BACK_IMG | - |
| 27 | `mark_front_code` | `text` | NULL | 원천: MARK_CODE_FRONT | - |
| 28 | `mark_back_code` | `text` | NULL | 원천: MARK_CODE_BACK | - |
| 29 | `edi_code_raw` | `text` | NULL | 원천: EDI_CODE | 073400340 |
| 30 | `std_code_raw` | `text` | NULL | 원천: STD_CD | 8800734003405,8800734003412,88007340… |
| 31 | `permit_date` | `date` | NULL | 원천: ITEM_PERMIT_DATE | 2004-11-25 |
| 32 | `image_regist_date` | `date` | NULL | 원천: IMG_REGIST_TS | 2012-11-22 |
| 33 | `change_date` | `date` | NULL | - | 2026-03-03 |
| 34 | `row_hash` | `character varying(64)` | NOT NULL | - | 6d176078ba42db3e2c805191acfd7bb714d9… |
| 35 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 00:55:59.854579+09:00 |
| 36 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 00:55:59.854579+09:00 |
| 37 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 38 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mfds_drug_idents_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_mfds_drug_idents_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `mfds_drug_idents_pkey` | PK | `PRIMARY KEY (item_seq)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `mfds_drug_idents_pkey` | PK | BTREE | `CREATE UNIQUE INDEX mfds_drug_idents_pkey ON src.mfds_drug_idents USING btree (item_seq)` |
| `idx_mfds_idents_class_no` | INDEX | BTREE | `CREATE INDEX idx_mfds_idents_class_no ON src.mfds_drug_idents USING btree (class_no)` |
| `idx_mfds_idents_shape_color` | INDEX | BTREE | `CREATE INDEX idx_mfds_idents_shape_color ON src.mfds_drug_idents USING btree (drug_shape, color_front, color_back)` |

### `src.mfds_drug_main_ingrs`

> **설명:** 식약처 의약품 제품 주성분 상세 1:N (15095677/getDrugPrdtMcpnDtlInq08)
> **유형:** Table · **컬럼 수:** 19 · **적재 건수:** 125,189 · **용량:** 60 MB · **PK:** `ingr_key`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `ingr_key` | `character varying(32)` | PK | ETL 결정적 SHA-256[:32] 키 | dc507a102d10a23277b27c92f1e8d894 |
| 2 | `item_seq` | `character varying(20)` | NOT NULL | - | 200410090 |
| 3 | `item_name` | `text` | NULL | 원천: PRDUCT | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 4 | `entp_name` | `text` | NULL | 원천: ENTRPS | 비아트리스코리아(주) |
| 5 | `entp_permit_no` | `character varying(30)` | NULL | 원천: ENTRPS_PRMISN_NO | 933 |
| 6 | `biz_reg_no` | `character varying(20)` | NULL | 원천: BIZRNO | 3158601434 |
| 7 | `total_amount_seq` | `character varying(20)` | NULL | 원천: TAMT_SEQ | 1 |
| 8 | `material_seq` | `character varying(20)` | NULL | 원천: MTRAL_SN | 1 |
| 9 | `material_code` | `character varying(30)` | NULL | 원천: MTRAL_CODE (Mxxxxxx) | M215219 |
| 10 | `material_name` | `text` | NULL | 원천: MTRAL_NM | 아토르바스타틴칼슘삼수화물 |
| 11 | `quantity` | `text` | NULL | 원천: QNT | 10.85 |
| 12 | `unit_name` | `character varying(50)` | NULL | 원천: INGD_UNIT_CD | 밀리그램 |
| 13 | `main_ingr_eng` | `text` | NULL | - | Atorvastatin Calcium Trihydrate |
| 14 | `active_content_note` | `text` | NULL | 원천: CPNT_CTNT_CONT | - |
| 15 | `row_hash` | `character varying(64)` | NOT NULL | - | 7af153e528fdcb199572b2ca5b458e140165… |
| 16 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 00:48:48.804657+09:00 |
| 17 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 00:48:48.804657+09:00 |
| 18 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 19 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_main_ingrs_key_hex` | CHECK | `CHECK (ingr_key::text ~ '^[0-9a-f]{32}$'::text)` |
| `ck_mfds_drug_main_ingrs_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_mfds_drug_main_ingrs_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `mfds_drug_main_ingrs_pkey` | PK | `PRIMARY KEY (ingr_key)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `mfds_drug_main_ingrs_pkey` | PK | BTREE | `CREATE UNIQUE INDEX mfds_drug_main_ingrs_pkey ON src.mfds_drug_main_ingrs USING btree (ingr_key)` |
| `idx_mfds_main_ingrs_code` | INDEX | BTREE | `CREATE INDEX idx_mfds_main_ingrs_code ON src.mfds_drug_main_ingrs USING btree (material_code) WHERE material_code IS NOT NULL` |
| `idx_mfds_main_ingrs_item` | INDEX | BTREE | `CREATE INDEX idx_mfds_main_ingrs_item ON src.mfds_drug_main_ingrs USING btree (item_seq)` |
| `idx_mfds_main_ingrs_name` | INDEX | BTREE | `CREATE INDEX idx_mfds_main_ingrs_name ON src.mfds_drug_main_ingrs USING btree (material_name)` |

### `src.mfds_drug_patents`

> **설명:** 식약처 의약품 특허정보(특허번호·구분·발명명칭·특허권자·존속만료일)
> **유형:** Table · **컬럼 수:** 18 · **적재 건수:** 188,972 · **용량:** 87 MB · **PK:** `patent_key`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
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
| 15 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-16 00:20:34.571330+09:00 |
| 16 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-16 00:20:34.571330+09:00 |
| 17 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 18 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mfds_patents_key_hex` | CHECK | `CHECK (patent_key::text ~ '^[0-9a-f]{32}$'::text)` |
| `ck_mfds_patents_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_mfds_patents_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `mfds_drug_patents_pkey` | PK | `PRIMARY KEY (patent_key)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `mfds_drug_patents_pkey` | PK | BTREE | `CREATE UNIQUE INDEX mfds_drug_patents_pkey ON src.mfds_drug_patents USING btree (patent_key)` |
| `idx_mfds_patents_item` | INDEX | BTREE | `CREATE INDEX idx_mfds_patents_item ON src.mfds_drug_patents USING btree (item_seq, patent_end_date DESC NULLS LAST) WHERE NOT is_deleted` |

### `src.mfds_drug_prmsn_list`

> **설명:** 식약처 의약품 제품 허가 목록 (15095677/getDrugPrdtPrmsnInq08)
> **유형:** Table · **컬럼 수:** 26 · **적재 건수:** 42,689 · **용량:** 22 MB · **PK:** `item_seq`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 200410090 |
| 2 | `item_name` | `text` | NOT NULL | - | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 3 | `item_eng_name` | `text` | NULL | - | Lipitor Tab. 10mg |
| 4 | `entp_name` | `text` | NULL | - | 비아트리스코리아(주) |
| 5 | `entp_eng_name` | `text` | NULL | - | Viatris |
| 6 | `entp_seq` | `character varying(30)` | NULL | - | 2021005633 |
| 7 | `entp_no` | `character varying(30)` | NULL | - | 933 |
| 8 | `biz_reg_no` | `character varying(20)` | NULL | 원천: BIZRNO (사업자등록번호) | 3158601434 |
| 9 | `permit_date` | `date` | NULL | 원천: ITEM_PERMIT_DATE (품목허가일자) | 2004-11-25 |
| 10 | `industry_type` | `character varying(50)` | NULL | 원천: INDUTY (업종 구분) | 의약품 및 의약외품 수입업 |
| 11 | `item_std_code` | `character varying(30)` | NULL | 원천: PRDLST_STDR_CODE (품목기준코드) | 200410090 |
| 12 | `etc_otc_name` | `character varying(30)` | NULL | 원천: SPCLTY_PBLC (전문/일반 구분) | 전문의약품 |
| 13 | `product_type` | `text` | NULL | 원천: PRDUCT_TYPE ([01140]해열.진통.소염제 등) | [02180]동맥경화용제 |
| 14 | `permit_no` | `character varying(50)` | NULL | 원천: PRDUCT_PRMISN_NO (품목허가번호) | 34 |
| 15 | `main_ingr_eng` | `text` | NULL | 원천: ITEM_INGR_NAME (영문 주성분 목록) | Atorvastatin Calcium Trihydrate |
| 16 | `main_ingr_count` | `integer` | NULL | 원천: ITEM_INGR_CNT (주성분 개수) | 1 |
| 17 | `big_image_url` | `text` | NULL | 원천: BIG_PRDT_IMG_URL (큰 제품 이미지 URL) | https://nedrug.mfds.go.kr/pbp/cmn/it… |
| 18 | `permit_kind_code` | `character varying(30)` | NULL | - | 허가 |
| 19 | `cancel_date` | `date` | NULL | - | - |
| 20 | `cancel_status` | `character varying(20)` | NULL | 원천: CANCEL_NAME (허가상태) | 정상 |
| 21 | `edi_code_raw` | `text` | NULL | 원천: EDI_CODE (원문 보험코드) | 073400340 |
| 22 | `row_hash` | `character varying(64)` | NOT NULL | - | 8da89de752ef517b7fcb8216d97393353127… |
| 23 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-09 23:54:31.800154+09:00 |
| 24 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-09 23:54:31.800154+09:00 |
| 25 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 26 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mfds_drug_prmsn_list_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_mfds_drug_prmsn_list_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `ck_prmsn_list_ingr_cnt` | CHECK | `CHECK (main_ingr_count IS NULL OR main_ingr_count >= 0)` |
| `mfds_drug_prmsn_list_pkey` | PK | `PRIMARY KEY (item_seq)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `mfds_drug_prmsn_list_pkey` | PK | BTREE | `CREATE UNIQUE INDEX mfds_drug_prmsn_list_pkey ON src.mfds_drug_prmsn_list USING btree (item_seq)` |
| `idx_mfds_prmsn_cancel` | INDEX | BTREE | `CREATE INDEX idx_mfds_prmsn_cancel ON src.mfds_drug_prmsn_list USING btree (cancel_status)` |
| `idx_mfds_prmsn_etc_otc` | INDEX | BTREE | `CREATE INDEX idx_mfds_prmsn_etc_otc ON src.mfds_drug_prmsn_list USING btree (etc_otc_name)` |
| `idx_mfds_prmsn_product_type` | INDEX | BTREE | `CREATE INDEX idx_mfds_prmsn_product_type ON src.mfds_drug_prmsn_list USING btree (product_type)` |

### `src.mfds_drug_recalls`

> **설명:** 식약처 의약품 회수·판매중지 명령 (MdcinRtrvlSleStpgeInfoService05)
> **유형:** Table · **컬럼 수:** 21 · **적재 건수:** 962 · **용량:** 736 kB · **PK:** `recall_key`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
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
| 18 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-11 21:31:31.730019+09:00 |
| 19 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-11 21:31:31.730019+09:00 |
| 20 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 21 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mfds_drug_recalls_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_mfds_drug_recalls_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `ck_recalls_key_hex` | CHECK | `CHECK (recall_key::text ~ '^[0-9a-f]{32}$'::text)` |
| `mfds_drug_recalls_pkey` | PK | `PRIMARY KEY (recall_key)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `mfds_drug_recalls_pkey` | PK | BTREE | `CREATE UNIQUE INDEX mfds_drug_recalls_pkey ON src.mfds_drug_recalls USING btree (recall_key)` |
| `idx_mfds_recalls_cmd_date` | INDEX | BTREE | `CREATE INDEX idx_mfds_recalls_cmd_date ON src.mfds_drug_recalls USING btree (command_date DESC)` |
| `idx_mfds_recalls_item` | INDEX | BTREE | `CREATE INDEX idx_mfds_recalls_item ON src.mfds_drug_recalls USING btree (item_seq) WHERE item_seq IS NOT NULL` |
| `idx_mfds_recalls_open_end` | INDEX | BTREE | `CREATE INDEX idx_mfds_recalls_open_end ON src.mfds_drug_recalls USING btree (open_end_date DESC)` |

### `src.mfds_drug_revaluations`

> **설명:** 식약처 의약품 재평가 정보(문헌·생동·임상 재평가 연도 및 결과 공고일)
> **유형:** Table · **컬럼 수:** 17 · **적재 건수:** 55,847 · **용량:** 22 MB · **PK:** `reval_key`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `reval_key` | `character varying(32)` | PK | - | 6b3bbd639f333645facb54ca9c78dc54 |
| 2 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 3 | `item_name` | `text` | NULL | - | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 4 | `entp_name` | `text` | NULL | - | 비아트리스코리아(주) |
| 5 | `entp_no` | `character varying(30)` | NULL | - | 933 |
| 6 | `biz_reg_no` | `character varying(20)` | NULL | - | 3158601434 |
| 7 | `item_no` | `character varying(50)` | NULL | - | 34 |
| 8 | `class_name` | `text` | NULL | - | 동맥경화용제 |
| 9 | `permit_date` | `date` | NULL | - | 2004-11-25 |
| 10 | `reeval_type` | `character varying(100)` | NULL | - | 문헌재평가 |
| 11 | `reeval_year` | `smallint` | NULL | - | 2011 |
| 12 | `result_date` | `date` | NULL | - | - |
| 13 | `row_hash` | `character varying(64)` | NOT NULL | - | fd10c3e0e4b5fff785928796c0fc7c12a767… |
| 14 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-16 00:25:16.070662+09:00 |
| 15 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-16 00:25:16.070662+09:00 |
| 16 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 17 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mfds_reval_key_hex` | CHECK | `CHECK (reval_key::text ~ '^[0-9a-f]{32}$'::text)` |
| `ck_mfds_reval_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_mfds_reval_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `mfds_drug_revaluations_pkey` | PK | `PRIMARY KEY (reval_key)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `mfds_drug_revaluations_pkey` | PK | BTREE | `CREATE UNIQUE INDEX mfds_drug_revaluations_pkey ON src.mfds_drug_revaluations USING btree (reval_key)` |
| `idx_mfds_reval_item` | INDEX | BTREE | `CREATE INDEX idx_mfds_reval_item ON src.mfds_drug_revaluations USING btree (item_seq, result_date DESC NULLS LAST) WHERE item_seq IS NOT NULL AND NOT is_deleted` |

### `src.mfds_drugs`

> **설명:** 식약처 의약품 제품 허가정보 상세 (15095677/getDrugPrdtPrmsnDtlInq08)
> **유형:** Table · **컬럼 수:** 49 · **적재 건수:** 42,689 · **용량:** 1005 MB · **PK:** `item_seq`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 200410090 |
| 2 | `item_name` | `text` | NOT NULL | - | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 3 | `item_eng_name` | `text` | NULL | - | Lipitor Tab. 10mg |
| 4 | `entp_name` | `text` | NULL | - | 비아트리스코리아(주) |
| 5 | `entp_eng_name` | `text` | NULL | - | Viatris |
| 6 | `entp_no` | `character varying(30)` | NULL | - | 933 |
| 7 | `biz_reg_no` | `character varying(20)` | NULL | 원천: BIZRNO (사업자등록번호) | 3158601434 |
| 8 | `consign_manufacturer` | `text` | NULL | 원천: CNSGN_MANUF (위탁제조업체) | Viatris Pharmaceuticals LLC, Pfizer … |
| 9 | `etc_otc_code` | `character varying(20)` | NULL | - | 전문의약품 |
| 10 | `permit_kind_name` | `character varying(50)` | NULL | - | 허가 |
| 11 | `product_category` | `character varying(50)` | NULL | 원천: MAKE_MATERIAL_FLAG (완제의약품/원료의약품) | 완제의약품 |
| 12 | `industry_type` | `character varying(100)` | NULL | 원천: INDUTY_TYPE (업종 구분) | 의약품 및 의약외품 수입업 |
| 13 | `new_drug_class` | `character varying(100)` | NULL | 원천: NEWDRUG_CLASS_NAME (신약 구분) | - |
| 14 | `narcotic_kind` | `character varying(100)` | NULL | 원천: NARCOTIC_KIND_CODE (마약/향정/한외마약) | - |
| 15 | `is_rare_drug` | `boolean` | NULL | 원천: RARE_DRUG_YN (Y->TRUE, N->FALSE, 공란->NULL) | False |
| 16 | `atc_code` | `character varying(20)` | NULL | - | C10AA05 |
| 17 | `cancel_status` | `character varying(20)` | NULL | 원천: CANCEL_NAME (정상/취하/유효기간만료/취소 등) | 정상 |
| 18 | `permit_date` | `date` | NULL | 원천: ITEM_PERMIT_DATE | 2004-11-25 |
| 19 | `cancel_date` | `date` | NULL | - | - |
| 20 | `change_date` | `date` | NULL | - | 2026-03-03 |
| 21 | `reexam_target` | `text` | NULL | - | - |
| 22 | `reexam_period` | `text` | NULL | 원천: REEXAM_DATE (재심사 기간 문자열) | - |
| 23 | `data_protect_start_date` | `date` | NULL | - | - |
| 24 | `data_protect_end_date` | `date` | NULL | - | - |
| 25 | `change_history` | `text` | NULL | 원천: GBN_NAME (변경이력 요약) | 사용상주의사항변경(부작용포함), 2026-03-03/사용상주의사항… |
| 26 | `appearance` | `text` | NULL | 원천: CHART (성상) | 흰색의 원형 필름코팅정 |
| 27 | `total_content` | `text` | NULL | - | 1정 (103.00 mg) 중 |
| 28 | `package_unit` | `text` | NULL | 원천: PACK_UNIT (포장단위) | 28정(7정/블리스터X4), 90정/병 |
| 29 | `storage_method` | `text` | NULL | - | 기밀용기, 실온보관 |
| 30 | `validity_period` | `text` | NULL | 원천: VALID_TERM (유효기간) | 제조일로부터 36 개월 |
| 31 | `material_raw` | `text` | NULL | 원천: MATERIAL_NAME (원료약품 및 분량 원문) | 총량 : 1정 (103.00 mg) 중\|성분명 : 아토르바스타틴… |
| 32 | `main_ingr_kor` | `text` | NULL | 원천: MAIN_ITEM_INGR (주성분 한글 원문) | [M215219]아토르바스타틴칼슘삼수화물 |
| 33 | `main_ingr_eng` | `text` | NULL | - | Atorvastatin Calcium Trihydrate |
| 34 | `additives_raw` | `text` | NULL | 원천: INGR_NAME (첨가제 원문) | [M040826]히드록시프로필셀룰로오스\|[M051564]탄산칼슘… |
| 35 | `edi_code_raw` | `text` | NULL | 원천: EDI_CODE | 073400340 |
| 36 | `barcode_raw` | `text` | NULL | 원천: BAR_CODE | 8800734003405,8800734003412,88007340… |
| 37 | `ee_doc_url` | `text` | NULL | 원천: EE_DOC_ID (효능효과 PDF URL) | https://nedrug.mfds.go.kr/pbp/cmn/pd… |
| 38 | `ud_doc_url` | `text` | NULL | 원천: UD_DOC_ID (용법용량 PDF URL) | https://nedrug.mfds.go.kr/pbp/cmn/pd… |
| 39 | `nb_doc_url` | `text` | NULL | 원천: NB_DOC_ID (주의사항 PDF URL) | https://nedrug.mfds.go.kr/pbp/cmn/pd… |
| 40 | `insert_file_url` | `text` | NULL | 원천: INSERT_FILE (첨부문서 URL) | - |
| 41 | `ee_doc_text` | `text` | NULL | 원천: EE_DOC_DATA (XML 정제) | 1. 다음의 심장혈관 질환에 대한 위험성감소 1) 관상동맥 심장 … |
| 42 | `ud_doc_text` | `text` | NULL | 원천: UD_DOC_DATA (XML 정제) | 아토르바스타틴을 투여전 및 투여중인 환자는 표준 콜레스테롤 저하식… |
| 43 | `nb_doc_text` | `text` | NULL | 원천: NB_DOC_DATA (XML 정제) | 1. 경고 현저한 크레아틴키나아제(CK) 레벨 상승이 나타나거나 … |
| 44 | `pn_doc_text` | `text` | NULL | 원천: PN_DOC_DATA (전문가용 문서 XML 정제) | - |
| 45 | `row_hash` | `character varying(64)` | NOT NULL | - | 5c377b859aeed4836f706d6937c6e90a3e1a… |
| 46 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 00:35:42.447020+09:00 |
| 47 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-15 22:45:58.420146+09:00 |
| 48 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 49 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mfds_drugs_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_mfds_drugs_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `mfds_drugs_pkey` | PK | `PRIMARY KEY (item_seq)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `mfds_drugs_pkey` | PK | BTREE | `CREATE UNIQUE INDEX mfds_drugs_pkey ON src.mfds_drugs USING btree (item_seq)` |
| `idx_mfds_drugs_atc` | INDEX | BTREE | `CREATE INDEX idx_mfds_drugs_atc ON src.mfds_drugs USING btree (atc_code) WHERE atc_code IS NOT NULL` |
| `idx_mfds_drugs_cancel` | INDEX | BTREE | `CREATE INDEX idx_mfds_drugs_cancel ON src.mfds_drugs USING btree (cancel_status)` |
| `idx_mfds_drugs_change_date` | INDEX | BTREE | `CREATE INDEX idx_mfds_drugs_change_date ON src.mfds_drugs USING btree (change_date DESC) WHERE change_date IS NOT NULL` |
| `idx_mfds_drugs_deleted` | INDEX | BTREE | `CREATE INDEX idx_mfds_drugs_deleted ON src.mfds_drugs USING btree (deleted_at DESC) WHERE is_deleted` |
| `idx_mfds_drugs_permit_date` | INDEX | BTREE | `CREATE INDEX idx_mfds_drugs_permit_date ON src.mfds_drugs USING btree (permit_date DESC) WHERE permit_date IS NOT NULL` |

### `src.mfds_dur_age`

> **설명:** 식약처 DUR 특정연령대금기 (15059486/getSpcifyAgrdeTabooInfoList03)
> **유형:** Table · **컬럼 수:** 27 · **적재 건수:** 2,770 · **용량:** 2208 kB · **PK:** `rule_key`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | PK | - | 57536551f5fd3f41269ed583d25bad32 |
| 2 | `type_name` | `text` | NULL | - | 특정연령대금기 |
| 3 | `item_seq` | `character varying(20)` | NOT NULL | - | 197900277 |
| 4 | `item_name` | `text` | NULL | - | 게보린정(수출명:돌로린정) |
| 5 | `entp_name` | `text` | NULL | - | 삼진제약(주) |
| 6 | `etc_otc_name` | `text` | NULL | - | 일반의약품 |
| 7 | `class_code` | `text` | NULL | - | 01140 |
| 8 | `class_name` | `text` | NULL | - | 해열.진통.소염제 |
| 9 | `appearance` | `text` | NULL | 원천: CHART | 홍색의 정제 |
| 10 | `form_name` | `text` | NULL | - | 나정 |
| 11 | `mix_type` | `text` | NULL | - | 복합 |
| 12 | `ingr_code` | `text` | NULL | - | D000573 |
| 13 | `ingr_name` | `text` | NULL | - | 이소프로필안티피린 |
| 14 | `ingr_eng_name` | `text` | NULL | - | Isopropylantipyrine |
| 15 | `ingr_eng_full_name` | `text` | NULL | 원천: INGR_ENG_NAME_FULL | Isopropylantipyrine(이소프로필안티피린) |
| 16 | `mix_ingr` | `text` | NULL | - | [D000147]Acetaminophen(아세트아미노펜)/[D00… |
| 17 | `main_ingr` | `text` | NULL | - | [M040353]아세트아미노펜/[M223183]카페인무수물/[M0… |
| 18 | `prohibit_content` | `text` | NULL | 원천: PROHBT_CONTENT | 이소프로필안티피린 함유제제(단일제, 복합제) |
| 19 | `remark` | `text` | NULL | - | - |
| 20 | `permit_date` | `date` | NULL | 원천: ITEM_PERMIT_DATE | 1979-03-15 |
| 21 | `notice_date` | `date` | NULL | 원천: NOTIFICATION_DATE | 2014-01-09 |
| 22 | `change_date` | `date` | NULL | - | 2025-11-10 |
| 23 | `row_hash` | `character varying(64)` | NOT NULL | - | 18b5b2e6e2978e81b11a767443d219d6d387… |
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 00:59:05.080187+09:00 |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 00:59:05.080187+09:00 |
| 26 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_dur_age_key_hex` | CHECK | `CHECK (rule_key::text ~ '^[0-9a-f]{32}$'::text)` |
| `ck_mfds_dur_age_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_mfds_dur_age_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `mfds_dur_age_pkey` | PK | `PRIMARY KEY (rule_key)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `mfds_dur_age_pkey` | PK | BTREE | `CREATE UNIQUE INDEX mfds_dur_age_pkey ON src.mfds_dur_age USING btree (rule_key)` |
| `idx_mfds_dur_age_ingr` | INDEX | BTREE | `CREATE INDEX idx_mfds_dur_age_ingr ON src.mfds_dur_age USING btree (ingr_code)` |
| `idx_mfds_dur_age_item` | INDEX | BTREE | `CREATE INDEX idx_mfds_dur_age_item ON src.mfds_dur_age USING btree (item_seq)` |

### `src.mfds_dur_dosage`

> **설명:** 식약처 DUR 용량주의 (15059486/getCpctyAtentInfoList03)
> **유형:** Table · **컬럼 수:** 27 · **적재 건수:** 6,400 · **용량:** 4592 kB · **PK:** `rule_key`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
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
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 01:00:27.151069+09:00 |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 01:00:27.151069+09:00 |
| 26 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_dur_dosage_key_hex` | CHECK | `CHECK (rule_key::text ~ '^[0-9a-f]{32}$'::text)` |
| `ck_mfds_dur_dosage_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_mfds_dur_dosage_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `mfds_dur_dosage_pkey` | PK | `PRIMARY KEY (rule_key)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `mfds_dur_dosage_pkey` | PK | BTREE | `CREATE UNIQUE INDEX mfds_dur_dosage_pkey ON src.mfds_dur_dosage USING btree (rule_key)` |
| `idx_mfds_dur_dosage_ingr` | INDEX | BTREE | `CREATE INDEX idx_mfds_dur_dosage_ingr ON src.mfds_dur_dosage USING btree (ingr_code)` |
| `idx_mfds_dur_dosage_item` | INDEX | BTREE | `CREATE INDEX idx_mfds_dur_dosage_item ON src.mfds_dur_dosage USING btree (item_seq)` |

### `src.mfds_dur_duration`

> **설명:** 식약처 DUR 투여기간주의 (15059486/getMdctnPdAtentInfoList03)
> **유형:** Table · **컬럼 수:** 27 · **적재 건수:** 461 · **용량:** 424 kB · **PK:** `rule_key`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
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
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 01:00:54.994278+09:00 |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 01:00:54.994278+09:00 |
| 26 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_dur_dur_key_hex` | CHECK | `CHECK (rule_key::text ~ '^[0-9a-f]{32}$'::text)` |
| `ck_mfds_dur_duration_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_mfds_dur_duration_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `mfds_dur_duration_pkey` | PK | `PRIMARY KEY (rule_key)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `mfds_dur_duration_pkey` | PK | BTREE | `CREATE UNIQUE INDEX mfds_dur_duration_pkey ON src.mfds_dur_duration USING btree (rule_key)` |
| `idx_mfds_dur_duration_ingr` | INDEX | BTREE | `CREATE INDEX idx_mfds_dur_duration_ingr ON src.mfds_dur_duration USING btree (ingr_code)` |
| `idx_mfds_dur_duration_item` | INDEX | BTREE | `CREATE INDEX idx_mfds_dur_duration_item ON src.mfds_dur_duration USING btree (item_seq)` |

### `src.mfds_dur_efficacy_dup`

> **설명:** 식약처 DUR 효능군중복주의 (15059486/getEfcyDplctInfoList03)
> **유형:** Table · **컬럼 수:** 34 · **적재 건수:** 7,094 · **용량:** 5936 kB · **PK:** `rule_key`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | PK | - | 3bd1f6e7c58f0d39c27f0611a3777864 |
| 2 | `dur_seq` | `text` | NULL | - | 2660 |
| 3 | `type_name` | `text` | NULL | - | 효능군중복 |
| 4 | `item_seq` | `character varying(20)` | NOT NULL | - | 200410090 |
| 5 | `item_name` | `text` | NULL | - | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 6 | `entp_name` | `text` | NULL | - | 비아트리스코리아(주) |
| 7 | `biz_reg_no` | `text` | NULL | 원천: BIZRNO | 3158601434 |
| 8 | `etc_otc_code` | `text` | NULL | - | 02 |
| 9 | `etc_otc_name` | `text` | NULL | - | 전문의약품 |
| 10 | `class_code` | `text` | NULL | - | 02180 |
| 11 | `class_name` | `text` | NULL | - | 동맥경화용제 |
| 12 | `appearance` | `text` | NULL | 원천: CHART | 흰색의 원형 필름코팅정 |
| 13 | `form_code` | `text` | NULL | - | 010201 |
| 14 | `form_code_name` | `text` | NULL | - | 필름코팅정 |
| 15 | `form_name` | `text` | NULL | - | 필름코팅정 |
| 16 | `mix_type` | `text` | NULL | 원천: MIX | 단일 |
| 17 | `ingr_code` | `text` | NULL | - | D000455 |
| 18 | `ingr_name` | `text` | NULL | - | 아토르바스타틴칼슘삼수화물 |
| 19 | `ingr_eng_name` | `text` | NULL | - | Atorvastatin Calcium Trihydrate |
| 20 | `ingr_eng_full_name` | `text` | NULL | - | Atorvastatin Calcium Trihydrate(아토르바… |
| 21 | `mix_ingr` | `text` | NULL | - | - |
| 22 | `main_ingr` | `text` | NULL | - | [M215219]아토르바스타틴칼슘삼수화물 |
| 23 | `effect_group_name` | `text` | NULL | 원천: EFFECT_NAME (효능군명) | 지질저하제 |
| 24 | `series_name` | `text` | NULL | 원천: SERS_NAME (계열명) | HMG-CoA 환원효소 저해제 |
| 25 | `prohibit_content` | `text` | NULL | 원천: PROHBT_CONTENT | - |
| 26 | `remark` | `text` | NULL | - | - |
| 27 | `permit_date` | `date` | NULL | 원천: ITEM_PERMIT_DATE | 2004-11-25 |
| 28 | `notice_date` | `date` | NULL | 원천: NOTIFICATION_DATE | 2012-12-26 |
| 29 | `change_date` | `date` | NULL | - | 2026-03-03 |
| 30 | `row_hash` | `character varying(64)` | NOT NULL | - | e3374f209a1c8147124a885b8860b8fa7c77… |
| 31 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 01:01:30.021054+09:00 |
| 32 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 01:01:30.021054+09:00 |
| 33 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 34 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_dur_efcy_key_hex` | CHECK | `CHECK (rule_key::text ~ '^[0-9a-f]{32}$'::text)` |
| `ck_mfds_dur_efficacy_dup_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_mfds_dur_efficacy_dup_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `mfds_dur_efficacy_dup_pkey` | PK | `PRIMARY KEY (rule_key)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `mfds_dur_efficacy_dup_pkey` | PK | BTREE | `CREATE UNIQUE INDEX mfds_dur_efficacy_dup_pkey ON src.mfds_dur_efficacy_dup USING btree (rule_key)` |
| `idx_mfds_dur_efcy_group` | INDEX | BTREE | `CREATE INDEX idx_mfds_dur_efcy_group ON src.mfds_dur_efficacy_dup USING btree (effect_group_name, series_name)` |
| `idx_mfds_dur_efcy_ingr` | INDEX | BTREE | `CREATE INDEX idx_mfds_dur_efcy_ingr ON src.mfds_dur_efficacy_dup USING btree (ingr_code)` |
| `idx_mfds_dur_efcy_item` | INDEX | BTREE | `CREATE INDEX idx_mfds_dur_efcy_item ON src.mfds_dur_efficacy_dup USING btree (item_seq)` |

### `src.mfds_dur_elderly`

> **설명:** 식약처 DUR 노인주의 (15059486/getOdsnAtentInfoList03)
> **유형:** Table · **컬럼 수:** 27 · **적재 건수:** 2,299 · **용량:** 1640 kB · **PK:** `rule_key`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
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
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 01:00:13.025499+09:00 |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 01:00:13.025499+09:00 |
| 26 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_dur_elder_key_hex` | CHECK | `CHECK (rule_key::text ~ '^[0-9a-f]{32}$'::text)` |
| `ck_mfds_dur_elderly_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_mfds_dur_elderly_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `mfds_dur_elderly_pkey` | PK | `PRIMARY KEY (rule_key)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `mfds_dur_elderly_pkey` | PK | BTREE | `CREATE UNIQUE INDEX mfds_dur_elderly_pkey ON src.mfds_dur_elderly USING btree (rule_key)` |
| `idx_mfds_dur_elder_ingr` | INDEX | BTREE | `CREATE INDEX idx_mfds_dur_elder_ingr ON src.mfds_dur_elderly USING btree (ingr_code)` |
| `idx_mfds_dur_elder_item` | INDEX | BTREE | `CREATE INDEX idx_mfds_dur_elder_item ON src.mfds_dur_elderly USING btree (item_seq)` |

### `src.mfds_dur_ingr_combo`

> **설명:** 식약처 DUR 성분 병용금기 (15056780/getUsjntTabooInfoList02)
> **유형:** Table · **컬럼 수:** 25 · **적재 건수:** 1,838 · **용량:** 1544 kB · **PK:** `combo_key`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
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
| 22 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 07:19:37.490696+09:00 |
| 23 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 07:19:37.490696+09:00 |
| 24 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 25 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_dur_combo_key_hex` | CHECK | `CHECK (combo_key::text ~ '^[0-9a-f]{32}$'::text)` |
| `ck_mfds_dur_ingr_combo_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_mfds_dur_ingr_combo_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `mfds_dur_ingr_combo_pkey` | PK | `PRIMARY KEY (combo_key)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `mfds_dur_ingr_combo_pkey` | PK | BTREE | `CREATE UNIQUE INDEX mfds_dur_ingr_combo_pkey ON src.mfds_dur_ingr_combo USING btree (combo_key)` |
| `idx_mfds_dur_combo_ingr` | INDEX | BTREE | `CREATE INDEX idx_mfds_dur_combo_ingr ON src.mfds_dur_ingr_combo USING btree (ingr_code)` |
| `idx_mfds_dur_combo_mix` | INDEX | BTREE | `CREATE INDEX idx_mfds_dur_combo_mix ON src.mfds_dur_ingr_combo USING btree (mixture_ingr_code)` |
| `idx_mfds_dur_combo_status` | INDEX | BTREE | `CREATE INDEX idx_mfds_dur_combo_status ON src.mfds_dur_ingr_combo USING btree (status_name)` |

### `src.mfds_dur_pregnancy`

> **설명:** 식약처 DUR 임부금기 (15059486/getPwnmTabooInfoList03)
> **유형:** Table · **컬럼 수:** 27 · **적재 건수:** 15,791 · **용량:** 13 MB · **PK:** `rule_key`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | PK | - | 411409f9c67eae7449591acc606ed540 |
| 2 | `type_name` | `text` | NULL | - | 임부금기 |
| 3 | `item_seq` | `character varying(20)` | NOT NULL | - | 200410090 |
| 4 | `item_name` | `text` | NULL | - | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 5 | `entp_name` | `text` | NULL | - | 비아트리스코리아(주) |
| 6 | `etc_otc_name` | `text` | NULL | - | 전문의약품 |
| 7 | `class_code` | `text` | NULL | - | 02180 |
| 8 | `class_name` | `text` | NULL | - | 동맥경화용제 |
| 9 | `appearance` | `text` | NULL | - | 흰색의 원형 필름코팅정 |
| 10 | `form_name` | `text` | NULL | - | 필름코팅정 |
| 11 | `mix_type` | `text` | NULL | - | 단일 |
| 12 | `ingr_code` | `text` | NULL | - | D000455 |
| 13 | `ingr_name` | `text` | NULL | - | 아토르바스타틴 |
| 14 | `ingr_eng_name` | `text` | NULL | - | Atorvastatin |
| 15 | `ingr_eng_full_name` | `text` | NULL | - | Atorvastatin(아토르바스타틴) |
| 16 | `mix_ingr` | `text` | NULL | - | - |
| 17 | `main_ingr` | `text` | NULL | - | [M215219]아토르바스타틴칼슘삼수화물 |
| 18 | `prohibit_content` | `text` | NULL | - | 임부에 대한 안전성 미확립. |
| 19 | `remark` | `text` | NULL | - | - |
| 20 | `permit_date` | `date` | NULL | - | 2004-11-25 |
| 21 | `notice_date` | `date` | NULL | - | 2008-12-11 |
| 22 | `change_date` | `date` | NULL | - | 2026-03-03 |
| 23 | `row_hash` | `character varying(64)` | NOT NULL | - | 80288315dd77c5ce63f0508bf3c8955c4eee… |
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 00:59:35.594152+09:00 |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 00:59:35.594152+09:00 |
| 26 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_dur_preg_key_hex` | CHECK | `CHECK (rule_key::text ~ '^[0-9a-f]{32}$'::text)` |
| `ck_mfds_dur_pregnancy_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_mfds_dur_pregnancy_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `mfds_dur_pregnancy_pkey` | PK | `PRIMARY KEY (rule_key)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `mfds_dur_pregnancy_pkey` | PK | BTREE | `CREATE UNIQUE INDEX mfds_dur_pregnancy_pkey ON src.mfds_dur_pregnancy USING btree (rule_key)` |
| `idx_mfds_dur_preg_ingr` | INDEX | BTREE | `CREATE INDEX idx_mfds_dur_preg_ingr ON src.mfds_dur_pregnancy USING btree (ingr_code)` |
| `idx_mfds_dur_preg_item` | INDEX | BTREE | `CREATE INDEX idx_mfds_dur_preg_item ON src.mfds_dur_pregnancy USING btree (item_seq)` |

### `src.mfds_dur_split`

> **설명:** 식약처 DUR 서방정분할주의 (15059486/getSeobangjeongPartitnAtentInfoList03)
> **유형:** Table · **컬럼 수:** 22 · **적재 건수:** 2,193 · **용량:** 1360 kB · **PK:** `rule_key`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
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
| 19 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 01:02:10.686940+09:00 |
| 20 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 01:02:10.686940+09:00 |
| 21 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 22 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_dur_split_key_hex` | CHECK | `CHECK (rule_key::text ~ '^[0-9a-f]{32}$'::text)` |
| `ck_mfds_dur_split_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_mfds_dur_split_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `mfds_dur_split_pkey` | PK | `PRIMARY KEY (rule_key)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `mfds_dur_split_pkey` | PK | BTREE | `CREATE UNIQUE INDEX mfds_dur_split_pkey ON src.mfds_dur_split USING btree (rule_key)` |
| `idx_mfds_dur_split_item` | INDEX | BTREE | `CREATE INDEX idx_mfds_dur_split_item ON src.mfds_dur_split USING btree (item_seq)` |

### `src.mfds_safety_letters`

> **설명:** 식약처 의약품 안전성 서한·속보 원문 및 첨부파일 URL
> **유형:** Table · **컬럼 수:** 17 · **적재 건수:** 322 · **용량:** 448 kB · **PK:** `letter_no`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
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
| 14 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-16 00:19:26.525950+09:00 |
| 15 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-16 00:19:26.525950+09:00 |
| 16 | `is_deleted` | `boolean` | NOT NULL | 기본: false | False |
| 17 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mfds_safety_letters_row_hash` | CHECK | `CHECK (row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_mfds_safety_letters_soft_del` | CHECK | `CHECK (NOT is_deleted AND deleted_at IS NULL OR is_deleted AND deleted_at IS NOT NULL)` |
| `mfds_safety_letters_pkey` | PK | `PRIMARY KEY (letter_no)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `mfds_safety_letters_pkey` | PK | BTREE | `CREATE UNIQUE INDEX mfds_safety_letters_pkey ON src.mfds_safety_letters USING btree (letter_no)` |
| `idx_mfds_safety_letters_date` | INDEX | BTREE | `CREATE INDEX idx_mfds_safety_letters_date ON src.mfds_safety_letters USING btree (notice_date DESC NULLS LAST, letter_no DESC) WHERE NOT is_deleted` |

---

## `core` 스키마 상세 (7개)

### `core.drug_disease_links`

> **설명:** 식약처 허가 효능·효과 텍스트 기반 연관 KCD 상병코드 매핑 테이블
> **유형:** Table · **컬럼 수:** 8 · **적재 건수:** 167,779 · **용량:** 51 MB · **PK:** `disease_code`, `item_seq`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 200410090 |
| 2 | `disease_code` | `character varying(20)` | PK | - | E782 |
| 3 | `matched_term` | `text` | NOT NULL | - | 원발성 이상베타리포프로테인혈증 |
| 4 | `match_source` | `character varying(10)` | NOT NULL | - | SYNONYM |
| 5 | `match_score` | `smallint` | NOT NULL | - | 155 |
| 6 | `row_hash` | `character varying(64)` | NULL | - | 39d6acd7e795137874368f5709c4741733b8… |
| 7 | `loaded_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-13 17:20:02.816902+09:00 |
| 8 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-13 17:20:02.816902+09:00 |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_disease_row_hash` | CHECK | `CHECK (row_hash IS NULL OR row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_disease_score` | CHECK | `CHECK (match_score >= 0)` |
| `ck_disease_source` | CHECK | `CHECK (match_source::text = ANY (ARRAY['PRIMARY'::character varying, 'SYNONYM'::character varying]::text[]))` |
| `drug_disease_links_pkey` | PK | `PRIMARY KEY (item_seq, disease_code)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `drug_disease_links_pkey` | PK | BTREE | `CREATE UNIQUE INDEX drug_disease_links_pkey ON core.drug_disease_links USING btree (item_seq, disease_code)` |
| `idx_core_disease_code` | INDEX | BTREE | `CREATE INDEX idx_core_disease_code ON core.drug_disease_links USING btree (disease_code)` |
| `idx_core_disease_item` | INDEX | BTREE | `CREATE INDEX idx_core_disease_item ON core.drug_disease_links USING btree (item_seq, match_score DESC)` |

### `core.drug_ingredients`

> **설명:** 식약처 허가 주성분·첨가제 및 원료코드(Mxxxxxx) 분리 파생 테이블
> **유형:** Table · **컬럼 수:** 8 · **적재 건수:** 391,539 · **용량:** 142 MB · **PK:** `ingr_name`, `item_seq`, `raw_code`, `role`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 200410090 |
| 2 | `role` | `character varying(10)` | PK | - | ADDITIVE |
| 3 | `raw_code` | `character varying(20)` | PK | - | M040826 |
| 4 | `ingr_name` | `text` | PK | - | 히드록시프로필셀룰로오스 |
| 5 | `display_order` | `smallint` | NOT NULL | - | 1 |
| 6 | `row_hash` | `character varying(64)` | NULL | - | fa2831109cd802856b21681d1f46452c1bd6… |
| 7 | `loaded_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 21:22:33.310139+09:00 |
| 8 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 21:22:33.310139+09:00 |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_ingr_order` | CHECK | `CHECK (display_order >= 1)` |
| `ck_ingr_role` | CHECK | `CHECK (role::text = ANY (ARRAY['MAIN'::character varying, 'ADDITIVE'::character varying]::text[]))` |
| `ck_ingr_row_hash` | CHECK | `CHECK (row_hash IS NULL OR row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `drug_ingredients_pkey` | PK | `PRIMARY KEY (item_seq, role, raw_code, ingr_name)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `drug_ingredients_pkey` | PK | BTREE | `CREATE UNIQUE INDEX drug_ingredients_pkey ON core.drug_ingredients USING btree (item_seq, role, raw_code, ingr_name)` |
| `idx_core_ingr_item_role` | INDEX | BTREE | `CREATE INDEX idx_core_ingr_item_role ON core.drug_ingredients USING btree (item_seq, role, display_order)` |
| `idx_core_ingr_name_trgm` | INDEX | GIN | `CREATE INDEX idx_core_ingr_name_trgm ON core.drug_ingredients USING gin (ingr_name gin_trgm_ops)` |
| `idx_core_ingr_raw_code` | INDEX | BTREE | `CREATE INDEX idx_core_ingr_raw_code ON core.drug_ingredients USING btree (raw_code) WHERE raw_code::text <> ''::text` |
| `idx_core_ingr_role_name` | INDEX | BTREE | `CREATE INDEX idx_core_ingr_role_name ON core.drug_ingredients USING btree (role, ingr_name)` |

### `core.drug_materials`

> **설명:** 식약처 원료약품 및 분량 원문(material_raw) 정형 파생 테이블
> **유형:** Table · **컬럼 수:** 11 · **적재 건수:** 94,069 · **용량:** 24 MB · **PK:** `item_seq`, `seq_no`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 200410090 |
| 2 | `seq_no` | `smallint` | PK | - | 1 |
| 3 | `total_qty` | `text` | NULL | - | 1정 (103.00 mg) 중 |
| 4 | `ingr_name` | `text` | NOT NULL | - | 아토르바스타틴칼슘삼수화물 |
| 5 | `amount` | `character varying(100)` | NULL | - | 10.85 |
| 6 | `unit` | `character varying(100)` | NULL | - | 밀리그램 |
| 7 | `standard` | `character varying(100)` | NULL | - | EP |
| 8 | `ingr_info` | `text` | NULL | - | 아토르바스타틴으로서 10 mg |
| 9 | `row_hash` | `character varying(64)` | NULL | - | a5983b501b086cfd5260296d8c8ce07d70c3… |
| 10 | `loaded_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 21:22:33.310139+09:00 |
| 11 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 21:22:33.310139+09:00 |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_materials_row_hash` | CHECK | `CHECK (row_hash IS NULL OR row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_materials_seq` | CHECK | `CHECK (seq_no >= 1)` |
| `drug_materials_pkey` | PK | `PRIMARY KEY (item_seq, seq_no)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `drug_materials_pkey` | PK | BTREE | `CREATE UNIQUE INDEX drug_materials_pkey ON core.drug_materials USING btree (item_seq, seq_no)` |
| `idx_core_materials_name` | INDEX | BTREE | `CREATE INDEX idx_core_materials_name ON core.drug_materials USING btree (ingr_name)` |

### `core.drug_monograph_links`

> **설명:** 국내 품목(item_seq)과 OpenFDA 성분 모노그래프(src.ext_ingr_monographs) N:M 브릿지
> **유형:** Table · **컬럼 수:** 7 · **적재 건수:** 46,926 · **용량:** 13 MB · **PK:** `item_seq`, `monograph_key`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 200410090 |
| 2 | `monograph_key` | `character varying(255)` | PK | - | 48A5M73Z4Q |
| 3 | `raw_ingr_norm` | `character varying(255)` | NOT NULL | - | atorvastatin calcium trihydrate |
| 4 | `display_order` | `smallint` | NOT NULL | 기본: 1 | 1 |
| 5 | `row_hash` | `character varying(64)` | NULL | - | 014c5d9cb17717c19841576ed6514f7528b9… |
| 6 | `loaded_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-11 00:35:36.768110+09:00 |
| 7 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-11 00:35:36.768110+09:00 |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mono_order` | CHECK | `CHECK (display_order >= 1)` |
| `ck_mono_row_hash` | CHECK | `CHECK (row_hash IS NULL OR row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `drug_monograph_links_pkey` | PK | `PRIMARY KEY (item_seq, monograph_key)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `drug_monograph_links_pkey` | PK | BTREE | `CREATE UNIQUE INDEX drug_monograph_links_pkey ON core.drug_monograph_links USING btree (item_seq, monograph_key)` |
| `idx_core_mono_links_item` | INDEX | BTREE | `CREATE INDEX idx_core_mono_links_item ON core.drug_monograph_links USING btree (item_seq, display_order)` |
| `idx_core_mono_links_key` | INDEX | BTREE | `CREATE INDEX idx_core_mono_links_key ON core.drug_monograph_links USING btree (monograph_key)` |

### `core.drug_safety_letter_links`

> **설명:** 국내 품목(item_seq) ↔ 식약처 안전성 서한(letter_no) 제품명·주성분 매핑 브리지
> **유형:** Table · **컬럼 수:** 7 · **적재 건수:** 20,696 · **용량:** 4296 kB · **PK:** `item_seq`, `letter_no`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 197900277 |
| 2 | `letter_no` | `character varying(30)` | PK | - | 246 |
| 3 | `matched_term` | `text` | NOT NULL | - | 아세트아미노펜 |
| 4 | `match_type` | `character varying(20)` | NOT NULL | - | INGREDIENT |
| 5 | `row_hash` | `character varying(64)` | NULL | - | 77ec19736e7aecd7ee0a319793d00c7dc01f… |
| 6 | `loaded_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-16 00:19:29.415715+09:00 |
| 7 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-16 00:19:29.415715+09:00 |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_safety_link_hash` | CHECK | `CHECK (row_hash IS NULL OR row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_safety_link_type` | CHECK | `CHECK (match_type::text = ANY (ARRAY['ITEM_NAME'::character varying, 'INGREDIENT'::character varying]::text[]))` |
| `drug_safety_letter_links_pkey` | PK | `PRIMARY KEY (item_seq, letter_no)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `drug_safety_letter_links_pkey` | PK | BTREE | `CREATE UNIQUE INDEX drug_safety_letter_links_pkey ON core.drug_safety_letter_links USING btree (item_seq, letter_no)` |
| `idx_core_safety_links_letter` | INDEX | BTREE | `CREATE INDEX idx_core_safety_links_letter ON core.drug_safety_letter_links USING btree (letter_no)` |

### `core.drug_sections`

> **설명:** 식약처 허가 원문(EE/UD/NB/PN) 섹션 구조화 및 신·간장애 스니펫 파생 테이블
> **유형:** Table · **컬럼 수:** 15 · **적재 건수:** 484,893 · **용량:** 1278 MB · **PK:** `doc_type`, `item_seq`, `section_seq`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | - | 200410090 |
| 2 | `doc_type` | `character varying(10)` | PK | - | NB |
| 3 | `section_seq` | `smallint` | PK | - | 3 |
| 4 | `section_code` | `character varying(30)` | NOT NULL | - | CAUTION |
| 5 | `section_group` | `character varying(10)` | NOT NULL | - | DETAIL |
| 6 | `section_title` | `text` | NOT NULL | - | 다음 환자에는 신중히 투여할 것. |
| 7 | `content` | `text` | NOT NULL | - | 1) 알코올 중독자 또는 간질환의 병력이 있는 환자(‘ 4. 이상… |
| 8 | `has_renal_info` | `boolean` | NOT NULL | 기본: false | True |
| 9 | `has_hepatic_info` | `boolean` | NOT NULL | 기본: false | True |
| 10 | `renal_snippet` | `text` | NULL | - | (1) 신기능 손상 또는 신장애 병력이 있는 환자 |
| 11 | `hepatic_snippet` | `text` | NULL | - | 1) 알코올 중독자 또는 간질환의 병력이 있는 환자(‘ 4. 이상… |
| 12 | `row_hash` | `character varying(64)` | NULL | - | c21b3f61a120d9cbcdaa44218ed5f5682a78… |
| 13 | `loaded_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-10 21:22:33.310139+09:00 |
| 14 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | 2026-12-15 21:58:02.186992+09:00 |
| 15 | `content_html` | `text` | NULL | 식약처 공식 XML 표(<table>) nh3 살균 HTML (표 포함 섹션 전용) | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_sections_doc_type` | CHECK | `CHECK (doc_type::text = ANY (ARRAY['EE'::character varying, 'UD'::character varying, 'NB'::character varying, 'PN'::character varying]::text[]))` |
| `ck_sections_group` | CHECK | `CHECK (section_group::text = ANY (ARRAY['SUMMARY'::character varying, 'DETAIL'::character varying]::text[]))` |
| `ck_sections_hepatic_flag` | CHECK | `CHECK (NOT has_hepatic_info AND hepatic_snippet IS NULL OR has_hepatic_info AND hepatic_snippet IS NOT NULL AND btrim(hepatic_snippet) <> ''::text)` |
| `ck_sections_renal_flag` | CHECK | `CHECK (NOT has_renal_info AND renal_snippet IS NULL OR has_renal_info AND renal_snippet IS NOT NULL AND btrim(renal_snippet) <> ''::text)` |
| `ck_sections_row_hash` | CHECK | `CHECK (row_hash IS NULL OR row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ck_sections_seq` | CHECK | `CHECK (section_seq >= 1)` |
| `drug_sections_pkey` | PK | `PRIMARY KEY (item_seq, doc_type, section_seq)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `drug_sections_pkey` | PK | BTREE | `CREATE UNIQUE INDEX drug_sections_pkey ON core.drug_sections USING btree (item_seq, doc_type, section_seq)` |
| `idx_core_sections_code` | INDEX | BTREE | `CREATE INDEX idx_core_sections_code ON core.drug_sections USING btree (section_code)` |
| `idx_core_sections_hepatic` | INDEX | BTREE | `CREATE INDEX idx_core_sections_hepatic ON core.drug_sections USING btree (item_seq) WHERE has_hepatic_info` |
| `idx_core_sections_item_group` | INDEX | BTREE | `CREATE INDEX idx_core_sections_item_group ON core.drug_sections USING btree (item_seq, section_group, doc_type)` |
| `idx_core_sections_renal` | INDEX | BTREE | `CREATE INDEX idx_core_sections_renal ON core.drug_sections USING btree (item_seq) WHERE has_renal_info` |

### `core.ingr_monograph_summaries`

> **설명:** OpenFDA 성분 모노그래프 국문 구조화 요약 저장 테이블 (src 원천 계층과 분리)
> **유형:** Table · **컬럼 수:** 6 · **적재 건수:** 0 · **용량:** 16 kB · **PK:** `monograph_key`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `monograph_key` | `character varying(255)` | PK | - | - |
| 2 | `summary_kor` | `jsonb` | NOT NULL | - | - |
| 3 | `model_name` | `character varying(64)` | NULL | - | - |
| 4 | `row_hash` | `character varying(64)` | NULL | - | - |
| 5 | `loaded_at` | `timestamp with time zone` | NOT NULL | 기본: now() | - |
| 6 | `updated_at` | `timestamp with time zone` | NOT NULL | 기본: now() | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mono_sum_row_hash` | CHECK | `CHECK (row_hash IS NULL OR row_hash::text ~ '^[0-9a-f]{64}$'::text)` |
| `ingr_monograph_summaries_pkey` | PK | `PRIMARY KEY (monograph_key)` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `ingr_monograph_summaries_pkey` | PK | BTREE | `CREATE UNIQUE INDEX ingr_monograph_summaries_pkey ON core.ingr_monograph_summaries USING btree (monograph_key)` |

---

## `gold` 스키마 상세 (32개)

### `gold.mv_drug_code_packages`

> **설명:** gold.mv_drug_code_packages
> **유형:** Materialized View · **컬럼 수:** 20 · **적재 건수:** 312,086 · **용량:** 81 MB · **PK:** -
> **의존 원천 (`pg_depend`):** `gold.v_hira_dgamt_latest`, `gold.v_hira_std_latest_codes`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 2 | `kd_barcode` | `character varying(13)` | NULL | - | 8800734003405 |
| 3 | `rep_kd_barcode` | `character varying(13)` | NULL | - | 8800734003405 |
| 4 | `edi_code` | `character varying(9)` | NULL | - | 073400340 |
| 5 | `std_name` | `text` | NULL | - | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 6 | `drug_spec` | `text` | NULL | - | 10밀리그램 |
| 7 | `pack_total_qty` | `integer` | NULL | - | 0 |
| 8 | `pack_form` | `text` | NULL | - | - |
| 9 | `hira_pay_type` | `character varying(20)` | NULL | - | 급여 |
| 10 | `hira_max_price` | `bigint` | NULL | - | 638 |
| 11 | `hira_spec` | `character varying(50)` | NULL | - | 1 |
| 12 | `hira_unit` | `character varying(30)` | NULL | - | 정 |
| 13 | `subst_possible_type` | `character varying(30)` | NULL | - | 생동대조 |
| 14 | `sell_expect_date` | `date` | NULL | - | - |
| 15 | `low_price_ess_type` | `character varying(30)` | NULL | - | - |
| 16 | `special_mgmt_type` | `character varying(60)` | NULL | - | 해당사항없음 |
| 17 | `is_safety_otc` | `boolean` | NULL | - | False |
| 18 | `is_special_drug` | `boolean` | NULL | - | False |
| 19 | `apply_start_date` | `date` | NULL | - | 2026-01-01 |
| 20 | `apply_end_date` | `date` | NULL | - | 9999-12-31 |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `idx_gold_mv_drug_code_packages_pk` | UNIQUE | BTREE | `CREATE UNIQUE INDEX idx_gold_mv_drug_code_packages_pk ON gold.mv_drug_code_packages USING btree (kd_barcode)` |
| `idx_gold_mv_drug_code_packages_edi` | INDEX | BTREE | `CREATE INDEX idx_gold_mv_drug_code_packages_edi ON gold.mv_drug_code_packages USING btree (edi_code) WHERE edi_code IS NOT NULL` |
| `idx_gold_mv_drug_code_packages_item` | INDEX | BTREE | `CREATE INDEX idx_gold_mv_drug_code_packages_item ON gold.mv_drug_code_packages USING btree (item_seq, apply_start_date DESC NULLS LAST)` |

### `gold.mv_drug_dur_combo`

> **설명:** gold.mv_drug_dur_combo
> **유형:** Materialized View · **컬럼 수:** 12 · **적재 건수:** 280,827 · **용량:** 113 MB · **PK:** -
> **의존 원천 (`pg_depend`):** `gold.v_dur_combo_bidirectional`, `src.mfds_drug_main_ingrs`, `src.mfds_drugs`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 2 | `item_name` | `text` | NULL | - | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 3 | `combo_key` | `character varying(32)` | NULL | - | f50ffa6c93200eba53dd5ee50b4db76c |
| 4 | `base_ingr_code` | `character varying(20)` | NULL | - | D000455 |
| 5 | `base_ingr_kor_name` | `text` | NULL | - | 아토르바스타틴 |
| 6 | `target_ingr_code` | `character varying(20)` | NULL | - | D001362 |
| 7 | `target_ingr_kor_name` | `text` | NULL | - | 글레카프레비르 |
| 8 | `target_ingr_eng_name` | `text` | NULL | - | Glecaprevir |
| 9 | `target_class` | `text` | NULL | - | [06290]기타의 화학요법제 |
| 10 | `prohibit_content` | `text` | NULL | - | 횡문근융해증을 비롯한 근육질환 등 중증 이상반응 |
| 11 | `remark` | `text` | NULL | - | - |
| 12 | `notice_date` | `date` | NULL | - | 2020-12-28 |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `idx_gold_mv_drug_dur_combo_pk` | UNIQUE | BTREE | `CREATE UNIQUE INDEX idx_gold_mv_drug_dur_combo_pk ON gold.mv_drug_dur_combo USING btree (item_seq, combo_key, base_ingr_code, target_ingr_code)` |
| `idx_gold_mv_drug_dur_combo_base` | INDEX | BTREE | `CREATE INDEX idx_gold_mv_drug_dur_combo_base ON gold.mv_drug_dur_combo USING btree (base_ingr_code, item_seq)` |
| `idx_gold_mv_drug_dur_combo_item` | INDEX | BTREE | `CREATE INDEX idx_gold_mv_drug_dur_combo_item ON gold.mv_drug_dur_combo USING btree (item_seq, notice_date DESC NULLS LAST)` |
| `idx_gold_mv_drug_dur_combo_target` | INDEX | BTREE | `CREATE INDEX idx_gold_mv_drug_dur_combo_target ON gold.mv_drug_dur_combo USING btree (target_ingr_code)` |

### `gold.mv_drug_flags`

> **설명:** gold.mv_drug_flags
> **유형:** Materialized View · **컬럼 수:** 16 · **적재 건수:** 42,670 · **용량:** 6696 kB · **PK:** -
> **의존 원천 (`pg_depend`):** `core.drug_disease_links`, `core.drug_ingredients`, `core.drug_monograph_links`, `core.drug_safety_letter_links`, `core.drug_sections`, `gold.mv_drug_dur_combo`, `src.mfds_drug_bundles`, `src.mfds_drug_domestic_patents`, `src.mfds_drug_patents`, `src.mfds_drug_recalls`, `src.mfds_drug_revaluations`, `src.mfds_drugs`, `src.mfds_safety_letters`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 2 | `recall_count` | `integer` | NULL | - | 0 |
| 3 | `has_active_recall` | `boolean` | NULL | - | False |
| 4 | `latest_recall_date` | `date` | NULL | - | - |
| 5 | `has_renal_info` | `boolean` | NULL | - | True |
| 6 | `has_hepatic_info` | `boolean` | NULL | - | True |
| 7 | `parsed_main_ingr_count` | `integer` | NULL | - | 1 |
| 8 | `additive_count` | `integer` | NULL | - | 9 |
| 9 | `dur_combo_count` | `integer` | NULL | - | 6 |
| 10 | `disease_link_count` | `integer` | NULL | - | 16 |
| 11 | `monograph_count` | `integer` | NULL | - | 1 |
| 12 | `has_monograph` | `boolean` | NULL | - | True |
| 13 | `bundle_count` | `integer` | NULL | - | 0 |
| 14 | `patent_count` | `integer` | NULL | - | 0 |
| 15 | `reval_count` | `integer` | NULL | - | 1 |
| 16 | `safety_letter_count` | `integer` | NULL | - | 0 |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `idx_gold_mv_drug_flags_pk` | UNIQUE | BTREE | `CREATE UNIQUE INDEX idx_gold_mv_drug_flags_pk ON gold.mv_drug_flags USING btree (item_seq)` |
| `idx_gold_mv_drug_flags_active_recall` | INDEX | BTREE | `CREATE INDEX idx_gold_mv_drug_flags_active_recall ON gold.mv_drug_flags USING btree (item_seq) WHERE has_active_recall` |
| `idx_gold_mv_drug_flags_monograph` | INDEX | BTREE | `CREATE INDEX idx_gold_mv_drug_flags_monograph ON gold.mv_drug_flags USING btree (item_seq) WHERE has_monograph` |

### `gold.mv_drug_master`

> **설명:** gold.mv_drug_master
> **유형:** Materialized View · **컬럼 수:** 75 · **적재 건수:** 42,670 · **용량:** 73 MB · **PK:** -
> **의존 원천 (`pg_depend`):** `gold.v_dur_rules_all`, `gold.v_hira_dgamt_latest`, `gold.v_hira_std_latest_codes`, `src.hira_atc_master`, `src.hira_ingr_master`, `src.mfds_drug_bioeq`, `src.mfds_drug_comp`, `src.mfds_drug_guides`, `src.mfds_drug_idents`, `src.mfds_drug_prmsn_list`, `src.mfds_drugs`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 2 | `item_name` | `text` | NULL | - | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 3 | `item_eng_name` | `text` | NULL | - | Lipitor Tab. 10mg |
| 4 | `entp_name` | `text` | NULL | - | 비아트리스코리아(주) |
| 5 | `entp_eng_name` | `text` | NULL | - | Viatris |
| 6 | `etc_otc_name` | `text` | NULL | - | 전문의약품 |
| 7 | `cancel_status` | `character varying(20)` | NULL | - | 정상 |
| 8 | `is_active_permit` | `boolean` | NULL | - | True |
| 9 | `permit_date` | `date` | NULL | - | 2004-11-25 |
| 10 | `cancel_date` | `date` | NULL | - | - |
| 11 | `change_date` | `date` | NULL | - | 2026-03-03 |
| 12 | `is_rare_drug` | `boolean` | NULL | - | False |
| 13 | `appearance` | `text` | NULL | - | 흰색의 원형 필름코팅정 |
| 14 | `package_unit` | `text` | NULL | - | 28정(7정/블리스터X4), 90정/병 |
| 15 | `storage_method` | `text` | NULL | - | 기밀용기, 실온보관 |
| 16 | `validity_period` | `text` | NULL | - | 제조일로부터 36 개월 |
| 17 | `main_ingr_kor` | `text` | NULL | - | [M215219]아토르바스타틴칼슘삼수화물 |
| 18 | `main_ingr_eng` | `text` | NULL | - | Atorvastatin Calcium Trihydrate |
| 19 | `main_ingr_count` | `integer` | NULL | - | 1 |
| 20 | `edi_code` | `character varying` | NULL | - | 073400340 |
| 21 | `pay_type` | `character varying(20)` | NULL | - | 급여 |
| 22 | `max_price` | `bigint` | NULL | - | 638 |
| 23 | `price_apply_date` | `date` | NULL | - | 2026-01-01 |
| 24 | `hira_spec` | `character varying(50)` | NULL | - | 1 |
| 25 | `hira_unit` | `character varying(30)` | NULL | - | 정 |
| 26 | `subst_possible_type` | `character varying(30)` | NULL | - | 생동대조 |
| 27 | `edi_count` | `integer` | NULL | - | 6 |
| 28 | `barcode_count` | `integer` | NULL | - | 8 |
| 29 | `ingr_code` | `character varying` | NULL | - | 111501ATB |
| 30 | `ingr_base_code` | `text` | NULL | - | 1115 |
| 31 | `kfdc_class_no` | `text` | NULL | - | 02180 |
| 32 | `meft_div_no` | `text` | NULL | - | 218 |
| 33 | `class_name` | `text` | NULL | - | 동맥경화용제 |
| 34 | `route` | `character varying` | NULL | - | 내복 |
| 35 | `form_name` | `text` | NULL | - | 정제,저작정 |
| 36 | `hira_ingr_summary` | `text` | NULL | - | atorvastatin calcium (as atorvastati… |
| 37 | `atc_code` | `text` | NULL | - | C10AA05 |
| 38 | `atc_lvl4` | `text` | NULL | - | C10AA |
| 39 | `atc_name` | `text` | NULL | - | atorvastatin |
| 40 | `item_image` | `text` | NULL | - | https://nedrug.mfds.go.kr/pbp/cmn/it… |
| 41 | `has_pill_ident` | `boolean` | NULL | - | True |
| 42 | `drug_shape` | `text` | NULL | - | 원형 |
| 43 | `color_front` | `text` | NULL | - | 하양 |
| 44 | `color_back` | `text` | NULL | - | - |
| 45 | `print_front` | `text` | NULL | - | ATV |
| 46 | `print_back` | `text` | NULL | - | 10 |
| 47 | `line_front` | `text` | NULL | - | - |
| 48 | `line_back` | `text` | NULL | - | - |
| 49 | `length_long` | `text` | NULL | - | 5.5 |
| 50 | `length_short` | `text` | NULL | - | 5.5 |
| 51 | `thickness` | `text` | NULL | - | 3.5 |
| 52 | `has_easy_guide` | `boolean` | NULL | - | False |
| 53 | `is_bioeq` | `boolean` | NULL | - | False |
| 54 | `is_comp_drug` | `boolean` | NULL | - | True |
| 55 | `consign_manufacturer` | `text` | NULL | - | Viatris Pharmaceuticals LLC, Pfizer … |
| 56 | `permit_kind_name` | `character varying(50)` | NULL | - | 허가 |
| 57 | `product_category` | `character varying(50)` | NULL | - | 완제의약품 |
| 58 | `industry_type` | `character varying(100)` | NULL | - | 의약품 및 의약외품 수입업 |
| 59 | `new_drug_class` | `character varying(100)` | NULL | - | - |
| 60 | `narcotic_kind` | `character varying(100)` | NULL | - | - |
| 61 | `is_narcotic` | `boolean` | NULL | - | False |
| 62 | `is_new_drug` | `boolean` | NULL | - | False |
| 63 | `is_imported` | `boolean` | NULL | - | True |
| 64 | `has_pn_doc` | `boolean` | NULL | - | False |
| 65 | `dur_rule_count` | `integer` | NULL | - | 2 |
| 66 | `dur_type_codes` | `text[]` | NULL | - | ['efficacy_dup', 'pregnancy'] |
| 67 | `dur_type_names` | `text[]` | NULL | - | ['임부금기', '효능군중복'] |
| 68 | `has_dur_pregnancy` | `boolean` | NULL | - | True |
| 69 | `has_dur_age` | `boolean` | NULL | - | False |
| 70 | `has_dur_elderly` | `boolean` | NULL | - | False |
| 71 | `has_dur_dosage` | `boolean` | NULL | - | False |
| 72 | `has_dur_duration` | `boolean` | NULL | - | False |
| 73 | `has_dur_efficacy_dup` | `boolean` | NULL | - | True |
| 74 | `has_dur_split` | `boolean` | NULL | - | False |
| 75 | `rank_score` | `double precision` | NULL | - | 23.0 |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `idx_gold_mv_drug_master_pk` | UNIQUE | BTREE | `CREATE UNIQUE INDEX idx_gold_mv_drug_master_pk ON gold.mv_drug_master USING btree (item_seq)` |
| `idx_gold_mv_drug_master_active` | INDEX | BTREE | `CREATE INDEX idx_gold_mv_drug_master_active ON gold.mv_drug_master USING btree (permit_date DESC NULLS LAST, item_seq) WHERE is_active_permit` |
| `idx_gold_mv_drug_master_atc` | INDEX | BTREE | `CREATE INDEX idx_gold_mv_drug_master_atc ON gold.mv_drug_master USING btree (atc_code, is_active_permit) WHERE atc_code IS NOT NULL` |
| `idx_gold_mv_drug_master_atc_lvl4` | INDEX | BTREE | `CREATE INDEX idx_gold_mv_drug_master_atc_lvl4 ON gold.mv_drug_master USING btree (atc_lvl4, is_active_permit) WHERE atc_lvl4 IS NOT NULL` |
| `idx_gold_mv_drug_master_atc_name_trgm` | INDEX | GIN | `CREATE INDEX idx_gold_mv_drug_master_atc_name_trgm ON gold.mv_drug_master USING gin (atc_name gin_trgm_ops) WHERE atc_name IS NOT NULL` |
| `idx_gold_mv_drug_master_class_name_trgm` | INDEX | GIN | `CREATE INDEX idx_gold_mv_drug_master_class_name_trgm ON gold.mv_drug_master USING gin (class_name gin_trgm_ops) WHERE class_name IS NOT NULL` |
| `idx_gold_mv_drug_master_edi` | INDEX | BTREE | `CREATE INDEX idx_gold_mv_drug_master_edi ON gold.mv_drug_master USING btree (edi_code) WHERE edi_code IS NOT NULL` |
| `idx_gold_mv_drug_master_entp_name_trgm` | INDEX | GIN | `CREATE INDEX idx_gold_mv_drug_master_entp_name_trgm ON gold.mv_drug_master USING gin (entp_name gin_trgm_ops) WHERE entp_name IS NOT NULL` |
| `idx_gold_mv_drug_master_hira_ingr_trgm` | INDEX | GIN | `CREATE INDEX idx_gold_mv_drug_master_hira_ingr_trgm ON gold.mv_drug_master USING gin (hira_ingr_summary gin_trgm_ops) WHERE hira_ingr_summary IS NOT NULL` |
| `idx_gold_mv_drug_master_ingr` | INDEX | BTREE | `CREATE INDEX idx_gold_mv_drug_master_ingr ON gold.mv_drug_master USING btree (ingr_code, is_active_permit) WHERE ingr_code IS NOT NULL` |
| `idx_gold_mv_drug_master_ingr_base` | INDEX | BTREE | `CREATE INDEX idx_gold_mv_drug_master_ingr_base ON gold.mv_drug_master USING btree (ingr_base_code, is_active_permit) WHERE ingr_base_code IS NOT NULL` |
| `idx_gold_mv_drug_master_ingr_eng_trgm` | INDEX | GIN | `CREATE INDEX idx_gold_mv_drug_master_ingr_eng_trgm ON gold.mv_drug_master USING gin (main_ingr_eng gin_trgm_ops) WHERE main_ingr_eng IS NOT NULL` |
| `idx_gold_mv_drug_master_ingr_kor_trgm` | INDEX | GIN | `CREATE INDEX idx_gold_mv_drug_master_ingr_kor_trgm ON gold.mv_drug_master USING gin (main_ingr_kor gin_trgm_ops) WHERE main_ingr_kor IS NOT NULL` |
| `idx_gold_mv_drug_master_item_eng_trgm` | INDEX | GIN | `CREATE INDEX idx_gold_mv_drug_master_item_eng_trgm ON gold.mv_drug_master USING gin (item_eng_name gin_trgm_ops) WHERE item_eng_name IS NOT NULL` |
| `idx_gold_mv_drug_master_item_name_trgm` | INDEX | GIN | `CREATE INDEX idx_gold_mv_drug_master_item_name_trgm ON gold.mv_drug_master USING gin (item_name gin_trgm_ops) WHERE item_name IS NOT NULL` |
| `idx_gold_mv_drug_master_kfdc_class` | INDEX | BTREE | `CREATE INDEX idx_gold_mv_drug_master_kfdc_class ON gold.mv_drug_master USING btree (kfdc_class_no) WHERE kfdc_class_no IS NOT NULL` |
| `idx_gold_mv_drug_master_meft_div` | INDEX | BTREE | `CREATE INDEX idx_gold_mv_drug_master_meft_div ON gold.mv_drug_master USING btree (meft_div_no) WHERE meft_div_no IS NOT NULL` |
| `idx_gold_mv_drug_master_pill_shape_color` | INDEX | BTREE | `CREATE INDEX idx_gold_mv_drug_master_pill_shape_color ON gold.mv_drug_master USING btree (drug_shape, color_front, color_back) WHERE has_pill_ident` |
| `idx_gold_mv_drug_master_print_back_trgm` | INDEX | GIN | `CREATE INDEX idx_gold_mv_drug_master_print_back_trgm ON gold.mv_drug_master USING gin (print_back gin_trgm_ops) WHERE print_back IS NOT NULL` |
| `idx_gold_mv_drug_master_print_front_trgm` | INDEX | GIN | `CREATE INDEX idx_gold_mv_drug_master_print_front_trgm ON gold.mv_drug_master USING gin (print_front gin_trgm_ops) WHERE print_front IS NOT NULL` |
| `idx_gold_mv_drug_master_rank` | INDEX | BTREE | `CREATE INDEX idx_gold_mv_drug_master_rank ON gold.mv_drug_master USING btree (rank_score DESC, item_seq) WHERE is_active_permit` |

### `gold.mv_dur_ingr_drugs`

> **설명:** gold.mv_dur_ingr_drugs
> **유형:** Materialized View · **컬럼 수:** 2 · **적재 건수:** 15,674 · **용량:** 2112 kB · **PK:** -
> **의존 원천 (`pg_depend`):** `gold.mv_drug_dur_combo`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `dur_ingr_code` | `character varying(20)` | NULL | - | D000455 |
| 2 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 |
| --- | --- | --- | --- |
| `idx_gold_mv_dur_ingr_drugs_pk` | UNIQUE | BTREE | `CREATE UNIQUE INDEX idx_gold_mv_dur_ingr_drugs_pk ON gold.mv_dur_ingr_drugs USING btree (dur_ingr_code, item_seq)` |
| `idx_gold_mv_dur_ingr_drugs_item` | INDEX | BTREE | `CREATE INDEX idx_gold_mv_dur_ingr_drugs_item ON gold.mv_dur_ingr_drugs USING btree (item_seq, dur_ingr_code)` |

### `gold.v_drug_alternatives`

> **설명:** gold.v_drug_alternatives
> **유형:** View · **컬럼 수:** 20 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `gold.mv_drug_master`, `src.mfds_drug_bundles`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `source_item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 2 | `alt_type` | `text` | NULL | - | SAME_INGR_EXACT |
| 3 | `match_key` | `character varying` | NULL | - | 111501ATB |
| 4 | `alt_item_seq` | `character varying(20)` | NULL | - | 201307559 |
| 5 | `alt_item_name` | `text` | NULL | - | 아토란정10밀리그램(아토르바스타틴칼슘수화물) |
| 6 | `alt_entp_name` | `text` | NULL | - | 진양제약(주) |
| 7 | `alt_etc_otc_name` | `text` | NULL | - | 전문의약품 |
| 8 | `alt_edi_code` | `character varying` | NULL | - | 650303020 |
| 9 | `alt_pay_type` | `character varying(20)` | NULL | - | 급여 |
| 10 | `alt_max_price` | `bigint` | NULL | - | 663 |
| 11 | `alt_ingr_code` | `character varying` | NULL | - | 111501ATB |
| 12 | `alt_atc_code` | `text` | NULL | - | C10AA05 |
| 13 | `alt_item_image` | `text` | NULL | - | https://nedrug.mfds.go.kr/pbp/cmn/it… |
| 14 | `alt_is_bioeq` | `boolean` | NULL | - | True |
| 15 | `alt_is_comp_drug` | `boolean` | NULL | - | False |
| 16 | `source_max_price` | `bigint` | NULL | - | 638 |
| 17 | `price_diff` | `bigint` | NULL | - | 25 |
| 18 | `alt_hira_ingr_summary` | `text` | NULL | - | atorvastatin calcium (as atorvastati… |
| 19 | `alt_rank_score` | `double precision` | NULL | - | 21.5 |
| 20 | `alt_is_same_bundle` | `boolean` | NULL | - | False |

### `gold.v_drug_bundles`

> **설명:** [서빙 뷰] 식약처 묶음의약품(위수탁·동일 제조소 쌍둥이약 클러스터)
> **유형:** View · **컬럼 수:** 17 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `gold.mv_drug_master`, `src.mfds_drug_bundles`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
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
> **유형:** View · **컬럼 수:** 20 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `gold.mv_drug_code_packages`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 2 | `kd_barcode` | `character varying(13)` | NULL | - | 8800734003405 |
| 3 | `rep_kd_barcode` | `character varying(13)` | NULL | - | 8800734003405 |
| 4 | `edi_code` | `character varying(9)` | NULL | - | 073400340 |
| 5 | `std_name` | `text` | NULL | - | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 6 | `drug_spec` | `text` | NULL | - | 10밀리그램 |
| 7 | `pack_total_qty` | `integer` | NULL | - | 0 |
| 8 | `pack_form` | `text` | NULL | - | - |
| 9 | `hira_pay_type` | `character varying(20)` | NULL | - | 급여 |
| 10 | `hira_max_price` | `bigint` | NULL | - | 638 |
| 11 | `hira_spec` | `character varying(50)` | NULL | - | 1 |
| 12 | `hira_unit` | `character varying(30)` | NULL | - | 정 |
| 13 | `subst_possible_type` | `character varying(30)` | NULL | - | 생동대조 |
| 14 | `sell_expect_date` | `date` | NULL | - | - |
| 15 | `low_price_ess_type` | `character varying(30)` | NULL | - | - |
| 16 | `special_mgmt_type` | `character varying(60)` | NULL | - | 해당사항없음 |
| 17 | `is_safety_otc` | `boolean` | NULL | - | False |
| 18 | `is_special_drug` | `boolean` | NULL | - | False |
| 19 | `apply_start_date` | `date` | NULL | - | 2026-01-01 |
| 20 | `apply_end_date` | `date` | NULL | - | 9999-12-31 |

### `gold.v_drug_detail`

> **설명:** gold.v_drug_detail
> **유형:** View · **컬럼 수:** 94 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `gold.v_drug_master`, `gold.v_hira_dgamt_latest`, `src.mfds_drug_bioeq`, `src.mfds_drug_comp`, `src.mfds_drug_prmsn_list`, `src.mfds_drugs`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 2 | `item_name` | `text` | NULL | - | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 3 | `item_eng_name` | `text` | NULL | - | Lipitor Tab. 10mg |
| 4 | `entp_name` | `text` | NULL | - | 비아트리스코리아(주) |
| 5 | `entp_eng_name` | `text` | NULL | - | Viatris |
| 6 | `entp_no` | `character varying(30)` | NULL | - | 933 |
| 7 | `biz_reg_no` | `character varying(20)` | NULL | - | 3158601434 |
| 8 | `permit_no` | `character varying(50)` | NULL | - | 34 |
| 9 | `etc_otc_name` | `text` | NULL | - | 전문의약품 |
| 10 | `cancel_status` | `character varying(20)` | NULL | - | 정상 |
| 11 | `is_active_permit` | `boolean` | NULL | - | True |
| 12 | `permit_date` | `date` | NULL | - | 2004-11-25 |
| 13 | `cancel_date` | `date` | NULL | - | - |
| 14 | `change_date` | `date` | NULL | - | 2026-03-03 |
| 15 | `is_rare_drug` | `boolean` | NULL | - | False |
| 16 | `appearance` | `text` | NULL | - | 흰색의 원형 필름코팅정 |
| 17 | `total_content` | `text` | NULL | - | 1정 (103.00 mg) 중 |
| 18 | `package_unit` | `text` | NULL | - | 28정(7정/블리스터X4), 90정/병 |
| 19 | `storage_method` | `text` | NULL | - | 기밀용기, 실온보관 |
| 20 | `validity_period` | `text` | NULL | - | 제조일로부터 36 개월 |
| 21 | `change_history` | `text` | NULL | - | 사용상주의사항변경(부작용포함), 2026-03-03/사용상주의사항… |
| 22 | `reexam_target` | `text` | NULL | - | - |
| 23 | `reexam_period` | `text` | NULL | - | - |
| 24 | `data_protect_start_date` | `date` | NULL | - | - |
| 25 | `data_protect_end_date` | `date` | NULL | - | - |
| 26 | `ee_doc_url` | `text` | NULL | - | https://nedrug.mfds.go.kr/pbp/cmn/pd… |
| 27 | `ud_doc_url` | `text` | NULL | - | https://nedrug.mfds.go.kr/pbp/cmn/pd… |
| 28 | `nb_doc_url` | `text` | NULL | - | https://nedrug.mfds.go.kr/pbp/cmn/pd… |
| 29 | `insert_file_url` | `text` | NULL | - | - |
| 30 | `main_ingr_kor` | `text` | NULL | - | [M215219]아토르바스타틴칼슘삼수화물 |
| 31 | `main_ingr_eng` | `text` | NULL | - | Atorvastatin Calcium Trihydrate |
| 32 | `main_ingr_count` | `integer` | NULL | - | 1 |
| 33 | `edi_code` | `character varying` | NULL | - | 073400340 |
| 34 | `pay_type` | `character varying(20)` | NULL | - | 급여 |
| 35 | `max_price` | `bigint` | NULL | - | 638 |
| 36 | `price_apply_date` | `date` | NULL | - | 2026-01-01 |
| 37 | `hira_spec` | `character varying(50)` | NULL | - | 1 |
| 38 | `hira_unit` | `character varying(30)` | NULL | - | 정 |
| 39 | `subst_possible_type` | `character varying(30)` | NULL | - | 생동대조 |
| 40 | `sell_expect_date` | `date` | NULL | - | - |
| 41 | `low_price_ess_type` | `character varying(30)` | NULL | - | - |
| 42 | `low_price_ess_add_price` | `bigint` | NULL | - | - |
| 43 | `opt_compound_type` | `character varying(50)` | NULL | - | - |
| 44 | `edi_count` | `integer` | NULL | - | 6 |
| 45 | `barcode_count` | `integer` | NULL | - | 8 |
| 46 | `ingr_code` | `character varying` | NULL | - | 111501ATB |
| 47 | `ingr_base_code` | `text` | NULL | - | 1115 |
| 48 | `kfdc_class_no` | `text` | NULL | - | 02180 |
| 49 | `meft_div_no` | `text` | NULL | - | 218 |
| 50 | `class_name` | `text` | NULL | - | 동맥경화용제 |
| 51 | `route` | `character varying` | NULL | - | 내복 |
| 52 | `form_name` | `text` | NULL | - | 정제,저작정 |
| 53 | `hira_ingr_summary` | `text` | NULL | - | atorvastatin calcium (as atorvastati… |
| 54 | `atc_code` | `text` | NULL | - | C10AA05 |
| 55 | `atc_lvl4` | `text` | NULL | - | C10AA |
| 56 | `atc_name` | `text` | NULL | - | atorvastatin |
| 57 | `item_image` | `text` | NULL | - | https://nedrug.mfds.go.kr/pbp/cmn/it… |
| 58 | `big_image_url` | `text` | NULL | - | https://nedrug.mfds.go.kr/pbp/cmn/it… |
| 59 | `has_pill_ident` | `boolean` | NULL | - | True |
| 60 | `has_easy_guide` | `boolean` | NULL | - | False |
| 61 | `is_bioeq` | `boolean` | NULL | - | False |
| 62 | `bioeq_notice_date` | `date` | NULL | - | - |
| 63 | `is_comp_drug` | `boolean` | NULL | - | True |
| 64 | `comp_drug_type` | `text` | NULL | - | 생동대조약 |
| 65 | `comp_notice_date` | `date` | NULL | - | 2002-11-22 |
| 66 | `consign_manufacturer` | `text` | NULL | - | Viatris Pharmaceuticals LLC, Pfizer … |
| 67 | `permit_kind_name` | `character varying(50)` | NULL | - | 허가 |
| 68 | `product_category` | `character varying(50)` | NULL | - | 완제의약품 |
| 69 | `industry_type` | `character varying(100)` | NULL | - | 의약품 및 의약외품 수입업 |
| 70 | `new_drug_class` | `character varying(100)` | NULL | - | - |
| 71 | `narcotic_kind` | `character varying(100)` | NULL | - | - |
| 72 | `is_narcotic` | `boolean` | NULL | - | False |
| 73 | `is_new_drug` | `boolean` | NULL | - | False |
| 74 | `is_imported` | `boolean` | NULL | - | True |
| 75 | `has_pn_doc` | `boolean` | NULL | - | False |
| 76 | `dur_rule_count` | `integer` | NULL | - | 2 |
| 77 | `dur_type_codes` | `text[]` | NULL | - | ['efficacy_dup', 'pregnancy'] |
| 78 | `dur_type_names` | `text[]` | NULL | - | ['임부금기', '효능군중복'] |
| 79 | `recall_count` | `integer` | NULL | - | 0 |
| 80 | `has_active_recall` | `boolean` | NULL | - | False |
| 81 | `latest_recall_date` | `date` | NULL | - | - |
| 82 | `has_renal_info` | `boolean` | NULL | - | True |
| 83 | `has_hepatic_info` | `boolean` | NULL | - | True |
| 84 | `parsed_main_ingr_count` | `integer` | NULL | - | 1 |
| 85 | `additive_count` | `integer` | NULL | - | 9 |
| 86 | `dur_combo_count` | `integer` | NULL | - | 6 |
| 87 | `disease_link_count` | `integer` | NULL | - | 16 |
| 88 | `monograph_count` | `integer` | NULL | - | 1 |
| 89 | `has_monograph` | `boolean` | NULL | - | True |
| 90 | `bundle_count` | `integer` | NULL | - | 0 |
| 91 | `patent_count` | `integer` | NULL | - | 0 |
| 92 | `reval_count` | `integer` | NULL | - | 1 |
| 93 | `safety_letter_count` | `integer` | NULL | - | 0 |
| 94 | `rank_score` | `double precision` | NULL | - | 23.0 |

### `gold.v_drug_diseases`

> **설명:** gold.v_drug_diseases
> **유형:** View · **컬럼 수:** 11 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `core.drug_disease_links`, `src.hira_disease_master`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 2 | `disease_code` | `character varying(20)` | NULL | - | E11 |
| 3 | `disease_cat3` | `character varying(3)` | NULL | - | E11 |
| 4 | `disease_kor_name` | `text` | NULL | - | 2형 당뇨병 |
| 5 | `disease_eng_name` | `text` | NULL | - | Type 2 diabetes mellitus |
| 6 | `matched_term` | `text` | NULL | - | 2형 당뇨병 |
| 7 | `match_source` | `character varying(10)` | NULL | - | PRIMARY |
| 8 | `match_score` | `smallint` | NULL | - | 65 |
| 9 | `complete_flag` | `character varying(10)` | NULL | - | N |
| 10 | `main_disease_flag` | `character varying(20)` | NULL | - | - |
| 11 | `infect_type` | `character varying(30)` | NULL | - | - |

### `gold.v_drug_dur_combo`

> **설명:** gold.v_drug_dur_combo
> **유형:** View · **컬럼 수:** 12 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `gold.mv_drug_dur_combo`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 2 | `item_name` | `text` | NULL | - | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 3 | `combo_key` | `character varying(32)` | NULL | - | f50ffa6c93200eba53dd5ee50b4db76c |
| 4 | `base_ingr_code` | `character varying(20)` | NULL | - | D000455 |
| 5 | `base_ingr_kor_name` | `text` | NULL | - | 아토르바스타틴 |
| 6 | `target_ingr_code` | `character varying(20)` | NULL | - | D001362 |
| 7 | `target_ingr_kor_name` | `text` | NULL | - | 글레카프레비르 |
| 8 | `target_ingr_eng_name` | `text` | NULL | - | Glecaprevir |
| 9 | `target_class` | `text` | NULL | - | [06290]기타의 화학요법제 |
| 10 | `prohibit_content` | `text` | NULL | - | 횡문근융해증을 비롯한 근육질환 등 중증 이상반응 |
| 11 | `remark` | `text` | NULL | - | - |
| 12 | `notice_date` | `date` | NULL | - | 2020-12-28 |

### `gold.v_drug_dur_combo_drugs`

> **설명:** gold.v_drug_dur_combo_drugs
> **유형:** View · **컬럼 수:** 17 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `gold.mv_drug_dur_combo`, `gold.mv_drug_master`, `gold.mv_dur_ingr_drugs`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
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
> **유형:** View · **컬럼 수:** 17 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `gold.v_dur_rules_all`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | NULL | - | 411409f9c67eae7449591acc606ed540 |
| 2 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 3 | `dur_type` | `text` | NULL | - | pregnancy |
| 4 | `type_name` | `text` | NULL | - | 임부금기 |
| 5 | `ingr_code` | `text` | NULL | - | D000455 |
| 6 | `ingr_name` | `text` | NULL | - | 아토르바스타틴 |
| 7 | `ingr_eng_name` | `text` | NULL | - | Atorvastatin |
| 8 | `mix_type` | `text` | NULL | - | 단일 |
| 9 | `mix_ingr` | `text` | NULL | - | - |
| 10 | `main_ingr` | `text` | NULL | - | [M215219]아토르바스타틴칼슘삼수화물 |
| 11 | `effect_group_name` | `text` | NULL | - | - |
| 12 | `series_name` | `text` | NULL | - | - |
| 13 | `prohibit_content` | `text` | NULL | - | 임부에 대한 안전성 미확립. |
| 14 | `remark` | `text` | NULL | - | - |
| 15 | `permit_date` | `date` | NULL | - | 2004-11-25 |
| 16 | `notice_date` | `date` | NULL | - | 2008-12-11 |
| 17 | `change_date` | `date` | NULL | - | 2026-03-03 |

### `gold.v_drug_easy_guide`

> **설명:** gold.v_drug_easy_guide
> **유형:** View · **컬럼 수:** 13 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `src.mfds_drug_guides`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 197900277 |
| 2 | `item_name` | `text` | NULL | - | 게보린정(수출명:돌로린정) |
| 3 | `entp_name` | `text` | NULL | - | 삼진제약(주) |
| 4 | `efficacy_text` | `text` | NULL | - | 이 약은 두통, 치통, 발치(이를 뽑음)후 동통(통증), 인후(목… |
| 5 | `usage_text` | `text` | NULL | - | 성인은 1회 1정 1일 3회까지 공복시를 피해 복용합니다. 복용간… |
| 6 | `warning_text` | `text` | NULL | - | 매일 세잔 이상 정기적 음주자가 이 약 또는 다른 해열진통제를 복… |
| 7 | `precaution_text` | `text` | NULL | - | 이 약에 과민증 또는 경험자, 다른 해열진통제(비스테로이드성 소염… |
| 8 | `interaction_text` | `text` | NULL | - | 아세트아미노펜을 포함하는 다른 제품, 바르비탈계 약물, 삼환계 항… |
| 9 | `side_effect_text` | `text` | NULL | - | 쇽 증상(호흡곤란, 온몸이 붉어짐, 혈관부기, 두드러기 등), 천… |
| 10 | `storage_text` | `text` | NULL | - | 습기와 빛을 피해 실온에서 보관하십시오. 어린이의 손이 닿지 않는… |
| 11 | `image_url` | `text` | NULL | - | https://nedrug.mfds.go.kr/pbp/cmn/it… |
| 12 | `open_date` | `date` | NULL | - | 2020-12-24 |
| 13 | `update_date` | `date` | NULL | - | 2026-10-23 |

### `gold.v_drug_ident`

> **설명:** gold.v_drug_ident
> **유형:** View · **컬럼 수:** 26 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `src.mfds_drug_idents`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 2 | `appearance` | `text` | NULL | - | 흰색의 원형 필름코팅정 |
| 3 | `image_url` | `text` | NULL | - | https://nedrug.mfds.go.kr/pbp/cmn/it… |
| 4 | `print_front` | `text` | NULL | - | ATV |
| 5 | `print_back` | `text` | NULL | - | 10 |
| 6 | `drug_shape` | `text` | NULL | - | 원형 |
| 7 | `color_front` | `text` | NULL | - | 하양 |
| 8 | `color_back` | `text` | NULL | - | - |
| 9 | `line_front` | `text` | NULL | - | - |
| 10 | `line_back` | `text` | NULL | - | - |
| 11 | `length_long` | `text` | NULL | - | 5.5 |
| 12 | `length_short` | `text` | NULL | - | 5.5 |
| 13 | `thickness` | `text` | NULL | - | 3.5 |
| 14 | `dosage_form_name` | `text` | NULL | - | 필름코팅정 |
| 15 | `class_no` | `text` | NULL | - | 02180 |
| 16 | `class_name` | `text` | NULL | - | 동맥경화용제 |
| 17 | `etc_otc_name` | `text` | NULL | - | 전문의약품 |
| 18 | `mark_front_desc` | `text` | NULL | - | - |
| 19 | `mark_back_desc` | `text` | NULL | - | - |
| 20 | `mark_front_img_url` | `text` | NULL | - | - |
| 21 | `mark_back_img_url` | `text` | NULL | - | - |
| 22 | `mark_front_code` | `text` | NULL | - | - |
| 23 | `mark_back_code` | `text` | NULL | - | - |
| 24 | `permit_date` | `date` | NULL | - | 2004-11-25 |
| 25 | `image_regist_date` | `date` | NULL | - | 2012-11-22 |
| 26 | `change_date` | `date` | NULL | - | 2026-03-03 |

### `gold.v_drug_ingredients`

> **설명:** gold.v_drug_ingredients
> **유형:** View · **컬럼 수:** 5 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `core.drug_ingredients`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 2 | `role` | `character varying(10)` | NULL | - | ADDITIVE |
| 3 | `raw_code` | `character varying(20)` | NULL | - | M040826 |
| 4 | `ingr_name` | `text` | NULL | - | 히드록시프로필셀룰로오스 |
| 5 | `display_order` | `smallint` | NULL | - | 1 |

### `gold.v_drug_main_ingrs`

> **설명:** gold.v_drug_main_ingrs
> **유형:** View · **컬럼 수:** 10 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `src.mfds_drug_main_ingrs`, `src.mfds_drugs`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `ingr_key` | `character varying(32)` | NULL | - | dc507a102d10a23277b27c92f1e8d894 |
| 2 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 3 | `total_amount_seq` | `character varying(20)` | NULL | - | 1 |
| 4 | `material_seq` | `character varying(20)` | NULL | - | 1 |
| 5 | `material_code` | `character varying(30)` | NULL | - | M215219 |
| 6 | `material_name` | `text` | NULL | - | 아토르바스타틴칼슘삼수화물 |
| 7 | `quantity` | `text` | NULL | - | 10.85 |
| 8 | `unit_name` | `character varying(50)` | NULL | - | 밀리그램 |
| 9 | `main_ingr_eng` | `text` | NULL | - | Atorvastatin Calcium Trihydrate |
| 10 | `active_content_note` | `text` | NULL | - | - |

### `gold.v_drug_master`

> **설명:** gold.v_drug_master
> **유형:** View · **컬럼 수:** 90 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `gold.mv_drug_flags`, `gold.mv_drug_master`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 2 | `item_name` | `text` | NULL | - | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 3 | `item_eng_name` | `text` | NULL | - | Lipitor Tab. 10mg |
| 4 | `entp_name` | `text` | NULL | - | 비아트리스코리아(주) |
| 5 | `entp_eng_name` | `text` | NULL | - | Viatris |
| 6 | `etc_otc_name` | `text` | NULL | - | 전문의약품 |
| 7 | `cancel_status` | `character varying(20)` | NULL | - | 정상 |
| 8 | `is_active_permit` | `boolean` | NULL | - | True |
| 9 | `permit_date` | `date` | NULL | - | 2004-11-25 |
| 10 | `cancel_date` | `date` | NULL | - | - |
| 11 | `change_date` | `date` | NULL | - | 2026-03-03 |
| 12 | `is_rare_drug` | `boolean` | NULL | - | False |
| 13 | `appearance` | `text` | NULL | - | 흰색의 원형 필름코팅정 |
| 14 | `package_unit` | `text` | NULL | - | 28정(7정/블리스터X4), 90정/병 |
| 15 | `storage_method` | `text` | NULL | - | 기밀용기, 실온보관 |
| 16 | `validity_period` | `text` | NULL | - | 제조일로부터 36 개월 |
| 17 | `main_ingr_kor` | `text` | NULL | - | [M215219]아토르바스타틴칼슘삼수화물 |
| 18 | `main_ingr_eng` | `text` | NULL | - | Atorvastatin Calcium Trihydrate |
| 19 | `main_ingr_count` | `integer` | NULL | - | 1 |
| 20 | `edi_code` | `character varying` | NULL | - | 073400340 |
| 21 | `pay_type` | `character varying(20)` | NULL | - | 급여 |
| 22 | `max_price` | `bigint` | NULL | - | 638 |
| 23 | `price_apply_date` | `date` | NULL | - | 2026-01-01 |
| 24 | `hira_spec` | `character varying(50)` | NULL | - | 1 |
| 25 | `hira_unit` | `character varying(30)` | NULL | - | 정 |
| 26 | `subst_possible_type` | `character varying(30)` | NULL | - | 생동대조 |
| 27 | `edi_count` | `integer` | NULL | - | 6 |
| 28 | `barcode_count` | `integer` | NULL | - | 8 |
| 29 | `ingr_code` | `character varying` | NULL | - | 111501ATB |
| 30 | `ingr_base_code` | `text` | NULL | - | 1115 |
| 31 | `kfdc_class_no` | `text` | NULL | - | 02180 |
| 32 | `meft_div_no` | `text` | NULL | - | 218 |
| 33 | `class_name` | `text` | NULL | - | 동맥경화용제 |
| 34 | `route` | `character varying` | NULL | - | 내복 |
| 35 | `form_name` | `text` | NULL | - | 정제,저작정 |
| 36 | `hira_ingr_summary` | `text` | NULL | - | atorvastatin calcium (as atorvastati… |
| 37 | `atc_code` | `text` | NULL | - | C10AA05 |
| 38 | `atc_lvl4` | `text` | NULL | - | C10AA |
| 39 | `atc_name` | `text` | NULL | - | atorvastatin |
| 40 | `item_image` | `text` | NULL | - | https://nedrug.mfds.go.kr/pbp/cmn/it… |
| 41 | `has_pill_ident` | `boolean` | NULL | - | True |
| 42 | `drug_shape` | `text` | NULL | - | 원형 |
| 43 | `color_front` | `text` | NULL | - | 하양 |
| 44 | `color_back` | `text` | NULL | - | - |
| 45 | `print_front` | `text` | NULL | - | ATV |
| 46 | `print_back` | `text` | NULL | - | 10 |
| 47 | `line_front` | `text` | NULL | - | - |
| 48 | `line_back` | `text` | NULL | - | - |
| 49 | `length_long` | `text` | NULL | - | 5.5 |
| 50 | `length_short` | `text` | NULL | - | 5.5 |
| 51 | `thickness` | `text` | NULL | - | 3.5 |
| 52 | `has_easy_guide` | `boolean` | NULL | - | False |
| 53 | `is_bioeq` | `boolean` | NULL | - | False |
| 54 | `is_comp_drug` | `boolean` | NULL | - | True |
| 55 | `consign_manufacturer` | `text` | NULL | - | Viatris Pharmaceuticals LLC, Pfizer … |
| 56 | `permit_kind_name` | `character varying(50)` | NULL | - | 허가 |
| 57 | `product_category` | `character varying(50)` | NULL | - | 완제의약품 |
| 58 | `industry_type` | `character varying(100)` | NULL | - | 의약품 및 의약외품 수입업 |
| 59 | `new_drug_class` | `character varying(100)` | NULL | - | - |
| 60 | `narcotic_kind` | `character varying(100)` | NULL | - | - |
| 61 | `is_narcotic` | `boolean` | NULL | - | False |
| 62 | `is_new_drug` | `boolean` | NULL | - | False |
| 63 | `is_imported` | `boolean` | NULL | - | True |
| 64 | `has_pn_doc` | `boolean` | NULL | - | False |
| 65 | `dur_rule_count` | `integer` | NULL | - | 2 |
| 66 | `dur_type_codes` | `text[]` | NULL | - | ['efficacy_dup', 'pregnancy'] |
| 67 | `dur_type_names` | `text[]` | NULL | - | ['임부금기', '효능군중복'] |
| 68 | `has_dur_pregnancy` | `boolean` | NULL | - | True |
| 69 | `has_dur_age` | `boolean` | NULL | - | False |
| 70 | `has_dur_elderly` | `boolean` | NULL | - | False |
| 71 | `has_dur_dosage` | `boolean` | NULL | - | False |
| 72 | `has_dur_duration` | `boolean` | NULL | - | False |
| 73 | `has_dur_efficacy_dup` | `boolean` | NULL | - | True |
| 74 | `has_dur_split` | `boolean` | NULL | - | False |
| 75 | `recall_count` | `integer` | NULL | - | 0 |
| 76 | `has_active_recall` | `boolean` | NULL | - | False |
| 77 | `latest_recall_date` | `date` | NULL | - | - |
| 78 | `has_renal_info` | `boolean` | NULL | - | True |
| 79 | `has_hepatic_info` | `boolean` | NULL | - | True |
| 80 | `parsed_main_ingr_count` | `integer` | NULL | - | 1 |
| 81 | `additive_count` | `integer` | NULL | - | 9 |
| 82 | `dur_combo_count` | `integer` | NULL | - | 6 |
| 83 | `disease_link_count` | `integer` | NULL | - | 16 |
| 84 | `monograph_count` | `integer` | NULL | - | 1 |
| 85 | `has_monograph` | `boolean` | NULL | - | True |
| 86 | `bundle_count` | `integer` | NULL | - | 0 |
| 87 | `patent_count` | `integer` | NULL | - | 0 |
| 88 | `reval_count` | `integer` | NULL | - | 1 |
| 89 | `safety_letter_count` | `integer` | NULL | - | 0 |
| 90 | `rank_score` | `double precision` | NULL | - | 23.0 |

### `gold.v_drug_materials`

> **설명:** gold.v_drug_materials
> **유형:** View · **컬럼 수:** 8 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `core.drug_materials`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 2 | `seq_no` | `smallint` | NULL | - | 1 |
| 3 | `total_qty` | `text` | NULL | - | 1정 (103.00 mg) 중 |
| 4 | `ingr_name` | `text` | NULL | - | 아토르바스타틴칼슘삼수화물 |
| 5 | `amount` | `character varying(100)` | NULL | - | 10.85 |
| 6 | `unit` | `character varying(100)` | NULL | - | 밀리그램 |
| 7 | `standard` | `character varying(100)` | NULL | - | EP |
| 8 | `ingr_info` | `text` | NULL | - | 아토르바스타틴으로서 10 mg |

### `gold.v_drug_monographs`

> **설명:** gold.v_drug_monographs
> **유형:** View · **컬럼 수:** 41 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `core.drug_monograph_links`, `core.ingr_monograph_summaries`, `src.ext_ingr_monographs`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 2 | `display_order` | `smallint` | NULL | - | 1 |
| 3 | `raw_ingr_norm` | `character varying(255)` | NULL | - | atorvastatin calcium trihydrate |
| 4 | `monograph_key` | `character varying(255)` | NULL | - | 48A5M73Z4Q |
| 5 | `unii` | `character varying(20)` | NULL | - | 48A5M73Z4Q |
| 6 | `rxcui` | `character varying(20)` | NULL | - | 1297766 |
| 7 | `canonical_name` | `text` | NULL | - | atorvastatin calcium trihydrate |
| 8 | `synonyms` | `jsonb` | NULL | - | ['atorvastatin calcium trihydrate', … |
| 9 | `pharm_class_epc` | `jsonb` | NULL | - | - |
| 10 | `pharm_class_moa` | `jsonb` | NULL | - | - |
| 11 | `pharm_class_cs` | `jsonb` | NULL | - | - |
| 12 | `fda_set_id` | `character varying(64)` | NULL | - | 10e766cc-c3fd-4584-a0d7-652c516e828c |
| 13 | `fda_effective_date` | `date` | NULL | - | 2026-10-08 |
| 14 | `fda_product_type` | `character varying(60)` | NULL | - | HUMAN PRESCRIPTION DRUG |
| 15 | `fda_brand_name` | `text` | NULL | - | ATORVASTATIN CALCIUM |
| 16 | `fda_generic_name` | `text` | NULL | - | ATORVASTATIN CALCIUM |
| 17 | `fda_route` | `jsonb` | NULL | - | ['ORAL'] |
| 18 | `is_single_ingredient_label` | `boolean` | NULL | - | True |
| 19 | `section_score` | `smallint` | NULL | - | 61 |
| 20 | `boxed_warning` | `text` | NULL | - | - |
| 21 | `description` | `text` | NULL | - | 11 DESCRIPTION Atorvastatin calcium … |
| 22 | `indications_and_usage` | `text` | NULL | - | 1 INDICATIONS AND USAGE Atorvastatin… |
| 23 | `dosage_and_administration` | `text` | NULL | - | 2 DOSAGE AND ADMINISTRATION Take ora… |
| 24 | `contraindications` | `text` | NULL | - | 4 CONTRAINDICATIONS Acute liver fail… |
| 25 | `warnings_and_cautions` | `text` | NULL | - | 5 WARNINGS AND PRECAUTIONS Myopathy … |
| 26 | `adverse_reactions` | `text` | NULL | - | 6 ADVERSE REACTIONS The following im… |
| 27 | `drug_interactions` | `text` | NULL | - | 7 DRUG INTERACTIONS See full prescri… |
| 28 | `use_in_specific_populations` | `text` | NULL | - | 8 USE IN SPECIFIC POPULATIONS Pregna… |
| 29 | `pregnancy` | `text` | NULL | - | 8.1 Pregnancy Risk Summary Discontin… |
| 30 | `pediatric_use` | `text` | NULL | - | 8.4 Pediatric Use The safety and eff… |
| 31 | `geriatric_use` | `text` | NULL | - | 8.5 Geriatric Use Of the total numbe… |
| 32 | `overdosage` | `text` | NULL | - | 10 OVERDOSAGE No specific antidotes … |
| 33 | `clinical_pharmacology` | `text` | NULL | - | 12 CLINICAL PHARMACOLOGY 12.1 Mechan… |
| 34 | `mechanism_of_action` | `text` | NULL | - | 12.1 Mechanism of Action Atorvastati… |
| 35 | `pharmacodynamics` | `text` | NULL | - | 12.2 Pharmacodynamics Atorvastatin c… |
| 36 | `pharmacokinetics` | `text` | NULL | - | 12.3 Pharmacokinetics Absorption Ato… |
| 37 | `nonclinical_toxicology` | `text` | NULL | - | 13 NONCLINICAL TOXICOLOGY 13.1 Carci… |
| 38 | `clinical_studies` | `text` | NULL | - | 14 CLINICAL STUDIES Prevention of Ca… |
| 39 | `recent_major_changes` | `text` | NULL | - | - |
| 40 | `summary_kor` | `jsonb` | NULL | - | - |
| 41 | `summary_model_name` | `character varying(64)` | NULL | - | - |

### `gold.v_drug_organ_dosing`

> **설명:** gold.v_drug_organ_dosing
> **유형:** View · **컬럼 수:** 9 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `core.drug_sections`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 2 | `doc_type` | `character varying(10)` | NULL | - | NB |
| 3 | `section_seq` | `smallint` | NULL | - | 3 |
| 4 | `section_code` | `character varying(30)` | NULL | - | CAUTION |
| 5 | `section_title` | `text` | NULL | - | 다음 환자에는 신중히 투여할 것. |
| 6 | `has_renal_info` | `boolean` | NULL | - | True |
| 7 | `renal_snippet` | `text` | NULL | - | (1) 신기능 손상 또는 신장애 병력이 있는 환자 |
| 8 | `has_hepatic_info` | `boolean` | NULL | - | True |
| 9 | `hepatic_snippet` | `text` | NULL | - | 1) 알코올 중독자 또는 간질환의 병력이 있는 환자(‘ 4. 이상… |

### `gold.v_drug_patents`

> **설명:** [서빙 뷰] 품목별 식약처 등재특허 · 국내 특허현황 및 존속만료일 통합
> **유형:** View · **컬럼 수:** 12 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `src.mfds_drug_domestic_patents`, `src.mfds_drug_patents`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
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
> **유형:** View · **컬럼 수:** 15 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `src.hira_dgamt`, `src.hira_std_code_master`, `src.mfds_drugs`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 2 | `edi_code` | `character varying(9)` | NULL | - | 648900250 |
| 3 | `apply_start_date` | `date` | NULL | - | 2023-07-01 |
| 4 | `pay_type` | `character varying(20)` | NULL | - | 삭제 |
| 5 | `max_price` | `bigint` | NULL | - | - |
| 6 | `spec` | `character varying(50)` | NULL | - | 1 |
| 7 | `unit` | `character varying(30)` | NULL | - | 정 |
| 8 | `etc_otc` | `character varying(20)` | NULL | - | 전문 |
| 9 | `subst_possible_type` | `character varying(30)` | NULL | - | 생동대조 |
| 10 | `prev_edi_code` | `character varying(20)` | NULL | - | 648900250 |
| 11 | `next_edi_code` | `character varying(20)` | NULL | - | 073400340 |
| 12 | `hira_item_name` | `text` | NULL | - | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물)_(10.85mg/1… |
| 13 | `sell_expect_date` | `date` | NULL | - | - |
| 14 | `low_price_ess_type` | `character varying(30)` | NULL | - | - |
| 15 | `low_price_ess_add_price` | `bigint` | NULL | - | - |

### `gold.v_drug_recalls`

> **설명:** gold.v_drug_recalls
> **유형:** View · **컬럼 수:** 13 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `src.mfds_drug_recalls`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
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

> **설명:** [서빙 뷰] 품목별 식약처 의약품 재평가(문헌·생동·임상) 결과 이력
> **유형:** View · **컬럼 수:** 9 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `src.mfds_drug_revaluations`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `reval_key` | `character varying(32)` | NULL | - | 6b3bbd639f333645facb54ca9c78dc54 |
| 2 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 3 | `reeval_year` | `smallint` | NULL | - | 2011 |
| 4 | `reeval_type` | `character varying(100)` | NULL | - | 문헌재평가 |
| 5 | `result_date` | `date` | NULL | - | - |
| 6 | `class_name` | `text` | NULL | - | 동맥경화용제 |
| 7 | `item_name` | `text` | NULL | - | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 8 | `entp_name` | `text` | NULL | - | 비아트리스코리아(주) |
| 9 | `permit_date` | `date` | NULL | - | 2004-11-25 |

### `gold.v_drug_safety_letters`

> **설명:** [서빙 뷰] 품목별 연관 식약처 의약품 안전성 서한·속보
> **유형:** View · **컬럼 수:** 13 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `core.drug_safety_letter_links`, `src.mfds_safety_letters`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 197900277 |
| 2 | `matched_term` | `text` | NULL | - | 아세트아미노펜 |
| 3 | `match_type` | `character varying(20)` | NULL | - | INGREDIENT |
| 4 | `letter_no` | `character varying(30)` | NULL | - | 246 |
| 5 | `title` | `text` | NULL | - | 아세아미노펜 함유 서방형 제제 관련 안전성 서한 배포 알림 |
| 6 | `notice_no` | `character varying(60)` | NULL | - | 1000000246 |
| 7 | `div_name` | `character varying(50)` | NULL | - | 안전성서한 |
| 8 | `notice_date` | `date` | NULL | - | 2018-03-13 |
| 9 | `summary` | `text` | NULL | - | 해열 및 진통에 사용되는 아세트아미노펜 함유 서방형 제제에 대하여… |
| 10 | `content` | `text` | NULL | - | EC는 아세트아미노펜 함유 서방형 제제는 일반제제와 달리 약물 방… |
| 11 | `action_detail` | `text` | NULL | - | 식약처는 해당 의약품에 대한 유럽 외의 국외 사용현황, 향후 조치… |
| 12 | `dept_name` | `character varying(100)` | NULL | - | 의약품안전국 의약품안전평가과 |
| 13 | `attach_file_url` | `text` | NULL | - | https://nedrug.mfds.go.kr/cmn/edms/d… |

### `gold.v_drug_sections`

> **설명:** gold.v_drug_sections
> **유형:** View · **컬럼 수:** 10 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `core.drug_sections`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 2 | `doc_type` | `character varying(10)` | NULL | - | NB |
| 3 | `section_seq` | `smallint` | NULL | - | 3 |
| 4 | `section_code` | `character varying(30)` | NULL | - | CAUTION |
| 5 | `section_group` | `character varying(10)` | NULL | - | DETAIL |
| 6 | `section_title` | `text` | NULL | - | 다음 환자에는 신중히 투여할 것. |
| 7 | `content` | `text` | NULL | - | 1) 알코올 중독자 또는 간질환의 병력이 있는 환자(‘ 4. 이상… |
| 8 | `content_html` | `text` | NULL | - | - |
| 9 | `has_renal_info` | `boolean` | NULL | - | True |
| 10 | `has_hepatic_info` | `boolean` | NULL | - | True |

### `gold.v_dur_combo_bidirectional`

> **설명:** gold.v_dur_combo_bidirectional
> **유형:** View · **컬럼 수:** 18 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `src.mfds_dur_ingr_combo`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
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
> **유형:** View · **컬럼 수:** 17 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `src.mfds_dur_age`, `src.mfds_dur_dosage`, `src.mfds_dur_duration`, `src.mfds_dur_efficacy_dup`, `src.mfds_dur_elderly`, `src.mfds_dur_pregnancy`, `src.mfds_dur_split`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | NULL | - | 411409f9c67eae7449591acc606ed540 |
| 2 | `dur_type` | `text` | NULL | - | pregnancy |
| 3 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 4 | `type_name` | `text` | NULL | - | 임부금기 |
| 5 | `ingr_code` | `text` | NULL | - | D000455 |
| 6 | `ingr_name` | `text` | NULL | - | 아토르바스타틴 |
| 7 | `ingr_eng_name` | `text` | NULL | - | Atorvastatin |
| 8 | `mix_type` | `text` | NULL | - | 단일 |
| 9 | `mix_ingr` | `text` | NULL | - | - |
| 10 | `main_ingr` | `text` | NULL | - | [M215219]아토르바스타틴칼슘삼수화물 |
| 11 | `effect_group_name` | `text` | NULL | - | - |
| 12 | `series_name` | `text` | NULL | - | - |
| 13 | `prohibit_content` | `text` | NULL | - | 임부에 대한 안전성 미확립. |
| 14 | `remark` | `text` | NULL | - | - |
| 15 | `permit_date` | `date` | NULL | - | 2004-11-25 |
| 16 | `notice_date` | `date` | NULL | - | 2008-12-11 |
| 17 | `change_date` | `date` | NULL | - | 2026-03-03 |

### `gold.v_hira_dgamt_latest`

> **설명:** gold.v_hira_dgamt_latest
> **유형:** View · **컬럼 수:** 19 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `src.hira_dgamt`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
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

> **설명:** [보조 뷰] 심평원 약가마스터 의약품표준코드(kd_barcode) 활성 스냅샷
> **유형:** View · **컬럼 수:** 21 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `src.hira_std_code_master`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `kd_barcode` | `character varying(13)` | NULL | - | 8800734003405 |
| 2 | `rep_kd_barcode` | `character varying(13)` | NULL | - | 8800734003405 |
| 3 | `edi_code` | `character varying(9)` | NULL | - | 073400340 |
| 4 | `revised_edi_code` | `character varying(20)` | NULL | - | 073400340 |
| 5 | `item_seq` | `character varying(20)` | NULL | - | 200410090 |
| 6 | `std_name` | `text` | NULL | - | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 7 | `entp_name` | `text` | NULL | - | 비아트리스코리아(주) |
| 8 | `drug_spec` | `text` | NULL | - | 10밀리그램 |
| 9 | `pack_total_qty` | `integer` | NULL | - | 0 |
| 10 | `form_name` | `character varying(100)` | NULL | - | - |
| 11 | `pack_form` | `text` | NULL | - | - |
| 12 | `etc_otc_name` | `character varying(30)` | NULL | - | 전문의약품 |
| 13 | `special_mgmt_type` | `character varying(60)` | NULL | - | 해당사항없음 |
| 14 | `is_safety_otc` | `boolean` | NULL | - | False |
| 15 | `is_special_drug` | `boolean` | NULL | - | False |
| 16 | `ingr_code` | `character varying(20)` | NULL | - | 111501ATB |
| 17 | `atc_code` | `character varying(20)` | NULL | - | C10AA05 |
| 18 | `permit_date` | `date` | NULL | - | 2004-11-25 |
| 19 | `cancel_date` | `date` | NULL | - | - |
| 20 | `transfer_start_date` | `date` | NULL | - | 2022-03-31 |
| 21 | `transfer_end_date` | `date` | NULL | - | 9999-12-31 |

### `gold.v_safety_letters`

> **설명:** [서빙 뷰] 식약처 의약품 안전성 서한·속보 전체 목록
> **유형:** View · **컬럼 수:** 12 · **적재 건수:** - · **용량:** - · **PK:** -
> **의존 원천 (`pg_depend`):** `src.mfds_safety_letters`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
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
