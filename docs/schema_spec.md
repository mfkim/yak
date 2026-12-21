# yak 전체 데이터베이스 테이블 명세서

> **생성 기준:** 2026-12-21 12:06:48 KST · PostgreSQL 18 실DB 카탈로그(`pg_catalog` · `pg_depend`) 자동 추출
> **구성:** `ops` (2) · `src` (32) · `core` (8) · `gold` (보조 4 + 마트 5 + 서빙 27 = 36) — **총 78개 오브젝트 (물리 테이블 42 + 마트 5 + 뷰 31)**
> **원천 원칙:** 수동 CSV·웹 크롤링·제3자 독점 라이선스 배제 — **정식 공공 REST API 무인 파이프라인**

---

## 1. 전체 오브젝트 인덱스 (78개)

| 스키마 | 오브젝트명 | 유형 | 컬럼 수 | 적재 건수 | 용량 | 역할 요약 |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `ops` | `etl_run_logs` | Table | 18 | 195 | 144 kB | ETL 수집·증분 워터마크·변경 건수·WAP 품질 검증 실행 이력 로그 |
| `ops` | `etl_watermarks` | Table | 7 | 35 | 40 kB | 소스별 증분 기준일(워터마크) 및 WAP 건수 급감 판정용 직전 성공 기준 테이블 |
| `src` | `ext_ingr_global_map` | Table | 16 | 3,872 | 1328 kB | 국내 영문 성분 토큰 ↔ 미국 NIH RxNorm / FDA UNII 정규화 매핑 브릿지 |
| `src` | `ext_ingr_monographs` | Table | 42 | 1,249 | 33 MB | 미국 FDA OpenFDA Drug Label (SPL) 단일 주성분 임상약리 모노그래프 원천 |
| `src` | `hira_atc_master` | Table | 16 | 21,967 | 7776 kB | 심평원 의약품 주성분별 ATC 코드 매핑 (odcloud 15118958) |
| `src` | `hira_dgamt` | Table | 24 | 94,433 | 30 MB | 심평원 약가기준정보 마스터 (15054445/getDgamtList, SCD Type 2 이력) |
| `src` | `hira_disease_master` | Table | 19 | 44,846 | 34 MB | 심평원 KCD 상병마스터 (odcloud 15067467, 동일 상병코드 동의어 병합) |
| `src` | `hira_ingr_master` | Table | 17 | 60,901 | 19 MB | 심평원 의약품 성분·약효 마스터 (15021027/getMajorCmpnNmCdList) |
| `src` | `hira_std_code_master` | Table | 30 | 312,086 | 128 MB | 심평원 약가마스터 의약품표준코드 REST API 원천 마스터 (식약처 item_seq ↔ 심평원 edi_code 공식 브리지) |
| `src` | `hira_supply_report_targets` | Table | 13 | 3,194 | 1240 kB | 심평원 생산·수입·공급중단 보고대상 의약품 지정 목록(공고연도·대표코드·품목기준코드) |
| `src` | `mfds_admin_dispositions` | Table | 16 | 514 | 648 kB | 식약처 의약품 등 행정처분 정보(위반법령·처분내용·처분확정일·공개종료일) |
| `src` | `mfds_drug_bioeq` | Table | 13 | 12,053 | 4192 kB | 식약처 생물학적동등성인정품목 (15058447/getMdcBioEqList01) |
| `src` | `mfds_drug_bundles` | Table | 24 | 16,280 | 11 MB | 식약처 묶음의약품(위수탁·공동생동 동일 제조소 대표품목 ↔ 위탁품목 매핑) |
| `src` | `mfds_drug_comp` | Table | 13 | 3,345 | 1176 kB | 식약처 대조약조회 마스터 (15058806/getMdcCompDrugList04) |
| `src` | `mfds_drug_domestic_patents` | Table | 15 | 6,045 | 2944 kB | 식약처 의약품 국내 특허현황(특허등록번호·특허등록일·특허권자) |
| `src` | `mfds_drug_guides` | Table | 19 | 4,740 | 12 MB | 식약처 의약품개요정보 e약은요 (15075057/getDrbEasyDrugList) |
| `src` | `mfds_drug_idents` | Table | 38 | 25,538 | 15 MB | 식약처 의약품 낱알식별 정보 (15057639/getMdcinGrnIdntfcInfoList03) |
| `src` | `mfds_drug_main_ingrs` | Table | 19 | 125,278 | 58 MB | 식약처 의약품 제품 주성분 상세 1:N (15095677/getDrugPrdtMcpnDtlInq08) |
| `src` | `mfds_drug_patents` | Table | 18 | 188,972 | 83 MB | 식약처 의약품 특허정보(특허번호·구분·발명명칭·특허권자·존속만료일) |
| `src` | `mfds_drug_prmsn_list` | Table | 26 | 42,704 | 22 MB | 식약처 의약품 제품 허가 목록 (15095677/getDrugPrdtPrmsnInq08) |
| `src` | `mfds_drug_recalls` | Table | 21 | 970 | 720 kB | 식약처 의약품 회수·판매중지 명령 (MdcinRtrvlSleStpgeInfoService05) |
| `src` | `mfds_drug_revaluations` | Table | 17 | 55,852 | 21 MB | 식약처 의약품 재평가 정보(문헌·생동·임상 재평가 연도 및 결과 공고일) |
| `src` | `mfds_drugs` | Table | 49 | 42,704 | 572 MB | 식약처 의약품 제품 허가정보 상세 (15095677/getDrugPrdtPrmsnDtlInq08) |
| `src` | `mfds_dur_age` | Table | 27 | 2,899 | 2264 kB | 식약처 DUR 특정연령대금기 (15059486/getSpcifyAgrdeTabooInfoList03) |
| `src` | `mfds_dur_dosage` | Table | 27 | 6,436 | 4400 kB | 식약처 DUR 용량주의 (15059486/getCpctyAtentInfoList03) |
| `src` | `mfds_dur_duration` | Table | 27 | 461 | 616 kB | 식약처 DUR 투여기간주의 (15059486/getMdctnPdAtentInfoList03) |
| `src` | `mfds_dur_efficacy_dup` | Table | 34 | 7,099 | 5968 kB | 식약처 DUR 효능군중복주의 (15059486/getEfcyDplctInfoList03) |
| `src` | `mfds_dur_elderly` | Table | 27 | 2,299 | 1568 kB | 식약처 DUR 노인주의 (15059486/getOdsnAtentInfoList03) |
| `src` | `mfds_dur_ingr_combo` | Table | 25 | 2,188 | 1768 kB | 식약처 DUR 성분 병용금기 (15056780/getUsjntTabooInfoList02) |
| `src` | `mfds_dur_ingr_rules` | Table | 27 | 3,149 | 2800 kB | 식약처 DUR 성분정보 6종(임부등급·1일최대용량·최대투여기간·연령기준·노인·효능군중복) 정형 규칙 |
| `src` | `mfds_dur_pregnancy` | Table | 27 | 22,242 | 18 MB | 식약처 DUR 임부금기 (15059486/getPwnmTabooInfoList03) |
| `src` | `mfds_dur_split` | Table | 22 | 2,194 | 1360 kB | 식약처 DUR 서방정분할주의 (15059486/getSeobangjeongPartitnAtentInfoList03) |
| `src` | `mfds_safety_letters` | Table | 17 | 322 | 576 kB | 식약처 의약품 안전성 서한·속보 원문 및 첨부파일 URL |
| `src` | `mfds_supply_shortages` | Table | 13 | 722 | 432 kB | 식약처 의약품 공급부족 보고 정보(품목기준코드·보고일자·표준코드 목록) |
| `core` | `drug_admin_disposition_links` | Table | 6 | 101 | 48 kB | 국내 허가 의약품(item_seq) ↔ 식약처 행정처분(adm_disps_seq) 다중 품목코드 분해 브리지 |
| `core` | `drug_disease_links` | Table | 8 | 167,645 | 36 MB | 식약처 허가 효능·효과 텍스트 기반 연관 KCD 상병코드 매핑 테이블 |
| `core` | `drug_ingredients` | Table | 8 | 391,397 | 123 MB | 식약처 허가 주성분·첨가제 및 원료코드(Mxxxxxx) 분리 파생 테이블 |
| `core` | `drug_materials` | Table | 11 | 94,007 | 23 MB | 식약처 원료약품 및 분량 원문(material_raw) 정형 파생 테이블 |
| `core` | `drug_monograph_links` | Table | 7 | 46,908 | 11 MB | 국내 품목(item_seq)과 OpenFDA 성분 모노그래프(src.ext_ingr_monographs) N:M 브릿지 |
| `core` | `drug_safety_letter_links` | Table | 7 | 20,682 | 4040 kB | 국내 품목(item_seq) ↔ 식약처 안전성 서한(letter_no) 제품명·주성분 매핑 브리지 |
| `core` | `drug_sections` | Table | 15 | 484,744 | 971 MB | 식약처 허가 원문(EE/UD/NB/PN) 섹션 구조화 및 신·간장애 스니펫 파생 테이블 |
| `core` | `ingr_monograph_summaries` | Table | 6 | 0 | 16 kB | OpenFDA 성분 모노그래프 국문 구조화 요약 저장 테이블 (src 원천 계층과 분리) |
| `gold` | `mv_drug_code_packages` | MATVIEW | 20 | 312,086 | 81 MB | [마트] 포장 단위 표준바코드(KD)·보험코드(EDI)·약가 결합 마트 |
| `gold` | `mv_drug_dur_combo` | MATVIEW | 12 | 90,808 | 35 MB | [마트] 품목 기준 병용금기 성분 쌍 (양방향 전개·remark 우선) |
| `gold` | `mv_drug_flags` | MATVIEW | 24 | 42,653 | 8472 kB | [마트] 품목별 1:N 하위 보유 건수·임상 플래그·주의 첨가제 8종 사전 집계 (팬아웃 차단) |
| `gold` | `mv_drug_master` | MATVIEW | 79 | 42,653 | 74 MB | [마트] 품목 통합 마스터 (허가·업체·자료보호·주성분·약가·ATC·제형·대표이미지·DUR 요약) |
| `gold` | `mv_dur_ingr_drugs` | MATVIEW | 2 | 17,141 | 2304 kB | [마트] DUR 성분코드별 정상 품목 역매핑 (다제 DUR·병용 품목용) |
| `gold` | `v_admin_dispositions` | VIEW | 14 | - | - | [서빙 뷰] 식약처 의약품 행정처분 전체 목록 및 연결 의약품 요약 |
| `gold` | `v_disease_master` | VIEW | 13 | - | - | [보조 뷰] 심평원 KCD 상병마스터 활성 사전 뷰 (하위 세부코드 계층 조회용) |
| `gold` | `v_drug_admin_dispositions` | VIEW | 13 | - | - | [서빙 뷰] 품목별 연관 식약처 의약품 행정처분 이력 |
| `gold` | `v_drug_alternatives` | VIEW | 26 | - | - | [서빙 뷰] 동일성분·동일약효 대체가능 의약품 및 안심 대체조제·주의 첨가제 결합 뷰 |
| `gold` | `v_drug_bundles` | VIEW | 20 | - | - | [서빙 뷰] 묶음의약품(위수탁·동일 제조소 대표 및 쌍둥이약 클러스터) 뷰 |
| `gold` | `v_drug_code_packages` | VIEW | 20 | - | - | [서빙 뷰] 포장별 표준바코드(KD)·보험코드(EDI)·급여·약가 뷰 |
| `gold` | `v_drug_detail` | VIEW | 102 | - | - | [서빙 뷰] 품목 단건 상세 히어로·허가·변경이력·대조약·생동성 통합 뷰 |
| `gold` | `v_drug_diseases` | VIEW | 11 | - | - | [서빙 뷰] 품목 연관 KCD-8 상병코드 매핑 뷰 |
| `gold` | `v_drug_dur_combo` | VIEW | 12 | - | - | [서빙 뷰] 품목 병용금기 성분 조합 및 조건부 비고(remark) 뷰 |
| `gold` | `v_drug_dur_combo_drugs` | VIEW | 21 | - | - | [서빙 뷰] 병용금기 상대 성분의 실제 국내 유통 의약품 역매핑 뷰 |
| `gold` | `v_drug_dur_details` | VIEW | 22 | - | - | [서빙 뷰] 품목 DUR 7대 규칙 + 성분 정량 기준 결합 뷰 |
| `gold` | `v_drug_easy_guide` | VIEW | 13 | - | - | [서빙 뷰] 환자용 쉬운 복약안내 e약은요 전용 뷰 |
| `gold` | `v_drug_ident` | VIEW | 26 | - | - | [서빙 뷰] 식약처 의약품 낱알식별 상세 정보 뷰 |
| `gold` | `v_drug_ingredients` | VIEW | 5 | - | - | [서빙 뷰] 파싱 주성분·첨가제 및 원료코드(Mxxxxxx) 목록 뷰 |
| `gold` | `v_drug_main_ingrs` | VIEW | 10 | - | - | [서빙 뷰] 식약처 공식 주성분 1:N 상세 목록 뷰 |
| `gold` | `v_drug_master` | VIEW | 102 | - | - | [서빙 뷰] 검색·목록·집계·역조회 통합 마스터 (mv_drug_master + mv_drug_flags) |
| `gold` | `v_drug_materials` | VIEW | 8 | - | - | [서빙 뷰] 식약처 원료약품 및 분량 정형 파생 뷰 |
| `gold` | `v_drug_monographs` | VIEW | 41 | - | - | [서빙 뷰] 해외 FDA OpenFDA 19섹션 모노그래프 + 국문 요약 결합 뷰 |
| `gold` | `v_drug_organ_dosing` | VIEW | 9 | - | - | [서빙 뷰] 신장애·간장애 투여 주의 발췌 문단 뷰 |
| `gold` | `v_drug_patents` | VIEW | 12 | - | - | [서빙 뷰] 식약처 등재특허·국내 특허현황 및 존속만료일 통합 뷰 |
| `gold` | `v_drug_price_history` | VIEW | 16 | - | - | [서빙 뷰] 보험코드별 약가·급여 SCD Type 2 이력 및 구코드 전환 뷰 (인덱스 푸시다운) |
| `gold` | `v_drug_recalls` | VIEW | 13 | - | - | [서빙 뷰] 품목별 위해의약품 회수·판매중지 이력 뷰 |
| `gold` | `v_drug_revaluations` | VIEW | 9 | - | - | [서빙 뷰] 식약처 의약품 재평가(문헌·생동·임상) 결과 이력 뷰 |
| `gold` | `v_drug_safety_letters` | VIEW | 13 | - | - | [서빙 뷰] 품목 연관 식약처 의약품 안전성 서한·속보 뷰 |
| `gold` | `v_drug_sections` | VIEW | 10 | - | - | [서빙 뷰] 식약처 허가 원문(EE/UD/NB/PN) 구조화 문단 뷰 |
| `gold` | `v_drug_supply_shortages` | VIEW | 14 | - | - | [서빙 뷰] 식약처 의약품 공급부족 보고 이력 및 최근 1년 내 보고 여부 |
| `gold` | `v_dur_combo_bidirectional` | VIEW | 18 | - | - | [보조 뷰] DUR 성분 병용금기(정상) 양방향 전개 + 정방향 우선 중복 제거 |
| `gold` | `v_dur_rules_all` | VIEW | 18 | - | - | [보조 뷰] 식약처 품목 DUR 7종 원천 테이블 통합 뷰 |
| `gold` | `v_hira_dgamt_latest` | VIEW | 19 | - | - | [보조 뷰] 심평원 보험코드(edi_code)별 최신 약가·급여 스냅샷 |
| `gold` | `v_hira_std_latest_codes` | VIEW | 21 | - | - | [보조 뷰] 심평원 약가마스터 의약품표준코드(kd_barcode) 활성 스냅샷 |
| `gold` | `v_safety_letters` | VIEW | 12 | - | - | [서빙 뷰] 식약처 의약품 안전성 서한·속보 전체 목록 뷰 |

---

## `ops` 스키마 상세 (2개)

### `ops.etl_run_logs` (Table · 195건 · 144 kB)

- **역할:** ETL 수집·증분 워터마크·변경 건수·WAP 품질 검증 실행 이력 로그
- **제약조건:** `ck_etl_logs_counts` (CHECK (((rows_fetched >= 0) AND (rows_inserted >= 0) AND (rows_updated >= 0) AND (rows_unchanged >= 0) AND (rows_deleted >= 0) AND ((api_total_count IS NULL) OR (api_total_count >= 0)) AND ((duration_sec IS NULL) OR (duration_sec >= (0)::numeric))))) · `ck_etl_logs_mode` (CHECK (((run_mode)::text = ANY (ARRAY[('full'::character varying)::text, ('daily'::character varying)::text, ('weekly'::character varying)::text, ('monthly'::character varying)::text, ('external'::character varying)::text, ('replay'::character varying)::text])))) · `ck_etl_logs_running` (CHECK ((((status)::text = 'RUNNING'::text) = (finished_at IS NULL)))) · `ck_etl_logs_schema` (CHECK (((schema_name)::text = ANY (ARRAY[('ops'::character varying)::text, ('src'::character varying)::text, ('core'::character varying)::text, ('gold'::character varying)::text])))) · `ck_etl_logs_status` (CHECK (((status)::text = ANY (ARRAY[('RUNNING'::character varying)::text, ('SUCCESS'::character varying)::text, ('FAILED'::character varying)::text, ('ROLLED_BACK'::character varying)::text])))) · `ck_etl_logs_time` (CHECK (((finished_at IS NULL) OR (finished_at >= started_at)))) · `etl_run_logs_rows_deleted_not_null` (NOT NULL rows_deleted) · `etl_run_logs_rows_fetched_not_null` (NOT NULL rows_fetched) · `etl_run_logs_rows_inserted_not_null` (NOT NULL rows_inserted) · `etl_run_logs_rows_unchanged_not_null` (NOT NULL rows_unchanged) · `etl_run_logs_rows_updated_not_null` (NOT NULL rows_updated) · `etl_run_logs_run_id_not_null` (NOT NULL run_id) · `etl_run_logs_run_mode_not_null` (NOT NULL run_mode) · `etl_run_logs_schema_name_not_null` (NOT NULL schema_name) · `etl_run_logs_source_name_not_null` (NOT NULL source_name) · `etl_run_logs_started_at_not_null` (NOT NULL started_at) · `etl_run_logs_status_not_null` (NOT NULL status) · `etl_run_logs_pkey` (PRIMARY KEY (run_id))
- **인덱스:** `etl_run_logs_pkey`, `idx_etl_run_logs_last_success`, `idx_etl_run_logs_source_started`, `idx_etl_run_logs_started`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `run_id` | `bigint` | NOT NULL | - | - |
| 2 | `schema_name` | `character varying(32)` | NOT NULL | 'src'::character varying | - |
| 3 | `source_name` | `character varying(64)` | NOT NULL | - | - |
| 4 | `run_mode` | `character varying(20)` | NOT NULL | 'full'::character varying | - |
| 5 | `started_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 6 | `finished_at` | `timestamp with time zone` | NULL | - | - |
| 7 | `duration_sec` | `numeric(10,2)` | NULL | - | - |
| 8 | `watermark_from` | `character varying(32)` | NULL | - | - |
| 9 | `watermark_to` | `character varying(32)` | NULL | - | - |
| 10 | `api_total_count` | `integer` | NULL | - | - |
| 11 | `rows_fetched` | `integer` | NOT NULL | 0 | - |
| 12 | `rows_inserted` | `integer` | NOT NULL | 0 | - |
| 13 | `rows_updated` | `integer` | NOT NULL | 0 | - |
| 14 | `rows_unchanged` | `integer` | NOT NULL | 0 | - |
| 15 | `rows_deleted` | `integer` | NOT NULL | 0 | - |
| 16 | `bronze_path` | `text` | NULL | - | - |
| 17 | `status` | `character varying(20)` | NOT NULL | 'RUNNING'::character varying | - |
| 18 | `error_message` | `text` | NULL | - | - |

### `ops.etl_watermarks` (Table · 35건 · 40 kB)

- **역할:** 소스별 증분 기준일(워터마크) 및 WAP 건수 급감 판정용 직전 성공 기준 테이블
- **제약조건:** `ck_etl_wm_api_total` (CHECK (((last_api_total IS NULL) OR (last_api_total >= 0)))) · `ck_etl_wm_schema` (CHECK (((schema_name)::text = ANY (ARRAY[('ops'::character varying)::text, ('src'::character varying)::text, ('core'::character varying)::text, ('gold'::character varying)::text])))) · `etl_watermarks_last_run_id_fkey` (FOREIGN KEY (last_run_id) REFERENCES ops.etl_run_logs(run_id) ON DELETE SET NULL) · `etl_watermarks_schema_name_not_null` (NOT NULL schema_name) · `etl_watermarks_source_name_not_null` (NOT NULL source_name) · `etl_watermarks_updated_at_not_null` (NOT NULL updated_at) · `etl_watermarks_pkey` (PRIMARY KEY (source_name))
- **인덱스:** `etl_watermarks_pkey`, `idx_etl_watermarks_last_run_id`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `source_name` | `character varying(64)` | NOT NULL | - | - |
| 2 | `schema_name` | `character varying(32)` | NOT NULL | 'src'::character varying | - |
| 3 | `last_watermark` | `character varying(32)` | NULL | - | - |
| 4 | `last_run_id` | `bigint` | NULL | - | - |
| 5 | `last_api_total` | `integer` | NULL | - | - |
| 6 | `last_success_at` | `timestamp with time zone` | NULL | - | - |
| 7 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |


---

## `src` 스키마 상세 (32개)

### `src.ext_ingr_global_map` (Table · 3,872건 · 1328 kB)

- **역할:** 국내 영문 성분 토큰 ↔ 미국 NIH RxNorm / FDA UNII 정규화 매핑 브릿지
- **제약조건:** `ck_ext_ingr_global_map_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_ext_ingr_global_map_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `ck_ext_map_drug_count` (CHECK ((drug_count >= 0))) · `ck_ext_map_method` (CHECK (((match_method IS NULL) OR ((match_method)::text = ANY (ARRAY[('RXNORM_IN'::character varying)::text, ('RXNORM_EXACT'::character varying)::text, ('SALT_STRIPPED'::character varying)::text, ('DIRECT'::character varying)::text]))))) · `ck_ext_map_status` (CHECK (((status)::text = ANY (ARRAY[('PENDING'::character varying)::text, ('MATCHED'::character varying)::text, ('NO_FDA_LABEL'::character varying)::text, ('NOT_FOUND'::character varying)::text, ('ERROR'::character varying)::text])))) · `ext_ingr_global_map_drug_count_not_null` (NOT NULL drug_count) · `ext_ingr_global_map_first_seen_at_not_null` (NOT NULL first_seen_at) · `ext_ingr_global_map_is_deleted_not_null` (NOT NULL is_deleted) · `ext_ingr_global_map_raw_ingr_norm_not_null` (NOT NULL raw_ingr_norm) · `ext_ingr_global_map_raw_ingr_sample_not_null` (NOT NULL raw_ingr_sample) · `ext_ingr_global_map_row_hash_not_null` (NOT NULL row_hash) · `ext_ingr_global_map_status_not_null` (NOT NULL status) · `ext_ingr_global_map_updated_at_not_null` (NOT NULL updated_at) · `ext_ingr_global_map_pkey` (PRIMARY KEY (raw_ingr_norm))
- **인덱스:** `ext_ingr_global_map_pkey`, `idx_ext_map_mono_key`, `idx_ext_map_status`, `idx_ext_map_unii`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `raw_ingr_norm` | `character varying(255)` | NOT NULL | - | 소문자·공백 정규화 원문 영문 성분 토큰 |
| 2 | `raw_ingr_sample` | `text` | NOT NULL | - | - |
| 3 | `drug_count` | `integer` | NOT NULL | 0 | - |
| 4 | `base_name_clean` | `text` | NULL | - | - |
| 5 | `rxcui` | `character varying(20)` | NULL | - | - |
| 6 | `rx_ingr_name` | `text` | NULL | - | - |
| 7 | `unii` | `character varying(20)` | NULL | - | - |
| 8 | `monograph_key` | `character varying(255)` | NULL | - | - |
| 9 | `match_method` | `character varying(30)` | NULL | - | RXNORM_IN \| RXNORM_EXACT \| SALT_STRIPPED \| DIRECT |
| 10 | `status` | `character varying(20)` | NOT NULL | 'PENDING'::character varying | PENDING \| MATCHED \| NO_FDA_LABEL \| NOT_FOUND \| ERROR |
| 11 | `error_message` | `text` | NULL | - | - |
| 12 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 13 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 14 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 15 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 16 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.ext_ingr_monographs` (Table · 1,249건 · 33 MB)

- **역할:** 미국 FDA OpenFDA Drug Label (SPL) 단일 주성분 임상약리 모노그래프 원천
- **제약조건:** `ck_ext_ingr_monographs_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_ext_ingr_monographs_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `ck_ext_mono_score` (CHECK ((section_score >= 0))) · `ext_ingr_monographs_canonical_name_not_null` (NOT NULL canonical_name) · `ext_ingr_monographs_first_seen_at_not_null` (NOT NULL first_seen_at) · `ext_ingr_monographs_is_deleted_not_null` (NOT NULL is_deleted) · `ext_ingr_monographs_is_single_ingredient_label_not_null` (NOT NULL is_single_ingredient_label) · `ext_ingr_monographs_monograph_key_not_null` (NOT NULL monograph_key) · `ext_ingr_monographs_row_hash_not_null` (NOT NULL row_hash) · `ext_ingr_monographs_section_score_not_null` (NOT NULL section_score) · `ext_ingr_monographs_updated_at_not_null` (NOT NULL updated_at) · `ext_ingr_monographs_pkey` (PRIMARY KEY (monograph_key))
- **인덱스:** `ext_ingr_monographs_pkey`, `idx_ext_mono_name_trgm`, `idx_ext_mono_rxcui`, `idx_ext_mono_unii`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `monograph_key` | `character varying(255)` | NOT NULL | - | UNII 우선, 없으면 소문자 canonical_name |
| 2 | `unii` | `character varying(20)` | NULL | - | - |
| 3 | `rxcui` | `character varying(20)` | NULL | - | - |
| 4 | `canonical_name` | `text` | NOT NULL | - | - |
| 5 | `synonyms` | `jsonb` | NULL | - | - |
| 6 | `pharm_class_epc` | `jsonb` | NULL | - | - |
| 7 | `pharm_class_moa` | `jsonb` | NULL | - | - |
| 8 | `pharm_class_cs` | `jsonb` | NULL | - | - |
| 9 | `fda_set_id` | `character varying(64)` | NULL | - | - |
| 10 | `fda_spl_id` | `character varying(64)` | NULL | - | - |
| 11 | `fda_effective_date` | `date` | NULL | - | 원천: effective_time (YYYYMMDD -> DATE 정형화) |
| 12 | `fda_product_type` | `character varying(60)` | NULL | - | - |
| 13 | `fda_brand_name` | `text` | NULL | - | - |
| 14 | `fda_generic_name` | `text` | NULL | - | - |
| 15 | `fda_route` | `jsonb` | NULL | - | - |
| 16 | `is_single_ingredient_label` | `boolean` | NOT NULL | false | - |
| 17 | `section_score` | `smallint` | NOT NULL | 0 | 대표 라벨 섹션 충실도 점수 |
| 18 | `boxed_warning` | `text` | NULL | - | - |
| 19 | `description` | `text` | NULL | - | - |
| 20 | `indications_and_usage` | `text` | NULL | - | - |
| 21 | `dosage_and_administration` | `text` | NULL | - | - |
| 22 | `contraindications` | `text` | NULL | - | - |
| 23 | `warnings_and_cautions` | `text` | NULL | - | - |
| 24 | `adverse_reactions` | `text` | NULL | - | - |
| 25 | `drug_interactions` | `text` | NULL | - | - |
| 26 | `use_in_specific_populations` | `text` | NULL | - | - |
| 27 | `pregnancy` | `text` | NULL | - | - |
| 28 | `pediatric_use` | `text` | NULL | - | - |
| 29 | `geriatric_use` | `text` | NULL | - | - |
| 30 | `overdosage` | `text` | NULL | - | - |
| 31 | `clinical_pharmacology` | `text` | NULL | - | - |
| 32 | `mechanism_of_action` | `text` | NULL | - | - |
| 33 | `pharmacodynamics` | `text` | NULL | - | - |
| 34 | `pharmacokinetics` | `text` | NULL | - | - |
| 35 | `nonclinical_toxicology` | `text` | NULL | - | - |
| 36 | `clinical_studies` | `text` | NULL | - | - |
| 37 | `recent_major_changes` | `text` | NULL | - | - |
| 38 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 39 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 40 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 41 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 42 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.hira_atc_master` (Table · 21,967건 · 7776 kB)

- **역할:** 심평원 의약품 주성분별 ATC 코드 매핑 (odcloud 15118958)
- **제약조건:** `ck_hira_atc_master_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_hira_atc_master_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `hira_atc_master_atc_code_not_null` (NOT NULL atc_code) · `hira_atc_master_edi_code_not_null` (NOT NULL edi_code) · `hira_atc_master_first_seen_at_not_null` (NOT NULL first_seen_at) · `hira_atc_master_is_deleted_not_null` (NOT NULL is_deleted) · `hira_atc_master_row_hash_not_null` (NOT NULL row_hash) · `hira_atc_master_updated_at_not_null` (NOT NULL updated_at) · `hira_atc_master_pkey` (PRIMARY KEY (edi_code, atc_code))
- **인덱스:** `hira_atc_master_pkey`, `idx_hira_atc_code`, `idx_hira_atc_ingr`, `idx_hira_atc_lvl4`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `edi_code` | `character varying(20)` | NOT NULL | - | 원천: 제품코드 (9자리 zfill 복원) |
| 2 | `atc_code` | `character varying(20)` | NOT NULL | - | 원천: ATC코드 (5자리 또는 7자리) |
| 3 | `atc_name` | `text` | NULL | - | - |
| 4 | `ingr_code` | `character varying(20)` | NULL | - | - |
| 5 | `meft_div_no` | `character varying(20)` | NULL | - | 원천: 식약분류 (3자리) |
| 6 | `item_name` | `text` | NULL | - | - |
| 7 | `entp_name` | `text` | NULL | - | - |
| 8 | `atc_lvl1` | `character varying(1)` | NULL | "left"((atc_code)::text, 1) | - |
| 9 | `atc_lvl2` | `character varying(3)` | NULL | "left"((atc_code)::text, 3) | - |
| 10 | `atc_lvl3` | `character varying(4)` | NULL | "left"((atc_code)::text, 4) | - |
| 11 | `atc_lvl4` | `character varying(5)` | NULL | "left"((atc_code)::text, 5) | - |
| 12 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 13 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 14 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 15 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 16 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.hira_dgamt` (Table · 94,433건 · 30 MB)

- **역할:** 심평원 약가기준정보 마스터 (15054445/getDgamtList, SCD Type 2 이력)
- **제약조건:** `ck_hira_dgamt_add_price` (CHECK (((low_price_ess_add_price IS NULL) OR (low_price_ess_add_price >= 0)))) · `ck_hira_dgamt_max_price` (CHECK (((max_price IS NULL) OR (max_price >= 0)))) · `ck_hira_dgamt_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_hira_dgamt_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `hira_dgamt_apply_start_date_not_null` (NOT NULL apply_start_date) · `hira_dgamt_edi_code_not_null` (NOT NULL edi_code) · `hira_dgamt_first_seen_at_not_null` (NOT NULL first_seen_at) · `hira_dgamt_is_deleted_not_null` (NOT NULL is_deleted) · `hira_dgamt_item_name_not_null` (NOT NULL item_name) · `hira_dgamt_row_hash_not_null` (NOT NULL row_hash) · `hira_dgamt_updated_at_not_null` (NOT NULL updated_at) · `hira_dgamt_pkey` (PRIMARY KEY (edi_code, apply_start_date))
- **인덱스:** `hira_dgamt_pkey`, `idx_hira_dgamt_apply_date`, `idx_hira_dgamt_ingr`, `idx_hira_dgamt_pay_type`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `edi_code` | `character varying(9)` | NOT NULL | - | 원천: mdsCd (9자리 제품코드, 앞자리 0 보존) |
| 2 | `apply_start_date` | `date` | NOT NULL | - | 원천: adtStaDd (적용시작일자) |
| 3 | `item_name` | `text` | NOT NULL | - | 원천: itmNm (품목명) |
| 4 | `entp_name` | `text` | NULL | - | 원천: mnfEntpNm (제조업체명) |
| 5 | `ingr_code` | `character varying(20)` | NULL | - | 원천: gnlNmCd (9자리 주성분코드) |
| 6 | `meft_div_no` | `character varying(10)` | NULL | - | 원천: meftDivNo (3자리 약효분류번호) |
| 7 | `route` | `character varying(20)` | NULL | - | 원천: injcPthNm (투여경로명) |
| 8 | `spec` | `character varying(50)` | NULL | - | 원천: nomNm (규격명) |
| 9 | `unit` | `character varying(30)` | NULL | - | - |
| 10 | `max_price` | `bigint` | NULL | - | 원천: mxCprc (상한가) |
| 11 | `pay_type` | `character varying(20)` | NULL | - | 원천: payTpNm (급여구분명) |
| 12 | `etc_otc` | `character varying(20)` | NULL | - | 원천: spcGnlTpNm (전문일반구분명) |
| 13 | `subst_possible_type` | `character varying(30)` | NULL | - | 원천: sbstPsblTpNm (대체가능구분명) |
| 14 | `low_price_ess_type` | `character varying(30)` | NULL | - | 원천: lprcEssTpNm (저가필수구분명) |
| 15 | `low_price_ess_add_price` | `bigint` | NULL | - | 원천: lprcEssAddcCuprc (저가필수가산금액) |
| 16 | `opt_compound_type` | `character varying(50)` | NULL | - | 원천: optCpmdImplTpNm (임의조제구분) |
| 17 | `prev_edi_code` | `character varying(20)` | NULL | - | 원천: chgBfMdsCd (변경전 제품코드) |
| 18 | `next_edi_code` | `character varying(20)` | NULL | - | 원천: chgAfMdsCd (변경후 제품코드) |
| 19 | `sell_expect_date` | `date` | NULL | - | 원천: sellEptDd (판매예정일자) |
| 20 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 21 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 22 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 23 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 24 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.hira_disease_master` (Table · 44,846건 · 34 MB)

- **역할:** 심평원 KCD 상병마스터 (odcloud 15067467, 동일 상병코드 동의어 병합)
- **제약조건:** `ck_hira_disease_aliases` (CHECK ((alias_count >= 0))) · `ck_hira_disease_master_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_hira_disease_master_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `hira_disease_master_alias_count_not_null` (NOT NULL alias_count) · `hira_disease_master_disease_code_not_null` (NOT NULL disease_code) · `hira_disease_master_disease_kor_name_not_null` (NOT NULL disease_kor_name) · `hira_disease_master_first_seen_at_not_null` (NOT NULL first_seen_at) · `hira_disease_master_is_deleted_not_null` (NOT NULL is_deleted) · `hira_disease_master_row_hash_not_null` (NOT NULL row_hash) · `hira_disease_master_updated_at_not_null` (NOT NULL updated_at) · `hira_disease_master_pkey` (PRIMARY KEY (disease_code))
- **인덱스:** `hira_disease_master_pkey`, `idx_hira_disease_cat3`, `idx_hira_disease_eng_trgm`, `idx_hira_disease_kor_trgm`, `idx_hira_disease_syn_trgm`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `disease_code` | `character varying(20)` | NOT NULL | - | 원천: 상병기호 (KCD 코드) |
| 2 | `disease_cat3` | `character varying(3)` | NULL | "left"((disease_code)::text, 3) | - |
| 3 | `disease_kor_name` | `text` | NOT NULL | - | 원천: 한글명 (대표명) |
| 4 | `disease_eng_name` | `text` | NULL | - | 원천: 영문명 (대표명) |
| 5 | `synonyms_kor` | `text` | NULL | - | 원천: 한글 동의어·포함용어 (\| 구분 병합) |
| 6 | `synonyms_eng` | `text` | NULL | - | 원천: 영문 동의어·포함용어 (\| 구분 병합) |
| 7 | `alias_count` | `integer` | NOT NULL | 0 | - |
| 8 | `complete_flag` | `character varying(10)` | NULL | - | 원천: 완전코드구분 |
| 9 | `main_disease_flag` | `character varying(20)` | NULL | - | 원천: 주상병사용구분 |
| 10 | `sex_type` | `character varying(20)` | NULL | - | - |
| 11 | `min_age` | `character varying(20)` | NULL | - | - |
| 12 | `max_age` | `character varying(20)` | NULL | - | - |
| 13 | `med_type` | `character varying(30)` | NULL | - | 원천: 양한방구분 |
| 14 | `infect_type` | `character varying(30)` | NULL | - | 원천: 법정감염병구분 |
| 15 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 16 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 17 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 18 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 19 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.hira_ingr_master` (Table · 60,901건 · 19 MB)

- **역할:** 심평원 의약품 성분·약효 마스터 (15021027/getMajorCmpnNmCdList)
- **제약조건:** `ck_hira_ingr_master_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_hira_ingr_master_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `hira_ingr_master_first_seen_at_not_null` (NOT NULL first_seen_at) · `hira_ingr_master_ingr_code_not_null` (NOT NULL ingr_code) · `hira_ingr_master_ingr_name_not_null` (NOT NULL ingr_name) · `hira_ingr_master_is_deleted_not_null` (NOT NULL is_deleted) · `hira_ingr_master_quantity_text_not_null` (NOT NULL quantity_text) · `hira_ingr_master_row_hash_not_null` (NOT NULL row_hash) · `hira_ingr_master_unit_name_not_null` (NOT NULL unit_name) · `hira_ingr_master_updated_at_not_null` (NOT NULL updated_at) · `hira_ingr_master_pkey` (PRIMARY KEY (ingr_code, ingr_name, quantity_text, unit_name))
- **인덱스:** `hira_ingr_master_pkey`, `idx_hira_ingr_base_code`, `idx_hira_ingr_meft_div`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `ingr_code` | `character varying(20)` | NOT NULL | - | 원천: gnlNmCd (9자리 일반명코드) |
| 2 | `ingr_name` | `text` | NOT NULL | - | 원천: gnlNm (영문 일반명) |
| 3 | `quantity_text` | `text` | NOT NULL | ''::text | 원천: iqtyTxt (함량, 공란은 빈문자열) |
| 4 | `unit_name` | `text` | NOT NULL | ''::text | 원천: unit (단위, 공란은 빈문자열) |
| 5 | `meft_div_no` | `character varying(10)` | NULL | - | 원천: meftDivNo (3자리 복지부 약효분류번호) |
| 6 | `div_name` | `text` | NULL | - | 원천: divNm (약효분류명) |
| 7 | `route` | `text` | NULL | - | 원천: injcPthCdNm (투여경로) |
| 8 | `form_name` | `text` | NULL | - | 원천: fomnTpCdNm (제형명) |
| 9 | `ingr_base_code` | `character varying(4)` | NULL | SUBSTRING(ingr_code FROM 1 FOR 4) | - |
| 10 | `strength_code` | `character varying(2)` | NULL | SUBSTRING(ingr_code FROM 5 FOR 2) | - |
| 11 | `route_code` | `character varying(1)` | NULL | SUBSTRING(ingr_code FROM 7 FOR 1) | - |
| 12 | `form_code` | `character varying(2)` | NULL | SUBSTRING(ingr_code FROM 8 FOR 2) | - |
| 13 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 14 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 15 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 16 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 17 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.hira_std_code_master` (Table · 312,086건 · 128 MB)

- **역할:** 심평원 약가마스터 의약품표준코드 REST API 원천 마스터 (식약처 item_seq ↔ 심평원 edi_code 공식 브리지)
- **제약조건:** `ck_hira_std_code_pack_qty` (CHECK (((pack_total_qty IS NULL) OR (pack_total_qty >= 0)))) · `ck_hira_std_code_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_hira_std_code_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `hira_std_code_master_edi_code_not_null` (NOT NULL edi_code) · `hira_std_code_master_first_seen_at_not_null` (NOT NULL first_seen_at) · `hira_std_code_master_is_deleted_not_null` (NOT NULL is_deleted) · `hira_std_code_master_is_safety_otc_not_null` (NOT NULL is_safety_otc) · `hira_std_code_master_is_special_drug_not_null` (NOT NULL is_special_drug) · `hira_std_code_master_kd_barcode_not_null` (NOT NULL kd_barcode) · `hira_std_code_master_row_hash_not_null` (NOT NULL row_hash) · `hira_std_code_master_std_name_not_null` (NOT NULL std_name) · `hira_std_code_master_updated_at_not_null` (NOT NULL updated_at) · `hira_std_code_master_pkey` (PRIMARY KEY (kd_barcode))
- **인덱스:** `hira_std_code_master_pkey`, `idx_hira_std_code_edi`, `idx_hira_std_code_ingr`, `idx_hira_std_code_item_seq`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `kd_barcode` | `character varying(13)` | NOT NULL | - | - |
| 2 | `rep_kd_barcode` | `character varying(13)` | NULL | - | - |
| 3 | `edi_code` | `character varying(9)` | NOT NULL | - | - |
| 4 | `revised_edi_code` | `character varying(20)` | NULL | - | - |
| 5 | `item_seq` | `character varying(20)` | NULL | - | - |
| 6 | `std_name` | `text` | NOT NULL | - | - |
| 7 | `entp_name` | `text` | NULL | - | - |
| 8 | `drug_spec` | `text` | NULL | - | - |
| 9 | `pack_total_qty` | `integer` | NULL | - | - |
| 10 | `form_name` | `character varying(100)` | NULL | - | - |
| 11 | `pack_form` | `text` | NULL | - | - |
| 12 | `etc_otc_name` | `character varying(30)` | NULL | - | - |
| 13 | `special_mgmt_type` | `character varying(60)` | NULL | - | - |
| 14 | `is_special_drug` | `boolean` | NOT NULL | false | - |
| 15 | `ingr_code` | `character varying(20)` | NULL | - | - |
| 16 | `atc_code` | `character varying(20)` | NULL | - | - |
| 17 | `permit_date` | `date` | NULL | - | - |
| 18 | `cancel_date` | `date` | NULL | - | - |
| 19 | `transfer_start_date` | `date` | NULL | - | - |
| 20 | `transfer_end_date` | `date` | NULL | - | - |
| 21 | `is_serial_excluded` | `boolean` | NULL | - | - |
| 22 | `serial_excl_reason` | `text` | NULL | - | - |
| 23 | `reader_type_name` | `character varying(50)` | NULL | - | - |
| 24 | `remark` | `text` | NULL | - | - |
| 25 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 26 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 27 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 28 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 29 | `deleted_at` | `timestamp with time zone` | NULL | - | - |
| 30 | `is_safety_otc` | `boolean` | NOT NULL | false | - |

### `src.hira_supply_report_targets` (Table · 3,194건 · 1240 kB)

- **역할:** 심평원 생산·수입·공급중단 보고대상 의약품 지정 목록(공고연도·대표코드·품목기준코드)
- **제약조건:** `ck_hira_supply_targets_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_hira_supply_targets_key` (CHECK (((target_key)::text ~ '^[0-9a-f]{32}$'::text))) · `ck_hira_supply_targets_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `hira_supply_report_targets_first_seen_at_not_null` (NOT NULL first_seen_at) · `hira_supply_report_targets_is_deleted_not_null` (NOT NULL is_deleted) · `hira_supply_report_targets_row_hash_not_null` (NOT NULL row_hash) · `hira_supply_report_targets_target_key_not_null` (NOT NULL target_key) · `hira_supply_report_targets_updated_at_not_null` (NOT NULL updated_at) · `hira_supply_report_targets_pkey` (PRIMARY KEY (target_key))
- **인덱스:** `hira_supply_report_targets_pkey`, `idx_hira_supply_targets_item`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `target_key` | `character varying(32)` | NOT NULL | - | - |
| 2 | `item_seq` | `character varying(20)` | NULL | - | 식약처 품목기준코드 |
| 3 | `rep_code` | `character varying(20)` | NULL | - | - |
| 4 | `item_name` | `text` | NULL | - | - |
| 5 | `entp_name` | `text` | NULL | - | - |
| 6 | `etc_otc_name` | `character varying(30)` | NULL | - | - |
| 7 | `atc_code` | `character varying(20)` | NULL | - | - |
| 8 | `announce_year` | `smallint` | NULL | - | 생산·수입·공급중단 보고대상 공고연도 |
| 9 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 10 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 11 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 12 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 13 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_admin_dispositions` (Table · 514건 · 648 kB)

- **역할:** 식약처 의약품 등 행정처분 정보(위반법령·처분내용·처분확정일·공개종료일)
- **제약조건:** `ck_mfds_admin_disp_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_admin_disp_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `mfds_admin_dispositions_adm_disps_seq_not_null` (NOT NULL adm_disps_seq) · `mfds_admin_dispositions_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_admin_dispositions_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_admin_dispositions_row_hash_not_null` (NOT NULL row_hash) · `mfds_admin_dispositions_updated_at_not_null` (NOT NULL updated_at) · `mfds_admin_dispositions_pkey` (PRIMARY KEY (adm_disps_seq))
- **인덱스:** `idx_mfds_admin_dispositions_date`, `mfds_admin_dispositions_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `adm_disps_seq` | `character varying(30)` | NOT NULL | - | 행정처분 일련번호 |
| 2 | `entp_name` | `text` | NULL | - | - |
| 3 | `entp_addr` | `text` | NULL | - | - |
| 4 | `entp_no` | `character varying(30)` | NULL | - | - |
| 5 | `biz_reg_no` | `character varying(20)` | NULL | - | - |
| 6 | `item_name_raw` | `text` | NULL | - | - |
| 7 | `item_seq_raw` | `text` | NULL | - | - |
| 8 | `violated_law` | `text` | NULL | - | - |
| 9 | `disposition_detail` | `text` | NULL | - | - |
| 10 | `settle_date` | `date` | NULL | - | 처분확정일자 |
| 11 | `open_end_date` | `date` | NULL | - | 공개종료일자 |
| 12 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 13 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 14 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 15 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 16 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_bioeq` (Table · 12,053건 · 4192 kB)

- **역할:** 식약처 생물학적동등성인정품목 (15058447/getMdcBioEqList01)
- **제약조건:** `ck_mfds_drug_bioeq_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_drug_bioeq_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `mfds_drug_bioeq_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_drug_bioeq_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_drug_bioeq_item_seq_not_null` (NOT NULL item_seq) · `mfds_drug_bioeq_row_hash_not_null` (NOT NULL row_hash) · `mfds_drug_bioeq_updated_at_not_null` (NOT NULL updated_at) · `mfds_drug_bioeq_pkey` (PRIMARY KEY (item_seq))
- **인덱스:** `idx_mfds_bioeq_notice_date`, `mfds_drug_bioeq_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 2 | `item_name` | `text` | NULL | - | - |
| 3 | `entp_name` | `text` | NULL | - | - |
| 4 | `biz_reg_no` | `character varying(30)` | NULL | - | 원천: BIZRNO |
| 5 | `ingr_kor_name` | `text` | NULL | - | - |
| 6 | `ingr_qty` | `text` | NULL | - | - |
| 7 | `dosage_form_name` | `text` | NULL | - | 원천: SHAPE_CODE_NAME |
| 8 | `notice_date` | `date` | NULL | - | 원천: BIOEQ_PRODT_NOTICE_DATE |
| 9 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 10 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 11 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 12 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 13 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_bundles` (Table · 16,280건 · 11 MB)

- **역할:** 식약처 묶음의약품(위수탁·공동생동 동일 제조소 대표품목 ↔ 위탁품목 매핑)
- **제약조건:** `ck_mfds_bundles_key_hex` (CHECK (((bundle_key)::text ~ '^[0-9a-f]{32}$'::text))) · `ck_mfds_bundles_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_bundles_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `mfds_drug_bundles_bundle_key_not_null` (NOT NULL bundle_key) · `mfds_drug_bundles_cnsgn_item_seq_not_null` (NOT NULL cnsgn_item_seq) · `mfds_drug_bundles_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_drug_bundles_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_drug_bundles_row_hash_not_null` (NOT NULL row_hash) · `mfds_drug_bundles_trust_item_seq_not_null` (NOT NULL trust_item_seq) · `mfds_drug_bundles_updated_at_not_null` (NOT NULL updated_at) · `mfds_drug_bundles_pkey` (PRIMARY KEY (bundle_key))
- **인덱스:** `idx_mfds_bundles_cnsgn`, `idx_mfds_bundles_trust`, `mfds_drug_bundles_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `bundle_key` | `character varying(32)` | NOT NULL | - | - |
| 2 | `trust_item_seq` | `character varying(20)` | NOT NULL | - | - |
| 3 | `trust_item_name` | `text` | NULL | - | - |
| 4 | `trust_main_ingr` | `text` | NULL | - | - |
| 5 | `trust_qnt_list` | `text` | NULL | - | - |
| 6 | `trust_entp_name` | `text` | NULL | - | - |
| 7 | `trust_manuf` | `text` | NULL | - | - |
| 8 | `trust_permit_date` | `date` | NULL | - | - |
| 9 | `trust_ingr_code` | `character varying(20)` | NULL | - | - |
| 10 | `trust_edi_code` | `character varying(20)` | NULL | - | - |
| 11 | `trust_atc_code` | `text` | NULL | - | - |
| 12 | `trust_cancel_status` | `character varying(30)` | NULL | - | - |
| 13 | `cnsgn_item_seq` | `character varying(20)` | NOT NULL | - | - |
| 14 | `cnsgn_item_name` | `text` | NULL | - | - |
| 15 | `cnsgn_entp_name` | `text` | NULL | - | - |
| 16 | `cnsgn_manuf` | `text` | NULL | - | - |
| 17 | `cnsgn_permit_date` | `date` | NULL | - | - |
| 18 | `cnsgn_edi_code` | `character varying(20)` | NULL | - | - |
| 19 | `cnsgn_cancel_status` | `character varying(30)` | NULL | - | - |
| 20 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 21 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 22 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 23 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 24 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_comp` (Table · 3,345건 · 1176 kB)

- **역할:** 식약처 대조약조회 마스터 (15058806/getMdcCompDrugList04)
- **제약조건:** `ck_mfds_drug_comp_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_drug_comp_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `mfds_drug_comp_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_drug_comp_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_drug_comp_item_seq_not_null` (NOT NULL item_seq) · `mfds_drug_comp_row_hash_not_null` (NOT NULL row_hash) · `mfds_drug_comp_updated_at_not_null` (NOT NULL updated_at) · `mfds_drug_comp_pkey` (PRIMARY KEY (item_seq))
- **인덱스:** `idx_mfds_comp_notice_date`, `mfds_drug_comp_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 2 | `item_name` | `text` | NULL | - | - |
| 3 | `entp_name` | `text` | NULL | - | - |
| 4 | `biz_reg_no` | `character varying(30)` | NULL | - | 원천: BIZRNO |
| 5 | `ingr_name` | `text` | NULL | - | - |
| 6 | `comp_drug_type` | `text` | NULL | - | 원천: COMP_DRUG_GB_KOR |
| 7 | `dosage_form_name` | `text` | NULL | - | 원천: SHAPE_CODE_NAME |
| 8 | `notice_date` | `date` | NULL | - | 원천: BIOEQ_NOTICE_DATE |
| 9 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 10 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 11 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 12 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 13 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_domestic_patents` (Table · 6,045건 · 2944 kB)

- **역할:** 식약처 의약품 국내 특허현황(특허등록번호·특허등록일·특허권자)
- **제약조건:** `ck_mfds_dom_patents_key_hex` (CHECK (((dom_patent_key)::text ~ '^[0-9a-f]{32}$'::text))) · `ck_mfds_dom_patents_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_dom_patents_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `mfds_drug_domestic_patents_dom_patent_key_not_null` (NOT NULL dom_patent_key) · `mfds_drug_domestic_patents_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_drug_domestic_patents_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_drug_domestic_patents_item_seq_not_null` (NOT NULL item_seq) · `mfds_drug_domestic_patents_patent_no_not_null` (NOT NULL patent_no) · `mfds_drug_domestic_patents_row_hash_not_null` (NOT NULL row_hash) · `mfds_drug_domestic_patents_updated_at_not_null` (NOT NULL updated_at) · `mfds_drug_domestic_patents_pkey` (PRIMARY KEY (dom_patent_key))
- **인덱스:** `idx_mfds_dom_patents_item`, `mfds_drug_domestic_patents_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `dom_patent_key` | `character varying(32)` | NOT NULL | - | - |
| 2 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 3 | `item_name` | `text` | NULL | - | - |
| 4 | `ingr_kor_name` | `text` | NULL | - | - |
| 5 | `ingr_eng_name` | `text` | NULL | - | - |
| 6 | `entp_name` | `text` | NULL | - | - |
| 7 | `patentee` | `text` | NULL | - | - |
| 8 | `patent_no` | `character varying(60)` | NOT NULL | - | - |
| 9 | `patent_no_norm` | `character varying(40)` | NULL | - | - |
| 10 | `patent_reg_date` | `date` | NULL | - | - |
| 11 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 12 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 13 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 14 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 15 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_guides` (Table · 4,740건 · 12 MB)

- **역할:** 식약처 의약품개요정보 e약은요 (15075057/getDrbEasyDrugList)
- **제약조건:** `ck_mfds_drug_guides_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_drug_guides_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `mfds_drug_guides_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_drug_guides_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_drug_guides_item_seq_not_null` (NOT NULL item_seq) · `mfds_drug_guides_row_hash_not_null` (NOT NULL row_hash) · `mfds_drug_guides_updated_at_not_null` (NOT NULL updated_at) · `mfds_drug_guides_pkey` (PRIMARY KEY (item_seq))
- **인덱스:** `idx_mfds_guides_update_date`, `mfds_drug_guides_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 2 | `item_name` | `text` | NULL | - | - |
| 3 | `entp_name` | `text` | NULL | - | - |
| 4 | `biz_reg_no` | `text` | NULL | - | 원천: bizrno |
| 5 | `efficacy_text` | `text` | NULL | - | 원천: efcyQesitm (HTML 정제) |
| 6 | `usage_text` | `text` | NULL | - | 원천: useMethodQesitm (HTML 정제) |
| 7 | `warning_text` | `text` | NULL | - | 원천: atpnWarnQesitm (HTML 정제) |
| 8 | `precaution_text` | `text` | NULL | - | 원천: atpnQesitm (HTML 정제) |
| 9 | `interaction_text` | `text` | NULL | - | 원천: intrcQesitm (HTML 정제) |
| 10 | `side_effect_text` | `text` | NULL | - | 원천: seQesitm (HTML 정제) |
| 11 | `storage_text` | `text` | NULL | - | 원천: depositMethodQesitm (HTML 정제) |
| 12 | `image_url` | `text` | NULL | - | 원천: itemImage |
| 13 | `open_date` | `date` | NULL | - | 원천: openDe |
| 14 | `update_date` | `date` | NULL | - | 원천: updateDe |
| 15 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 16 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 17 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 18 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 19 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_idents` (Table · 25,538건 · 15 MB)

- **역할:** 식약처 의약품 낱알식별 정보 (15057639/getMdcinGrnIdntfcInfoList03)
- **제약조건:** `ck_mfds_drug_idents_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_drug_idents_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `mfds_drug_idents_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_drug_idents_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_drug_idents_item_seq_not_null` (NOT NULL item_seq) · `mfds_drug_idents_row_hash_not_null` (NOT NULL row_hash) · `mfds_drug_idents_updated_at_not_null` (NOT NULL updated_at) · `mfds_drug_idents_pkey` (PRIMARY KEY (item_seq))
- **인덱스:** `idx_mfds_idents_class_no`, `idx_mfds_idents_shape_color`, `mfds_drug_idents_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 2 | `item_name` | `text` | NULL | - | - |
| 3 | `item_eng_name` | `text` | NULL | - | - |
| 4 | `entp_seq` | `text` | NULL | - | - |
| 5 | `entp_name` | `text` | NULL | - | - |
| 6 | `biz_reg_no` | `text` | NULL | - | 원천: BIZRNO |
| 7 | `appearance` | `text` | NULL | - | 원천: CHART |
| 8 | `image_url` | `text` | NULL | - | 원천: ITEM_IMAGE |
| 9 | `print_front` | `text` | NULL | - | - |
| 10 | `print_back` | `text` | NULL | - | - |
| 11 | `drug_shape` | `text` | NULL | - | - |
| 12 | `color_front` | `text` | NULL | - | 원천: COLOR_CLASS1 |
| 13 | `color_back` | `text` | NULL | - | 원천: COLOR_CLASS2 |
| 14 | `line_front` | `text` | NULL | - | - |
| 15 | `line_back` | `text` | NULL | - | - |
| 16 | `length_long` | `text` | NULL | - | 원천: LENG_LONG |
| 17 | `length_short` | `text` | NULL | - | 원천: LENG_SHORT |
| 18 | `thickness` | `text` | NULL | - | 원천: THICK |
| 19 | `dosage_form_name` | `text` | NULL | - | 원천: FORM_CODE_NAME |
| 20 | `class_no` | `text` | NULL | - | - |
| 21 | `class_name` | `text` | NULL | - | - |
| 22 | `etc_otc_name` | `text` | NULL | - | - |
| 23 | `mark_front_desc` | `text` | NULL | - | 원천: MARK_CODE_FRONT_ANAL |
| 24 | `mark_back_desc` | `text` | NULL | - | 원천: MARK_CODE_BACK_ANAL |
| 25 | `mark_front_img_url` | `text` | NULL | - | 원천: MARK_CODE_FRONT_IMG |
| 26 | `mark_back_img_url` | `text` | NULL | - | 원천: MARK_CODE_BACK_IMG |
| 27 | `mark_front_code` | `text` | NULL | - | 원천: MARK_CODE_FRONT |
| 28 | `mark_back_code` | `text` | NULL | - | 원천: MARK_CODE_BACK |
| 29 | `edi_code_raw` | `text` | NULL | - | 원천: EDI_CODE |
| 30 | `std_code_raw` | `text` | NULL | - | 원천: STD_CD |
| 31 | `permit_date` | `date` | NULL | - | 원천: ITEM_PERMIT_DATE |
| 32 | `image_regist_date` | `date` | NULL | - | 원천: IMG_REGIST_TS |
| 33 | `change_date` | `date` | NULL | - | - |
| 34 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 35 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 36 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 37 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 38 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_main_ingrs` (Table · 125,278건 · 58 MB)

- **역할:** 식약처 의약품 제품 주성분 상세 1:N (15095677/getDrugPrdtMcpnDtlInq08)
- **제약조건:** `ck_main_ingrs_key_hex` (CHECK (((ingr_key)::text ~ '^[0-9a-f]{32}$'::text))) · `ck_mfds_drug_main_ingrs_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_drug_main_ingrs_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `mfds_drug_main_ingrs_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_drug_main_ingrs_ingr_key_not_null` (NOT NULL ingr_key) · `mfds_drug_main_ingrs_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_drug_main_ingrs_item_seq_not_null` (NOT NULL item_seq) · `mfds_drug_main_ingrs_row_hash_not_null` (NOT NULL row_hash) · `mfds_drug_main_ingrs_updated_at_not_null` (NOT NULL updated_at) · `mfds_drug_main_ingrs_pkey` (PRIMARY KEY (ingr_key))
- **인덱스:** `idx_mfds_main_ingrs_code`, `idx_mfds_main_ingrs_item`, `idx_mfds_main_ingrs_name`, `mfds_drug_main_ingrs_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `ingr_key` | `character varying(32)` | NOT NULL | - | ETL 결정적 SHA-256[:32] 키 |
| 2 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 3 | `item_name` | `text` | NULL | - | 원천: PRDUCT |
| 4 | `entp_name` | `text` | NULL | - | 원천: ENTRPS |
| 5 | `entp_permit_no` | `character varying(30)` | NULL | - | 원천: ENTRPS_PRMISN_NO |
| 6 | `biz_reg_no` | `character varying(20)` | NULL | - | 원천: BIZRNO |
| 7 | `total_amount_seq` | `character varying(20)` | NULL | - | 원천: TAMT_SEQ |
| 8 | `material_seq` | `character varying(20)` | NULL | - | 원천: MTRAL_SN |
| 9 | `material_code` | `character varying(30)` | NULL | - | 원천: MTRAL_CODE (Mxxxxxx) |
| 10 | `material_name` | `text` | NULL | - | 원천: MTRAL_NM |
| 11 | `quantity` | `text` | NULL | - | 원천: QNT |
| 12 | `unit_name` | `character varying(50)` | NULL | - | 원천: INGD_UNIT_CD |
| 13 | `main_ingr_eng` | `text` | NULL | - | - |
| 14 | `active_content_note` | `text` | NULL | - | 원천: CPNT_CTNT_CONT |
| 15 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 16 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 17 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 18 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 19 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_patents` (Table · 188,972건 · 83 MB)

- **역할:** 식약처 의약품 특허정보(특허번호·구분·발명명칭·특허권자·존속만료일)
- **제약조건:** `ck_mfds_patents_key_hex` (CHECK (((patent_key)::text ~ '^[0-9a-f]{32}$'::text))) · `ck_mfds_patents_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_patents_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `mfds_drug_patents_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_drug_patents_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_drug_patents_item_seq_not_null` (NOT NULL item_seq) · `mfds_drug_patents_patent_key_not_null` (NOT NULL patent_key) · `mfds_drug_patents_row_hash_not_null` (NOT NULL row_hash) · `mfds_drug_patents_updated_at_not_null` (NOT NULL updated_at) · `mfds_drug_patents_pkey` (PRIMARY KEY (patent_key))
- **인덱스:** `idx_mfds_patents_item`, `mfds_drug_patents_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `patent_key` | `character varying(32)` | NOT NULL | - | - |
| 2 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 3 | `item_name` | `text` | NULL | - | - |
| 4 | `entp_name` | `text` | NULL | - | - |
| 5 | `patent_no` | `character varying(60)` | NULL | - | - |
| 6 | `patent_no_norm` | `character varying(40)` | NULL | - | - |
| 7 | `page_category` | `character varying(40)` | NULL | - | - |
| 8 | `patent_type` | `character varying(40)` | NULL | - | - |
| 9 | `invention_title` | `text` | NULL | - | - |
| 10 | `patentee` | `text` | NULL | - | - |
| 11 | `patent_status` | `character varying(40)` | NULL | - | - |
| 12 | `patent_end_date` | `date` | NULL | - | - |
| 13 | `pms_end_date` | `date` | NULL | - | - |
| 14 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 15 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 16 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 17 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 18 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_prmsn_list` (Table · 42,704건 · 22 MB)

- **역할:** 식약처 의약품 제품 허가 목록 (15095677/getDrugPrdtPrmsnInq08)
- **제약조건:** `ck_mfds_drug_prmsn_list_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_drug_prmsn_list_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `ck_prmsn_list_ingr_cnt` (CHECK (((main_ingr_count IS NULL) OR (main_ingr_count >= 0)))) · `mfds_drug_prmsn_list_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_drug_prmsn_list_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_drug_prmsn_list_item_name_not_null` (NOT NULL item_name) · `mfds_drug_prmsn_list_item_seq_not_null` (NOT NULL item_seq) · `mfds_drug_prmsn_list_row_hash_not_null` (NOT NULL row_hash) · `mfds_drug_prmsn_list_updated_at_not_null` (NOT NULL updated_at) · `mfds_drug_prmsn_list_pkey` (PRIMARY KEY (item_seq))
- **인덱스:** `idx_mfds_prmsn_cancel`, `idx_mfds_prmsn_etc_otc`, `idx_mfds_prmsn_product_type`, `mfds_drug_prmsn_list_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 2 | `item_name` | `text` | NOT NULL | - | - |
| 3 | `item_eng_name` | `text` | NULL | - | - |
| 4 | `entp_name` | `text` | NULL | - | - |
| 5 | `entp_eng_name` | `text` | NULL | - | - |
| 6 | `entp_seq` | `character varying(30)` | NULL | - | - |
| 7 | `entp_no` | `character varying(30)` | NULL | - | - |
| 8 | `biz_reg_no` | `character varying(20)` | NULL | - | 원천: BIZRNO (사업자등록번호) |
| 9 | `permit_date` | `date` | NULL | - | 원천: ITEM_PERMIT_DATE (품목허가일자) |
| 10 | `industry_type` | `character varying(50)` | NULL | - | 원천: INDUTY (업종 구분) |
| 11 | `item_std_code` | `character varying(30)` | NULL | - | 원천: PRDLST_STDR_CODE (품목기준코드) |
| 12 | `etc_otc_name` | `character varying(30)` | NULL | - | 원천: SPCLTY_PBLC (전문/일반 구분) |
| 13 | `product_type` | `text` | NULL | - | 원천: PRDUCT_TYPE ([01140]해열.진통.소염제 등) |
| 14 | `permit_no` | `character varying(50)` | NULL | - | 원천: PRDUCT_PRMISN_NO (품목허가번호) |
| 15 | `main_ingr_eng` | `text` | NULL | - | 원천: ITEM_INGR_NAME (영문 주성분 목록) |
| 16 | `main_ingr_count` | `integer` | NULL | - | 원천: ITEM_INGR_CNT (주성분 개수) |
| 17 | `big_image_url` | `text` | NULL | - | 원천: BIG_PRDT_IMG_URL (큰 제품 이미지 URL) |
| 18 | `permit_kind_code` | `character varying(30)` | NULL | - | - |
| 19 | `cancel_date` | `date` | NULL | - | - |
| 20 | `cancel_status` | `character varying(20)` | NULL | - | 원천: CANCEL_NAME (허가상태) |
| 21 | `edi_code_raw` | `text` | NULL | - | 원천: EDI_CODE (원문 보험코드) |
| 22 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 23 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 24 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 25 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 26 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_recalls` (Table · 970건 · 720 kB)

- **역할:** 식약처 의약품 회수·판매중지 명령 (MdcinRtrvlSleStpgeInfoService05)
- **제약조건:** `ck_mfds_drug_recalls_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_drug_recalls_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `ck_recalls_key_hex` (CHECK (((recall_key)::text ~ '^[0-9a-f]{32}$'::text))) · `mfds_drug_recalls_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_drug_recalls_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_drug_recalls_recall_key_not_null` (NOT NULL recall_key) · `mfds_drug_recalls_row_hash_not_null` (NOT NULL row_hash) · `mfds_drug_recalls_updated_at_not_null` (NOT NULL updated_at) · `mfds_drug_recalls_pkey` (PRIMARY KEY (recall_key))
- **인덱스:** `idx_mfds_recalls_cmd_date`, `idx_mfds_recalls_item`, `idx_mfds_recalls_open_end`, `mfds_drug_recalls_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `recall_key` | `character varying(32)` | NOT NULL | - | ETL 결정적 SHA-256[:32] 키 |
| 2 | `item_seq` | `character varying(20)` | NULL | - | - |
| 3 | `item_name` | `text` | NULL | - | 원천: PRDUCT |
| 4 | `entp_name` | `text` | NULL | - | 원천: ENTRPS |
| 5 | `entp_address` | `text` | NULL | - | 원천: ENTRPS_ADRES |
| 6 | `biz_reg_no` | `character varying(30)` | NULL | - | 원천: BIZRNO |
| 7 | `std_code_raw` | `text` | NULL | - | 원천: STD_CD |
| 8 | `recall_reason` | `text` | NULL | - | 원천: RTRVL_RESN |
| 9 | `lot_no` | `text` | NULL | - | 원천: MNFCTUR_NO |
| 10 | `manufacture_date_raw` | `character varying(50)` | NULL | - | 원천: MNFCTUR_DT |
| 11 | `shelf_life_raw` | `text` | NULL | - | 원천: USGPD |
| 12 | `package_unit` | `text` | NULL | - | 원천: PACKNG_UNIT |
| 13 | `command_timestamp_raw` | `character varying(20)` | NULL | - | 원천: RTRVL_CMMND_DT |
| 14 | `command_date` | `date` | NULL | - | 원천: RECALL_COMMAND_DATE (DATE 정형화) |
| 15 | `open_end_date` | `date` | NULL | - | 원천: OPEN_END_DATE (DATE 정형화) |
| 16 | `remark` | `text` | NULL | - | 원천: RM |
| 17 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 18 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 19 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 20 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 21 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drug_revaluations` (Table · 55,852건 · 21 MB)

- **역할:** 식약처 의약품 재평가 정보(문헌·생동·임상 재평가 연도 및 결과 공고일)
- **제약조건:** `ck_mfds_reval_key_hex` (CHECK (((reval_key)::text ~ '^[0-9a-f]{32}$'::text))) · `ck_mfds_reval_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_reval_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `mfds_drug_revaluations_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_drug_revaluations_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_drug_revaluations_reval_key_not_null` (NOT NULL reval_key) · `mfds_drug_revaluations_row_hash_not_null` (NOT NULL row_hash) · `mfds_drug_revaluations_updated_at_not_null` (NOT NULL updated_at) · `mfds_drug_revaluations_pkey` (PRIMARY KEY (reval_key))
- **인덱스:** `idx_mfds_reval_item`, `mfds_drug_revaluations_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `reval_key` | `character varying(32)` | NOT NULL | - | - |
| 2 | `item_seq` | `character varying(20)` | NULL | - | - |
| 3 | `item_name` | `text` | NULL | - | - |
| 4 | `entp_name` | `text` | NULL | - | - |
| 5 | `entp_no` | `character varying(30)` | NULL | - | - |
| 6 | `biz_reg_no` | `character varying(20)` | NULL | - | - |
| 7 | `item_no` | `character varying(50)` | NULL | - | - |
| 8 | `class_name` | `text` | NULL | - | - |
| 9 | `permit_date` | `date` | NULL | - | - |
| 10 | `reeval_type` | `character varying(100)` | NULL | - | - |
| 11 | `reeval_year` | `smallint` | NULL | - | - |
| 12 | `result_date` | `date` | NULL | - | - |
| 13 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 14 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 15 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 16 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 17 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_drugs` (Table · 42,704건 · 572 MB)

- **역할:** 식약처 의약품 제품 허가정보 상세 (15095677/getDrugPrdtPrmsnDtlInq08)
- **제약조건:** `ck_mfds_drugs_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_drugs_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `mfds_drugs_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_drugs_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_drugs_item_name_not_null` (NOT NULL item_name) · `mfds_drugs_item_seq_not_null` (NOT NULL item_seq) · `mfds_drugs_row_hash_not_null` (NOT NULL row_hash) · `mfds_drugs_updated_at_not_null` (NOT NULL updated_at) · `mfds_drugs_pkey` (PRIMARY KEY (item_seq))
- **인덱스:** `idx_mfds_drugs_atc`, `idx_mfds_drugs_cancel`, `idx_mfds_drugs_change_date`, `idx_mfds_drugs_deleted`, `idx_mfds_drugs_permit_date`, `mfds_drugs_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 2 | `item_name` | `text` | NOT NULL | - | - |
| 3 | `item_eng_name` | `text` | NULL | - | - |
| 4 | `entp_name` | `text` | NULL | - | - |
| 5 | `entp_eng_name` | `text` | NULL | - | - |
| 6 | `entp_no` | `character varying(30)` | NULL | - | - |
| 7 | `biz_reg_no` | `character varying(20)` | NULL | - | 원천: BIZRNO (사업자등록번호) |
| 8 | `consign_manufacturer` | `text` | NULL | - | 원천: CNSGN_MANUF (위탁제조업체) |
| 9 | `etc_otc_code` | `character varying(20)` | NULL | - | - |
| 10 | `permit_kind_name` | `character varying(50)` | NULL | - | - |
| 11 | `product_category` | `character varying(50)` | NULL | - | 원천: MAKE_MATERIAL_FLAG (완제의약품/원료의약품) |
| 12 | `industry_type` | `character varying(100)` | NULL | - | 원천: INDUTY_TYPE (업종 구분) |
| 13 | `new_drug_class` | `character varying(100)` | NULL | - | 원천: NEWDRUG_CLASS_NAME (신약 구분) |
| 14 | `narcotic_kind` | `character varying(100)` | NULL | - | 원천: NARCOTIC_KIND_CODE (마약/향정/한외마약) |
| 15 | `is_rare_drug` | `boolean` | NULL | - | 원천: RARE_DRUG_YN (Y->TRUE, N->FALSE, 공란->NULL) |
| 16 | `atc_code` | `character varying(20)` | NULL | - | - |
| 17 | `cancel_status` | `character varying(20)` | NULL | - | 원천: CANCEL_NAME (정상/취하/유효기간만료/취소 등) |
| 18 | `permit_date` | `date` | NULL | - | 원천: ITEM_PERMIT_DATE |
| 19 | `cancel_date` | `date` | NULL | - | - |
| 20 | `change_date` | `date` | NULL | - | - |
| 21 | `reexam_target` | `text` | NULL | - | - |
| 22 | `reexam_period` | `text` | NULL | - | 원천: REEXAM_DATE (재심사 기간 문자열) |
| 23 | `data_protect_start_date` | `date` | NULL | - | - |
| 24 | `data_protect_end_date` | `date` | NULL | - | - |
| 25 | `change_history` | `text` | NULL | - | 원천: GBN_NAME (변경이력 요약) |
| 26 | `appearance` | `text` | NULL | - | 원천: CHART (성상) |
| 27 | `total_content` | `text` | NULL | - | - |
| 28 | `package_unit` | `text` | NULL | - | 원천: PACK_UNIT (포장단위) |
| 29 | `storage_method` | `text` | NULL | - | - |
| 30 | `validity_period` | `text` | NULL | - | 원천: VALID_TERM (유효기간) |
| 31 | `material_raw` | `text` | NULL | - | 원천: MATERIAL_NAME (원료약품 및 분량 원문) |
| 32 | `main_ingr_kor` | `text` | NULL | - | 원천: MAIN_ITEM_INGR (주성분 한글 원문) |
| 33 | `main_ingr_eng` | `text` | NULL | - | - |
| 34 | `additives_raw` | `text` | NULL | - | 원천: INGR_NAME (첨가제 원문) |
| 35 | `edi_code_raw` | `text` | NULL | - | 원천: EDI_CODE |
| 36 | `barcode_raw` | `text` | NULL | - | 원천: BAR_CODE |
| 37 | `ee_doc_url` | `text` | NULL | - | 원천: EE_DOC_ID (효능효과 PDF URL) |
| 38 | `ud_doc_url` | `text` | NULL | - | 원천: UD_DOC_ID (용법용량 PDF URL) |
| 39 | `nb_doc_url` | `text` | NULL | - | 원천: NB_DOC_ID (주의사항 PDF URL) |
| 40 | `insert_file_url` | `text` | NULL | - | 원천: INSERT_FILE (첨부문서 URL) |
| 41 | `ee_doc_text` | `text` | NULL | - | 원천: EE_DOC_DATA (XML 정제) |
| 42 | `ud_doc_text` | `text` | NULL | - | 원천: UD_DOC_DATA (XML 정제) |
| 43 | `nb_doc_text` | `text` | NULL | - | 원천: NB_DOC_DATA (XML 정제) |
| 44 | `pn_doc_text` | `text` | NULL | - | 원천: PN_DOC_DATA (전문가용 문서 XML 정제) |
| 45 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 46 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 47 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 48 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 49 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_dur_age` (Table · 2,899건 · 2264 kB)

- **역할:** 식약처 DUR 특정연령대금기 (15059486/getSpcifyAgrdeTabooInfoList03)
- **제약조건:** `ck_dur_age_key_hex` (CHECK (((rule_key)::text ~ '^[0-9a-f]{32}$'::text))) · `ck_mfds_dur_age_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_dur_age_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `mfds_dur_age_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_dur_age_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_dur_age_item_seq_not_null` (NOT NULL item_seq) · `mfds_dur_age_row_hash_not_null` (NOT NULL row_hash) · `mfds_dur_age_rule_key_not_null` (NOT NULL rule_key) · `mfds_dur_age_updated_at_not_null` (NOT NULL updated_at) · `mfds_dur_age_pkey` (PRIMARY KEY (rule_key))
- **인덱스:** `idx_mfds_dur_age_ingr`, `idx_mfds_dur_age_item`, `mfds_dur_age_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `rule_key` | `character varying(32)` | NOT NULL | - | - |
| 2 | `type_name` | `text` | NULL | - | - |
| 3 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 4 | `item_name` | `text` | NULL | - | - |
| 5 | `entp_name` | `text` | NULL | - | - |
| 6 | `etc_otc_name` | `text` | NULL | - | - |
| 7 | `class_code` | `text` | NULL | - | - |
| 8 | `class_name` | `text` | NULL | - | - |
| 9 | `appearance` | `text` | NULL | - | 원천: CHART |
| 10 | `form_name` | `text` | NULL | - | - |
| 11 | `mix_type` | `text` | NULL | - | - |
| 12 | `ingr_code` | `text` | NULL | - | - |
| 13 | `ingr_name` | `text` | NULL | - | - |
| 14 | `ingr_eng_name` | `text` | NULL | - | - |
| 15 | `ingr_eng_full_name` | `text` | NULL | - | 원천: INGR_ENG_NAME_FULL |
| 16 | `mix_ingr` | `text` | NULL | - | - |
| 17 | `main_ingr` | `text` | NULL | - | - |
| 18 | `prohibit_content` | `text` | NULL | - | 원천: PROHBT_CONTENT |
| 19 | `remark` | `text` | NULL | - | - |
| 20 | `permit_date` | `date` | NULL | - | 원천: ITEM_PERMIT_DATE |
| 21 | `notice_date` | `date` | NULL | - | 원천: NOTIFICATION_DATE |
| 22 | `change_date` | `date` | NULL | - | - |
| 23 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 26 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_dur_dosage` (Table · 6,436건 · 4400 kB)

- **역할:** 식약처 DUR 용량주의 (15059486/getCpctyAtentInfoList03)
- **제약조건:** `ck_dur_dosage_key_hex` (CHECK (((rule_key)::text ~ '^[0-9a-f]{32}$'::text))) · `ck_mfds_dur_dosage_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_dur_dosage_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `mfds_dur_dosage_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_dur_dosage_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_dur_dosage_item_seq_not_null` (NOT NULL item_seq) · `mfds_dur_dosage_row_hash_not_null` (NOT NULL row_hash) · `mfds_dur_dosage_rule_key_not_null` (NOT NULL rule_key) · `mfds_dur_dosage_updated_at_not_null` (NOT NULL updated_at) · `mfds_dur_dosage_pkey` (PRIMARY KEY (rule_key))
- **인덱스:** `idx_mfds_dur_dosage_ingr`, `idx_mfds_dur_dosage_item`, `mfds_dur_dosage_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `rule_key` | `character varying(32)` | NOT NULL | - | - |
| 2 | `type_name` | `text` | NULL | - | - |
| 3 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 4 | `item_name` | `text` | NULL | - | - |
| 5 | `entp_name` | `text` | NULL | - | - |
| 6 | `etc_otc_name` | `text` | NULL | - | - |
| 7 | `class_code` | `text` | NULL | - | - |
| 8 | `class_name` | `text` | NULL | - | - |
| 9 | `appearance` | `text` | NULL | - | - |
| 10 | `form_name` | `text` | NULL | - | - |
| 11 | `mix_type` | `text` | NULL | - | - |
| 12 | `ingr_code` | `text` | NULL | - | - |
| 13 | `ingr_name` | `text` | NULL | - | - |
| 14 | `ingr_eng_name` | `text` | NULL | - | - |
| 15 | `ingr_eng_full_name` | `text` | NULL | - | - |
| 16 | `mix_ingr` | `text` | NULL | - | - |
| 17 | `main_ingr` | `text` | NULL | - | - |
| 18 | `prohibit_content` | `text` | NULL | - | - |
| 19 | `remark` | `text` | NULL | - | - |
| 20 | `permit_date` | `date` | NULL | - | - |
| 21 | `notice_date` | `date` | NULL | - | - |
| 22 | `change_date` | `date` | NULL | - | - |
| 23 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 26 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_dur_duration` (Table · 461건 · 616 kB)

- **역할:** 식약처 DUR 투여기간주의 (15059486/getMdctnPdAtentInfoList03)
- **제약조건:** `ck_dur_dur_key_hex` (CHECK (((rule_key)::text ~ '^[0-9a-f]{32}$'::text))) · `ck_mfds_dur_duration_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_dur_duration_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `mfds_dur_duration_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_dur_duration_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_dur_duration_item_seq_not_null` (NOT NULL item_seq) · `mfds_dur_duration_row_hash_not_null` (NOT NULL row_hash) · `mfds_dur_duration_rule_key_not_null` (NOT NULL rule_key) · `mfds_dur_duration_updated_at_not_null` (NOT NULL updated_at) · `mfds_dur_duration_pkey` (PRIMARY KEY (rule_key))
- **인덱스:** `idx_mfds_dur_duration_ingr`, `idx_mfds_dur_duration_item`, `mfds_dur_duration_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `rule_key` | `character varying(32)` | NOT NULL | - | - |
| 2 | `type_name` | `text` | NULL | - | - |
| 3 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 4 | `item_name` | `text` | NULL | - | - |
| 5 | `entp_name` | `text` | NULL | - | - |
| 6 | `etc_otc_name` | `text` | NULL | - | - |
| 7 | `class_code` | `text` | NULL | - | - |
| 8 | `class_name` | `text` | NULL | - | - |
| 9 | `appearance` | `text` | NULL | - | - |
| 10 | `form_name` | `text` | NULL | - | - |
| 11 | `mix_type` | `text` | NULL | - | - |
| 12 | `ingr_code` | `text` | NULL | - | - |
| 13 | `ingr_name` | `text` | NULL | - | - |
| 14 | `ingr_eng_name` | `text` | NULL | - | - |
| 15 | `ingr_eng_full_name` | `text` | NULL | - | - |
| 16 | `mix_ingr` | `text` | NULL | - | - |
| 17 | `main_ingr` | `text` | NULL | - | - |
| 18 | `prohibit_content` | `text` | NULL | - | - |
| 19 | `remark` | `text` | NULL | - | - |
| 20 | `permit_date` | `date` | NULL | - | - |
| 21 | `notice_date` | `date` | NULL | - | - |
| 22 | `change_date` | `date` | NULL | - | - |
| 23 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 26 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_dur_efficacy_dup` (Table · 7,099건 · 5968 kB)

- **역할:** 식약처 DUR 효능군중복주의 (15059486/getEfcyDplctInfoList03)
- **제약조건:** `ck_dur_efcy_key_hex` (CHECK (((rule_key)::text ~ '^[0-9a-f]{32}$'::text))) · `ck_mfds_dur_efficacy_dup_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_dur_efficacy_dup_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `mfds_dur_efficacy_dup_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_dur_efficacy_dup_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_dur_efficacy_dup_item_seq_not_null` (NOT NULL item_seq) · `mfds_dur_efficacy_dup_row_hash_not_null` (NOT NULL row_hash) · `mfds_dur_efficacy_dup_rule_key_not_null` (NOT NULL rule_key) · `mfds_dur_efficacy_dup_updated_at_not_null` (NOT NULL updated_at) · `mfds_dur_efficacy_dup_pkey` (PRIMARY KEY (rule_key))
- **인덱스:** `idx_mfds_dur_efcy_group`, `idx_mfds_dur_efcy_ingr`, `idx_mfds_dur_efcy_item`, `mfds_dur_efficacy_dup_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `rule_key` | `character varying(32)` | NOT NULL | - | - |
| 2 | `dur_seq` | `text` | NULL | - | - |
| 3 | `type_name` | `text` | NULL | - | - |
| 4 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 5 | `item_name` | `text` | NULL | - | - |
| 6 | `entp_name` | `text` | NULL | - | - |
| 7 | `biz_reg_no` | `text` | NULL | - | 원천: BIZRNO |
| 8 | `etc_otc_code` | `text` | NULL | - | - |
| 9 | `etc_otc_name` | `text` | NULL | - | - |
| 10 | `class_code` | `text` | NULL | - | - |
| 11 | `class_name` | `text` | NULL | - | - |
| 12 | `appearance` | `text` | NULL | - | 원천: CHART |
| 13 | `form_code` | `text` | NULL | - | - |
| 14 | `form_code_name` | `text` | NULL | - | - |
| 15 | `form_name` | `text` | NULL | - | - |
| 16 | `mix_type` | `text` | NULL | - | 원천: MIX |
| 17 | `ingr_code` | `text` | NULL | - | - |
| 18 | `ingr_name` | `text` | NULL | - | - |
| 19 | `ingr_eng_name` | `text` | NULL | - | - |
| 20 | `ingr_eng_full_name` | `text` | NULL | - | - |
| 21 | `mix_ingr` | `text` | NULL | - | - |
| 22 | `main_ingr` | `text` | NULL | - | - |
| 23 | `effect_group_name` | `text` | NULL | - | 원천: EFFECT_NAME (효능군명) |
| 24 | `series_name` | `text` | NULL | - | 원천: SERS_NAME (계열명) |
| 25 | `prohibit_content` | `text` | NULL | - | 원천: PROHBT_CONTENT |
| 26 | `remark` | `text` | NULL | - | - |
| 27 | `permit_date` | `date` | NULL | - | 원천: ITEM_PERMIT_DATE |
| 28 | `notice_date` | `date` | NULL | - | 원천: NOTIFICATION_DATE |
| 29 | `change_date` | `date` | NULL | - | - |
| 30 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 31 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 32 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 33 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 34 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_dur_elderly` (Table · 2,299건 · 1568 kB)

- **역할:** 식약처 DUR 노인주의 (15059486/getOdsnAtentInfoList03)
- **제약조건:** `ck_dur_elder_key_hex` (CHECK (((rule_key)::text ~ '^[0-9a-f]{32}$'::text))) · `ck_mfds_dur_elderly_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_dur_elderly_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `mfds_dur_elderly_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_dur_elderly_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_dur_elderly_item_seq_not_null` (NOT NULL item_seq) · `mfds_dur_elderly_row_hash_not_null` (NOT NULL row_hash) · `mfds_dur_elderly_rule_key_not_null` (NOT NULL rule_key) · `mfds_dur_elderly_updated_at_not_null` (NOT NULL updated_at) · `mfds_dur_elderly_pkey` (PRIMARY KEY (rule_key))
- **인덱스:** `idx_mfds_dur_elder_ingr`, `idx_mfds_dur_elder_item`, `mfds_dur_elderly_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `rule_key` | `character varying(32)` | NOT NULL | - | - |
| 2 | `type_name` | `text` | NULL | - | - |
| 3 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 4 | `item_name` | `text` | NULL | - | - |
| 5 | `entp_name` | `text` | NULL | - | - |
| 6 | `etc_otc_name` | `text` | NULL | - | - |
| 7 | `class_code` | `text` | NULL | - | - |
| 8 | `class_name` | `text` | NULL | - | - |
| 9 | `appearance` | `text` | NULL | - | - |
| 10 | `form_name` | `text` | NULL | - | - |
| 11 | `mix_type` | `text` | NULL | - | - |
| 12 | `ingr_code` | `text` | NULL | - | - |
| 13 | `ingr_name` | `text` | NULL | - | - |
| 14 | `ingr_eng_name` | `text` | NULL | - | - |
| 15 | `ingr_eng_full_name` | `text` | NULL | - | - |
| 16 | `mix_ingr` | `text` | NULL | - | - |
| 17 | `main_ingr` | `text` | NULL | - | - |
| 18 | `prohibit_content` | `text` | NULL | - | - |
| 19 | `remark` | `text` | NULL | - | - |
| 20 | `permit_date` | `date` | NULL | - | - |
| 21 | `notice_date` | `date` | NULL | - | - |
| 22 | `change_date` | `date` | NULL | - | - |
| 23 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 26 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_dur_ingr_combo` (Table · 2,188건 · 1768 kB)

- **역할:** 식약처 DUR 성분 병용금기 (15056780/getUsjntTabooInfoList02)
- **제약조건:** `ck_dur_combo_key_hex` (CHECK (((combo_key)::text ~ '^[0-9a-f]{32}$'::text))) · `ck_mfds_dur_ingr_combo_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_dur_ingr_combo_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `mfds_dur_ingr_combo_combo_key_not_null` (NOT NULL combo_key) · `mfds_dur_ingr_combo_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_dur_ingr_combo_ingr_code_not_null` (NOT NULL ingr_code) · `mfds_dur_ingr_combo_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_dur_ingr_combo_mixture_ingr_code_not_null` (NOT NULL mixture_ingr_code) · `mfds_dur_ingr_combo_row_hash_not_null` (NOT NULL row_hash) · `mfds_dur_ingr_combo_updated_at_not_null` (NOT NULL updated_at) · `mfds_dur_ingr_combo_pkey` (PRIMARY KEY (combo_key))
- **인덱스:** `idx_mfds_dur_combo_ingr`, `idx_mfds_dur_combo_mix`, `idx_mfds_dur_combo_status`, `mfds_dur_ingr_combo_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `combo_key` | `character varying(32)` | NOT NULL | - | - |
| 2 | `type_name` | `text` | NULL | - | - |
| 3 | `ingr_code` | `character varying(20)` | NOT NULL | - | - |
| 4 | `ingr_kor_name` | `text` | NULL | - | - |
| 5 | `ingr_eng_name` | `text` | NULL | - | - |
| 6 | `mix_type` | `text` | NULL | - | - |
| 7 | `mix_ingr` | `text` | NULL | - | 원천: MIX |
| 8 | `origin_raw` | `text` | NULL | - | 원천: ORI ([Mxxxxxx] 원료코드 목록) |
| 9 | `ingr_class` | `text` | NULL | - | 원천: CLASS |
| 10 | `mixture_ingr_code` | `character varying(20)` | NOT NULL | - | - |
| 11 | `mixture_ingr_kor_name` | `text` | NULL | - | - |
| 12 | `mixture_ingr_eng_name` | `text` | NULL | - | - |
| 13 | `mixture_mix_type` | `text` | NULL | - | - |
| 14 | `mixture_mix_ingr` | `text` | NULL | - | 원천: MIXTURE_MIX |
| 15 | `mixture_origin_raw` | `text` | NULL | - | 원천: MIXTURE_ORI |
| 16 | `mixture_class` | `text` | NULL | - | - |
| 17 | `prohibit_content` | `text` | NULL | - | 원천: PROHBT_CONTENT |
| 18 | `remark` | `text` | NULL | - | - |
| 19 | `status_name` | `character varying(20)` | NULL | - | 원천: DEL_YN (정상/삭제) |
| 20 | `notice_date` | `date` | NULL | - | 원천: NOTIFICATION_DATE |
| 21 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 22 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 23 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 24 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 25 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_dur_ingr_rules` (Table · 3,149건 · 2800 kB)

- **역할:** 식약처 DUR 성분정보 6종(임부등급·1일최대용량·최대투여기간·연령기준·노인·효능군중복) 정형 규칙
- **제약조건:** `ck_mfds_dur_ingr_rules_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_dur_ingr_rules_key` (CHECK (((ingr_rule_key)::text ~ '^[0-9a-f]{32}$'::text))) · `ck_mfds_dur_ingr_rules_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `ck_mfds_dur_ingr_rules_type` (CHECK (((dur_type)::text = ANY (ARRAY[('pregnancy'::character varying)::text, ('dosage'::character varying)::text, ('duration'::character varying)::text, ('elderly'::character varying)::text, ('age'::character varying)::text, ('efficacy_dup'::character varying)::text])))) · `mfds_dur_ingr_rules_dur_type_not_null` (NOT NULL dur_type) · `mfds_dur_ingr_rules_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_dur_ingr_rules_ingr_code_not_null` (NOT NULL ingr_code) · `mfds_dur_ingr_rules_ingr_rule_key_not_null` (NOT NULL ingr_rule_key) · `mfds_dur_ingr_rules_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_dur_ingr_rules_row_hash_not_null` (NOT NULL row_hash) · `mfds_dur_ingr_rules_updated_at_not_null` (NOT NULL updated_at) · `mfds_dur_ingr_rules_pkey` (PRIMARY KEY (ingr_rule_key))
- **인덱스:** `idx_mfds_dur_ingr_rules_lookup`, `mfds_dur_ingr_rules_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `ingr_rule_key` | `character varying(32)` | NOT NULL | - | - |
| 2 | `dur_type` | `character varying(20)` | NOT NULL | - | DUR 규칙 구분(pregnancy/dosage/duration/elderly/age/efficacy_dup) |
| 3 | `dur_seq` | `character varying(30)` | NULL | - | - |
| 4 | `type_name` | `character varying(50)` | NULL | - | - |
| 5 | `ingr_code` | `character varying(20)` | NOT NULL | - | 식약처 DUR 성분코드(Dxxxxxx) |
| 6 | `ingr_name` | `text` | NULL | - | - |
| 7 | `ingr_eng_name` | `text` | NULL | - | - |
| 8 | `mix_type` | `character varying(30)` | NULL | - | - |
| 9 | `mix_ingr` | `text` | NULL | - | - |
| 10 | `ori_ingr` | `text` | NULL | - | - |
| 11 | `class_name` | `text` | NULL | - | - |
| 12 | `form_name` | `text` | NULL | - | - |
| 13 | `grade` | `character varying(30)` | NULL | - | 임부금기 등급(1등급/2등급) |
| 14 | `max_qty` | `text` | NULL | - | 1일 최대 투여용량 기준 |
| 15 | `max_dosage_term` | `character varying(100)` | NULL | - | 최대 투여기간 기준 |
| 16 | `age_base` | `character varying(100)` | NULL | - | 특정연령대 금기 기준 연령 |
| 17 | `effect_code` | `text` | NULL | - | - |
| 18 | `series_name` | `text` | NULL | - | - |
| 19 | `prohibit_content` | `text` | NULL | - | - |
| 20 | `remark` | `text` | NULL | - | - |
| 21 | `status_name` | `character varying(20)` | NULL | - | - |
| 22 | `notice_date` | `date` | NULL | - | - |
| 23 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 26 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_dur_pregnancy` (Table · 22,242건 · 18 MB)

- **역할:** 식약처 DUR 임부금기 (15059486/getPwnmTabooInfoList03)
- **제약조건:** `ck_dur_preg_key_hex` (CHECK (((rule_key)::text ~ '^[0-9a-f]{32}$'::text))) · `ck_mfds_dur_pregnancy_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_dur_pregnancy_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `mfds_dur_pregnancy_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_dur_pregnancy_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_dur_pregnancy_item_seq_not_null` (NOT NULL item_seq) · `mfds_dur_pregnancy_row_hash_not_null` (NOT NULL row_hash) · `mfds_dur_pregnancy_rule_key_not_null` (NOT NULL rule_key) · `mfds_dur_pregnancy_updated_at_not_null` (NOT NULL updated_at) · `mfds_dur_pregnancy_pkey` (PRIMARY KEY (rule_key))
- **인덱스:** `idx_mfds_dur_preg_ingr`, `idx_mfds_dur_preg_item`, `mfds_dur_pregnancy_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `rule_key` | `character varying(32)` | NOT NULL | - | - |
| 2 | `type_name` | `text` | NULL | - | - |
| 3 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 4 | `item_name` | `text` | NULL | - | - |
| 5 | `entp_name` | `text` | NULL | - | - |
| 6 | `etc_otc_name` | `text` | NULL | - | - |
| 7 | `class_code` | `text` | NULL | - | - |
| 8 | `class_name` | `text` | NULL | - | - |
| 9 | `appearance` | `text` | NULL | - | - |
| 10 | `form_name` | `text` | NULL | - | - |
| 11 | `mix_type` | `text` | NULL | - | - |
| 12 | `ingr_code` | `text` | NULL | - | - |
| 13 | `ingr_name` | `text` | NULL | - | - |
| 14 | `ingr_eng_name` | `text` | NULL | - | - |
| 15 | `ingr_eng_full_name` | `text` | NULL | - | - |
| 16 | `mix_ingr` | `text` | NULL | - | - |
| 17 | `main_ingr` | `text` | NULL | - | - |
| 18 | `prohibit_content` | `text` | NULL | - | - |
| 19 | `remark` | `text` | NULL | - | - |
| 20 | `permit_date` | `date` | NULL | - | - |
| 21 | `notice_date` | `date` | NULL | - | - |
| 22 | `change_date` | `date` | NULL | - | - |
| 23 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 26 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_dur_split` (Table · 2,194건 · 1360 kB)

- **역할:** 식약처 DUR 서방정분할주의 (15059486/getSeobangjeongPartitnAtentInfoList03)
- **제약조건:** `ck_dur_split_key_hex` (CHECK (((rule_key)::text ~ '^[0-9a-f]{32}$'::text))) · `ck_mfds_dur_split_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_dur_split_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `mfds_dur_split_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_dur_split_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_dur_split_item_seq_not_null` (NOT NULL item_seq) · `mfds_dur_split_row_hash_not_null` (NOT NULL row_hash) · `mfds_dur_split_rule_key_not_null` (NOT NULL rule_key) · `mfds_dur_split_updated_at_not_null` (NOT NULL updated_at) · `mfds_dur_split_pkey` (PRIMARY KEY (rule_key))
- **인덱스:** `idx_mfds_dur_split_item`, `mfds_dur_split_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `rule_key` | `character varying(32)` | NOT NULL | - | - |
| 2 | `type_name` | `text` | NULL | - | - |
| 3 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 4 | `item_name` | `text` | NULL | - | - |
| 5 | `entp_name` | `text` | NULL | - | - |
| 6 | `biz_reg_no` | `text` | NULL | - | 원천: BIZRNO |
| 7 | `etc_otc_name` | `text` | NULL | - | - |
| 8 | `class_code` | `text` | NULL | - | - |
| 9 | `class_name` | `text` | NULL | - | - |
| 10 | `appearance` | `text` | NULL | - | 원천: CHART |
| 11 | `form_code_name` | `text` | NULL | - | - |
| 12 | `mix_type` | `text` | NULL | - | 원천: MIX |
| 13 | `main_ingr` | `text` | NULL | - | - |
| 14 | `prohibit_content` | `text` | NULL | - | 원천: PROHBT_CONTENT |
| 15 | `remark` | `text` | NULL | - | - |
| 16 | `permit_date` | `date` | NULL | - | 원천: ITEM_PERMIT_DATE |
| 17 | `change_date` | `date` | NULL | - | - |
| 18 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 19 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 20 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 21 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 22 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_safety_letters` (Table · 322건 · 576 kB)

- **역할:** 식약처 의약품 안전성 서한·속보 원문 및 첨부파일 URL
- **제약조건:** `ck_mfds_safety_letters_row_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_safety_letters_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `mfds_safety_letters_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_safety_letters_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_safety_letters_letter_no_not_null` (NOT NULL letter_no) · `mfds_safety_letters_row_hash_not_null` (NOT NULL row_hash) · `mfds_safety_letters_title_not_null` (NOT NULL title) · `mfds_safety_letters_updated_at_not_null` (NOT NULL updated_at) · `mfds_safety_letters_pkey` (PRIMARY KEY (letter_no))
- **인덱스:** `idx_mfds_safety_letters_date`, `mfds_safety_letters_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `letter_no` | `character varying(30)` | NOT NULL | - | - |
| 2 | `title` | `text` | NOT NULL | - | - |
| 3 | `notice_no` | `character varying(60)` | NULL | - | - |
| 4 | `div_code` | `character varying(20)` | NULL | - | - |
| 5 | `div_name` | `character varying(50)` | NULL | - | - |
| 6 | `notice_date` | `date` | NULL | - | - |
| 7 | `open_start_date` | `date` | NULL | - | - |
| 8 | `summary` | `text` | NULL | - | - |
| 9 | `content` | `text` | NULL | - | - |
| 10 | `action_detail` | `text` | NULL | - | - |
| 11 | `dept_name` | `character varying(100)` | NULL | - | - |
| 12 | `attach_file_url` | `text` | NULL | - | - |
| 13 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 14 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 15 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 16 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 17 | `deleted_at` | `timestamp with time zone` | NULL | - | - |

### `src.mfds_supply_shortages` (Table · 722건 · 432 kB)

- **역할:** 식약처 의약품 공급부족 보고 정보(품목기준코드·보고일자·표준코드 목록)
- **제약조건:** `ck_mfds_shortages_hash` (CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))) · `ck_mfds_shortages_key` (CHECK (((shortage_key)::text ~ '^[0-9a-f]{32}$'::text))) · `ck_mfds_shortages_soft_del` (CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))) · `mfds_supply_shortages_first_seen_at_not_null` (NOT NULL first_seen_at) · `mfds_supply_shortages_is_deleted_not_null` (NOT NULL is_deleted) · `mfds_supply_shortages_row_hash_not_null` (NOT NULL row_hash) · `mfds_supply_shortages_shortage_key_not_null` (NOT NULL shortage_key) · `mfds_supply_shortages_updated_at_not_null` (NOT NULL updated_at) · `mfds_supply_shortages_pkey` (PRIMARY KEY (shortage_key))
- **인덱스:** `idx_mfds_supply_shortages_date`, `idx_mfds_supply_shortages_item`, `mfds_supply_shortages_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `shortage_key` | `character varying(32)` | NOT NULL | - | - |
| 2 | `item_seq` | `character varying(20)` | NULL | - | 식약처 품목기준코드 |
| 3 | `item_name` | `text` | NULL | - | - |
| 4 | `entp_name` | `text` | NULL | - | - |
| 5 | `biz_reg_no` | `character varying(20)` | NULL | - | - |
| 6 | `std_codes_raw` | `text` | NULL | - | 연관 표준바코드·보험코드 원문 목록 |
| 7 | `report_date` | `date` | NULL | - | 공급부족 보고일자 |
| 8 | `report_date_raw` | `character varying(30)` | NULL | - | - |
| 9 | `row_hash` | `character varying(64)` | NOT NULL | - | - |
| 10 | `first_seen_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 11 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 12 | `is_deleted` | `boolean` | NOT NULL | false | - |
| 13 | `deleted_at` | `timestamp with time zone` | NULL | - | - |


---

## `core` 스키마 상세 (8개)

### `core.drug_admin_disposition_links` (Table · 101건 · 48 kB)

- **역할:** 국내 허가 의약품(item_seq) ↔ 식약처 행정처분(adm_disps_seq) 다중 품목코드 분해 브리지
- **제약조건:** `ck_admin_disp_link_hash` (CHECK (((row_hash IS NULL) OR ((row_hash)::text ~ '^[0-9a-f]{64}$'::text)))) · `ck_admin_disp_link_type` (CHECK (((match_type)::text = ANY (ARRAY[('ITEM_SEQ'::character varying)::text, ('ENTP_ITEM_NAME'::character varying)::text])))) · `drug_admin_disposition_links_adm_disps_seq_not_null` (NOT NULL adm_disps_seq) · `drug_admin_disposition_links_item_seq_not_null` (NOT NULL item_seq) · `drug_admin_disposition_links_loaded_at_not_null` (NOT NULL loaded_at) · `drug_admin_disposition_links_match_type_not_null` (NOT NULL match_type) · `drug_admin_disposition_links_updated_at_not_null` (NOT NULL updated_at) · `drug_admin_disposition_links_pkey` (PRIMARY KEY (item_seq, adm_disps_seq))
- **인덱스:** `drug_admin_disposition_links_pkey`, `idx_core_admin_disp_links_seq`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 2 | `adm_disps_seq` | `character varying(30)` | NOT NULL | - | - |
| 3 | `match_type` | `character varying(20)` | NOT NULL | - | - |
| 4 | `row_hash` | `character varying(64)` | NULL | - | - |
| 5 | `loaded_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 6 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |

### `core.drug_disease_links` (Table · 167,645건 · 36 MB)

- **역할:** 식약처 허가 효능·효과 텍스트 기반 연관 KCD 상병코드 매핑 테이블
- **제약조건:** `ck_disease_row_hash` (CHECK (((row_hash IS NULL) OR ((row_hash)::text ~ '^[0-9a-f]{64}$'::text)))) · `ck_disease_score` (CHECK ((match_score >= 0))) · `ck_disease_source` (CHECK (((match_source)::text = ANY (ARRAY[('PRIMARY'::character varying)::text, ('SYNONYM'::character varying)::text])))) · `drug_disease_links_disease_code_not_null` (NOT NULL disease_code) · `drug_disease_links_item_seq_not_null` (NOT NULL item_seq) · `drug_disease_links_loaded_at_not_null` (NOT NULL loaded_at) · `drug_disease_links_match_score_not_null` (NOT NULL match_score) · `drug_disease_links_match_source_not_null` (NOT NULL match_source) · `drug_disease_links_matched_term_not_null` (NOT NULL matched_term) · `drug_disease_links_updated_at_not_null` (NOT NULL updated_at) · `drug_disease_links_pkey` (PRIMARY KEY (item_seq, disease_code))
- **인덱스:** `drug_disease_links_pkey`, `idx_core_disease_code`, `idx_core_disease_item`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 2 | `disease_code` | `character varying(20)` | NOT NULL | - | - |
| 3 | `matched_term` | `text` | NOT NULL | - | - |
| 4 | `match_source` | `character varying(10)` | NOT NULL | - | - |
| 5 | `match_score` | `smallint` | NOT NULL | - | - |
| 6 | `row_hash` | `character varying(64)` | NULL | - | - |
| 7 | `loaded_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 8 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |

### `core.drug_ingredients` (Table · 391,397건 · 123 MB)

- **역할:** 식약처 허가 주성분·첨가제 및 원료코드(Mxxxxxx) 분리 파생 테이블
- **제약조건:** `ck_ingr_order` (CHECK ((display_order >= 1))) · `ck_ingr_role` (CHECK (((role)::text = ANY (ARRAY[('MAIN'::character varying)::text, ('ADDITIVE'::character varying)::text])))) · `ck_ingr_row_hash` (CHECK (((row_hash IS NULL) OR ((row_hash)::text ~ '^[0-9a-f]{64}$'::text)))) · `drug_ingredients_display_order_not_null` (NOT NULL display_order) · `drug_ingredients_ingr_name_not_null` (NOT NULL ingr_name) · `drug_ingredients_item_seq_not_null` (NOT NULL item_seq) · `drug_ingredients_loaded_at_not_null` (NOT NULL loaded_at) · `drug_ingredients_raw_code_not_null` (NOT NULL raw_code) · `drug_ingredients_role_not_null` (NOT NULL role) · `drug_ingredients_updated_at_not_null` (NOT NULL updated_at) · `drug_ingredients_pkey` (PRIMARY KEY (item_seq, role, raw_code, ingr_name))
- **인덱스:** `drug_ingredients_pkey`, `idx_core_ingr_item_role`, `idx_core_ingr_name_trgm`, `idx_core_ingr_raw_code`, `idx_core_ingr_role_name`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 2 | `role` | `character varying(10)` | NOT NULL | - | - |
| 3 | `raw_code` | `character varying(20)` | NOT NULL | ''::character varying | - |
| 4 | `ingr_name` | `text` | NOT NULL | - | - |
| 5 | `display_order` | `smallint` | NOT NULL | - | - |
| 6 | `row_hash` | `character varying(64)` | NULL | - | - |
| 7 | `loaded_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 8 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |

### `core.drug_materials` (Table · 94,007건 · 23 MB)

- **역할:** 식약처 원료약품 및 분량 원문(material_raw) 정형 파생 테이블
- **제약조건:** `ck_materials_row_hash` (CHECK (((row_hash IS NULL) OR ((row_hash)::text ~ '^[0-9a-f]{64}$'::text)))) · `ck_materials_seq` (CHECK ((seq_no >= 1))) · `drug_materials_ingr_name_not_null` (NOT NULL ingr_name) · `drug_materials_item_seq_not_null` (NOT NULL item_seq) · `drug_materials_loaded_at_not_null` (NOT NULL loaded_at) · `drug_materials_seq_no_not_null` (NOT NULL seq_no) · `drug_materials_updated_at_not_null` (NOT NULL updated_at) · `drug_materials_pkey` (PRIMARY KEY (item_seq, seq_no))
- **인덱스:** `drug_materials_pkey`, `idx_core_materials_name`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 2 | `seq_no` | `smallint` | NOT NULL | - | - |
| 3 | `total_qty` | `text` | NULL | - | - |
| 4 | `ingr_name` | `text` | NOT NULL | - | - |
| 5 | `amount` | `character varying(100)` | NULL | - | - |
| 6 | `unit` | `character varying(100)` | NULL | - | - |
| 7 | `standard` | `character varying(100)` | NULL | - | - |
| 8 | `ingr_info` | `text` | NULL | - | - |
| 9 | `row_hash` | `character varying(64)` | NULL | - | - |
| 10 | `loaded_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 11 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |

### `core.drug_monograph_links` (Table · 46,908건 · 11 MB)

- **역할:** 국내 품목(item_seq)과 OpenFDA 성분 모노그래프(src.ext_ingr_monographs) N:M 브릿지
- **제약조건:** `ck_mono_order` (CHECK ((display_order >= 1))) · `ck_mono_row_hash` (CHECK (((row_hash IS NULL) OR ((row_hash)::text ~ '^[0-9a-f]{64}$'::text)))) · `drug_monograph_links_display_order_not_null` (NOT NULL display_order) · `drug_monograph_links_item_seq_not_null` (NOT NULL item_seq) · `drug_monograph_links_loaded_at_not_null` (NOT NULL loaded_at) · `drug_monograph_links_monograph_key_not_null` (NOT NULL monograph_key) · `drug_monograph_links_raw_ingr_norm_not_null` (NOT NULL raw_ingr_norm) · `drug_monograph_links_updated_at_not_null` (NOT NULL updated_at) · `drug_monograph_links_pkey` (PRIMARY KEY (item_seq, monograph_key))
- **인덱스:** `drug_monograph_links_pkey`, `idx_core_mono_links_item`, `idx_core_mono_links_key`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 2 | `monograph_key` | `character varying(255)` | NOT NULL | - | - |
| 3 | `raw_ingr_norm` | `character varying(255)` | NOT NULL | - | - |
| 4 | `display_order` | `smallint` | NOT NULL | 1 | - |
| 5 | `row_hash` | `character varying(64)` | NULL | - | - |
| 6 | `loaded_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 7 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |

### `core.drug_safety_letter_links` (Table · 20,682건 · 4040 kB)

- **역할:** 국내 품목(item_seq) ↔ 식약처 안전성 서한(letter_no) 제품명·주성분 매핑 브리지
- **제약조건:** `ck_safety_link_hash` (CHECK (((row_hash IS NULL) OR ((row_hash)::text ~ '^[0-9a-f]{64}$'::text)))) · `ck_safety_link_type` (CHECK (((match_type)::text = ANY (ARRAY[('ITEM_NAME'::character varying)::text, ('INGREDIENT'::character varying)::text])))) · `drug_safety_letter_links_item_seq_not_null` (NOT NULL item_seq) · `drug_safety_letter_links_letter_no_not_null` (NOT NULL letter_no) · `drug_safety_letter_links_loaded_at_not_null` (NOT NULL loaded_at) · `drug_safety_letter_links_match_type_not_null` (NOT NULL match_type) · `drug_safety_letter_links_matched_term_not_null` (NOT NULL matched_term) · `drug_safety_letter_links_updated_at_not_null` (NOT NULL updated_at) · `drug_safety_letter_links_pkey` (PRIMARY KEY (item_seq, letter_no))
- **인덱스:** `drug_safety_letter_links_pkey`, `idx_core_safety_links_letter`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 2 | `letter_no` | `character varying(30)` | NOT NULL | - | - |
| 3 | `matched_term` | `text` | NOT NULL | - | - |
| 4 | `match_type` | `character varying(20)` | NOT NULL | - | - |
| 5 | `row_hash` | `character varying(64)` | NULL | - | - |
| 6 | `loaded_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 7 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |

### `core.drug_sections` (Table · 484,744건 · 971 MB)

- **역할:** 식약처 허가 원문(EE/UD/NB/PN) 섹션 구조화 및 신·간장애 스니펫 파생 테이블
- **제약조건:** `ck_sections_doc_type` (CHECK (((doc_type)::text = ANY (ARRAY[('EE'::character varying)::text, ('UD'::character varying)::text, ('NB'::character varying)::text, ('PN'::character varying)::text])))) · `ck_sections_group` (CHECK (((section_group)::text = ANY (ARRAY[('SUMMARY'::character varying)::text, ('DETAIL'::character varying)::text])))) · `ck_sections_hepatic_flag` (CHECK ((((NOT has_hepatic_info) AND (hepatic_snippet IS NULL)) OR (has_hepatic_info AND (hepatic_snippet IS NOT NULL) AND (btrim(hepatic_snippet) <> ''::text))))) · `ck_sections_renal_flag` (CHECK ((((NOT has_renal_info) AND (renal_snippet IS NULL)) OR (has_renal_info AND (renal_snippet IS NOT NULL) AND (btrim(renal_snippet) <> ''::text))))) · `ck_sections_row_hash` (CHECK (((row_hash IS NULL) OR ((row_hash)::text ~ '^[0-9a-f]{64}$'::text)))) · `ck_sections_seq` (CHECK ((section_seq >= 1))) · `drug_sections_content_not_null` (NOT NULL content) · `drug_sections_doc_type_not_null` (NOT NULL doc_type) · `drug_sections_has_hepatic_info_not_null` (NOT NULL has_hepatic_info) · `drug_sections_has_renal_info_not_null` (NOT NULL has_renal_info) · `drug_sections_item_seq_not_null` (NOT NULL item_seq) · `drug_sections_loaded_at_not_null` (NOT NULL loaded_at) · `drug_sections_section_code_not_null` (NOT NULL section_code) · `drug_sections_section_group_not_null` (NOT NULL section_group) · `drug_sections_section_seq_not_null` (NOT NULL section_seq) · `drug_sections_section_title_not_null` (NOT NULL section_title) · `drug_sections_updated_at_not_null` (NOT NULL updated_at) · `drug_sections_pkey` (PRIMARY KEY (item_seq, doc_type, section_seq))
- **인덱스:** `drug_sections_pkey`, `idx_core_sections_code`, `idx_core_sections_hepatic`, `idx_core_sections_item_group`, `idx_core_sections_renal`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NOT NULL | - | - |
| 2 | `doc_type` | `character varying(10)` | NOT NULL | - | - |
| 3 | `section_seq` | `smallint` | NOT NULL | - | - |
| 4 | `section_code` | `character varying(30)` | NOT NULL | - | - |
| 5 | `section_group` | `character varying(10)` | NOT NULL | - | - |
| 6 | `section_title` | `text` | NOT NULL | - | - |
| 7 | `content` | `text` | NOT NULL | - | - |
| 8 | `has_renal_info` | `boolean` | NOT NULL | false | - |
| 9 | `has_hepatic_info` | `boolean` | NOT NULL | false | - |
| 10 | `renal_snippet` | `text` | NULL | - | - |
| 11 | `hepatic_snippet` | `text` | NULL | - | - |
| 12 | `row_hash` | `character varying(64)` | NULL | - | - |
| 13 | `loaded_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 14 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 15 | `content_html` | `text` | NULL | - | 식약처 공식 XML 표(<table>) nh3 살균 HTML (표 포함 섹션 전용) |

### `core.ingr_monograph_summaries` (Table · 0건 · 16 kB)

- **역할:** OpenFDA 성분 모노그래프 국문 구조화 요약 저장 테이블 (src 원천 계층과 분리)
- **제약조건:** `ck_mono_sum_row_hash` (CHECK (((row_hash IS NULL) OR ((row_hash)::text ~ '^[0-9a-f]{64}$'::text)))) · `ingr_monograph_summaries_loaded_at_not_null` (NOT NULL loaded_at) · `ingr_monograph_summaries_monograph_key_not_null` (NOT NULL monograph_key) · `ingr_monograph_summaries_summary_kor_not_null` (NOT NULL summary_kor) · `ingr_monograph_summaries_updated_at_not_null` (NOT NULL updated_at) · `ingr_monograph_summaries_pkey` (PRIMARY KEY (monograph_key))
- **인덱스:** `ingr_monograph_summaries_pkey`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `monograph_key` | `character varying(255)` | NOT NULL | - | - |
| 2 | `summary_kor` | `jsonb` | NOT NULL | - | - |
| 3 | `model_name` | `character varying(64)` | NULL | - | - |
| 4 | `row_hash` | `character varying(64)` | NULL | - | - |
| 5 | `loaded_at` | `timestamp with time zone` | NOT NULL | now() | - |
| 6 | `updated_at` | `timestamp with time zone` | NOT NULL | now() | - |


---

## `gold` 스키마 상세 (36개)

### `gold.mv_drug_code_packages` (MATVIEW · 312,086건 · 81 MB)

- **역할:** [마트] 포장 단위 표준바코드(KD)·보험코드(EDI)·약가 결합 마트
- **인덱스:** `idx_gold_mv_drug_code_packages_edi`, `idx_gold_mv_drug_code_packages_item`, `idx_gold_mv_drug_code_packages_pk`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | - |
| 2 | `kd_barcode` | `character varying(13)` | NULL | - | - |
| 3 | `rep_kd_barcode` | `character varying(13)` | NULL | - | - |
| 4 | `edi_code` | `character varying(9)` | NULL | - | - |
| 5 | `std_name` | `text` | NULL | - | - |
| 6 | `drug_spec` | `text` | NULL | - | - |
| 7 | `pack_total_qty` | `integer` | NULL | - | - |
| 8 | `pack_form` | `text` | NULL | - | - |
| 9 | `hira_pay_type` | `character varying(20)` | NULL | - | - |
| 10 | `hira_max_price` | `bigint` | NULL | - | - |
| 11 | `hira_spec` | `character varying(50)` | NULL | - | - |
| 12 | `hira_unit` | `character varying(30)` | NULL | - | - |
| 13 | `subst_possible_type` | `character varying(30)` | NULL | - | - |
| 14 | `sell_expect_date` | `date` | NULL | - | - |
| 15 | `low_price_ess_type` | `character varying(30)` | NULL | - | - |
| 16 | `special_mgmt_type` | `character varying(60)` | NULL | - | - |
| 17 | `is_safety_otc` | `boolean` | NULL | - | - |
| 18 | `is_special_drug` | `boolean` | NULL | - | - |
| 19 | `apply_start_date` | `date` | NULL | - | - |
| 20 | `apply_end_date` | `date` | NULL | - | - |

### `gold.mv_drug_dur_combo` (MATVIEW · 90,808건 · 35 MB)

- **역할:** [마트] 품목 기준 병용금기 성분 쌍 (양방향 전개·remark 우선)
- **인덱스:** `idx_gold_mv_drug_dur_combo_base`, `idx_gold_mv_drug_dur_combo_item`, `idx_gold_mv_drug_dur_combo_pk`, `idx_gold_mv_drug_dur_combo_target`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | - |
| 2 | `item_name` | `text` | NULL | - | - |
| 3 | `combo_key` | `character varying(32)` | NULL | - | - |
| 4 | `base_ingr_code` | `character varying(20)` | NULL | - | - |
| 5 | `base_ingr_kor_name` | `text` | NULL | - | - |
| 6 | `target_ingr_code` | `character varying(20)` | NULL | - | - |
| 7 | `target_ingr_kor_name` | `text` | NULL | - | - |
| 8 | `target_ingr_eng_name` | `text` | NULL | - | - |
| 9 | `target_class` | `text` | NULL | - | - |
| 10 | `prohibit_content` | `text` | NULL | - | - |
| 11 | `remark` | `text` | NULL | - | - |
| 12 | `notice_date` | `date` | NULL | - | - |

### `gold.mv_drug_flags` (MATVIEW · 42,653건 · 8472 kB)

- **역할:** [마트] 품목별 1:N 하위 보유 건수·임상 플래그·주의 첨가제 8종 사전 집계 (팬아웃 차단)
- **인덱스:** `idx_gold_mv_drug_flags_active_recall`, `idx_gold_mv_drug_flags_admin_disp`, `idx_gold_mv_drug_flags_monograph`, `idx_gold_mv_drug_flags_pk`, `idx_gold_mv_drug_flags_shortage`, `idx_gold_mv_drug_flags_supply_target`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | - |
| 2 | `recall_count` | `integer` | NULL | - | - |
| 3 | `has_active_recall` | `boolean` | NULL | - | - |
| 4 | `latest_recall_date` | `date` | NULL | - | - |
| 5 | `has_renal_info` | `boolean` | NULL | - | - |
| 6 | `has_hepatic_info` | `boolean` | NULL | - | - |
| 7 | `parsed_main_ingr_count` | `integer` | NULL | - | - |
| 8 | `additive_count` | `integer` | NULL | - | - |
| 9 | `dur_combo_count` | `integer` | NULL | - | - |
| 10 | `disease_link_count` | `integer` | NULL | - | - |
| 11 | `monograph_count` | `integer` | NULL | - | - |
| 12 | `has_monograph` | `boolean` | NULL | - | - |
| 13 | `bundle_count` | `integer` | NULL | - | - |
| 14 | `patent_count` | `integer` | NULL | - | - |
| 15 | `reval_count` | `integer` | NULL | - | - |
| 16 | `safety_letter_count` | `integer` | NULL | - | - |
| 17 | `supply_shortage_count` | `integer` | NULL | - | - |
| 18 | `has_recent_supply_shortage` | `boolean` | NULL | - | - |
| 19 | `latest_supply_shortage_date` | `date` | NULL | - | - |
| 20 | `is_supply_report_target` | `boolean` | NULL | - | - |
| 21 | `supply_report_year` | `smallint` | NULL | - | - |
| 22 | `admin_disposition_count` | `integer` | NULL | - | - |
| 23 | `has_active_admin_disposition` | `boolean` | NULL | - | - |
| 24 | `caution_additive_codes` | `text[]` | NULL | - | - |

### `gold.mv_drug_master` (MATVIEW · 42,653건 · 74 MB)

- **역할:** [마트] 품목 통합 마스터 (허가·업체·자료보호·주성분·약가·ATC·제형·대표이미지·DUR 요약)
- **인덱스:** `idx_gold_mv_drug_master_active`, `idx_gold_mv_drug_master_atc`, `idx_gold_mv_drug_master_atc_lvl4`, `idx_gold_mv_drug_master_atc_name_trgm`, `idx_gold_mv_drug_master_cancel_date`, `idx_gold_mv_drug_master_change_date`, `idx_gold_mv_drug_master_class_name_trgm`, `idx_gold_mv_drug_master_data_protect`, `idx_gold_mv_drug_master_edi`, `idx_gold_mv_drug_master_entp_btrim`, `idx_gold_mv_drug_master_entp_name_trgm`, `idx_gold_mv_drug_master_hira_ingr_trgm`, `idx_gold_mv_drug_master_ingr`, `idx_gold_mv_drug_master_ingr_base`, `idx_gold_mv_drug_master_ingr_eng_trgm`, `idx_gold_mv_drug_master_ingr_kor_trgm`, `idx_gold_mv_drug_master_item_eng_trgm`, `idx_gold_mv_drug_master_item_name_trgm`, `idx_gold_mv_drug_master_kfdc_class`, `idx_gold_mv_drug_master_meft_div`, `idx_gold_mv_drug_master_pill_shape_color`, `idx_gold_mv_drug_master_pk`, `idx_gold_mv_drug_master_price_apply`, `idx_gold_mv_drug_master_print_back_trgm`, `idx_gold_mv_drug_master_print_front_trgm`, `idx_gold_mv_drug_master_rank`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | - |
| 2 | `item_name` | `text` | NULL | - | - |
| 3 | `item_eng_name` | `text` | NULL | - | - |
| 4 | `entp_name` | `text` | NULL | - | - |
| 5 | `entp_eng_name` | `text` | NULL | - | - |
| 6 | `entp_no` | `character varying(30)` | NULL | - | - |
| 7 | `biz_reg_no` | `character varying(20)` | NULL | - | - |
| 8 | `etc_otc_name` | `text` | NULL | - | - |
| 9 | `cancel_status` | `character varying(20)` | NULL | - | - |
| 10 | `is_active_permit` | `boolean` | NULL | - | - |
| 11 | `permit_date` | `date` | NULL | - | - |
| 12 | `cancel_date` | `date` | NULL | - | - |
| 13 | `change_date` | `date` | NULL | - | - |
| 14 | `data_protect_start_date` | `date` | NULL | - | - |
| 15 | `data_protect_end_date` | `date` | NULL | - | - |
| 16 | `is_rare_drug` | `boolean` | NULL | - | - |
| 17 | `appearance` | `text` | NULL | - | - |
| 18 | `package_unit` | `text` | NULL | - | - |
| 19 | `storage_method` | `text` | NULL | - | - |
| 20 | `validity_period` | `text` | NULL | - | - |
| 21 | `main_ingr_kor` | `text` | NULL | - | - |
| 22 | `main_ingr_eng` | `text` | NULL | - | - |
| 23 | `main_ingr_count` | `integer` | NULL | - | - |
| 24 | `edi_code` | `character varying` | NULL | - | - |
| 25 | `pay_type` | `character varying(20)` | NULL | - | - |
| 26 | `max_price` | `bigint` | NULL | - | - |
| 27 | `price_apply_date` | `date` | NULL | - | - |
| 28 | `hira_spec` | `character varying(50)` | NULL | - | - |
| 29 | `hira_unit` | `character varying(30)` | NULL | - | - |
| 30 | `subst_possible_type` | `character varying(30)` | NULL | - | - |
| 31 | `edi_count` | `integer` | NULL | - | - |
| 32 | `barcode_count` | `integer` | NULL | - | - |
| 33 | `ingr_code` | `character varying` | NULL | - | - |
| 34 | `ingr_base_code` | `text` | NULL | - | - |
| 35 | `kfdc_class_no` | `text` | NULL | - | - |
| 36 | `meft_div_no` | `text` | NULL | - | - |
| 37 | `class_name` | `text` | NULL | - | - |
| 38 | `route` | `character varying` | NULL | - | - |
| 39 | `form_name` | `text` | NULL | - | - |
| 40 | `hira_ingr_summary` | `text` | NULL | - | - |
| 41 | `atc_code` | `text` | NULL | - | - |
| 42 | `atc_lvl4` | `text` | NULL | - | - |
| 43 | `atc_name` | `text` | NULL | - | - |
| 44 | `item_image` | `text` | NULL | - | - |
| 45 | `has_pill_ident` | `boolean` | NULL | - | - |
| 46 | `drug_shape` | `text` | NULL | - | - |
| 47 | `color_front` | `text` | NULL | - | - |
| 48 | `color_back` | `text` | NULL | - | - |
| 49 | `print_front` | `text` | NULL | - | - |
| 50 | `print_back` | `text` | NULL | - | - |
| 51 | `line_front` | `text` | NULL | - | - |
| 52 | `line_back` | `text` | NULL | - | - |
| 53 | `length_long` | `text` | NULL | - | - |
| 54 | `length_short` | `text` | NULL | - | - |
| 55 | `thickness` | `text` | NULL | - | - |
| 56 | `has_easy_guide` | `boolean` | NULL | - | - |
| 57 | `is_bioeq` | `boolean` | NULL | - | - |
| 58 | `is_comp_drug` | `boolean` | NULL | - | - |
| 59 | `consign_manufacturer` | `text` | NULL | - | - |
| 60 | `permit_kind_name` | `character varying(50)` | NULL | - | - |
| 61 | `product_category` | `character varying(50)` | NULL | - | - |
| 62 | `industry_type` | `character varying(100)` | NULL | - | - |
| 63 | `new_drug_class` | `character varying(100)` | NULL | - | - |
| 64 | `narcotic_kind` | `character varying(100)` | NULL | - | - |
| 65 | `is_narcotic` | `boolean` | NULL | - | - |
| 66 | `is_new_drug` | `boolean` | NULL | - | - |
| 67 | `is_imported` | `boolean` | NULL | - | - |
| 68 | `has_pn_doc` | `boolean` | NULL | - | - |
| 69 | `dur_rule_count` | `integer` | NULL | - | - |
| 70 | `dur_type_codes` | `text[]` | NULL | - | - |
| 71 | `dur_type_names` | `text[]` | NULL | - | - |
| 72 | `has_dur_pregnancy` | `boolean` | NULL | - | - |
| 73 | `has_dur_age` | `boolean` | NULL | - | - |
| 74 | `has_dur_elderly` | `boolean` | NULL | - | - |
| 75 | `has_dur_dosage` | `boolean` | NULL | - | - |
| 76 | `has_dur_duration` | `boolean` | NULL | - | - |
| 77 | `has_dur_efficacy_dup` | `boolean` | NULL | - | - |
| 78 | `has_dur_split` | `boolean` | NULL | - | - |
| 79 | `rank_score` | `double precision` | NULL | - | - |

### `gold.mv_dur_ingr_drugs` (MATVIEW · 17,141건 · 2304 kB)

- **역할:** [마트] DUR 성분코드별 정상 품목 역매핑 (다제 DUR·병용 품목용)
- **인덱스:** `idx_gold_mv_dur_ingr_drugs_item`, `idx_gold_mv_dur_ingr_drugs_pk`

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `dur_ingr_code` | `character varying(20)` | NULL | - | - |
| 2 | `item_seq` | `character varying(20)` | NULL | - | - |

### `gold.v_admin_dispositions` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 식약처 의약품 행정처분 전체 목록 및 연결 의약품 요약

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `adm_disps_seq` | `character varying(30)` | NULL | - | - |
| 2 | `entp_name` | `text` | NULL | - | - |
| 3 | `entp_addr` | `text` | NULL | - | - |
| 4 | `entp_no` | `character varying(30)` | NULL | - | - |
| 5 | `biz_reg_no` | `character varying(20)` | NULL | - | - |
| 6 | `item_name_raw` | `text` | NULL | - | - |
| 7 | `item_seq_raw` | `text` | NULL | - | - |
| 8 | `violated_law` | `text` | NULL | - | - |
| 9 | `disposition_detail` | `text` | NULL | - | - |
| 10 | `settle_date` | `date` | NULL | - | - |
| 11 | `open_end_date` | `date` | NULL | - | - |
| 12 | `is_active` | `boolean` | NULL | - | - |
| 13 | `linked_drug_count` | `integer` | NULL | - | - |
| 14 | `linked_drugs` | `jsonb` | NULL | - | - |

### `gold.v_disease_master` (VIEW · 뷰(가상) · -)

- **역할:** [보조 뷰] 심평원 KCD 상병마스터 활성 사전 뷰 (하위 세부코드 계층 조회용)

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `disease_code` | `character varying(20)` | NULL | - | - |
| 2 | `disease_cat3` | `character varying(3)` | NULL | - | - |
| 3 | `disease_kor_name` | `text` | NULL | - | - |
| 4 | `disease_eng_name` | `text` | NULL | - | - |
| 5 | `synonyms_kor` | `text` | NULL | - | - |
| 6 | `synonyms_eng` | `text` | NULL | - | - |
| 7 | `complete_flag` | `character varying(10)` | NULL | - | - |
| 8 | `main_disease_flag` | `character varying(20)` | NULL | - | - |
| 9 | `sex_type` | `character varying(20)` | NULL | - | - |
| 10 | `min_age` | `character varying(20)` | NULL | - | - |
| 11 | `max_age` | `character varying(20)` | NULL | - | - |
| 12 | `med_type` | `character varying(30)` | NULL | - | - |
| 13 | `infect_type` | `character varying(30)` | NULL | - | - |

### `gold.v_drug_admin_dispositions` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 품목별 연관 식약처 의약품 행정처분 이력

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | - |
| 2 | `match_type` | `character varying(20)` | NULL | - | - |
| 3 | `adm_disps_seq` | `character varying(30)` | NULL | - | - |
| 4 | `entp_name` | `text` | NULL | - | - |
| 5 | `entp_addr` | `text` | NULL | - | - |
| 6 | `entp_no` | `character varying(30)` | NULL | - | - |
| 7 | `biz_reg_no` | `character varying(20)` | NULL | - | - |
| 8 | `item_name_raw` | `text` | NULL | - | - |
| 9 | `violated_law` | `text` | NULL | - | - |
| 10 | `disposition_detail` | `text` | NULL | - | - |
| 11 | `settle_date` | `date` | NULL | - | - |
| 12 | `open_end_date` | `date` | NULL | - | - |
| 13 | `is_active` | `boolean` | NULL | - | - |

### `gold.v_drug_alternatives` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 동일성분·동일약효 대체가능 의약품 및 안심 대체조제·주의 첨가제 결합 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `source_item_seq` | `character varying(20)` | NULL | - | - |
| 2 | `alt_type` | `text` | NULL | - | - |
| 3 | `match_key` | `character varying` | NULL | - | - |
| 4 | `alt_item_seq` | `character varying(20)` | NULL | - | - |
| 5 | `alt_item_name` | `text` | NULL | - | - |
| 6 | `alt_entp_name` | `text` | NULL | - | - |
| 7 | `alt_etc_otc_name` | `text` | NULL | - | - |
| 8 | `alt_edi_code` | `character varying` | NULL | - | - |
| 9 | `alt_pay_type` | `character varying(20)` | NULL | - | - |
| 10 | `alt_max_price` | `bigint` | NULL | - | - |
| 11 | `alt_ingr_code` | `character varying` | NULL | - | - |
| 12 | `alt_atc_code` | `text` | NULL | - | - |
| 13 | `alt_item_image` | `text` | NULL | - | - |
| 14 | `alt_is_bioeq` | `boolean` | NULL | - | - |
| 15 | `alt_is_comp_drug` | `boolean` | NULL | - | - |
| 16 | `source_max_price` | `bigint` | NULL | - | - |
| 17 | `price_diff` | `bigint` | NULL | - | - |
| 18 | `alt_hira_ingr_summary` | `text` | NULL | - | - |
| 19 | `alt_rank_score` | `double precision` | NULL | - | - |
| 20 | `alt_is_same_bundle` | `boolean` | NULL | - | - |
| 21 | `alt_subst_possible_type` | `character varying(30)` | NULL | - | - |
| 22 | `alt_has_active_recall` | `boolean` | NULL | - | - |
| 23 | `alt_has_recent_supply_shortage` | `boolean` | NULL | - | - |
| 24 | `alt_latest_supply_shortage_date` | `date` | NULL | - | - |
| 25 | `alt_additive_count` | `integer` | NULL | - | - |
| 26 | `alt_caution_additive_codes` | `text[]` | NULL | - | - |

### `gold.v_drug_bundles` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 묶음의약품(위수탁·동일 제조소 대표 및 쌍둥이약 클러스터) 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `cluster_trust_seq` | `character varying(20)` | NULL | - | - |
| 2 | `member_item_seq` | `character varying(20)` | NULL | - | - |
| 3 | `member_role` | `text` | NULL | - | - |
| 4 | `manuf_name` | `text` | NULL | - | - |
| 5 | `trust_main_ingr` | `text` | NULL | - | - |
| 6 | `member_item_name` | `text` | NULL | - | - |
| 7 | `member_entp_name` | `text` | NULL | - | - |
| 8 | `member_etc_otc_name` | `text` | NULL | - | - |
| 9 | `member_edi_code` | `character varying` | NULL | - | - |
| 10 | `member_pay_type` | `character varying(20)` | NULL | - | - |
| 11 | `member_max_price` | `bigint` | NULL | - | - |
| 12 | `member_permit_date` | `date` | NULL | - | - |
| 13 | `member_cancel_status` | `character varying` | NULL | - | - |
| 14 | `member_is_active_permit` | `boolean` | NULL | - | - |
| 15 | `member_is_bioeq` | `boolean` | NULL | - | - |
| 16 | `member_is_comp_drug` | `boolean` | NULL | - | - |
| 17 | `member_item_image` | `text` | NULL | - | - |
| 18 | `member_subst_possible_type` | `character varying(30)` | NULL | - | - |
| 19 | `member_has_active_recall` | `boolean` | NULL | - | - |
| 20 | `member_has_recent_supply_shortage` | `boolean` | NULL | - | - |

### `gold.v_drug_code_packages` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 포장별 표준바코드(KD)·보험코드(EDI)·급여·약가 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | - |
| 2 | `kd_barcode` | `character varying(13)` | NULL | - | - |
| 3 | `rep_kd_barcode` | `character varying(13)` | NULL | - | - |
| 4 | `edi_code` | `character varying(9)` | NULL | - | - |
| 5 | `std_name` | `text` | NULL | - | - |
| 6 | `drug_spec` | `text` | NULL | - | - |
| 7 | `pack_total_qty` | `integer` | NULL | - | - |
| 8 | `pack_form` | `text` | NULL | - | - |
| 9 | `hira_pay_type` | `character varying(20)` | NULL | - | - |
| 10 | `hira_max_price` | `bigint` | NULL | - | - |
| 11 | `hira_spec` | `character varying(50)` | NULL | - | - |
| 12 | `hira_unit` | `character varying(30)` | NULL | - | - |
| 13 | `subst_possible_type` | `character varying(30)` | NULL | - | - |
| 14 | `sell_expect_date` | `date` | NULL | - | - |
| 15 | `low_price_ess_type` | `character varying(30)` | NULL | - | - |
| 16 | `special_mgmt_type` | `character varying(60)` | NULL | - | - |
| 17 | `is_safety_otc` | `boolean` | NULL | - | - |
| 18 | `is_special_drug` | `boolean` | NULL | - | - |
| 19 | `apply_start_date` | `date` | NULL | - | - |
| 20 | `apply_end_date` | `date` | NULL | - | - |

### `gold.v_drug_detail` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 품목 단건 상세 히어로·허가·변경이력·대조약·생동성 통합 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | - |
| 2 | `item_name` | `text` | NULL | - | - |
| 3 | `item_eng_name` | `text` | NULL | - | - |
| 4 | `entp_name` | `text` | NULL | - | - |
| 5 | `entp_eng_name` | `text` | NULL | - | - |
| 6 | `entp_no` | `character varying(30)` | NULL | - | - |
| 7 | `biz_reg_no` | `character varying(20)` | NULL | - | - |
| 8 | `permit_no` | `character varying(50)` | NULL | - | - |
| 9 | `etc_otc_name` | `text` | NULL | - | - |
| 10 | `cancel_status` | `character varying(20)` | NULL | - | - |
| 11 | `is_active_permit` | `boolean` | NULL | - | - |
| 12 | `permit_date` | `date` | NULL | - | - |
| 13 | `cancel_date` | `date` | NULL | - | - |
| 14 | `change_date` | `date` | NULL | - | - |
| 15 | `is_rare_drug` | `boolean` | NULL | - | - |
| 16 | `appearance` | `text` | NULL | - | - |
| 17 | `total_content` | `text` | NULL | - | - |
| 18 | `package_unit` | `text` | NULL | - | - |
| 19 | `storage_method` | `text` | NULL | - | - |
| 20 | `validity_period` | `text` | NULL | - | - |
| 21 | `change_history` | `text` | NULL | - | - |
| 22 | `reexam_target` | `text` | NULL | - | - |
| 23 | `reexam_period` | `text` | NULL | - | - |
| 24 | `data_protect_start_date` | `date` | NULL | - | - |
| 25 | `data_protect_end_date` | `date` | NULL | - | - |
| 26 | `ee_doc_url` | `text` | NULL | - | - |
| 27 | `ud_doc_url` | `text` | NULL | - | - |
| 28 | `nb_doc_url` | `text` | NULL | - | - |
| 29 | `insert_file_url` | `text` | NULL | - | - |
| 30 | `main_ingr_kor` | `text` | NULL | - | - |
| 31 | `main_ingr_eng` | `text` | NULL | - | - |
| 32 | `main_ingr_count` | `integer` | NULL | - | - |
| 33 | `edi_code` | `character varying` | NULL | - | - |
| 34 | `pay_type` | `character varying(20)` | NULL | - | - |
| 35 | `max_price` | `bigint` | NULL | - | - |
| 36 | `price_apply_date` | `date` | NULL | - | - |
| 37 | `hira_spec` | `character varying(50)` | NULL | - | - |
| 38 | `hira_unit` | `character varying(30)` | NULL | - | - |
| 39 | `subst_possible_type` | `character varying(30)` | NULL | - | - |
| 40 | `sell_expect_date` | `date` | NULL | - | - |
| 41 | `low_price_ess_type` | `character varying(30)` | NULL | - | - |
| 42 | `low_price_ess_add_price` | `bigint` | NULL | - | - |
| 43 | `opt_compound_type` | `character varying(50)` | NULL | - | - |
| 44 | `edi_count` | `integer` | NULL | - | - |
| 45 | `barcode_count` | `integer` | NULL | - | - |
| 46 | `ingr_code` | `character varying` | NULL | - | - |
| 47 | `ingr_base_code` | `text` | NULL | - | - |
| 48 | `kfdc_class_no` | `text` | NULL | - | - |
| 49 | `meft_div_no` | `text` | NULL | - | - |
| 50 | `class_name` | `text` | NULL | - | - |
| 51 | `route` | `character varying` | NULL | - | - |
| 52 | `form_name` | `text` | NULL | - | - |
| 53 | `hira_ingr_summary` | `text` | NULL | - | - |
| 54 | `atc_code` | `text` | NULL | - | - |
| 55 | `atc_lvl4` | `text` | NULL | - | - |
| 56 | `atc_name` | `text` | NULL | - | - |
| 57 | `item_image` | `text` | NULL | - | - |
| 58 | `big_image_url` | `text` | NULL | - | - |
| 59 | `has_pill_ident` | `boolean` | NULL | - | - |
| 60 | `has_easy_guide` | `boolean` | NULL | - | - |
| 61 | `is_bioeq` | `boolean` | NULL | - | - |
| 62 | `bioeq_notice_date` | `date` | NULL | - | - |
| 63 | `is_comp_drug` | `boolean` | NULL | - | - |
| 64 | `comp_drug_type` | `text` | NULL | - | - |
| 65 | `comp_notice_date` | `date` | NULL | - | - |
| 66 | `consign_manufacturer` | `text` | NULL | - | - |
| 67 | `permit_kind_name` | `character varying(50)` | NULL | - | - |
| 68 | `product_category` | `character varying(50)` | NULL | - | - |
| 69 | `industry_type` | `character varying(100)` | NULL | - | - |
| 70 | `new_drug_class` | `character varying(100)` | NULL | - | - |
| 71 | `narcotic_kind` | `character varying(100)` | NULL | - | - |
| 72 | `is_narcotic` | `boolean` | NULL | - | - |
| 73 | `is_new_drug` | `boolean` | NULL | - | - |
| 74 | `is_imported` | `boolean` | NULL | - | - |
| 75 | `has_pn_doc` | `boolean` | NULL | - | - |
| 76 | `dur_rule_count` | `integer` | NULL | - | - |
| 77 | `dur_type_codes` | `text[]` | NULL | - | - |
| 78 | `dur_type_names` | `text[]` | NULL | - | - |
| 79 | `recall_count` | `integer` | NULL | - | - |
| 80 | `has_active_recall` | `boolean` | NULL | - | - |
| 81 | `latest_recall_date` | `date` | NULL | - | - |
| 82 | `has_renal_info` | `boolean` | NULL | - | - |
| 83 | `has_hepatic_info` | `boolean` | NULL | - | - |
| 84 | `parsed_main_ingr_count` | `integer` | NULL | - | - |
| 85 | `additive_count` | `integer` | NULL | - | - |
| 86 | `dur_combo_count` | `integer` | NULL | - | - |
| 87 | `disease_link_count` | `integer` | NULL | - | - |
| 88 | `monograph_count` | `integer` | NULL | - | - |
| 89 | `has_monograph` | `boolean` | NULL | - | - |
| 90 | `bundle_count` | `integer` | NULL | - | - |
| 91 | `patent_count` | `integer` | NULL | - | - |
| 92 | `reval_count` | `integer` | NULL | - | - |
| 93 | `safety_letter_count` | `integer` | NULL | - | - |
| 94 | `supply_shortage_count` | `integer` | NULL | - | - |
| 95 | `has_recent_supply_shortage` | `boolean` | NULL | - | - |
| 96 | `latest_supply_shortage_date` | `date` | NULL | - | - |
| 97 | `is_supply_report_target` | `boolean` | NULL | - | - |
| 98 | `supply_report_year` | `smallint` | NULL | - | - |
| 99 | `admin_disposition_count` | `integer` | NULL | - | - |
| 100 | `has_active_admin_disposition` | `boolean` | NULL | - | - |
| 101 | `caution_additive_codes` | `text[]` | NULL | - | - |
| 102 | `rank_score` | `double precision` | NULL | - | - |

### `gold.v_drug_diseases` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 품목 연관 KCD-8 상병코드 매핑 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | - |
| 2 | `disease_code` | `character varying(20)` | NULL | - | - |
| 3 | `disease_cat3` | `character varying(3)` | NULL | - | - |
| 4 | `disease_kor_name` | `text` | NULL | - | - |
| 5 | `disease_eng_name` | `text` | NULL | - | - |
| 6 | `matched_term` | `text` | NULL | - | - |
| 7 | `match_source` | `character varying(10)` | NULL | - | - |
| 8 | `match_score` | `smallint` | NULL | - | - |
| 9 | `complete_flag` | `character varying(10)` | NULL | - | - |
| 10 | `main_disease_flag` | `character varying(20)` | NULL | - | - |
| 11 | `infect_type` | `character varying(30)` | NULL | - | - |

### `gold.v_drug_dur_combo` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 품목 병용금기 성분 조합 및 조건부 비고(remark) 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | - |
| 2 | `item_name` | `text` | NULL | - | - |
| 3 | `combo_key` | `character varying(32)` | NULL | - | - |
| 4 | `base_ingr_code` | `character varying(20)` | NULL | - | - |
| 5 | `base_ingr_kor_name` | `text` | NULL | - | - |
| 6 | `target_ingr_code` | `character varying(20)` | NULL | - | - |
| 7 | `target_ingr_kor_name` | `text` | NULL | - | - |
| 8 | `target_ingr_eng_name` | `text` | NULL | - | - |
| 9 | `target_class` | `text` | NULL | - | - |
| 10 | `prohibit_content` | `text` | NULL | - | - |
| 11 | `remark` | `text` | NULL | - | - |
| 12 | `notice_date` | `date` | NULL | - | - |

### `gold.v_drug_dur_combo_drugs` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 병용금기 상대 성분의 실제 국내 유통 의약품 역매핑 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `source_item_seq` | `character varying(20)` | NULL | - | - |
| 2 | `target_item_seq` | `character varying(20)` | NULL | - | - |
| 3 | `target_item_name` | `text` | NULL | - | - |
| 4 | `target_entp_name` | `text` | NULL | - | - |
| 5 | `target_etc_otc_name` | `text` | NULL | - | - |
| 6 | `target_edi_code` | `character varying` | NULL | - | - |
| 7 | `target_pay_type` | `character varying(20)` | NULL | - | - |
| 8 | `target_max_price` | `bigint` | NULL | - | - |
| 9 | `target_item_image` | `text` | NULL | - | - |
| 10 | `base_ingr_code` | `character varying(20)` | NULL | - | - |
| 11 | `base_ingr_kor_name` | `text` | NULL | - | - |
| 12 | `target_ingr_code` | `character varying(20)` | NULL | - | - |
| 13 | `target_ingr_kor_name` | `text` | NULL | - | - |
| 14 | `target_ingr_eng_name` | `text` | NULL | - | - |
| 15 | `target_class` | `text` | NULL | - | - |
| 16 | `prohibit_content` | `text` | NULL | - | - |
| 17 | `remark` | `text` | NULL | - | - |
| 18 | `notice_date` | `date` | NULL | - | - |
| 19 | `target_route` | `character varying` | NULL | - | - |
| 20 | `target_form_name` | `text` | NULL | - | - |
| 21 | `target_rank_score` | `double precision` | NULL | - | - |

### `gold.v_drug_dur_details` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 품목 DUR 7대 규칙 + 성분 정량 기준 결합 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `rule_key` | `character varying(32)` | NULL | - | - |
| 2 | `item_seq` | `character varying(20)` | NULL | - | - |
| 3 | `dur_type` | `text` | NULL | - | - |
| 4 | `type_name` | `text` | NULL | - | - |
| 5 | `ingr_code` | `text` | NULL | - | - |
| 6 | `ingr_name` | `text` | NULL | - | - |
| 7 | `ingr_eng_name` | `text` | NULL | - | - |
| 8 | `form_name` | `text` | NULL | - | - |
| 9 | `mix_type` | `text` | NULL | - | - |
| 10 | `mix_ingr` | `text` | NULL | - | - |
| 11 | `main_ingr` | `text` | NULL | - | - |
| 12 | `effect_group_name` | `text` | NULL | - | - |
| 13 | `series_name` | `text` | NULL | - | - |
| 14 | `preg_grade` | `character varying(30)` | NULL | - | - |
| 15 | `max_qty` | `text` | NULL | - | - |
| 16 | `max_dosage_term` | `character varying(100)` | NULL | - | - |
| 17 | `age_base` | `character varying(100)` | NULL | - | - |
| 18 | `prohibit_content` | `text` | NULL | - | - |
| 19 | `remark` | `text` | NULL | - | - |
| 20 | `permit_date` | `date` | NULL | - | - |
| 21 | `notice_date` | `date` | NULL | - | - |
| 22 | `change_date` | `date` | NULL | - | - |

### `gold.v_drug_easy_guide` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 환자용 쉬운 복약안내 e약은요 전용 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | - |
| 2 | `item_name` | `text` | NULL | - | - |
| 3 | `entp_name` | `text` | NULL | - | - |
| 4 | `efficacy_text` | `text` | NULL | - | - |
| 5 | `usage_text` | `text` | NULL | - | - |
| 6 | `warning_text` | `text` | NULL | - | - |
| 7 | `precaution_text` | `text` | NULL | - | - |
| 8 | `interaction_text` | `text` | NULL | - | - |
| 9 | `side_effect_text` | `text` | NULL | - | - |
| 10 | `storage_text` | `text` | NULL | - | - |
| 11 | `image_url` | `text` | NULL | - | - |
| 12 | `open_date` | `date` | NULL | - | - |
| 13 | `update_date` | `date` | NULL | - | - |

### `gold.v_drug_ident` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 식약처 의약품 낱알식별 상세 정보 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | - |
| 2 | `appearance` | `text` | NULL | - | - |
| 3 | `image_url` | `text` | NULL | - | - |
| 4 | `print_front` | `text` | NULL | - | - |
| 5 | `print_back` | `text` | NULL | - | - |
| 6 | `drug_shape` | `text` | NULL | - | - |
| 7 | `color_front` | `text` | NULL | - | - |
| 8 | `color_back` | `text` | NULL | - | - |
| 9 | `line_front` | `text` | NULL | - | - |
| 10 | `line_back` | `text` | NULL | - | - |
| 11 | `length_long` | `text` | NULL | - | - |
| 12 | `length_short` | `text` | NULL | - | - |
| 13 | `thickness` | `text` | NULL | - | - |
| 14 | `dosage_form_name` | `text` | NULL | - | - |
| 15 | `class_no` | `text` | NULL | - | - |
| 16 | `class_name` | `text` | NULL | - | - |
| 17 | `etc_otc_name` | `text` | NULL | - | - |
| 18 | `mark_front_desc` | `text` | NULL | - | - |
| 19 | `mark_back_desc` | `text` | NULL | - | - |
| 20 | `mark_front_img_url` | `text` | NULL | - | - |
| 21 | `mark_back_img_url` | `text` | NULL | - | - |
| 22 | `mark_front_code` | `text` | NULL | - | - |
| 23 | `mark_back_code` | `text` | NULL | - | - |
| 24 | `permit_date` | `date` | NULL | - | - |
| 25 | `image_regist_date` | `date` | NULL | - | - |
| 26 | `change_date` | `date` | NULL | - | - |

### `gold.v_drug_ingredients` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 파싱 주성분·첨가제 및 원료코드(Mxxxxxx) 목록 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | - |
| 2 | `role` | `character varying(10)` | NULL | - | - |
| 3 | `raw_code` | `character varying(20)` | NULL | - | - |
| 4 | `ingr_name` | `text` | NULL | - | - |
| 5 | `display_order` | `smallint` | NULL | - | - |

### `gold.v_drug_main_ingrs` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 식약처 공식 주성분 1:N 상세 목록 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `ingr_key` | `character varying(32)` | NULL | - | - |
| 2 | `item_seq` | `character varying(20)` | NULL | - | - |
| 3 | `total_amount_seq` | `character varying(20)` | NULL | - | - |
| 4 | `material_seq` | `character varying(20)` | NULL | - | - |
| 5 | `material_code` | `character varying(30)` | NULL | - | - |
| 6 | `material_name` | `text` | NULL | - | - |
| 7 | `quantity` | `text` | NULL | - | - |
| 8 | `unit_name` | `character varying(50)` | NULL | - | - |
| 9 | `main_ingr_eng` | `text` | NULL | - | - |
| 10 | `active_content_note` | `text` | NULL | - | - |

### `gold.v_drug_master` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 검색·목록·집계·역조회 통합 마스터 (mv_drug_master + mv_drug_flags)

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | - |
| 2 | `item_name` | `text` | NULL | - | - |
| 3 | `item_eng_name` | `text` | NULL | - | - |
| 4 | `entp_name` | `text` | NULL | - | - |
| 5 | `entp_eng_name` | `text` | NULL | - | - |
| 6 | `entp_no` | `character varying(30)` | NULL | - | - |
| 7 | `biz_reg_no` | `character varying(20)` | NULL | - | - |
| 8 | `etc_otc_name` | `text` | NULL | - | - |
| 9 | `cancel_status` | `character varying(20)` | NULL | - | - |
| 10 | `is_active_permit` | `boolean` | NULL | - | - |
| 11 | `permit_date` | `date` | NULL | - | - |
| 12 | `cancel_date` | `date` | NULL | - | - |
| 13 | `change_date` | `date` | NULL | - | - |
| 14 | `data_protect_start_date` | `date` | NULL | - | - |
| 15 | `data_protect_end_date` | `date` | NULL | - | - |
| 16 | `is_rare_drug` | `boolean` | NULL | - | - |
| 17 | `appearance` | `text` | NULL | - | - |
| 18 | `package_unit` | `text` | NULL | - | - |
| 19 | `storage_method` | `text` | NULL | - | - |
| 20 | `validity_period` | `text` | NULL | - | - |
| 21 | `main_ingr_kor` | `text` | NULL | - | - |
| 22 | `main_ingr_eng` | `text` | NULL | - | - |
| 23 | `main_ingr_count` | `integer` | NULL | - | - |
| 24 | `edi_code` | `character varying` | NULL | - | - |
| 25 | `pay_type` | `character varying(20)` | NULL | - | - |
| 26 | `max_price` | `bigint` | NULL | - | - |
| 27 | `price_apply_date` | `date` | NULL | - | - |
| 28 | `hira_spec` | `character varying(50)` | NULL | - | - |
| 29 | `hira_unit` | `character varying(30)` | NULL | - | - |
| 30 | `subst_possible_type` | `character varying(30)` | NULL | - | - |
| 31 | `edi_count` | `integer` | NULL | - | - |
| 32 | `barcode_count` | `integer` | NULL | - | - |
| 33 | `ingr_code` | `character varying` | NULL | - | - |
| 34 | `ingr_base_code` | `text` | NULL | - | - |
| 35 | `kfdc_class_no` | `text` | NULL | - | - |
| 36 | `meft_div_no` | `text` | NULL | - | - |
| 37 | `class_name` | `text` | NULL | - | - |
| 38 | `route` | `character varying` | NULL | - | - |
| 39 | `form_name` | `text` | NULL | - | - |
| 40 | `hira_ingr_summary` | `text` | NULL | - | - |
| 41 | `atc_code` | `text` | NULL | - | - |
| 42 | `atc_lvl4` | `text` | NULL | - | - |
| 43 | `atc_name` | `text` | NULL | - | - |
| 44 | `item_image` | `text` | NULL | - | - |
| 45 | `has_pill_ident` | `boolean` | NULL | - | - |
| 46 | `drug_shape` | `text` | NULL | - | - |
| 47 | `color_front` | `text` | NULL | - | - |
| 48 | `color_back` | `text` | NULL | - | - |
| 49 | `print_front` | `text` | NULL | - | - |
| 50 | `print_back` | `text` | NULL | - | - |
| 51 | `line_front` | `text` | NULL | - | - |
| 52 | `line_back` | `text` | NULL | - | - |
| 53 | `length_long` | `text` | NULL | - | - |
| 54 | `length_short` | `text` | NULL | - | - |
| 55 | `thickness` | `text` | NULL | - | - |
| 56 | `has_easy_guide` | `boolean` | NULL | - | - |
| 57 | `is_bioeq` | `boolean` | NULL | - | - |
| 58 | `is_comp_drug` | `boolean` | NULL | - | - |
| 59 | `consign_manufacturer` | `text` | NULL | - | - |
| 60 | `permit_kind_name` | `character varying(50)` | NULL | - | - |
| 61 | `product_category` | `character varying(50)` | NULL | - | - |
| 62 | `industry_type` | `character varying(100)` | NULL | - | - |
| 63 | `new_drug_class` | `character varying(100)` | NULL | - | - |
| 64 | `narcotic_kind` | `character varying(100)` | NULL | - | - |
| 65 | `is_narcotic` | `boolean` | NULL | - | - |
| 66 | `is_new_drug` | `boolean` | NULL | - | - |
| 67 | `is_imported` | `boolean` | NULL | - | - |
| 68 | `has_pn_doc` | `boolean` | NULL | - | - |
| 69 | `dur_rule_count` | `integer` | NULL | - | - |
| 70 | `dur_type_codes` | `text[]` | NULL | - | - |
| 71 | `dur_type_names` | `text[]` | NULL | - | - |
| 72 | `has_dur_pregnancy` | `boolean` | NULL | - | - |
| 73 | `has_dur_age` | `boolean` | NULL | - | - |
| 74 | `has_dur_elderly` | `boolean` | NULL | - | - |
| 75 | `has_dur_dosage` | `boolean` | NULL | - | - |
| 76 | `has_dur_duration` | `boolean` | NULL | - | - |
| 77 | `has_dur_efficacy_dup` | `boolean` | NULL | - | - |
| 78 | `has_dur_split` | `boolean` | NULL | - | - |
| 79 | `recall_count` | `integer` | NULL | - | - |
| 80 | `has_active_recall` | `boolean` | NULL | - | - |
| 81 | `latest_recall_date` | `date` | NULL | - | - |
| 82 | `has_renal_info` | `boolean` | NULL | - | - |
| 83 | `has_hepatic_info` | `boolean` | NULL | - | - |
| 84 | `parsed_main_ingr_count` | `integer` | NULL | - | - |
| 85 | `additive_count` | `integer` | NULL | - | - |
| 86 | `dur_combo_count` | `integer` | NULL | - | - |
| 87 | `disease_link_count` | `integer` | NULL | - | - |
| 88 | `monograph_count` | `integer` | NULL | - | - |
| 89 | `has_monograph` | `boolean` | NULL | - | - |
| 90 | `bundle_count` | `integer` | NULL | - | - |
| 91 | `patent_count` | `integer` | NULL | - | - |
| 92 | `reval_count` | `integer` | NULL | - | - |
| 93 | `safety_letter_count` | `integer` | NULL | - | - |
| 94 | `supply_shortage_count` | `integer` | NULL | - | - |
| 95 | `has_recent_supply_shortage` | `boolean` | NULL | - | - |
| 96 | `latest_supply_shortage_date` | `date` | NULL | - | - |
| 97 | `is_supply_report_target` | `boolean` | NULL | - | - |
| 98 | `supply_report_year` | `smallint` | NULL | - | - |
| 99 | `admin_disposition_count` | `integer` | NULL | - | - |
| 100 | `has_active_admin_disposition` | `boolean` | NULL | - | - |
| 101 | `caution_additive_codes` | `text[]` | NULL | - | - |
| 102 | `rank_score` | `double precision` | NULL | - | - |

### `gold.v_drug_materials` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 식약처 원료약품 및 분량 정형 파생 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | - |
| 2 | `seq_no` | `smallint` | NULL | - | - |
| 3 | `total_qty` | `text` | NULL | - | - |
| 4 | `ingr_name` | `text` | NULL | - | - |
| 5 | `amount` | `character varying(100)` | NULL | - | - |
| 6 | `unit` | `character varying(100)` | NULL | - | - |
| 7 | `standard` | `character varying(100)` | NULL | - | - |
| 8 | `ingr_info` | `text` | NULL | - | - |

### `gold.v_drug_monographs` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 해외 FDA OpenFDA 19섹션 모노그래프 + 국문 요약 결합 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | - |
| 2 | `display_order` | `smallint` | NULL | - | - |
| 3 | `raw_ingr_norm` | `character varying(255)` | NULL | - | - |
| 4 | `monograph_key` | `character varying(255)` | NULL | - | - |
| 5 | `unii` | `character varying(20)` | NULL | - | - |
| 6 | `rxcui` | `character varying(20)` | NULL | - | - |
| 7 | `canonical_name` | `text` | NULL | - | - |
| 8 | `synonyms` | `jsonb` | NULL | - | - |
| 9 | `pharm_class_epc` | `jsonb` | NULL | - | - |
| 10 | `pharm_class_moa` | `jsonb` | NULL | - | - |
| 11 | `pharm_class_cs` | `jsonb` | NULL | - | - |
| 12 | `fda_set_id` | `character varying(64)` | NULL | - | - |
| 13 | `fda_effective_date` | `date` | NULL | - | - |
| 14 | `fda_product_type` | `character varying(60)` | NULL | - | - |
| 15 | `fda_brand_name` | `text` | NULL | - | - |
| 16 | `fda_generic_name` | `text` | NULL | - | - |
| 17 | `fda_route` | `jsonb` | NULL | - | - |
| 18 | `is_single_ingredient_label` | `boolean` | NULL | - | - |
| 19 | `section_score` | `smallint` | NULL | - | - |
| 20 | `boxed_warning` | `text` | NULL | - | - |
| 21 | `description` | `text` | NULL | - | - |
| 22 | `indications_and_usage` | `text` | NULL | - | - |
| 23 | `dosage_and_administration` | `text` | NULL | - | - |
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

### `gold.v_drug_organ_dosing` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 신장애·간장애 투여 주의 발췌 문단 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | - |
| 2 | `doc_type` | `character varying(10)` | NULL | - | - |
| 3 | `section_seq` | `smallint` | NULL | - | - |
| 4 | `section_code` | `character varying(30)` | NULL | - | - |
| 5 | `section_title` | `text` | NULL | - | - |
| 6 | `has_renal_info` | `boolean` | NULL | - | - |
| 7 | `renal_snippet` | `text` | NULL | - | - |
| 8 | `has_hepatic_info` | `boolean` | NULL | - | - |
| 9 | `hepatic_snippet` | `text` | NULL | - | - |

### `gold.v_drug_patents` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 식약처 등재특허·국내 특허현황 및 존속만료일 통합 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `record_key` | `text` | NULL | - | - |
| 2 | `item_seq` | `character varying(20)` | NULL | - | - |
| 3 | `patent_no` | `text` | NULL | - | - |
| 4 | `page_category` | `text` | NULL | - | - |
| 5 | `patent_type` | `text` | NULL | - | - |
| 6 | `invention_title` | `text` | NULL | - | - |
| 7 | `patentee` | `text` | NULL | - | - |
| 8 | `patent_status` | `text` | NULL | - | - |
| 9 | `patent_reg_date` | `date` | NULL | - | - |
| 10 | `patent_end_date` | `date` | NULL | - | - |
| 11 | `pms_end_date` | `date` | NULL | - | - |
| 12 | `is_active_patent` | `boolean` | NULL | - | - |

### `gold.v_drug_price_history` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 보험코드별 약가·급여 SCD Type 2 이력 및 구코드 전환 뷰 (인덱스 푸시다운)

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | - |
| 2 | `edi_code` | `character varying(9)` | NULL | - | - |
| 3 | `apply_start_date` | `date` | NULL | - | - |
| 4 | `pay_type` | `character varying(20)` | NULL | - | - |
| 5 | `max_price` | `bigint` | NULL | - | - |
| 6 | `spec` | `character varying(50)` | NULL | - | - |
| 7 | `unit` | `character varying(30)` | NULL | - | - |
| 8 | `etc_otc` | `character varying(20)` | NULL | - | - |
| 9 | `subst_possible_type` | `character varying(30)` | NULL | - | - |
| 10 | `prev_edi_code` | `text` | NULL | - | - |
| 11 | `next_edi_code` | `text` | NULL | - | - |
| 12 | `hira_item_name` | `text` | NULL | - | - |
| 13 | `sell_expect_date` | `date` | NULL | - | - |
| 14 | `low_price_ess_type` | `character varying(30)` | NULL | - | - |
| 15 | `low_price_ess_add_price` | `bigint` | NULL | - | - |
| 16 | `is_legacy_code` | `boolean` | NULL | - | - |

### `gold.v_drug_recalls` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 품목별 위해의약품 회수·판매중지 이력 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `recall_key` | `character varying(32)` | NULL | - | - |
| 2 | `item_seq` | `character varying(20)` | NULL | - | - |
| 3 | `item_name` | `text` | NULL | - | - |
| 4 | `entp_name` | `text` | NULL | - | - |
| 5 | `recall_reason` | `text` | NULL | - | - |
| 6 | `lot_no` | `text` | NULL | - | - |
| 7 | `manufacture_date_raw` | `character varying(50)` | NULL | - | - |
| 8 | `shelf_life_raw` | `text` | NULL | - | - |
| 9 | `package_unit` | `text` | NULL | - | - |
| 10 | `command_date` | `date` | NULL | - | - |
| 11 | `open_end_date` | `date` | NULL | - | - |
| 12 | `is_active` | `boolean` | NULL | - | - |
| 13 | `remark` | `text` | NULL | - | - |

### `gold.v_drug_revaluations` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 식약처 의약품 재평가(문헌·생동·임상) 결과 이력 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `reval_key` | `character varying(32)` | NULL | - | - |
| 2 | `item_seq` | `character varying(20)` | NULL | - | - |
| 3 | `reeval_year` | `smallint` | NULL | - | - |
| 4 | `reeval_type` | `character varying(100)` | NULL | - | - |
| 5 | `result_date` | `date` | NULL | - | - |
| 6 | `class_name` | `text` | NULL | - | - |
| 7 | `item_name` | `text` | NULL | - | - |
| 8 | `entp_name` | `text` | NULL | - | - |
| 9 | `permit_date` | `date` | NULL | - | - |

### `gold.v_drug_safety_letters` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 품목 연관 식약처 의약품 안전성 서한·속보 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | - |
| 2 | `matched_term` | `text` | NULL | - | - |
| 3 | `match_type` | `character varying(20)` | NULL | - | - |
| 4 | `letter_no` | `character varying(30)` | NULL | - | - |
| 5 | `title` | `text` | NULL | - | - |
| 6 | `notice_no` | `character varying(60)` | NULL | - | - |
| 7 | `div_name` | `character varying(50)` | NULL | - | - |
| 8 | `notice_date` | `date` | NULL | - | - |
| 9 | `summary` | `text` | NULL | - | - |
| 10 | `content` | `text` | NULL | - | - |
| 11 | `action_detail` | `text` | NULL | - | - |
| 12 | `dept_name` | `character varying(100)` | NULL | - | - |
| 13 | `attach_file_url` | `text` | NULL | - | - |

### `gold.v_drug_sections` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 식약처 허가 원문(EE/UD/NB/PN) 구조화 문단 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | - | - |
| 2 | `doc_type` | `character varying(10)` | NULL | - | - |
| 3 | `section_seq` | `smallint` | NULL | - | - |
| 4 | `section_code` | `character varying(30)` | NULL | - | - |
| 5 | `section_group` | `character varying(10)` | NULL | - | - |
| 6 | `section_title` | `text` | NULL | - | - |
| 7 | `content` | `text` | NULL | - | - |
| 8 | `content_html` | `text` | NULL | - | - |
| 9 | `has_renal_info` | `boolean` | NULL | - | - |
| 10 | `has_hepatic_info` | `boolean` | NULL | - | - |

### `gold.v_drug_supply_shortages` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 식약처 의약품 공급부족 보고 이력 및 최근 1년 내 보고 여부

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `shortage_key` | `character varying(32)` | NULL | - | - |
| 2 | `item_seq` | `character varying(20)` | NULL | - | - |
| 3 | `item_name` | `text` | NULL | - | - |
| 4 | `entp_name` | `text` | NULL | - | - |
| 5 | `biz_reg_no` | `character varying(20)` | NULL | - | - |
| 6 | `std_codes_raw` | `text` | NULL | - | - |
| 7 | `report_date` | `date` | NULL | - | - |
| 8 | `is_recent` | `boolean` | NULL | - | - |
| 9 | `has_drug_detail` | `boolean` | NULL | - | - |
| 10 | `is_active_permit` | `boolean` | NULL | - | - |
| 11 | `etc_otc_name` | `text` | NULL | - | - |
| 12 | `pay_type` | `character varying(20)` | NULL | - | - |
| 13 | `max_price` | `bigint` | NULL | - | - |
| 14 | `bundle_count` | `integer` | NULL | - | - |

### `gold.v_dur_combo_bidirectional` (VIEW · 뷰(가상) · -)

- **역할:** [보조 뷰] DUR 성분 병용금기(정상) 양방향 전개 + 정방향 우선 중복 제거

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `combo_key` | `character varying(32)` | NULL | - | - |
| 2 | `base_ingr_code` | `character varying(20)` | NULL | - | - |
| 3 | `base_ingr_kor_name` | `text` | NULL | - | - |
| 4 | `base_ingr_eng_name` | `text` | NULL | - | - |
| 5 | `base_origin_raw` | `text` | NULL | - | - |
| 6 | `base_class` | `text` | NULL | - | - |
| 7 | `target_ingr_code` | `character varying(20)` | NULL | - | - |
| 8 | `target_ingr_kor_name` | `text` | NULL | - | - |
| 9 | `target_ingr_eng_name` | `text` | NULL | - | - |
| 10 | `target_origin_raw` | `text` | NULL | - | - |
| 11 | `target_class` | `text` | NULL | - | - |
| 12 | `prohibit_content` | `text` | NULL | - | - |
| 13 | `remark` | `text` | NULL | - | - |
| 14 | `notice_date` | `date` | NULL | - | - |
| 15 | `base_mix_type` | `text` | NULL | - | - |
| 16 | `base_mix_ingr` | `text` | NULL | - | - |
| 17 | `target_mix_type` | `text` | NULL | - | - |
| 18 | `target_mix_ingr` | `text` | NULL | - | - |

### `gold.v_dur_rules_all` (VIEW · 뷰(가상) · -)

- **역할:** [보조 뷰] 식약처 품목 DUR 7종 원천 테이블 통합 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `rule_key` | `character varying(32)` | NULL | - | - |
| 2 | `dur_type` | `text` | NULL | - | - |
| 3 | `item_seq` | `character varying(20)` | NULL | - | - |
| 4 | `type_name` | `text` | NULL | - | - |
| 5 | `ingr_code` | `text` | NULL | - | - |
| 6 | `ingr_name` | `text` | NULL | - | - |
| 7 | `ingr_eng_name` | `text` | NULL | - | - |
| 8 | `form_name` | `text` | NULL | - | - |
| 9 | `mix_type` | `text` | NULL | - | - |
| 10 | `mix_ingr` | `text` | NULL | - | - |
| 11 | `main_ingr` | `text` | NULL | - | - |
| 12 | `effect_group_name` | `text` | NULL | - | - |
| 13 | `series_name` | `text` | NULL | - | - |
| 14 | `prohibit_content` | `text` | NULL | - | - |
| 15 | `remark` | `text` | NULL | - | - |
| 16 | `permit_date` | `date` | NULL | - | - |
| 17 | `notice_date` | `date` | NULL | - | - |
| 18 | `change_date` | `date` | NULL | - | - |

### `gold.v_hira_dgamt_latest` (VIEW · 뷰(가상) · -)

- **역할:** [보조 뷰] 심평원 보험코드(edi_code)별 최신 약가·급여 스냅샷

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `edi_code` | `character varying(9)` | NULL | - | - |
| 2 | `apply_start_date` | `date` | NULL | - | - |
| 3 | `item_name` | `text` | NULL | - | - |
| 4 | `entp_name` | `text` | NULL | - | - |
| 5 | `ingr_code` | `character varying(20)` | NULL | - | - |
| 6 | `meft_div_no` | `character varying(10)` | NULL | - | - |
| 7 | `route` | `character varying(20)` | NULL | - | - |
| 8 | `spec` | `character varying(50)` | NULL | - | - |
| 9 | `unit` | `character varying(30)` | NULL | - | - |
| 10 | `max_price` | `bigint` | NULL | - | - |
| 11 | `pay_type` | `character varying(20)` | NULL | - | - |
| 12 | `etc_otc` | `character varying(20)` | NULL | - | - |
| 13 | `subst_possible_type` | `character varying(30)` | NULL | - | - |
| 14 | `low_price_ess_type` | `character varying(30)` | NULL | - | - |
| 15 | `low_price_ess_add_price` | `bigint` | NULL | - | - |
| 16 | `opt_compound_type` | `character varying(50)` | NULL | - | - |
| 17 | `prev_edi_code` | `character varying(20)` | NULL | - | - |
| 18 | `next_edi_code` | `character varying(20)` | NULL | - | - |
| 19 | `sell_expect_date` | `date` | NULL | - | - |

### `gold.v_hira_std_latest_codes` (VIEW · 뷰(가상) · -)

- **역할:** [보조 뷰] 심평원 약가마스터 의약품표준코드(kd_barcode) 활성 스냅샷

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `kd_barcode` | `character varying(13)` | NULL | - | - |
| 2 | `rep_kd_barcode` | `character varying(13)` | NULL | - | - |
| 3 | `edi_code` | `character varying(9)` | NULL | - | - |
| 4 | `revised_edi_code` | `character varying(20)` | NULL | - | - |
| 5 | `item_seq` | `character varying(20)` | NULL | - | - |
| 6 | `std_name` | `text` | NULL | - | - |
| 7 | `entp_name` | `text` | NULL | - | - |
| 8 | `drug_spec` | `text` | NULL | - | - |
| 9 | `pack_total_qty` | `integer` | NULL | - | - |
| 10 | `form_name` | `character varying(100)` | NULL | - | - |
| 11 | `pack_form` | `text` | NULL | - | - |
| 12 | `etc_otc_name` | `character varying(30)` | NULL | - | - |
| 13 | `special_mgmt_type` | `character varying(60)` | NULL | - | - |
| 14 | `is_safety_otc` | `boolean` | NULL | - | - |
| 15 | `is_special_drug` | `boolean` | NULL | - | - |
| 16 | `ingr_code` | `character varying(20)` | NULL | - | - |
| 17 | `atc_code` | `character varying(20)` | NULL | - | - |
| 18 | `permit_date` | `date` | NULL | - | - |
| 19 | `cancel_date` | `date` | NULL | - | - |
| 20 | `transfer_start_date` | `date` | NULL | - | - |
| 21 | `transfer_end_date` | `date` | NULL | - | - |

### `gold.v_safety_letters` (VIEW · 뷰(가상) · -)

- **역할:** [서빙 뷰] 식약처 의약품 안전성 서한·속보 전체 목록 뷰

| # | 컬럼명 | 타입 | NULL | 기본값 | 설명 |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `letter_no` | `character varying(30)` | NULL | - | - |
| 2 | `title` | `text` | NULL | - | - |
| 3 | `notice_no` | `character varying(60)` | NULL | - | - |
| 4 | `div_code` | `character varying(20)` | NULL | - | - |
| 5 | `div_name` | `character varying(50)` | NULL | - | - |
| 6 | `notice_date` | `date` | NULL | - | - |
| 7 | `open_start_date` | `date` | NULL | - | - |
| 8 | `summary` | `text` | NULL | - | - |
| 9 | `content` | `text` | NULL | - | - |
| 10 | `action_detail` | `text` | NULL | - | - |
| 11 | `dept_name` | `character varying(100)` | NULL | - | - |
| 12 | `attach_file_url` | `text` | NULL | - | - |
