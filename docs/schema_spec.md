# yak 전체 데이터베이스 테이블 명세서

> **생성 기준:** 2026-12-14 14:02:31 KST · PostgreSQL 18 실DB 카탈로그(`pg_catalog` · `pg_depend`) 자동 추출
> **구성:** `ops` (2) · `src` (27) · `core` (6) · `gold` (보조 4 + 마트 5 + 서빙 22 = 31) — **총 66개 오브젝트**
> **샘플 기준:** 품목 기반 오브젝트는 대표 품목 **리피토정10밀리그램(`200410090`)** 또는 **게보린정(`197900277`)** 실제 적재 데이터를 우선 표시합니다.

---

## 1. 계층 흐름 요약

```mermaid
flowchart LR
    OPS["ops (2)<br/>감사 · 워터마크"] -.-> SRC["src (27)<br/>원천 정형 적재"]
    OPS -.-> CORE["core (6)<br/>원문 파싱 · 매핑"]
    SRC --> CORE --> GOLD["gold (31)<br/>보조 4 → 마트 5 → 서빙 22"]
    SRC --> GOLD --> API["FastAPI 서비스 (27 v1 APIs)"]
```

## 2. 전체 오브젝트 인덱스 (66개)

| 스키마 | 오브젝트명 | 유형 | 컬럼 수 | 적재 건수 | 용량 | 역할 요약 |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `ops` | `etl_run_logs` | Table | 18 | 129 | 120 kB | 모든 ETL 배치의 실행 시각·성공 여부·처리 건수·브론즈 경로·오류 기록 |
| `ops` | `etl_watermarks` | Table | 7 | 26 | 40 kB | 원천별 마지막 성공 실행 ID·증분 기준일·직전 건수(WAP 급감 가드 기준) |
| `src` | `ext_ingr_global_map` | Table | 16 | 3,872 | 1328 kB | 국내 영문 주성분 → RxNorm(rxcui)/FDA(unii) 매핑 캐시 및 실패 상태 |
| `src` | `ext_ingr_monographs` | Table | 42 | 1,248 | 31 MB | OpenFDA 공식 의약품 라벨 19개 임상 섹션 원문 |
| `src` | `ext_atc_classes` | Table | 11 | 5,330 | 1264 kB | WHO ATC 계층 분류 사전 (Level 1~4: NLM RxClass, Level 5 보강: Wikidata CC0 1.0) |
| `src` | `hira_atc_master` | Table | 16 | 21,967 | 7776 kB | 보험코드별 WHO ATC 7자리 분류 코드 및 약효군명 |
| `src` | `hira_dgamt` | Table | 24 | 94,433 | 30 MB | 심평원 약가기준정보 SCD Type 2 이력(급여·상한가·주성분코드·변경전후 EDI) |
| `src` | `hira_disease_master` | Table | 19 | 44,846 | 34 MB | KCD-8 한국표준질병사인분류 사전(한글/영문명·완전코드·감염병 구분) |
| `src` | `hira_ingr_master` | Table | 17 | 60,901 | 19 MB | 심평원 주성분 9자리 마스터(앞4자리 자동 생성·약효분류·투여경로·제형) |
| `src` | `kpis_standard_codes` | Table | 23 | 513,841 | 172 MB | 식약처(item_seq) ↔ 심평원(edi_code) 연결 브리지 및 포장/바코드 마스터 |
| `src` | `mfds_drug_bioeq` | Table | 13 | 12,053 | 4192 kB | 생물학적동등성(생동성) 인정 품목 및 공고일 |
| `src` | `mfds_drug_comp` | Table | 13 | 3,345 | 1176 kB | 식약처 지정 대조약 구분 및 공고일 |
| `src` | `mfds_drug_guides` | Table | 19 | 4,739 | 12 MB | e약은요 환자용 쉬운 복약안내 7개 항목 |
| `src` | `mfds_drug_idents` | Table | 38 | 25,534 | 15 MB | 낱알식별 정보(정제 이미지·모양·색상·각인·분할선·크기·마크) |
| `src` | `mfds_drug_main_ingrs` | Table | 19 | 125,189 | 58 MB | 식약처 공식 1:N 주성분 상세(원료코드 Mxxxxxx·성분명·함량·단위) |
| `src` | `mfds_drug_prmsn_list` | Table | 26 | 42,670 | 22 MB | 식약처 경량 허가 목록. 전문/일반·약효분류·큰 이미지 URL · 주간 List-Diff 기준표 |
| `src` | `mfds_drug_recalls` | Table | 21 | 954 | 744 kB | 위해의약품 회수·판매중지 명령 이력 및 제조번호 |
| `src` | `mfds_drugs` | Table | 49 | 42,670 | 530 MB | 전체 중심 허브. 식약처 허가 상세·성상·저장·유효기간·효능/용법/주의/전문가 원문 |
| `src` | `mfds_dur_age` | Table | 27 | 2,769 | 2128 kB | DUR 특정연령대 금기 (품목 단위) |
| `src` | `mfds_dur_dosage` | Table | 27 | 6,394 | 4360 kB | DUR 1일 최대 용량 주의 (품목 단위) |
| `src` | `mfds_dur_duration` | Table | 27 | 461 | 640 kB | DUR 최대 투여기간 주의 (품목 단위) |
| `src` | `mfds_dur_efficacy_dup` | Table | 34 | 7,092 | 5968 kB | DUR 효능군 중복 주의 (품목 단위) |
| `src` | `mfds_dur_elderly` | Table | 27 | 2,299 | 1568 kB | DUR 노인 주의 (품목 단위) |
| `src` | `mfds_dur_ingr_combo` | Table | 25 | 1,838 | 1504 kB | DUR 병용금기 성분 쌍(Dxxxxxx ↔ Dxxxxxx, 단일/복합 조건 포함) |
| `src` | `mfds_dur_pregnancy` | Table | 27 | 15,787 | 13 MB | DUR 임부 금기 1·2등급 (품목 단위) |
| `src` | `mfds_dur_split` | Table | 22 | 2,193 | 1360 kB | DUR 분할 투여 주의 (품목 단위) |
| `src` | `nedrug_change_history` | Table | 13 | 259,377 | 99 MB | 의약품안전나라 품목별·문서별(ALL/EE/UD/NB) 허가 변경이력 타임라인 |
| `src` | `nedrug_item_enrichment` | Table | 22 | 41,155 | 496 MB | 의약품안전나라(nedrug) 품목별 살균 허가원문 HTML(표 보존)·RMP·단위총중량·동영상/PDF 메타 |
| `src` | `nedrug_production_records` | Table | 9 | 148,441 | 37 MB | 의약품안전나라 연도별 완제의약품 생산실적 시계열 (단위: 천원) |
| `core` | `drug_disease_links` | Table | 8 | 170,592 | 37 MB | 효능효과 원문 기반 KCD-8 연관 상병코드 최장일치 Trie 매핑 |
| `core` | `drug_ingredients` | Table | 8 | 391,539 | 124 MB | 주성분(MAIN)·첨가제(ADDITIVE) 정규화 목록 |
| `core` | `drug_materials` | Table | 11 | 94,069 | 23 MB | 원료약품 및 분량 반정형 문자열의 행 단위 표 분해 |
| `core` | `drug_monograph_links` | Table | 7 | 46,926 | 11 MB | 국내 품목(item_seq) ↔ 해외 FDA 모노그래프(monograph_key) 1:N 연결 |
| `core` | `drug_sections` | Table | 14 | 458,787 | 680 MB | 효능·용법·주의·전문가 원문 문단 분해 + 신장애·간장애 키워드/발췌 |
| `core` | `ingr_monograph_summaries` | Table | 6 | 0 | 16 kB | OpenFDA 영문 모노그래프의 LLM 국문 JSON 요약 캐시 (선택적) |
| `gold` | `mv_drug_code_packages` | Materialized View | 18 | 330,813 | 73 MB | [마트 Step 1] 포장단위별 표준코드(바코드)·EDI·급여·약가 사전 조인 마트 |
| `gold` | `mv_drug_dur_combo` | Materialized View | 12 | 280,827 | 113 MB | [마트 Step 1] 품목별 DUR 병용금기(단일/복합 교차오염 차단 완료) |
| `gold` | `mv_drug_flags` | Materialized View | 17 | 42,670 | 6288 kB | [마트 Step 2] 품목별 1:N 건수·배지 및 안전나라 RMP·HTML표·변경이력 사전 집계 |
| `gold` | `mv_drug_master` | Materialized View | 79 | 42,670 | 75 MB | [마트 Step 1] 품목 통합 마스터(허가+약가+성분+ATC+낱알+DUR+생산실적 랭킹, 인덱스 21개) |
| `gold` | `mv_dur_ingr_drugs` | Materialized View | 2 | 15,674 | 2112 kB | [마트 Step 2] DUR 성분코드(Dxxxxxx) → 국내 품목 역매핑 인덱스 |
| `gold` | `v_drug_alternatives` | View | 21 | - | - | [서빙 뷰] 4단계 상호배타 대체약 (WHERE source_item_seq + LIMIT 필수) |
| `gold` | `v_drug_change_history` | View | 8 | - | - | [서빙 뷰] 품목별·문서별 허가 변경이력 타임라인 |
| `gold` | `v_atc_hierarchy` | View | 6 | - | - | [서빙 뷰] WHO ATC 1~5단계 통합 계층 조회 (RxClass L1~4 + HIRA 우선 / Wikidata CC0 폴백) |
| `gold` | `v_drug_code_packages` | View | 18 | - | - | [서빙 뷰] 포장별 표준코드(바코드)·EDI·급여·약가 목록 |
| `gold` | `v_drug_detail` | View | 104 | - | - | [서빙 뷰] 상세 페이지 1:1 종합(LATERAL LIMIT 1 팬아웃 차단) |
| `gold` | `v_drug_diseases` | View | 11 | - | - | [서빙 뷰] 허가 효능 기반 KCD-8 연관 상병코드 |
| `gold` | `v_drug_dur_combo` | View | 12 | - | - | [서빙 뷰] 품목별 DUR 병용금기 상대 성분 목록 |
| `gold` | `v_drug_dur_combo_drugs` | View | 17 | - | - | [서빙 뷰] 병용금기 상대 실제 의약품 (WHERE source_item_seq + LIMIT 필수) |
| `gold` | `v_drug_dur_details` | View | 17 | - | - | [서빙 뷰] 품목 단위 DUR 7종 상세 규칙 |
| `gold` | `v_drug_easy_guide` | View | 13 | - | - | [서빙 뷰] e약은요 환자용 쉬운 복약안내 |
| `gold` | `v_drug_ident` | View | 26 | - | - | [서빙 뷰] 낱알식별·각인·분할선·마크 상세 |
| `gold` | `v_drug_ingredients` | View | 5 | - | - | [서빙 뷰] 파싱 정규화 주성분·첨가제 목록 |
| `gold` | `v_drug_main_ingrs` | View | 10 | - | - | [서빙 뷰] 식약처 공식 1:N 주성분·원료코드·함량 |
| `gold` | `v_drug_master` | View | 95 | - | - | [서빙 뷰] 검색·목록·필터용 통합 마스터 (mv_drug_master + mv_drug_flags) |
| `gold` | `v_drug_materials` | View | 8 | - | - | [서빙 뷰] 원료약품 및 분량 표 |
| `gold` | `v_drug_monographs` | View | 41 | - | - | [서빙 뷰] 품목별 해외 FDA 19섹션 모노그래프 + 국문 요약 |
| `gold` | `v_drug_nedrug_docs` | View | 11 | - | - | [서빙 뷰] 의약품안전나라 살균 허가원문 HTML(표 보존) 및 보강 메타 |
| `gold` | `v_drug_organ_dosing` | View | 9 | - | - | [서빙 뷰] 신장애·간장애 환자 투여 주의 발췌 전용 |
| `gold` | `v_drug_price_history` | View | 15 | - | - | [서빙 뷰] 보험코드별 약가·급여 변동 시계열 (SCD2) |
| `gold` | `v_drug_production` | View | 4 | - | - | [서빙 뷰] 연도별 완제의약품 생산실적 시계열 (단위: 천원) |
| `gold` | `v_drug_recalls` | View | 13 | - | - | [서빙 뷰] 위해의약품 회수·판매중지 이력 (is_active 실시간 판정) |
| `gold` | `v_drug_sections` | View | 9 | - | - | [서빙 뷰] 효능·용법·주의·전문가 구조화 문단 |
| `gold` | `v_dur_combo_bidirectional` | View | 18 | - | - | [보조 뷰] 정상 병용금기(A↔B) 양방향 전개 + 정방향 우선 중복 제거 |
| `gold` | `v_dur_rules_all` | View | 17 | - | - | [보조 뷰] 품목 DUR 7개 원천 테이블 UNION ALL 표준 통합 |
| `gold` | `v_hira_dgamt_latest` | View | 19 | - | - | [보조 뷰] 심평원 보험코드(edi_code)별 최신 약가·급여 1건 추출 |
| `gold` | `v_kpis_latest_codes` | View | 18 | - | - | [보조 뷰] KPIS 바코드(kd_barcode)별 최신 적용 스냅샷 1건 추출 |

---

## `ops` 스키마 상세 (2개)

### `ops.etl_run_logs`

> **설명:** 모든 ETL 배치의 실행 시각·성공 여부·처리 건수·브론즈 경로·오류 기록
> **유형:** Table · **컬럼 수:** 18 · **적재 건수:** 129 · **용량:** 120 kB · **PK:** `run_id` · **갱신:** 매 배치

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `run_id` | `bigint` | PK | 배치 실행 고유 ID | 64 |
| 2 | `schema_name` | `character varying(32)` | NOT NULL | 대상 스키마명 (기본: 'src'::character varying) | src |
| 3 | `source_name` | `character varying(64)` | NOT NULL | 원천/작업 식별명 | hira_ingr_master |
| 4 | `run_mode` | `character varying(20)` | NOT NULL | 실행 모드 (full/daily/weekly/monthly) (기본: 'full'::character varying) | full |
| 5 | `started_at` | `timestamp with time zone` | NOT NULL | 배치 시작 시각 (기본: now()) | 2026-12-10 19:33:59.225652+09:00 |
| 6 | `finished_at` | `timestamp with time zone` | NULL | 배치 종료 시각 | 2026-12-10 19:33:59.780494+09:00 |
| 7 | `duration_sec` | `numeric(10,2)` | NULL | 소요 시간 (초) | 0.55 |
| 8 | `watermark_from` | `character varying(32)` | NULL | 증분 수집 시작 기준일 | - |
| 9 | `watermark_to` | `character varying(32)` | NULL | 증분 수집 종료 기준일 | 20261210 |
| 10 | `api_total_count` | `integer` | NULL | 원천 API 보고 전체 건수 | 0 |
| 11 | `rows_fetched` | `integer` | NOT NULL | 수집된 원본 건수 (기본: 0) | 0 |
| 12 | `rows_inserted` | `integer` | NOT NULL | 신규 삽입 건수 (기본: 0) | 0 |
| 13 | `rows_updated` | `integer` | NOT NULL | 변경 갱신 건수 (기본: 0) | 0 |
| 14 | `rows_unchanged` | `integer` | NOT NULL | 변경 없음(스킵) 건수 (기본: 0) | 0 |
| 15 | `rows_deleted` | `integer` | NOT NULL | Soft Delete/삭제 건수 (기본: 0) | 0 |
| 16 | `bronze_path` | `text` | NULL | 저장된 브론즈 아카이브 상대 경로 | full/20261210/hira_ingr_master.json… |
| 17 | `status` | `character varying(20)` | NOT NULL | 실행 상태 (RUNNING/SUCCESS/FAILED) (기본: 'RUNNING'::character varying) | SUCCESS |
| 18 | `error_message` | `text` | NULL | 실패 시 오류 메시지 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_etl_logs_counts` | CHECK | `CHECK (((rows_fetched >= 0) AND (rows_inserted >= 0) AND (rows_updated >= 0) AND (rows_unchanged >= 0) AND (rows_deleted >= 0) AND ((api_total_count IS NULL) OR (api_total_count >= 0)) AND ((duration_sec IS NULL) OR (duration_sec >= (0)::numeric))))` |
| `ck_etl_logs_mode` | CHECK | `CHECK (((run_mode)::text = ANY ((ARRAY['full'::character varying, 'daily'::character varying, 'weekly'::character varying, 'monthly'::character varying, 'replay'::character varying])::text[])))` |
| `ck_etl_logs_running` | CHECK | `CHECK ((((status)::text = 'RUNNING'::text) = (finished_at IS NULL)))` |
| `ck_etl_logs_schema` | CHECK | `CHECK (((schema_name)::text = ANY ((ARRAY['ops'::character varying, 'src'::character varying, 'core'::character varying, 'gold'::character varying])::text[])))` |
| `ck_etl_logs_status` | CHECK | `CHECK (((status)::text = ANY ((ARRAY['RUNNING'::character varying, 'SUCCESS'::character varying, 'FAILED'::character varying, 'ROLLED_BACK'::character varying])::text[])))` |
| `ck_etl_logs_time` | CHECK | `CHECK (((finished_at IS NULL) OR (finished_at >= started_at)))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `etl_run_logs_pkey` | PK | BTREE | `(run_id)` |
| `idx_etl_run_logs_last_success` | INDEX | BTREE | `(source_name, finished_at DESC) WHERE ((status)::text = 'SUCCESS'::text)` |
| `idx_etl_run_logs_source_started` | INDEX | BTREE | `(source_name, started_at DESC)` |
| `idx_etl_run_logs_started` | INDEX | BTREE | `(started_at DESC)` |

### `ops.etl_watermarks`

> **설명:** 원천별 마지막 성공 실행 ID·증분 기준일·직전 건수(WAP 급감 가드 기준)
> **유형:** Table · **컬럼 수:** 7 · **적재 건수:** 26 · **용량:** 40 kB · **PK:** `source_name` · **갱신:** 매 배치

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `source_name` | `character varying(64)` | PK | 원천/작업 식별명 | mfds_drug_prmsn_list |
| 2 | `schema_name` | `character varying(32)` | NOT NULL | 대상 스키마명 (기본: 'src'::character varying) | src |
| 3 | `last_watermark` | `character varying(32)` | NULL | 마지막 성공 배치의 증분 기준일·워터마크 값 | 20261209 |
| 4 | `last_run_id` | `bigint` | NULL | 마지막 성공 실행 ID | 5 |
| 5 | `last_api_total` | `integer` | NULL | 직전 성공 배치의 원천 API 보고 전체 건수 (WAP 급감 가드 비교 기준) | 42677 |
| 6 | `last_success_at` | `timestamp with time zone` | NULL | 마지막 성공 배치 완료 시각 | 2026-12-09 23:57:19.811140+09:00 |
| 7 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-09 23:57:19.811140+09:00 |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_etl_wm_api_total` | CHECK | `CHECK (((last_api_total IS NULL) OR (last_api_total >= 0)))` |
| `ck_etl_wm_schema` | CHECK | `CHECK (((schema_name)::text = ANY ((ARRAY['ops'::character varying, 'src'::character varying, 'core'::character varying, 'gold'::character varying])::text[])))` |
| `etl_watermarks_last_run_id_fkey` | FK | `FOREIGN KEY (last_run_id) REFERENCES ops.etl_run_logs(run_id) ON DELETE SET NULL` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `etl_watermarks_pkey` | PK | BTREE | `(source_name)` |
| `idx_etl_watermarks_last_run_id` | INDEX | BTREE | `(last_run_id) WHERE (last_run_id IS NOT NULL)` |

## `src` 스키마 상세 (26개)

### `src.ext_ingr_global_map`

> **설명:** 국내 영문 주성분 → RxNorm(rxcui)/FDA(unii) 매핑 캐시 및 실패 상태
> **유형:** Table · **컬럼 수:** 16 · **적재 건수:** 3,872 · **용량:** 1328 kB · **PK:** `raw_ingr_norm` · **갱신:** 월간 신규 증분

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `raw_ingr_norm` | `character varying(255)` | PK | 소문자·공백 정규화 원문 영문 성분 토큰 | hawthorn berry 60% ethanol extract |
| 2 | `raw_ingr_sample` | `text` | NOT NULL | 정규화 전 원문 영문 성분명 샘플 | Hawthorn Berry 60% Ethanol Extract |
| 3 | `drug_count` | `integer` | NOT NULL | 해당 성분을 보유한 국내 품목 수 (기본: 0) | 17 |
| 4 | `base_name_clean` | `text` | NULL | 기준 성분 name_clean | hawthorn berry 60% ethanol extract |
| 5 | `rxcui` | `character varying(20)` | NULL | NLM RxNorm 개념 식별자 (RxCUI) | - |
| 6 | `rx_ingr_name` | `text` | NULL | RxNorm 정규화 성분명 | - |
| 7 | `unii` | `character varying(20)` | NULL | FDA 고유 물질 식별자 (UNII) | - |
| 8 | `monograph_key` | `character varying(255)` | NULL | 해외 모노그래프 고유 식별자 (UNII/RxCUI 기반) | - |
| 9 | `match_method` | `character varying(30)` | NULL | RXNORM_IN  /  RXNORM_EXACT  /  SALT_STRIPPED  /  DIRECT | - |
| 10 | `status` | `character varying(20)` | NOT NULL | PENDING  /  MATCHED  /  NO_FDA_LABEL  /  NOT_FOUND  /  ERROR (기본: 'PENDING'::character varying) | NOT_FOUND |
| 11 | `error_message` | `text` | NULL | 실패 시 오류 메시지 | - |
| 12 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 0cce0615d4d8b8c1886defc95899da76739… |
| 13 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-10 22:39:01.302081+09:00 |
| 14 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 23:08:50.625194+09:00 |
| 15 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 16 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_ext_ingr_global_map_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_ext_ingr_global_map_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |
| `ck_ext_map_drug_count` | CHECK | `CHECK ((drug_count >= 0))` |
| `ck_ext_map_method` | CHECK | `CHECK (((match_method IS NULL) OR ((match_method)::text = ANY ((ARRAY['RXNORM_IN'::character varying, 'RXNORM_EXACT'::character varying, 'SALT_STRIPPED'::character varying, 'DIRECT'::character varying])::text[]))))` |
| `ck_ext_map_status` | CHECK | `CHECK (((status)::text = ANY ((ARRAY['PENDING'::character varying, 'MATCHED'::character varying, 'NO_FDA_LABEL'::character varying, 'NOT_FOUND'::character varying, 'ERROR'::character varying])::text[])))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `ext_ingr_global_map_pkey` | PK | BTREE | `(raw_ingr_norm)` |
| `idx_ext_map_mono_key` | INDEX | BTREE | `(monograph_key) WHERE (monograph_key IS NOT NULL)` |
| `idx_ext_map_status` | INDEX | BTREE | `(status, drug_count DESC)` |
| `idx_ext_map_unii` | INDEX | BTREE | `(unii) WHERE (unii IS NOT NULL)` |

### `src.ext_ingr_monographs`

> **설명:** OpenFDA 공식 의약품 라벨 19개 임상 섹션 원문
> **유형:** Table · **컬럼 수:** 42 · **적재 건수:** 1,248 · **용량:** 31 MB · **PK:** `monograph_key` · **갱신:** 월간 신규 증분

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `monograph_key` | `character varying(255)` | PK | UNII 우선, 없으면 소문자 canonical_name | 786Z46389E |
| 2 | `unii` | `character varying(20)` | NULL | FDA 고유 물질 식별자 (UNII) | 786Z46389E |
| 3 | `rxcui` | `character varying(20)` | NULL | NLM RxNorm 개념 식별자 (RxCUI) | 235743 |
| 4 | `canonical_name` | `text` | NOT NULL | 표준 영문 성분명 | metformin hydrochloride |
| 5 | `synonyms` | `jsonb` | NULL | 영문 동의어 목록 | ['metFORMIN hydrochloride', 'METFOR… |
| 6 | `pharm_class_epc` | `jsonb` | NULL | FDA 확립 약리학적 분류 (EPC) | - |
| 7 | `pharm_class_moa` | `jsonb` | NULL | FDA 작용기전 분류 (MoA) | - |
| 8 | `pharm_class_cs` | `jsonb` | NULL | FDA 화학구조 분류 (CS) | - |
| 9 | `fda_set_id` | `character varying(64)` | NULL | OpenFDA SPL Set ID | 06ade2e1-5981-4e3d-b7e9-7ff083eb4551 |
| 10 | `fda_spl_id` | `character varying(64)` | NULL | OpenFDA SPL 문서 고유 ID | 5ff27392-eab5-4971-e063-6394a90aed35 |
| 11 | `fda_effective_date` | `date` | NULL | 원천: effective_time (YYYYMMDD -> DATE 정형화) | 2026-11-10 |
| 12 | `fda_product_type` | `character varying(60)` | NULL | FDA 의약품 유형 (처방/OTC) | HUMAN PRESCRIPTION DRUG |
| 13 | `fda_brand_name` | `text` | NULL | FDA 대표 브랜드명 | Metformin HCl |
| 14 | `fda_generic_name` | `text` | NULL | FDA 대표 제네릭명 | METFORMIN HCL |
| 15 | `fda_route` | `jsonb` | NULL | FDA 투여경로 | ['ORAL'] |
| 16 | `is_single_ingredient_label` | `boolean` | NOT NULL | 단일성분 라벨 여부 (기본: false) | True |
| 17 | `section_score` | `smallint` | NOT NULL | 대표 라벨 섹션 충실도 점수 (기본: 0) | 37 |
| 18 | `boxed_warning` | `text` | NULL | FDA 블랙박스 경고 (최고 등급 경고) | - |
| 19 | `description` | `text` | NULL | 성분·제제 개요 | DESCRIPTION Metformin Hydrochloride… |
| 20 | `indications_and_usage` | `text` | NULL | 적응증 및 용도 (FDA) | INDICATIONS & USAGE Metformin Hydro… |
| 21 | `dosage_and_administration` | `text` | NULL | 용법·용량 (FDA) | DOSAGE & ADMINISTRATION There is no… |
| 22 | `contraindications` | `text` | NULL | 금기 (FDA) | CONTRAINDICATIONS Metformin Hydroch… |
| 23 | `warnings_and_cautions` | `text` | NULL | 경고 및 주의사항 (FDA) | - |
| 24 | `adverse_reactions` | `text` | NULL | 이상반응 (FDA) | ADVERSE REACTIONS In a US double-bl… |
| 25 | `drug_interactions` | `text` | NULL | 약물 상호작용 (FDA) | DRUG INTERACTIONS (Clinical Evaluat… |
| 26 | `use_in_specific_populations` | `text` | NULL | 특수 집단 투여 (신/간장애·고령 등) | - |
| 27 | `pregnancy` | `text` | NULL | 임부 투여 (FDA) | PREGNANCY Teratogenic Effects: Preg… |
| 28 | `pediatric_use` | `text` | NULL | 소아 투여 (FDA) | PEDIATRIC USE The safety and effect… |
| 29 | `geriatric_use` | `text` | NULL | 고령자 투여 (FDA) | GERIATRIC USE Controlled clinical s… |
| 30 | `overdosage` | `text` | NULL | 과량 투여 시 처치 (FDA) | OVERDOSAGE Overdose of metformin hy… |
| 31 | `clinical_pharmacology` | `text` | NULL | 임상약리 (FDA) | CLINICAL PHARMACOLOGY Mechanism of … |
| 32 | `mechanism_of_action` | `text` | NULL | 작용기전 (FDA) | - |
| 33 | `pharmacodynamics` | `text` | NULL | 약력학 (FDA) | - |
| 34 | `pharmacokinetics` | `text` | NULL | 약동학 — 흡수·분포·대사·배설 (FDA) | - |
| 35 | `nonclinical_toxicology` | `text` | NULL | 비임상 독성 (FDA) | - |
| 36 | `clinical_studies` | `text` | NULL | 임상시험 결과 (FDA) | - |
| 37 | `recent_major_changes` | `text` | NULL | 최근 주요 라벨 변경사항 (FDA) | - |
| 38 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | bbd189d546d4f3f3a48d07e8d6789033ea7… |
| 39 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-10 22:40:52.749152+09:00 |
| 40 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 22:40:52.749152+09:00 |
| 41 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 42 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_ext_ingr_monographs_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_ext_ingr_monographs_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |
| `ck_ext_mono_score` | CHECK | `CHECK ((section_score >= 0))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `ext_ingr_monographs_pkey` | PK | BTREE | `(monograph_key)` |
| `idx_ext_mono_name_trgm` | INDEX | GIN | `(canonical_name gin_trgm_ops)` |
| `idx_ext_mono_rxcui` | INDEX | BTREE | `(rxcui) WHERE (rxcui IS NOT NULL)` |
| `idx_ext_mono_unii` | INDEX | BTREE | `(unii) WHERE (unii IS NOT NULL)` |


### `src.ext_atc_classes`

> **유형:** Table · **컬럼:** 11개 · **적재 건수:** 5,330건 · **용량:** 1264 kB
> **설명:** WHO ATC 계층 분류 사전 (Level 1~4: NIH NLM RxClass, Level 5 보강: Wikidata CC0 1.0)

| 컬럼명 | 타입 | NULL | 기본값 | 설명 |
|---|---|---|---|---|
| `atc_code` | `character varying(10)` | NO | `-` | ATC 분류 코드 (1/3/4/5/7자리) |
| `atc_level` | `smallint` | NO | `-` | ATC 계층 단계 (1: 해부학적 주군, 2: 치료학적 부군, 3: 약리학적 소군, 4: 화학적 소군, 5: 화학물질명) |
| `parent_code` | `character varying(10)` | YES | `-` | 직계 상위 ATC 코드 (Level 1은 NULL) |
| `atc_name_en` | `text` | NO | `-` | 영문 분류명 |
| `atc_name_ko` | `text` | YES | `-` | 국문 분류명 (향후 확장용) |
| `source_system` | `character varying(30)` | NO | `'NLM_RXCLASS'::character varying` | 수집 원천 식별자 (NLM_RXCLASS | WIKIDATA) |
| `row_hash` | `character varying(64)` | NO | `-` | - |
| `first_seen_at` | `timestamp with time zone` | NO | `now()` | - |
| `updated_at` | `timestamp with time zone` | NO | `now()` | - |
| `is_deleted` | `boolean` | NO | `false` | - |
| `deleted_at` | `timestamp with time zone` | YES | `-` | - |

**제약조건**

| 제약명 | 유형 | 정의 |
|---|---|---|
| `ck_ext_atc_classes_level` | CHECK | `CHECK (((atc_level >= 1) AND (atc_level <= 5)))` |
| `ck_ext_atc_classes_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_ext_atc_classes_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |
| `ext_atc_classes_atc_code_not_null` | n | `NOT NULL atc_code` |
| `ext_atc_classes_atc_level_not_null` | n | `NOT NULL atc_level` |
| `ext_atc_classes_atc_name_en_not_null` | n | `NOT NULL atc_name_en` |
| `ext_atc_classes_first_seen_at_not_null` | n | `NOT NULL first_seen_at` |
| `ext_atc_classes_is_deleted_not_null` | n | `NOT NULL is_deleted` |
| `ext_atc_classes_row_hash_not_null` | n | `NOT NULL row_hash` |
| `ext_atc_classes_source_system_not_null` | n | `NOT NULL source_system` |
| `ext_atc_classes_updated_at_not_null` | n | `NOT NULL updated_at` |
| `ext_atc_classes_pkey` | PRIMARY KEY | `PRIMARY KEY (atc_code)` |

**인덱스**

| 인덱스명 | 정의 |
|---|---|
| `ext_atc_classes_pkey` | `CREATE UNIQUE INDEX ext_atc_classes_pkey ON src.ext_atc_classes USING btree (atc_code)` |
| `idx_ext_atc_level` | `CREATE INDEX idx_ext_atc_level ON src.ext_atc_classes USING btree (atc_level) WHERE (NOT is_deleted)` |
| `idx_ext_atc_parent` | `CREATE INDEX idx_ext_atc_parent ON src.ext_atc_classes USING btree (parent_code) WHERE ((parent_code IS NOT NULL) AND (NOT is_deleted))` |

### `src.hira_atc_master`

> **설명:** 보험코드별 WHO ATC 7자리 분류 코드 및 약효군명
> **유형:** Table · **컬럼 수:** 16 · **적재 건수:** 21,967 · **용량:** 7776 kB · **PK:** `edi_code`, `atc_code` · **갱신:** 월간 전량

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `edi_code` | `character varying(20)` | PK | 원천: 제품코드 (9자리 zfill 복원) | 645302132 |
| 2 | `atc_code` | `character varying(20)` | PK | 원천: ATC코드 (5자리 또는 7자리) | N05CC01 |
| 3 | `atc_name` | `text` | NULL | WHO ATC 약효군명 | chloral hydrate |
| 4 | `ingr_code` | `character varying(20)` | NULL | 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | 130830ASY |
| 5 | `meft_div_no` | `character varying(20)` | NULL | 원천: 식약분류 (3자리) | 112 |
| 6 | `item_name` | `text` | NULL | 제품명 (국문) | 포크랄시럽(포수클로랄)_(9.5g/95mL) |
| 7 | `entp_name` | `text` | NULL | 제조/수입 업체명 (국문) | 한림제약(주) |
| 8 | `atc_lvl1` | `character varying(1)` | GENERATED | WHO ATC 1단계 해부학적 대분류 코드 (1자리) (생성식: "left"((atc_code)::text, 1)) | N |
| 9 | `atc_lvl2` | `character varying(3)` | GENERATED | WHO ATC 2단계 치료군 분류 코드 (3자리) (생성식: "left"((atc_code)::text, 3)) | N05 |
| 10 | `atc_lvl3` | `character varying(4)` | GENERATED | WHO ATC 3단계 약리군 분류 코드 (4자리) (생성식: "left"((atc_code)::text, 4)) | N05C |
| 11 | `atc_lvl4` | `character varying(5)` | GENERATED | WHO ATC 4단계 코드 (앞 5자리, 동일 약효군) (생성식: "left"((atc_code)::text, 5)) | N05CC |
| 12 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 8c7b1a5bdd632ef744798fb4489d8ca7698… |
| 13 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-10 19:34:00.507368+09:00 |
| 14 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 19:34:00.507368+09:00 |
| 15 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 16 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_hira_atc_master_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_hira_atc_master_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `hira_atc_master_pkey` | PK | BTREE | `(edi_code, atc_code)` |
| `idx_hira_atc_code` | INDEX | BTREE | `(atc_code)` |
| `idx_hira_atc_ingr` | INDEX | BTREE | `(ingr_code) WHERE (ingr_code IS NOT NULL)` |
| `idx_hira_atc_lvl4` | INDEX | BTREE | `(atc_lvl4)` |

### `src.hira_dgamt`

> **설명:** 심평원 약가기준정보 SCD Type 2 이력(급여·상한가·주성분코드·변경전후 EDI)
> **유형:** Table · **컬럼 수:** 24 · **적재 건수:** 94,433 · **용량:** 30 MB · **PK:** `edi_code`, `apply_start_date` · **갱신:** 월간 증분 / 분기 전량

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
| 9 | `unit` | `character varying(30)` | NULL | 단위 | 정 |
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
| 20 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 57df9f1d466a6566372553a0b75a86728d2… |
| 21 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-10 07:21:10.286117+09:00 |
| 22 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 07:21:10.286117+09:00 |
| 23 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 24 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_hira_dgamt_add_price` | CHECK | `CHECK (((low_price_ess_add_price IS NULL) OR (low_price_ess_add_price >= 0)))` |
| `ck_hira_dgamt_max_price` | CHECK | `CHECK (((max_price IS NULL) OR (max_price >= 0)))` |
| `ck_hira_dgamt_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_hira_dgamt_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `hira_dgamt_pkey` | PK | BTREE | `(edi_code, apply_start_date)` |
| `idx_hira_dgamt_apply_date` | INDEX | BTREE | `(apply_start_date DESC)` |
| `idx_hira_dgamt_ingr` | INDEX | BTREE | `(ingr_code) WHERE (ingr_code IS NOT NULL)` |
| `idx_hira_dgamt_pay_type` | INDEX | BTREE | `(pay_type)` |

### `src.hira_disease_master`

> **설명:** KCD-8 한국표준질병사인분류 사전(한글/영문명·완전코드·감염병 구분)
> **유형:** Table · **컬럼 수:** 19 · **적재 건수:** 44,846 · **용량:** 34 MB · **PK:** `disease_code` · **갱신:** 월간 전량

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `disease_code` | `character varying(20)` | PK | 원천: 상병기호 (KCD 코드) | A00 |
| 2 | `disease_cat3` | `character varying(3)` | GENERATED | KCD-8 3단 분류 코드 (생성식: "left"((disease_code)::text, 3)) | A00 |
| 3 | `disease_kor_name` | `text` | NOT NULL | 원천: 한글명 (대표명) | 콜레라 |
| 4 | `disease_eng_name` | `text` | NULL | 원천: 영문명 (대표명) | Cholera |
| 5 | `synonyms_kor` | `text` | NULL | 원천: 한글 동의어·포함용어 ( /  구분 병합) | - |
| 6 | `synonyms_eng` | `text` | NULL | 원천: 영문 동의어·포함용어 ( /  구분 병합) | - |
| 7 | `alias_count` | `integer` | NOT NULL | 해당 상병코드의 동의어·유의어 건수 (기본: 0) | 0 |
| 8 | `complete_flag` | `character varying(10)` | NULL | 원천: 완전코드구분 | N |
| 9 | `main_disease_flag` | `character varying(20)` | NULL | 원천: 주상병사용구분 | - |
| 10 | `sex_type` | `character varying(20)` | NULL | 성별 제한 구분 (남성/여성 전용 상병 등) | - |
| 11 | `min_age` | `character varying(20)` | NULL | 상병 적용 하한 연령 | - |
| 12 | `max_age` | `character varying(20)` | NULL | 상병 적용 상한 연령 | - |
| 13 | `med_type` | `character varying(30)` | NULL | 원천: 양한방구분 | 양·한방 공통 |
| 14 | `infect_type` | `character varying(30)` | NULL | 원천: 법정감염병구분 | 제2급 |
| 15 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 0993069f99b5c0df63865ad068f9c514898… |
| 16 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-10 19:34:25.724196+09:00 |
| 17 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 19:34:25.724196+09:00 |
| 18 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 19 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_hira_disease_aliases` | CHECK | `CHECK ((alias_count >= 0))` |
| `ck_hira_disease_master_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_hira_disease_master_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `hira_disease_master_pkey` | PK | BTREE | `(disease_code)` |
| `idx_hira_disease_cat3` | INDEX | BTREE | `(disease_cat3)` |
| `idx_hira_disease_eng_trgm` | INDEX | GIN | `(disease_eng_name gin_trgm_ops)` |
| `idx_hira_disease_kor_trgm` | INDEX | GIN | `(disease_kor_name gin_trgm_ops)` |
| `idx_hira_disease_syn_trgm` | INDEX | GIN | `(synonyms_kor gin_trgm_ops)` |

### `src.hira_ingr_master`

> **설명:** 심평원 주성분 9자리 마스터(앞4자리 자동 생성·약효분류·투여경로·제형)
> **유형:** Table · **컬럼 수:** 17 · **적재 건수:** 60,901 · **용량:** 19 MB · **PK:** `ingr_code`, `ingr_name`, `quantity_text`, `unit_name` · **갱신:** 월간 전량

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `ingr_code` | `character varying(20)` | PK | 원천: gnlNmCd (9자리 일반명코드) | 141638COM |
| 2 | `ingr_name` | `text` | PK | 원천: gnlNm (영문 일반명) | desoxymethasone |
| 3 | `quantity_text` | `text` | PK | 원천: iqtyTxt (함량, 공란은 빈문자열) (기본: ''::text) | 12.5 |
| 4 | `unit_name` | `text` | PK | 원천: unit (단위, 공란은 빈문자열) (기본: ''::text) | mg(2.5mg/g) |
| 5 | `meft_div_no` | `character varying(10)` | NULL | 원천: meftDivNo (3자리 복지부 약효분류번호) | 264 |
| 6 | `div_name` | `text` | NULL | 원천: divNm (약효분류명) | 진통·진양·수렴·소염제 |
| 7 | `route` | `text` | NULL | 원천: injcPthCdNm (투여경로) | 외용 |
| 8 | `form_name` | `text` | NULL | 원천: fomnTpCdNm (제형명) | 연고제 |
| 9 | `ingr_base_code` | `character varying(4)` | GENERATED | 심평원 주성분 앞 4자리 (동일성분 그룹 키) (생성식: SUBSTRING(ingr_code FROM 1 FOR …) | 1416 |
| 10 | `strength_code` | `character varying(2)` | GENERATED | 심평원 주성분 함량 구분 코드 (5~6번째 자리) (생성식: SUBSTRING(ingr_code FROM 5 FOR …) | 38 |
| 11 | `route_code` | `character varying(1)` | GENERATED | 심평원 투여경로 코드 (7번째 자리) (생성식: SUBSTRING(ingr_code FROM 7 FOR …) | C |
| 12 | `form_code` | `character varying(2)` | GENERATED | 심평원 제형 코드 (8~9번째 자리) (생성식: SUBSTRING(ingr_code FROM 8 FOR …) | OM |
| 13 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 797e8a04b7b250ffda09e38289f6a83c658… |
| 14 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-10 20:37:55.047431+09:00 |
| 15 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 20:37:55.047431+09:00 |
| 16 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 17 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_hira_ingr_master_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_hira_ingr_master_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `hira_ingr_master_pkey` | PK | BTREE | `(ingr_code, ingr_name, quantity_text, unit_name)` |
| `idx_hira_ingr_base_code` | INDEX | BTREE | `(ingr_base_code)` |
| `idx_hira_ingr_meft_div` | INDEX | BTREE | `(meft_div_no)` |

### `src.kpis_standard_codes`

> **설명:** 식약처(item_seq) ↔ 심평원(edi_code) 연결 브리지 및 포장/바코드 마스터
> **유형:** Table · **컬럼 수:** 23 · **적재 건수:** 513,841 · **용량:** 172 MB · **PK:** `kd_barcode`, `apply_start_date` · **갱신:** 월간 CSV 전량

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `kd_barcode` | `character varying(13)` | PK | 원천 CSV: 표준코드 (13자리 바코드) | 8800734003405 |
| 2 | `apply_start_date` | `date` | PK | 적용/고시 시작일자 | 2022-03-31 |
| 3 | `apply_end_date` | `date` | NOT NULL | 적용 종료일자 | 2022-12-26 |
| 4 | `edi_code` | `character varying(9)` | NOT NULL | ETL 파생: 표준코드[3:12] (9자리 보험코드) | 073400340 |
| 5 | `item_seq` | `character varying(20)` | NOT NULL | 원천 CSV: 품목기준코드 | 200410090 |
| 6 | `std_name` | `text` | NOT NULL | 표준코드 제품명 | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 7 | `transfer_start_date` | `date` | NULL | 양도양수 적용 시작일 | 2022-03-31 |
| 8 | `transfer_end_date` | `date` | NULL | 양도양수 적용 종료일 | 9999-12-31 |
| 9 | `pack_total_qty` | `integer` | NULL | 포장 총수량 | 0 |
| 10 | `max_price` | `bigint` | NULL | 상한금액 (원) | 0 |
| 11 | `pay_type_code` | `character varying(2)` | NULL | 원천 CSV: 급여/비급여구분 (0:급여, 9:비급여) | 9 |
| 12 | `is_safety_otc` | `boolean` | NULL | 안전상비의약품 여부 | False |
| 13 | `etc_otc_code` | `character varying(2)` | NULL | 원천 CSV: 일반/전문구분 (1:일반, 2:전문, 3:기타) | 2 |
| 14 | `is_special_drug` | `boolean` | NULL | 특수약품 여부 | False |
| 15 | `mfds_cancel_date` | `date` | NULL | 식약처 취소일자 (KPIS 기준) | - |
| 16 | `serial_excl_code` | `character varying(2)` | NULL | 일련번호 제외 코드 | 0 |
| 17 | `serial_excl_reason_code` | `character varying(4)` | NULL | 일련번호 제외 사유 코드 | - |
| 18 | `reader_type_code` | `character varying(2)` | NULL | 바코드 리더 구분 코드 | 0 |
| 19 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 46ad0958377c7621b5d0ea128e444559181… |
| 20 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-10 19:34:51.759635+09:00 |
| 21 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 19:34:51.759635+09:00 |
| 22 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 23 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_kpis_max_price` | CHECK | `CHECK (((max_price IS NULL) OR (max_price >= 0)))` |
| `ck_kpis_pack_qty` | CHECK | `CHECK (((pack_total_qty IS NULL) OR (pack_total_qty >= 0)))` |
| `ck_kpis_standard_codes_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_kpis_standard_codes_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `kpis_standard_codes_pkey` | PK | BTREE | `(kd_barcode, apply_start_date)` |
| `idx_kpis_apply_end` | INDEX | BTREE | `(apply_end_date DESC)` |
| `idx_kpis_edi_code` | INDEX | BTREE | `(edi_code)` |
| `idx_kpis_item_edi` | INDEX | BTREE | `(item_seq, edi_code)` |

### `src.mfds_drug_bioeq`

> **설명:** 생물학적동등성(생동성) 인정 품목 및 공고일
> **유형:** Table · **컬럼 수:** 13 · **적재 건수:** 12,053 · **용량:** 4192 kB · **PK:** `item_seq` · **갱신:** 주간 전량

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | 식약처 품목기준코드 (전체 허브 키) | 199700180 |
| 2 | `item_name` | `text` | NULL | 제품명 (국문) | 크목실린건조시럽4:1(아목시실린:클라불란산칼륨)[수출명: 클루목… |
| 3 | `entp_name` | `text` | NULL | 제조/수입 업체명 (국문) | (주)종근당 |
| 4 | `biz_reg_no` | `character varying(30)` | NULL | 원천: BIZRNO | 3128560679 |
| 5 | `ingr_kor_name` | `text` | NULL | 생동성 인정 대상 주성분명 (국문) | 아목시실린·클라불란산칼륨(4:1) |
| 6 | `ingr_qty` | `text` | NULL | 생동성 인정 대상 주성분 함량 | 27.031그램 |
| 7 | `dosage_form_name` | `text` | NULL | 원천: SHAPE_CODE_NAME | 건조시럽제, 산제 |
| 8 | `notice_date` | `date` | NULL | 원천: BIOEQ_PRODT_NOTICE_DATE | 2026-11-26 |
| 9 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 4aa4d55ea8a45ed5f62b0cedf9c3e3e6438… |
| 10 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-10 00:58:25.297260+09:00 |
| 11 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 00:58:25.297260+09:00 |
| 12 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 13 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mfds_drug_bioeq_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_mfds_drug_bioeq_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `mfds_drug_bioeq_pkey` | PK | BTREE | `(item_seq)` |
| `idx_mfds_bioeq_notice_date` | INDEX | BTREE | `(notice_date DESC)` |

### `src.mfds_drug_comp`

> **설명:** 식약처 지정 대조약 구분 및 공고일
> **유형:** Table · **컬럼 수:** 13 · **적재 건수:** 3,345 · **용량:** 1176 kB · **PK:** `item_seq` · **갱신:** 주간 전량

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `item_name` | `text` | NULL | 제품명 (국문) | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 3 | `entp_name` | `text` | NULL | 제조/수입 업체명 (국문) | 비아트리스코리아(주) |
| 4 | `biz_reg_no` | `character varying(30)` | NULL | 원천: BIZRNO | 3158601434 |
| 5 | `ingr_name` | `text` | NULL | 성분명 (국문) | 아토르바스타틴칼슘삼수화물 |
| 6 | `comp_drug_type` | `text` | NULL | 원천: COMP_DRUG_GB_KOR | 생동대조약 |
| 7 | `dosage_form_name` | `text` | NULL | 원천: SHAPE_CODE_NAME | 필름코팅정 |
| 8 | `notice_date` | `date` | NULL | 원천: BIOEQ_NOTICE_DATE | 2002-11-22 |
| 9 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | b0861f7a6ce25d047e61a0d66bd346423c0… |
| 10 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-10 07:19:31.824072+09:00 |
| 11 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 07:19:31.824072+09:00 |
| 12 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 13 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mfds_drug_comp_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_mfds_drug_comp_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `mfds_drug_comp_pkey` | PK | BTREE | `(item_seq)` |
| `idx_mfds_comp_notice_date` | INDEX | BTREE | `(notice_date DESC)` |

### `src.mfds_drug_guides`

> **설명:** e약은요 환자용 쉬운 복약안내 7개 항목
> **유형:** Table · **컬럼 수:** 19 · **적재 건수:** 4,739 · **용량:** 12 MB · **PK:** `item_seq` · **갱신:** 주간 전량

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | 식약처 품목기준코드 (전체 허브 키) | 197900277 |
| 2 | `item_name` | `text` | NULL | 제품명 (국문) | 게보린정(수출명:돌로린정) |
| 3 | `entp_name` | `text` | NULL | 제조/수입 업체명 (국문) | 삼진제약(주) |
| 4 | `biz_reg_no` | `text` | NULL | 원천: bizrno | 1248531621 |
| 5 | `efficacy_text` | `text` | NULL | 원천: efcyQesitm (HTML 정제) | 이 약은 두통, 치통, 발치(이를 뽑음)후 동통(통증), 인후(… |
| 6 | `usage_text` | `text` | NULL | 원천: useMethodQesitm (HTML 정제) | 성인은 1회 1정 1일 3회까지 공복시를 피해 복용합니다. 복용… |
| 7 | `warning_text` | `text` | NULL | 원천: atpnWarnQesitm (HTML 정제) | 매일 세잔 이상 정기적 음주자가 이 약 또는 다른 해열진통제를 … |
| 8 | `precaution_text` | `text` | NULL | 원천: atpnQesitm (HTML 정제) | 이 약에 과민증 또는 경험자, 다른 해열진통제(비스테로이드성 소… |
| 9 | `interaction_text` | `text` | NULL | 원천: intrcQesitm (HTML 정제) | 아세트아미노펜을 포함하는 다른 제품, 바르비탈계 약물, 삼환계 … |
| 10 | `side_effect_text` | `text` | NULL | 원천: seQesitm (HTML 정제) | 쇽 증상(호흡곤란, 온몸이 붉어짐, 혈관부기, 두드러기 등), … |
| 11 | `storage_text` | `text` | NULL | 원천: depositMethodQesitm (HTML 정제) | 습기와 빛을 피해 실온에서 보관하십시오. 어린이의 손이 닿지 않… |
| 12 | `image_url` | `text` | NULL | 원천: itemImage | https://nedrug.mfds.go.kr/pbp/cmn/i… |
| 13 | `open_date` | `date` | NULL | 원천: openDe | 2020-12-24 |
| 14 | `update_date` | `date` | NULL | 원천: updateDe | 2026-10-23 |
| 15 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 724977d95b8ecef15324bf3e86cd66d77c4… |
| 16 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-10 00:58:06.280211+09:00 |
| 17 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 00:58:06.280211+09:00 |
| 18 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 19 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mfds_drug_guides_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_mfds_drug_guides_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `mfds_drug_guides_pkey` | PK | BTREE | `(item_seq)` |
| `idx_mfds_guides_update_date` | INDEX | BTREE | `(update_date DESC)` |

### `src.mfds_drug_idents`

> **설명:** 낱알식별 정보(정제 이미지·모양·색상·각인·분할선·크기·마크)
> **유형:** Table · **컬럼 수:** 38 · **적재 건수:** 25,534 · **용량:** 15 MB · **PK:** `item_seq` · **갱신:** 주간 전량

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `item_name` | `text` | NULL | 제품명 (국문) | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 3 | `item_eng_name` | `text` | NULL | 제품명 (영문) | Lipitor Tab. 10mg |
| 4 | `entp_seq` | `text` | NULL | 업체 일련번호 | 2021005633 |
| 5 | `entp_name` | `text` | NULL | 제조/수입 업체명 (국문) | 비아트리스코리아(주) |
| 6 | `biz_reg_no` | `text` | NULL | 원천: BIZRNO | 3158601434 |
| 7 | `appearance` | `text` | NULL | 원천: CHART | 흰색의 원형 필름코팅정 |
| 8 | `image_url` | `text` | NULL | 원천: ITEM_IMAGE | https://nedrug.mfds.go.kr/pbp/cmn/i… |
| 9 | `print_front` | `text` | NULL | 앞면 식별 각인 | ATV |
| 10 | `print_back` | `text` | NULL | 뒷면 식별 각인 | 10 |
| 11 | `drug_shape` | `text` | NULL | 제형 모양 (원형/타원형 등) | 원형 |
| 12 | `color_front` | `text` | NULL | 원천: COLOR_CLASS1 | 하양 |
| 13 | `color_back` | `text` | NULL | 원천: COLOR_CLASS2 | - |
| 14 | `line_front` | `text` | NULL | 앞면 분할선 | - |
| 15 | `line_back` | `text` | NULL | 뒷면 분할선 | - |
| 16 | `length_long` | `text` | NULL | 원천: LENG_LONG | 5.5 |
| 17 | `length_short` | `text` | NULL | 원천: LENG_SHORT | 5.5 |
| 18 | `thickness` | `text` | NULL | 원천: THICK | 3.5 |
| 19 | `dosage_form_name` | `text` | NULL | 원천: FORM_CODE_NAME | 필름코팅정 |
| 20 | `class_no` | `text` | NULL | 식약처 분류번호 (5자리) | 02180 |
| 21 | `class_name` | `text` | NULL | 약효분류명 | 동맥경화용제 |
| 22 | `etc_otc_name` | `text` | NULL | 전문/일반의약품 구분명 | 전문의약품 |
| 23 | `mark_front_desc` | `text` | NULL | 원천: MARK_CODE_FRONT_ANAL | - |
| 24 | `mark_back_desc` | `text` | NULL | 원천: MARK_CODE_BACK_ANAL | - |
| 25 | `mark_front_img_url` | `text` | NULL | 원천: MARK_CODE_FRONT_IMG | - |
| 26 | `mark_back_img_url` | `text` | NULL | 원천: MARK_CODE_BACK_IMG | - |
| 27 | `mark_front_code` | `text` | NULL | 원천: MARK_CODE_FRONT | - |
| 28 | `mark_back_code` | `text` | NULL | 원천: MARK_CODE_BACK | - |
| 29 | `edi_code_raw` | `text` | NULL | 원천: EDI_CODE | 073400340 |
| 30 | `std_code_raw` | `text` | NULL | 원천: STD_CD | 8800734003405,8800734003412,8800734… |
| 31 | `permit_date` | `date` | NULL | 원천: ITEM_PERMIT_DATE | 2004-11-25 |
| 32 | `image_regist_date` | `date` | NULL | 원천: IMG_REGIST_TS | 2012-11-22 |
| 33 | `change_date` | `date` | NULL | 최종 허가 변경일자 | 2026-03-03 |
| 34 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 6d176078ba42db3e2c805191acfd7bb714d… |
| 35 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-10 00:55:59.854579+09:00 |
| 36 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 00:55:59.854579+09:00 |
| 37 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 38 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mfds_drug_idents_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_mfds_drug_idents_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `mfds_drug_idents_pkey` | PK | BTREE | `(item_seq)` |
| `idx_mfds_idents_class_no` | INDEX | BTREE | `(class_no)` |
| `idx_mfds_idents_shape_color` | INDEX | BTREE | `(drug_shape, color_front, color_back)` |

### `src.mfds_drug_main_ingrs`

> **설명:** 식약처 공식 1:N 주성분 상세(원료코드 Mxxxxxx·성분명·함량·단위)
> **유형:** Table · **컬럼 수:** 19 · **적재 건수:** 125,189 · **용량:** 58 MB · **PK:** `ingr_key` · **갱신:** 일간 단건 + 주간 30일 백필

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `ingr_key` | `character varying(32)` | PK | ETL 결정적 SHA-256[:32] 키 | dc507a102d10a23277b27c92f1e8d894 |
| 2 | `item_seq` | `character varying(20)` | NOT NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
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
| 13 | `main_ingr_eng` | `text` | NULL | 주성분 영문명 문자열 | Atorvastatin Calcium Trihydrate |
| 14 | `active_content_note` | `text` | NULL | 원천: CPNT_CTNT_CONT | - |
| 15 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 7af153e528fdcb199572b2ca5b458e14016… |
| 16 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-10 00:48:48.804657+09:00 |
| 17 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 00:48:48.804657+09:00 |
| 18 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 19 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_main_ingrs_key_hex` | CHECK | `CHECK (((ingr_key)::text ~ '^[0-9a-f]{32}$'::text))` |
| `ck_mfds_drug_main_ingrs_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_mfds_drug_main_ingrs_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `mfds_drug_main_ingrs_pkey` | PK | BTREE | `(ingr_key)` |
| `idx_mfds_main_ingrs_code` | INDEX | BTREE | `(material_code) WHERE (material_code IS NOT NULL)` |
| `idx_mfds_main_ingrs_item` | INDEX | BTREE | `(item_seq)` |
| `idx_mfds_main_ingrs_name` | INDEX | BTREE | `(material_name)` |

### `src.mfds_drug_prmsn_list`

> **설명:** 식약처 경량 허가 목록. 전문/일반·약효분류·큰 이미지 URL · 주간 List-Diff 기준표
> **유형:** Table · **컬럼 수:** 26 · **적재 건수:** 42,670 · **용량:** 22 MB · **PK:** `item_seq` · **갱신:** 주간 전량

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `item_name` | `text` | NOT NULL | 제품명 (국문) | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 3 | `item_eng_name` | `text` | NULL | 제품명 (영문) | Lipitor Tab. 10mg |
| 4 | `entp_name` | `text` | NULL | 제조/수입 업체명 (국문) | 비아트리스코리아(주) |
| 5 | `entp_eng_name` | `text` | NULL | 업체명 (영문) | Viatris |
| 6 | `entp_seq` | `character varying(30)` | NULL | 업체 일련번호 | 2021005633 |
| 7 | `entp_no` | `character varying(30)` | NULL | 업체 허가번호 | 933 |
| 8 | `biz_reg_no` | `character varying(20)` | NULL | 원천: BIZRNO (사업자등록번호) | 3158601434 |
| 9 | `permit_date` | `date` | NULL | 원천: ITEM_PERMIT_DATE (품목허가일자) | 2004-11-25 |
| 10 | `industry_type` | `character varying(50)` | NULL | 원천: INDUTY (업종 구분) | 의약품 및 의약외품 수입업 |
| 11 | `item_std_code` | `character varying(30)` | NULL | 원천: PRDLST_STDR_CODE (품목기준코드) | 200410090 |
| 12 | `etc_otc_name` | `character varying(30)` | NULL | 원천: SPCLTY_PBLC (전문/일반 구분) | 전문의약품 |
| 13 | `product_type` | `text` | NULL | 원천: PRDUCT_TYPE ([01140]해열.진통.소염제 등) | [02180]동맥경화용제 |
| 14 | `permit_no` | `character varying(50)` | NULL | 원천: PRDUCT_PRMISN_NO (품목허가번호) | 34 |
| 15 | `main_ingr_eng` | `text` | NULL | 원천: ITEM_INGR_NAME (영문 주성분 목록) | Atorvastatin Calcium Trihydrate |
| 16 | `main_ingr_count` | `integer` | NULL | 원천: ITEM_INGR_CNT (주성분 개수) | 1 |
| 17 | `big_image_url` | `text` | NULL | 원천: BIG_PRDT_IMG_URL (큰 제품 이미지 URL) | https://nedrug.mfds.go.kr/pbp/cmn/i… |
| 18 | `permit_kind_code` | `character varying(30)` | NULL | 허가/신고 구분코드 | 허가 |
| 19 | `cancel_date` | `date` | NULL | 허가 취소/취하 일자 | - |
| 20 | `cancel_status` | `character varying(20)` | NULL | 원천: CANCEL_NAME (허가상태) | 정상 |
| 21 | `edi_code_raw` | `text` | NULL | 원천: EDI_CODE (원문 보험코드) | 073400340 |
| 22 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 8da89de752ef517b7fcb8216d9739335312… |
| 23 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-09 23:54:31.800154+09:00 |
| 24 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-09 23:54:31.800154+09:00 |
| 25 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 26 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mfds_drug_prmsn_list_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_mfds_drug_prmsn_list_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |
| `ck_prmsn_list_ingr_cnt` | CHECK | `CHECK (((main_ingr_count IS NULL) OR (main_ingr_count >= 0)))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `mfds_drug_prmsn_list_pkey` | PK | BTREE | `(item_seq)` |
| `idx_mfds_prmsn_cancel` | INDEX | BTREE | `(cancel_status)` |
| `idx_mfds_prmsn_etc_otc` | INDEX | BTREE | `(etc_otc_name)` |
| `idx_mfds_prmsn_product_type` | INDEX | BTREE | `(product_type)` |

### `src.mfds_drug_recalls`

> **설명:** 위해의약품 회수·판매중지 명령 이력 및 제조번호
> **유형:** Table · **컬럼 수:** 21 · **적재 건수:** 954 · **용량:** 744 kB · **PK:** `recall_key` · **갱신:** 일간 + 주간 전량

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `recall_key` | `character varying(32)` | PK | ETL 결정적 SHA-256[:32] 키 | f98ab4da4dace0a1a17a24b2dbd52c48 |
| 2 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200900384 |
| 3 | `item_name` | `text` | NULL | 원천: PRDUCT | 드림아이알지피(폴리헥사메틸렌비구아니드염산염 액 20%) |
| 4 | `entp_name` | `text` | NULL | 원천: ENTRPS | 주식회사 케이앤제이씨 |
| 5 | `entp_address` | `text` | NULL | 원천: ENTRPS_ADRES | 전남광주통합특별시 북구 |
| 6 | `biz_reg_no` | `character varying(30)` | NULL | 원천: BIZRNO | 1298175306 |
| 7 | `std_code_raw` | `text` | NULL | 원천: STD_CD | - |
| 8 | `recall_reason` | `text` | NULL | 원천: RTRVL_RESN | 자진회수 |
| 9 | `lot_no` | `text` | NULL | 원천: MNFCTUR_NO | L025091001,L026090701 |
| 10 | `manufacture_date_raw` | `character varying(50)` | NULL | 원천: MNFCTUR_DT | - |
| 11 | `shelf_life_raw` | `text` | NULL | 원천: USGPD | 제조일로부터 36개월 |
| 12 | `package_unit` | `text` | NULL | 원천: PACKNG_UNIT | 자사포장 |
| 13 | `command_timestamp_raw` | `character varying(20)` | NULL | 원천: RTRVL_CMMND_DT | - |
| 14 | `command_date` | `date` | NULL | 원천: RECALL_COMMAND_DATE (DATE 정형화) | 2026-12-08 |
| 15 | `open_end_date` | `date` | NULL | 원천: OPEN_END_DATE (DATE 정형화) | 2029-12-07 |
| 16 | `remark` | `text` | NULL | 원천: RM | - |
| 17 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | b9a8db4b3f792b8768cda182655e0731d15… |
| 18 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-11 21:31:31.730019+09:00 |
| 19 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-11 21:31:31.730019+09:00 |
| 20 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 21 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mfds_drug_recalls_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_mfds_drug_recalls_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |
| `ck_recalls_key_hex` | CHECK | `CHECK (((recall_key)::text ~ '^[0-9a-f]{32}$'::text))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `mfds_drug_recalls_pkey` | PK | BTREE | `(recall_key)` |
| `idx_mfds_recalls_cmd_date` | INDEX | BTREE | `(command_date DESC)` |
| `idx_mfds_recalls_item` | INDEX | BTREE | `(item_seq) WHERE (item_seq IS NOT NULL)` |
| `idx_mfds_recalls_open_end` | INDEX | BTREE | `(open_end_date DESC)` |

### `src.mfds_drugs`

> **설명:** 전체 중심 허브. 식약처 허가 상세·성상·저장·유효기간·효능/용법/주의/전문가 원문
> **유형:** Table · **컬럼 수:** 49 · **적재 건수:** 42,670 · **용량:** 530 MB · **PK:** `item_seq` · **갱신:** 일간 증분 + 주간 List-Diff

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `item_name` | `text` | NOT NULL | 제품명 (국문) | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 3 | `item_eng_name` | `text` | NULL | 제품명 (영문) | Lipitor Tab. 10mg |
| 4 | `entp_name` | `text` | NULL | 제조/수입 업체명 (국문) | 비아트리스코리아(주) |
| 5 | `entp_eng_name` | `text` | NULL | 업체명 (영문) | Viatris |
| 6 | `entp_no` | `character varying(30)` | NULL | 업체 허가번호 | 933 |
| 7 | `biz_reg_no` | `character varying(20)` | NULL | 원천: BIZRNO (사업자등록번호) | 3158601434 |
| 8 | `consign_manufacturer` | `text` | NULL | 원천: CNSGN_MANUF (위탁제조업체) | Viatris Pharmaceuticals LLC, Pfizer… |
| 9 | `etc_otc_code` | `character varying(20)` | NULL | 전문/일반 구분 원본값 | 전문의약품 |
| 10 | `permit_kind_name` | `character varying(50)` | NULL | 허가/신고 구분명 | 허가 |
| 11 | `product_category` | `character varying(50)` | NULL | 원천: MAKE_MATERIAL_FLAG (완제의약품/원료의약품) | 완제의약품 |
| 12 | `industry_type` | `character varying(100)` | NULL | 원천: INDUTY_TYPE (업종 구분) | 의약품 및 의약외품 수입업 |
| 13 | `new_drug_class` | `character varying(100)` | NULL | 원천: NEWDRUG_CLASS_NAME (신약 구분) | - |
| 14 | `narcotic_kind` | `character varying(100)` | NULL | 원천: NARCOTIC_KIND_CODE (마약/향정/한외마약) | - |
| 15 | `is_rare_drug` | `boolean` | NULL | 원천: RARE_DRUG_YN (Y->TRUE, N->FALSE, 공란->NULL) | False |
| 16 | `atc_code` | `character varying(20)` | NULL | WHO ATC 코드 (최대 7자리) | C10AA05 |
| 17 | `cancel_status` | `character varying(20)` | NULL | 원천: CANCEL_NAME (정상/취하/유효기간만료/취소 등) | 정상 |
| 18 | `permit_date` | `date` | NULL | 원천: ITEM_PERMIT_DATE | 2004-11-25 |
| 19 | `cancel_date` | `date` | NULL | 허가 취소/취하 일자 | - |
| 20 | `change_date` | `date` | NULL | 최종 허가 변경일자 | 2026-03-03 |
| 21 | `reexam_target` | `text` | NULL | 재심사 대상 구분 | - |
| 22 | `reexam_period` | `text` | NULL | 원천: REEXAM_DATE (재심사 기간 문자열) | - |
| 23 | `data_protect_start_date` | `date` | NULL | 자료보호 시작일 | - |
| 24 | `data_protect_end_date` | `date` | NULL | 자료보호 종료일 | - |
| 25 | `change_history` | `text` | NULL | 원천: GBN_NAME (변경이력 요약) | 사용상주의사항변경(부작용포함), 2026-03-03/사용상주의사… |
| 26 | `appearance` | `text` | NULL | 원천: CHART (성상) | 흰색의 원형 필름코팅정 |
| 27 | `total_content` | `text` | NULL | 총량 | 1정 (103.00 mg) 중 |
| 28 | `package_unit` | `text` | NULL | 원천: PACK_UNIT (포장단위) | 28정(7정/블리스터X4), 90정/병 |
| 29 | `storage_method` | `text` | NULL | 저장방법 | 기밀용기, 실온보관 |
| 30 | `validity_period` | `text` | NULL | 원천: VALID_TERM (유효기간) | 제조일로부터 36 개월 |
| 31 | `material_raw` | `text` | NULL | 원천: MATERIAL_NAME (원료약품 및 분량 원문) | 총량 : 1정 (103.00 mg) 중\|성분명 : 아토르바스타… |
| 32 | `main_ingr_kor` | `text` | NULL | 원천: MAIN_ITEM_INGR (주성분 한글 원문) | [M215219]아토르바스타틴칼슘삼수화물 |
| 33 | `main_ingr_eng` | `text` | NULL | 주성분 영문명 문자열 | Atorvastatin Calcium Trihydrate |
| 34 | `additives_raw` | `text` | NULL | 원천: INGR_NAME (첨가제 원문) | [M040826]히드록시프로필셀룰로오스\|[M051564]탄산칼… |
| 35 | `edi_code_raw` | `text` | NULL | 원천: EDI_CODE | 073400340 |
| 36 | `barcode_raw` | `text` | NULL | 원천: BAR_CODE | 8800734003405,8800734003412,8800734… |
| 37 | `ee_doc_url` | `text` | NULL | 원천: EE_DOC_ID (효능효과 PDF URL) | HTTPS://NEDRUG.MFDS.GO.KR/PBP/CMN/P… |
| 38 | `ud_doc_url` | `text` | NULL | 원천: UD_DOC_ID (용법용량 PDF URL) | HTTPS://NEDRUG.MFDS.GO.KR/PBP/CMN/P… |
| 39 | `nb_doc_url` | `text` | NULL | 원천: NB_DOC_ID (주의사항 PDF URL) | HTTPS://NEDRUG.MFDS.GO.KR/PBP/CMN/P… |
| 40 | `insert_file_url` | `text` | NULL | 원천: INSERT_FILE (첨부문서 URL) | - |
| 41 | `ee_doc_text` | `text` | NULL | 원천: EE_DOC_DATA (XML 정제) | 1. 다음의 심장혈관 질환에 대한 위험성감소 1) 관상동맥 심장… |
| 42 | `ud_doc_text` | `text` | NULL | 원천: UD_DOC_DATA (XML 정제) | 아토르바스타틴을 투여전 및 투여중인 환자는 표준 콜레스테롤 저하… |
| 43 | `nb_doc_text` | `text` | NULL | 원천: NB_DOC_DATA (XML 정제) | 1. 경고 현저한 크레아틴키나아제(CK) 레벨 상승이 나타나거나… |
| 44 | `pn_doc_text` | `text` | NULL | 원천: PN_DOC_DATA (전문가용 문서 XML 정제) | - |
| 45 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 5c377b859aeed4836f706d6937c6e90a3e1… |
| 46 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-10 00:35:42.447020+09:00 |
| 47 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 07:14:42.043089+09:00 |
| 48 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 49 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mfds_drugs_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_mfds_drugs_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `mfds_drugs_pkey` | PK | BTREE | `(item_seq)` |
| `idx_mfds_drugs_atc` | INDEX | BTREE | `(atc_code) WHERE (atc_code IS NOT NULL)` |
| `idx_mfds_drugs_cancel` | INDEX | BTREE | `(cancel_status)` |
| `idx_mfds_drugs_change_date` | INDEX | BTREE | `(change_date DESC) WHERE (change_date IS NOT NULL)` |
| `idx_mfds_drugs_deleted` | INDEX | BTREE | `(deleted_at DESC) WHERE is_deleted` |
| `idx_mfds_drugs_permit_date` | INDEX | BTREE | `(permit_date DESC) WHERE (permit_date IS NOT NULL)` |

### `src.mfds_dur_age`

> **설명:** DUR 특정연령대 금기 (품목 단위)
> **유형:** Table · **컬럼 수:** 27 · **적재 건수:** 2,769 · **용량:** 2128 kB · **PK:** `rule_key` · **갱신:** 주간 전량

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | PK | DUR 규칙 고유 해시 키 | 57536551f5fd3f41269ed583d25bad32 |
| 2 | `type_name` | `text` | NULL | DUR 유형 국문명 | 특정연령대금기 |
| 3 | `item_seq` | `character varying(20)` | NOT NULL | 식약처 품목기준코드 (전체 허브 키) | 197900277 |
| 4 | `item_name` | `text` | NULL | 제품명 (국문) | 게보린정(수출명:돌로린정) |
| 5 | `entp_name` | `text` | NULL | 제조/수입 업체명 (국문) | 삼진제약(주) |
| 6 | `etc_otc_name` | `text` | NULL | 전문/일반의약품 구분명 | 일반의약품 |
| 7 | `class_code` | `text` | NULL | 식약처 약효분류번호 | 01140 |
| 8 | `class_name` | `text` | NULL | 약효분류명 | 해열.진통.소염제 |
| 9 | `appearance` | `text` | NULL | 원천: CHART | 홍색의 정제 |
| 10 | `form_name` | `text` | NULL | 제형 구분명 | 나정 |
| 11 | `mix_type` | `text` | NULL | 단일/복합 구분 | 복합 |
| 12 | `ingr_code` | `text` | NULL | 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | D000573 |
| 13 | `ingr_name` | `text` | NULL | 성분명 (국문) | 이소프로필안티피린 |
| 14 | `ingr_eng_name` | `text` | NULL | 성분명 (영문) | Isopropylantipyrine |
| 15 | `ingr_eng_full_name` | `text` | NULL | 원천: INGR_ENG_NAME_FULL | Isopropylantipyrine(이소프로필안티피린) |
| 16 | `mix_ingr` | `text` | NULL | 복합제 구성 성분 정보 | [D000147]Acetaminophen(아세트아미노펜)/[D0… |
| 17 | `main_ingr` | `text` | NULL | 주성분 문자열 | [M040353]아세트아미노펜/[M223183]카페인무수물/[M… |
| 18 | `prohibit_content` | `text` | NULL | 원천: PROHBT_CONTENT | 이소프로필안티피린 함유제제(단일제, 복합제) |
| 19 | `remark` | `text` | NULL | 비고/참고사항 | - |
| 20 | `permit_date` | `date` | NULL | 원천: ITEM_PERMIT_DATE | 1979-03-15 |
| 21 | `notice_date` | `date` | NULL | 원천: NOTIFICATION_DATE | 2014-01-09 |
| 22 | `change_date` | `date` | NULL | 최종 허가 변경일자 | 2025-11-10 |
| 23 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 18b5b2e6e2978e81b11a767443d219d6d38… |
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-10 00:59:05.080187+09:00 |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 00:59:05.080187+09:00 |
| 26 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_dur_age_key_hex` | CHECK | `CHECK (((rule_key)::text ~ '^[0-9a-f]{32}$'::text))` |
| `ck_mfds_dur_age_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_mfds_dur_age_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `mfds_dur_age_pkey` | PK | BTREE | `(rule_key)` |
| `idx_mfds_dur_age_ingr` | INDEX | BTREE | `(ingr_code)` |
| `idx_mfds_dur_age_item` | INDEX | BTREE | `(item_seq)` |

### `src.mfds_dur_dosage`

> **설명:** DUR 1일 최대 용량 주의 (품목 단위)
> **유형:** Table · **컬럼 수:** 27 · **적재 건수:** 6,394 · **용량:** 4360 kB · **PK:** `rule_key` · **갱신:** 주간 전량

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | PK | DUR 규칙 고유 해시 키 | 92882393d55caaabd41a4b27acb85b4e |
| 2 | `type_name` | `text` | NULL | DUR 유형 국문명 | 용량주의 |
| 3 | `item_seq` | `character varying(20)` | NOT NULL | 식약처 품목기준코드 (전체 허브 키) | 198600630 |
| 4 | `item_name` | `text` | NULL | 제품명 (국문) | 카프릴정12.5밀리그람(캅토프릴)수출명;Captolongtabl… |
| 5 | `entp_name` | `text` | NULL | 제조/수입 업체명 (국문) | (주)보령 |
| 6 | `etc_otc_name` | `text` | NULL | 전문/일반의약품 구분명 | 전문의약품 |
| 7 | `class_code` | `text` | NULL | 식약처 약효분류번호 | 02140 |
| 8 | `class_name` | `text` | NULL | 약효분류명 | 혈압강하제 |
| 9 | `appearance` | `text` | NULL | 의약품 성상 설명 | 이 약은 흰색 원형정제이다. |
| 10 | `form_name` | `text` | NULL | 제형 구분명 | 나정 |
| 11 | `mix_type` | `text` | NULL | 단일/복합 구분 | 단일 |
| 12 | `ingr_code` | `text` | NULL | 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | D000176 |
| 13 | `ingr_name` | `text` | NULL | 성분명 (국문) | 캅토프릴 |
| 14 | `ingr_eng_name` | `text` | NULL | 성분명 (영문) | Captopril |
| 15 | `ingr_eng_full_name` | `text` | NULL | 원천: INGR_ENG_NAME_FULL | Captopril(캅토프릴) |
| 16 | `mix_ingr` | `text` | NULL | 복합제 구성 성분 정보 | - |
| 17 | `main_ingr` | `text` | NULL | 주성분 문자열 | [M081550]캅토프릴 |
| 18 | `prohibit_content` | `text` | NULL | 금기/주의 상세 사유 | - |
| 19 | `remark` | `text` | NULL | 비고/참고사항 | - |
| 20 | `permit_date` | `date` | NULL | 품목 허가일자 | 1986-12-22 |
| 21 | `notice_date` | `date` | NULL | 공고/고시 일자 | 2013-07-03 |
| 22 | `change_date` | `date` | NULL | 최종 허가 변경일자 | 2020-12-29 |
| 23 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | c7261b51716be1f39f3dcba6509ef93068e… |
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-10 01:00:27.151069+09:00 |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 01:00:27.151069+09:00 |
| 26 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_dur_dosage_key_hex` | CHECK | `CHECK (((rule_key)::text ~ '^[0-9a-f]{32}$'::text))` |
| `ck_mfds_dur_dosage_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_mfds_dur_dosage_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `mfds_dur_dosage_pkey` | PK | BTREE | `(rule_key)` |
| `idx_mfds_dur_dosage_ingr` | INDEX | BTREE | `(ingr_code)` |
| `idx_mfds_dur_dosage_item` | INDEX | BTREE | `(item_seq)` |

### `src.mfds_dur_duration`

> **설명:** DUR 최대 투여기간 주의 (품목 단위)
> **유형:** Table · **컬럼 수:** 27 · **적재 건수:** 461 · **용량:** 640 kB · **PK:** `rule_key` · **갱신:** 주간 전량

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | PK | DUR 규칙 고유 해시 키 | c0758d862b77b1e3f1eeaaae482217c0 |
| 2 | `type_name` | `text` | NULL | DUR 유형 국문명 | 투여기간주의 |
| 3 | `item_seq` | `character varying(20)` | NOT NULL | 식약처 품목기준코드 (전체 허브 키) | 197200484 |
| 4 | `item_name` | `text` | NULL | 제품명 (국문) | 맥페란정(메토클로프라미드) |
| 5 | `entp_name` | `text` | NULL | 제조/수입 업체명 (국문) | 동화약품(주) |
| 6 | `etc_otc_name` | `text` | NULL | 전문/일반의약품 구분명 | 전문의약품 |
| 7 | `class_code` | `text` | NULL | 식약처 약효분류번호 | 02390 |
| 8 | `class_name` | `text` | NULL | 약효분류명 | 기타의 소화기관용약 |
| 9 | `appearance` | `text` | NULL | 의약품 성상 설명 | 흰색의 원형 필름코팅정 |
| 10 | `form_name` | `text` | NULL | 제형 구분명 | 필름코팅정 |
| 11 | `mix_type` | `text` | NULL | 단일/복합 구분 | 단일 |
| 12 | `ingr_code` | `text` | NULL | 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | D000425 |
| 13 | `ingr_name` | `text` | NULL | 성분명 (국문) | 메토클로프라미드 |
| 14 | `ingr_eng_name` | `text` | NULL | 성분명 (영문) | Metoclopramide |
| 15 | `ingr_eng_full_name` | `text` | NULL | 원천: INGR_ENG_NAME_FULL | Metoclopramide(메토클로프라미드) |
| 16 | `mix_ingr` | `text` | NULL | 복합제 구성 성분 정보 | - |
| 17 | `main_ingr` | `text` | NULL | 주성분 문자열 | [M050465]메토클로프라미드 |
| 18 | `prohibit_content` | `text` | NULL | 금기/주의 상세 사유 | - |
| 19 | `remark` | `text` | NULL | 비고/참고사항 | - |
| 20 | `permit_date` | `date` | NULL | 품목 허가일자 | 1972-02-10 |
| 21 | `notice_date` | `date` | NULL | 공고/고시 일자 | 2015-03-31 |
| 22 | `change_date` | `date` | NULL | 최종 허가 변경일자 | 2014-01-03 |
| 23 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 9856fc3053f03010625e3863fe393e1084a… |
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-10 01:00:54.994278+09:00 |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 01:00:54.994278+09:00 |
| 26 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_dur_dur_key_hex` | CHECK | `CHECK (((rule_key)::text ~ '^[0-9a-f]{32}$'::text))` |
| `ck_mfds_dur_duration_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_mfds_dur_duration_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `mfds_dur_duration_pkey` | PK | BTREE | `(rule_key)` |
| `idx_mfds_dur_duration_ingr` | INDEX | BTREE | `(ingr_code)` |
| `idx_mfds_dur_duration_item` | INDEX | BTREE | `(item_seq)` |

### `src.mfds_dur_efficacy_dup`

> **설명:** DUR 효능군 중복 주의 (품목 단위)
> **유형:** Table · **컬럼 수:** 34 · **적재 건수:** 7,092 · **용량:** 5968 kB · **PK:** `rule_key` · **갱신:** 주간 전량

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | PK | DUR 규칙 고유 해시 키 | 3bd1f6e7c58f0d39c27f0611a3777864 |
| 2 | `dur_seq` | `text` | NULL | DUR 효능군 중복 규칙 일련번호 | 2660 |
| 3 | `type_name` | `text` | NULL | DUR 유형 국문명 | 효능군중복 |
| 4 | `item_seq` | `character varying(20)` | NOT NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 5 | `item_name` | `text` | NULL | 제품명 (국문) | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 6 | `entp_name` | `text` | NULL | 제조/수입 업체명 (국문) | 비아트리스코리아(주) |
| 7 | `biz_reg_no` | `text` | NULL | 원천: BIZRNO | 3158601434 |
| 8 | `etc_otc_code` | `text` | NULL | 전문/일반 구분 원본값 | 02 |
| 9 | `etc_otc_name` | `text` | NULL | 전문/일반의약품 구분명 | 전문의약품 |
| 10 | `class_code` | `text` | NULL | 식약처 약효분류번호 | 02180 |
| 11 | `class_name` | `text` | NULL | 약효분류명 | 동맥경화용제 |
| 12 | `appearance` | `text` | NULL | 원천: CHART | 흰색의 원형 필름코팅정 |
| 13 | `form_code` | `text` | NULL | DUR 효능군 중복 대상 제형 코드 | 010201 |
| 14 | `form_code_name` | `text` | NULL | DUR 효능군 중복 대상 제형명 | 필름코팅정 |
| 15 | `form_name` | `text` | NULL | 제형 구분명 | 필름코팅정 |
| 16 | `mix_type` | `text` | NULL | 원천: MIX | 단일 |
| 17 | `ingr_code` | `text` | NULL | 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | D000455 |
| 18 | `ingr_name` | `text` | NULL | 성분명 (국문) | 아토르바스타틴칼슘삼수화물 |
| 19 | `ingr_eng_name` | `text` | NULL | 성분명 (영문) | Atorvastatin Calcium Trihydrate |
| 20 | `ingr_eng_full_name` | `text` | NULL | 원천: INGR_ENG_NAME_FULL | Atorvastatin Calcium Trihydrate(아토르… |
| 21 | `mix_ingr` | `text` | NULL | 복합제 구성 성분 정보 | - |
| 22 | `main_ingr` | `text` | NULL | 주성분 문자열 | [M215219]아토르바스타틴칼슘삼수화물 |
| 23 | `effect_group_name` | `text` | NULL | 원천: EFFECT_NAME (효능군명) | 지질저하제 |
| 24 | `series_name` | `text` | NULL | 원천: SERS_NAME (계열명) | HMG-CoA 환원효소 저해제 |
| 25 | `prohibit_content` | `text` | NULL | 원천: PROHBT_CONTENT | - |
| 26 | `remark` | `text` | NULL | 비고/참고사항 | - |
| 27 | `permit_date` | `date` | NULL | 원천: ITEM_PERMIT_DATE | 2004-11-25 |
| 28 | `notice_date` | `date` | NULL | 원천: NOTIFICATION_DATE | 2012-12-26 |
| 29 | `change_date` | `date` | NULL | 최종 허가 변경일자 | 2026-03-03 |
| 30 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | e3374f209a1c8147124a885b8860b8fa7c7… |
| 31 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-10 01:01:30.021054+09:00 |
| 32 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 01:01:30.021054+09:00 |
| 33 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 34 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_dur_efcy_key_hex` | CHECK | `CHECK (((rule_key)::text ~ '^[0-9a-f]{32}$'::text))` |
| `ck_mfds_dur_efficacy_dup_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_mfds_dur_efficacy_dup_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `mfds_dur_efficacy_dup_pkey` | PK | BTREE | `(rule_key)` |
| `idx_mfds_dur_efcy_group` | INDEX | BTREE | `(effect_group_name, series_name)` |
| `idx_mfds_dur_efcy_ingr` | INDEX | BTREE | `(ingr_code)` |
| `idx_mfds_dur_efcy_item` | INDEX | BTREE | `(item_seq)` |

### `src.mfds_dur_elderly`

> **설명:** DUR 노인 주의 (품목 단위)
> **유형:** Table · **컬럼 수:** 27 · **적재 건수:** 2,299 · **용량:** 1568 kB · **PK:** `rule_key` · **갱신:** 주간 전량

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | PK | DUR 규칙 고유 해시 키 | 118e3a25cd0aa07b14eb4ea2d5e1b5ae |
| 2 | `type_name` | `text` | NULL | DUR 유형 국문명 | 노인주의 |
| 3 | `item_seq` | `character varying(20)` | NOT NULL | 식약처 품목기준코드 (전체 허브 키) | 196000010 |
| 4 | `item_name` | `text` | NULL | 제품명 (국문) | 페니라민주사(클로르페니라민말레산염) |
| 5 | `entp_name` | `text` | NULL | 제조/수입 업체명 (국문) | (주)유한양행 |
| 6 | `etc_otc_name` | `text` | NULL | 전문/일반의약품 구분명 | 전문의약품 |
| 7 | `class_code` | `text` | NULL | 식약처 약효분류번호 | 01410 |
| 8 | `class_name` | `text` | NULL | 약효분류명 | 항히스타민제 |
| 9 | `appearance` | `text` | NULL | 의약품 성상 설명 | 무색 투명한 액이 충전된 앰플 |
| 10 | `form_name` | `text` | NULL | 제형 구분명 | 용액주사제 |
| 11 | `mix_type` | `text` | NULL | 단일/복합 구분 | 단일 |
| 12 | `ingr_code` | `text` | NULL | 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | D000893 |
| 13 | `ingr_name` | `text` | NULL | 성분명 (국문) | 클로르페니라민 |
| 14 | `ingr_eng_name` | `text` | NULL | 성분명 (영문) | Chlorpheniramine |
| 15 | `ingr_eng_full_name` | `text` | NULL | 원천: INGR_ENG_NAME_FULL | Chlorpheniramine(클로르페니라민) |
| 16 | `mix_ingr` | `text` | NULL | 복합제 구성 성분 정보 | [M223211]클로르페니라민말레산염 |
| 17 | `main_ingr` | `text` | NULL | 주성분 문자열 | [M223211]클로르페니라민말레산염 |
| 18 | `prohibit_content` | `text` | NULL | 금기/주의 상세 사유 | - |
| 19 | `remark` | `text` | NULL | 비고/참고사항 | - |
| 20 | `permit_date` | `date` | NULL | 품목 허가일자 | 1960-07-21 |
| 21 | `notice_date` | `date` | NULL | 공고/고시 일자 | 2020-09-24 |
| 22 | `change_date` | `date` | NULL | 최종 허가 변경일자 | 2014-05-21 |
| 23 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 621ec5ddd6eeac7c0955f9eaa48f90adba5… |
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-10 01:00:13.025499+09:00 |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 01:00:13.025499+09:00 |
| 26 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_dur_elder_key_hex` | CHECK | `CHECK (((rule_key)::text ~ '^[0-9a-f]{32}$'::text))` |
| `ck_mfds_dur_elderly_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_mfds_dur_elderly_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `mfds_dur_elderly_pkey` | PK | BTREE | `(rule_key)` |
| `idx_mfds_dur_elder_ingr` | INDEX | BTREE | `(ingr_code)` |
| `idx_mfds_dur_elder_item` | INDEX | BTREE | `(item_seq)` |

### `src.mfds_dur_ingr_combo`

> **설명:** DUR 병용금기 성분 쌍(Dxxxxxx ↔ Dxxxxxx, 단일/복합 조건 포함)
> **유형:** Table · **컬럼 수:** 25 · **적재 건수:** 1,838 · **용량:** 1504 kB · **PK:** `combo_key` · **갱신:** 주간 전량

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `combo_key` | `character varying(32)` | PK | 병용금기 규칙 고유 키 | dad1e779b47fc2313937fd68a8a1fdc6 |
| 2 | `type_name` | `text` | NULL | DUR 유형 국문명 | 병용금기 |
| 3 | `ingr_code` | `character varying(20)` | NOT NULL | 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | D000762 |
| 4 | `ingr_kor_name` | `text` | NULL | 병용금기 기준 주성분명 (국문) | 이트라코나졸 |
| 5 | `ingr_eng_name` | `text` | NULL | 성분명 (영문) | Itraconazole |
| 6 | `mix_type` | `text` | NULL | 단일/복합 구분 | 단일 |
| 7 | `mix_ingr` | `text` | NULL | 원천: MIX | - |
| 8 | `origin_raw` | `text` | NULL | 원천: ORI ([Mxxxxxx] 원료코드 목록) | [M083733]이트라코나졸제피과립/[M083734]이트라코나졸… |
| 9 | `ingr_class` | `text` | NULL | 원천: CLASS | [06290]기타의 화학요법제 |
| 10 | `mixture_ingr_code` | `character varying(20)` | NOT NULL | 병용 상대 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | D000027 |
| 11 | `mixture_ingr_kor_name` | `text` | NULL | 병용 상대 ingr_kor_name | 심바스타틴 |
| 12 | `mixture_ingr_eng_name` | `text` | NULL | 병용 상대 성분명 (영문) | Simvastatin |
| 13 | `mixture_mix_type` | `text` | NULL | 병용 상대 단일/복합 구분 | 단일 |
| 14 | `mixture_mix_ingr` | `text` | NULL | 원천: MIXTURE_MIX | - |
| 15 | `mixture_origin_raw` | `text` | NULL | 원천: MIXTURE_ORI | [M089710]심바스타틴 |
| 16 | `mixture_class` | `text` | NULL | 병용 상대 class | [02180]동맥경화용제 |
| 17 | `prohibit_content` | `text` | NULL | 원천: PROHBT_CONTENT | 횡문근융해증 |
| 18 | `remark` | `text` | NULL | 비고/참고사항 | - |
| 19 | `status_name` | `character varying(20)` | NULL | 원천: DEL_YN (정상/삭제) | 정상 |
| 20 | `notice_date` | `date` | NULL | 원천: NOTIFICATION_DATE | 2009-03-03 |
| 21 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 7d4234dffa399281be59c8a8f40c2be3595… |
| 22 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-10 07:19:37.490696+09:00 |
| 23 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 07:19:37.490696+09:00 |
| 24 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 25 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_dur_combo_key_hex` | CHECK | `CHECK (((combo_key)::text ~ '^[0-9a-f]{32}$'::text))` |
| `ck_mfds_dur_ingr_combo_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_mfds_dur_ingr_combo_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `mfds_dur_ingr_combo_pkey` | PK | BTREE | `(combo_key)` |
| `idx_mfds_dur_combo_ingr` | INDEX | BTREE | `(ingr_code)` |
| `idx_mfds_dur_combo_mix` | INDEX | BTREE | `(mixture_ingr_code)` |
| `idx_mfds_dur_combo_status` | INDEX | BTREE | `(status_name)` |

### `src.mfds_dur_pregnancy`

> **설명:** DUR 임부 금기 1·2등급 (품목 단위)
> **유형:** Table · **컬럼 수:** 27 · **적재 건수:** 15,787 · **용량:** 13 MB · **PK:** `rule_key` · **갱신:** 주간 전량

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | PK | DUR 규칙 고유 해시 키 | 411409f9c67eae7449591acc606ed540 |
| 2 | `type_name` | `text` | NULL | DUR 유형 국문명 | 임부금기 |
| 3 | `item_seq` | `character varying(20)` | NOT NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 4 | `item_name` | `text` | NULL | 제품명 (국문) | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 5 | `entp_name` | `text` | NULL | 제조/수입 업체명 (국문) | 비아트리스코리아(주) |
| 6 | `etc_otc_name` | `text` | NULL | 전문/일반의약품 구분명 | 전문의약품 |
| 7 | `class_code` | `text` | NULL | 식약처 약효분류번호 | 02180 |
| 8 | `class_name` | `text` | NULL | 약효분류명 | 동맥경화용제 |
| 9 | `appearance` | `text` | NULL | 의약품 성상 설명 | 흰색의 원형 필름코팅정 |
| 10 | `form_name` | `text` | NULL | 제형 구분명 | 필름코팅정 |
| 11 | `mix_type` | `text` | NULL | 단일/복합 구분 | 단일 |
| 12 | `ingr_code` | `text` | NULL | 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | D000455 |
| 13 | `ingr_name` | `text` | NULL | 성분명 (국문) | 아토르바스타틴 |
| 14 | `ingr_eng_name` | `text` | NULL | 성분명 (영문) | Atorvastatin |
| 15 | `ingr_eng_full_name` | `text` | NULL | 원천: INGR_ENG_NAME_FULL | Atorvastatin(아토르바스타틴) |
| 16 | `mix_ingr` | `text` | NULL | 복합제 구성 성분 정보 | - |
| 17 | `main_ingr` | `text` | NULL | 주성분 문자열 | [M215219]아토르바스타틴칼슘삼수화물 |
| 18 | `prohibit_content` | `text` | NULL | 금기/주의 상세 사유 | 임부에 대한 안전성 미확립. |
| 19 | `remark` | `text` | NULL | 비고/참고사항 | - |
| 20 | `permit_date` | `date` | NULL | 품목 허가일자 | 2004-11-25 |
| 21 | `notice_date` | `date` | NULL | 공고/고시 일자 | 2008-12-11 |
| 22 | `change_date` | `date` | NULL | 최종 허가 변경일자 | 2026-03-03 |
| 23 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 80288315dd77c5ce63f0508bf3c8955c4ee… |
| 24 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-10 00:59:35.594152+09:00 |
| 25 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 00:59:35.594152+09:00 |
| 26 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 27 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_dur_preg_key_hex` | CHECK | `CHECK (((rule_key)::text ~ '^[0-9a-f]{32}$'::text))` |
| `ck_mfds_dur_pregnancy_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_mfds_dur_pregnancy_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `mfds_dur_pregnancy_pkey` | PK | BTREE | `(rule_key)` |
| `idx_mfds_dur_preg_ingr` | INDEX | BTREE | `(ingr_code)` |
| `idx_mfds_dur_preg_item` | INDEX | BTREE | `(item_seq)` |

### `src.mfds_dur_split`

> **설명:** DUR 분할 투여 주의 (품목 단위)
> **유형:** Table · **컬럼 수:** 22 · **적재 건수:** 2,193 · **용량:** 1360 kB · **PK:** `rule_key` · **갱신:** 주간 전량

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | PK | DUR 규칙 고유 해시 키 | b18d780975a4ab30a655d84bed17f99d |
| 2 | `type_name` | `text` | NULL | DUR 유형 국문명 | 분할주의 |
| 3 | `item_seq` | `character varying(20)` | NOT NULL | 식약처 품목기준코드 (전체 허브 키) | 197100081 |
| 4 | `item_name` | `text` | NULL | 제품명 (국문) | 키모랄에스정 |
| 5 | `entp_name` | `text` | NULL | 제조/수입 업체명 (국문) | (주)에이프로젠바이오로직스 |
| 6 | `biz_reg_no` | `text` | NULL | 원천: BIZRNO | 2188100518 |
| 7 | `etc_otc_name` | `text` | NULL | 전문/일반의약품 구분명 | 일반의약품 |
| 8 | `class_code` | `text` | NULL | 식약처 약효분류번호 | 03950 |
| 9 | `class_name` | `text` | NULL | 약효분류명 | 효소제제 |
| 10 | `appearance` | `text` | NULL | 원천: CHART | 내수용 : 연녹색의 원형 장용성 필름코팅정, 수출용 : 적색의 … |
| 11 | `form_code_name` | `text` | NULL | 분할주의 대상 제형명 | 장용성필름코팅정 |
| 12 | `mix_type` | `text` | NULL | 원천: MIX | 복합 |
| 13 | `main_ingr` | `text` | NULL | 주성분 문자열 | [M051649]결정트립신/[M095415]브로멜라인/[M095… |
| 14 | `prohibit_content` | `text` | NULL | 원천: PROHBT_CONTENT | 분할불가 |
| 15 | `remark` | `text` | NULL | 비고/참고사항 | - |
| 16 | `permit_date` | `date` | NULL | 원천: ITEM_PERMIT_DATE | - |
| 17 | `change_date` | `date` | NULL | 최종 허가 변경일자 | 2021-06-29 |
| 18 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 098e638c7a1dad9aee663a398d43aa65b3c… |
| 19 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-10 01:02:10.686940+09:00 |
| 20 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 01:02:10.686940+09:00 |
| 21 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 22 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_dur_split_key_hex` | CHECK | `CHECK (((rule_key)::text ~ '^[0-9a-f]{32}$'::text))` |
| `ck_mfds_dur_split_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_mfds_dur_split_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `mfds_dur_split_pkey` | PK | BTREE | `(rule_key)` |
| `idx_mfds_dur_split_item` | INDEX | BTREE | `(item_seq)` |

### `src.nedrug_change_history`

> **설명:** 의약품안전나라 품목별·문서별(ALL/EE/UD/NB) 허가 변경이력 타임라인
> **유형:** Table · **컬럼 수:** 13 · **적재 건수:** 259,377 · **용량:** 99 MB · **PK:** `change_key` · **갱신:** 백필 + 일간 변경분 증분

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `change_key` | `character varying(64)` | PK | 품목·문서구분·변경일·요약 기반 결정적 SHA-256 고유 키 | 82d37f58627df7c44f44dfce34cddf3bea6… |
| 2 | `item_seq` | `character varying(20)` | NOT NULL | 원천 CSV: 품목기준코드 | 200410090 |
| 3 | `doc_scope` | `character varying(16)` | NOT NULL | 변경 문서 구분 (ALL / EE / UD / NB) | NB |
| 4 | `change_date` | `date` | NULL | 최종 허가 변경일자 | 2026-03-03 |
| 5 | `change_date_raw` | `character varying(40)` | NULL | 원문 변경일자 문자열 | 2026-03-03 |
| 6 | `change_type` | `text` | NULL | 허가 변경 유형/구분명 | 사용상주의사항변경(부작용포함) |
| 7 | `change_summary` | `text` | NULL | 허가 변경 상세 요약 내용 | - |
| 8 | `detail_url` | `text` | NULL | 안전나라 변경이력 원문 상세 URL | - |
| 9 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 29ea63fc4a2074e88cf56d8e8bc3e4ba98d… |
| 10 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-13 05:36:51.951717+09:00 |
| 11 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-13 05:36:51.951717+09:00 |
| 12 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 13 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_nedrug_change_history_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_nedrug_change_history_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |
| `ck_nedrug_change_scope` | CHECK | `CHECK (((doc_scope)::text = ANY ((ARRAY['ALL'::character varying, 'EE'::character varying, 'UD'::character varying, 'NB'::character varying])::text[])))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `nedrug_change_history_pkey` | PK | BTREE | `(change_key)` |
| `idx_nedrug_change_item_date` | INDEX | BTREE | `(item_seq, change_date DESC NULLS LAST, doc_scope) WHERE (NOT is_deleted)` |

### `src.nedrug_item_enrichment`

> **설명:** 의약품안전나라(nedrug) 품목별 살균 허가원문 HTML(표 보존)·RMP·단위총중량·동영상/PDF 메타
> **유형:** Table · **컬럼 수:** 22 · **적재 건수:** 41,155 · **용량:** 496 MB · **PK:** `item_seq` · **갱신:** 백필 + 일간 변경분 증분 (cache updateTs 스킵)

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | 원천 CSV: 품목기준코드 | 200410090 |
| 2 | `is_rmp_target` | `boolean` | NULL | RMP(위해성관리계획) 대상 의약품 여부 | False |
| 3 | `rmp_summary` | `text` | NULL | RMP(위해성관리계획) 요약 내용 | - |
| 4 | `unit_weight_text` | `text` | NULL | 단위총중량 원문 텍스트 | 1정 (103.00 mg) 중 |
| 5 | `pack_detail_text` | `text` | NULL | 세부 포장단위 원문 텍스트 | 28정(7정/블리스터X4), 90정/병 |
| 6 | `insert_pdf_url` | `text` | NULL | 의약품 첨부문서 PDF URL | - |
| 7 | `eguide_video_url` | `text` | NULL | e약은요 복약안내 동영상 URL | - |
| 8 | `ee_html` | `text` | NULL | 효능·효과 살균 원문 HTML (nh3, 표 보존) | <p>1. 다음의 심장혈관 질환에 대한 위험성감소</p> <p>… |
| 9 | `ud_html` | `text` | NULL | 용법·용량 살균 원문 HTML (nh3, 표 보존) | <p>아토르바스타틴을 투여전 및 투여중인 환자는 표준 콜레스테롤… |
| 10 | `nb_html` | `text` | NULL | 사용상의 주의사항 살균 원문 HTML (nh3, 표 보존) | <p>1. 경고</p> <p>현저한 크레아틴키나아제(CK) 레벨… |
| 11 | `has_html_table` | `boolean` | NOT NULL | 허가원문 내 HTML 표(`<table>`) 포함 여부 (기본: false) | True |
| 12 | `source_cache_ts` | `character varying(64)` | NULL | 안전나라 getItemDetailCache updateTs 원문 (증분 스킵 비교용) | 2026-11-13 05:36:36.0 |
| 13 | `source_url` | `text` | NULL | 의약품안전나라 품목상세 조회 URL | https://nedrug.mfds.go.kr/pbp/CCBBB… |
| 14 | `http_status` | `smallint` | NULL | HTTP 응답 상태 코드 | 200 |
| 15 | `status` | `character varying(20)` | NOT NULL | OK | NOT_FOUND | PARSE_WARN | ERROR (기본: 'OK'::character varying) | OK |
| 16 | `error_message` | `text` | NULL | 실패 시 오류 메시지 | - |
| 17 | `last_checked_at` | `timestamp with time zone` | NOT NULL | 안전나라 최종 확인 시각 (기본: now()) | 2026-12-13 05:36:38.169504+09:00 |
| 18 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | f33deda80c96c32f64b9d64c47d7c346226… |
| 19 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-13 05:36:51.849476+09:00 |
| 20 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-13 05:36:51.849476+09:00 |
| 21 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 22 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_nedrug_enrich_status` | CHECK | `CHECK (((status)::text = ANY ((ARRAY['OK'::character varying, 'NOT_FOUND'::character varying, 'PARSE_WARN'::character varying, 'ERROR'::character varying])::text[])))` |
| `ck_nedrug_item_enrichment_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_nedrug_item_enrichment_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `nedrug_item_enrichment_pkey` | PK | BTREE | `(item_seq)` |
| `idx_nedrug_enrich_checked_at` | INDEX | BTREE | `(last_checked_at) WHERE (NOT is_deleted)` |
| `idx_nedrug_enrich_rmp` | INDEX | BTREE | `(item_seq) WHERE ((is_rmp_target IS TRUE) AND (NOT is_deleted))` |
| `idx_nedrug_enrich_status` | INDEX | BTREE | `(status, last_checked_at) WHERE (NOT is_deleted)` |

### `src.nedrug_production_records`

> **설명:** 의약품안전나라 연도별 완제의약품 생산실적 시계열 (단위: 천원)
> **유형:** Table · **컬럼 수:** 9 · **적재 건수:** 148,441 · **용량:** 37 MB · **PK:** `item_seq`, `prod_year` · **갱신:** 백필 + 연간/변경분 증분

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | 원천 CSV: 품목기준코드 | 197900277 |
| 2 | `prod_year` | `smallint` | PK | 생산실적 집계 연도 | 2019 |
| 3 | `prod_amount_thousand` | `bigint` | NOT NULL | 완제의약품 생산실적 금액 (단위: 천원) | 18973033 |
| 4 | `source_channel` | `character varying(20)` | NOT NULL | 수집 출처 채널 (nedrug_html 등) (기본: 'nedrug_page'::character va…) | nedrug_page |
| 5 | `row_hash` | `character varying(64)` | NOT NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 8429aec57f3eb137195bbb4ba20b38bb07c… |
| 6 | `first_seen_at` | `timestamp with time zone` | NOT NULL | 최초 적재 시각 (기본: now()) | 2026-12-13 02:00:33.589727+09:00 |
| 7 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-13 02:00:33.589727+09:00 |
| 8 | `is_deleted` | `boolean` | NOT NULL | 원천 소멸에 따른 Soft Delete 여부 (기본: false) | False |
| 9 | `deleted_at` | `timestamp with time zone` | NULL | Soft Delete 처리 시각 | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_nedrug_prod_amount` | CHECK | `CHECK ((prod_amount_thousand >= 0))` |
| `ck_nedrug_prod_channel` | CHECK | `CHECK (((source_channel)::text = ANY ((ARRAY['mfds_bulk'::character varying, 'nedrug_page'::character varying, 'nedrug_excel'::character varying])::text[])))` |
| `ck_nedrug_prod_year` | CHECK | `CHECK (((prod_year >= 1990) AND (prod_year <= 2100)))` |
| `ck_nedrug_production_records_row_hash` | CHECK | `CHECK (((row_hash)::text ~ '^[0-9a-f]{64}$'::text))` |
| `ck_nedrug_production_records_soft_del` | CHECK | `CHECK ((((NOT is_deleted) AND (deleted_at IS NULL)) OR (is_deleted AND (deleted_at IS NOT NULL))))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `nedrug_production_records_pkey` | PK | BTREE | `(item_seq, prod_year)` |
| `idx_nedrug_prod_item_year` | INDEX | BTREE | `(item_seq, prod_year DESC) WHERE (NOT is_deleted)` |
| `idx_nedrug_prod_year_amount` | INDEX | BTREE | `(prod_year DESC, prod_amount_thousand DESC) WHERE (NOT is_deleted)` |

## `core` 스키마 상세 (6개)

### `core.drug_disease_links`

> **설명:** 효능효과 원문 기반 KCD-8 연관 상병코드 최장일치 Trie 매핑
> **유형:** Table · **컬럼 수:** 8 · **적재 건수:** 170,592 · **용량:** 37 MB · **PK:** `item_seq`, `disease_code` · **갱신:** 일간/주간 부분 + 월간 전량

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `disease_code` | `character varying(20)` | PK | KCD-8 상병코드 | E11 |
| 3 | `matched_term` | `text` | NOT NULL | 효능 원문에서 매칭된 상병 키워드 | 2형 당뇨병 |
| 4 | `match_source` | `character varying(10)` | NOT NULL | 매칭 출처 (PRIMARY/SYNONYM) | PRIMARY |
| 5 | `match_score` | `smallint` | NOT NULL | 매칭 신뢰도 점수 | 65 |
| 6 | `row_hash` | `character varying(64)` | NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 250945018006c543f5740b69707764d732d… |
| 7 | `loaded_at` | `timestamp with time zone` | NOT NULL | 마지막 확인/적재 시각 (기본: now()) | 2026-12-10 21:26:15.245169+09:00 |
| 8 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 21:26:15.245169+09:00 |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_disease_row_hash` | CHECK | `CHECK (((row_hash IS NULL) OR ((row_hash)::text ~ '^[0-9a-f]{64}$'::text)))` |
| `ck_disease_score` | CHECK | `CHECK ((match_score >= 0))` |
| `ck_disease_source` | CHECK | `CHECK (((match_source)::text = ANY ((ARRAY['PRIMARY'::character varying, 'SYNONYM'::character varying])::text[])))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `drug_disease_links_pkey` | PK | BTREE | `(item_seq, disease_code)` |
| `idx_core_disease_code` | INDEX | BTREE | `(disease_code)` |
| `idx_core_disease_item` | INDEX | BTREE | `(item_seq, match_score DESC)` |

### `core.drug_ingredients`

> **설명:** 주성분(MAIN)·첨가제(ADDITIVE) 정규화 목록
> **유형:** Table · **컬럼 수:** 8 · **적재 건수:** 391,539 · **용량:** 124 MB · **PK:** `item_seq`, `role`, `raw_code`, `ingr_name` · **갱신:** 일간/주간 부분 재파싱

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `role` | `character varying(10)` | PK | 성분 역할 (MAIN 주성분 / ADDITIVE 첨가제) | ADDITIVE |
| 3 | `raw_code` | `character varying(20)` | PK | 추출된 원료코드 (Mxxxxxx) (기본: ''::character varying) | M040826 |
| 4 | `ingr_name` | `text` | PK | 성분명 (국문) | 히드록시프로필셀룰로오스 |
| 5 | `display_order` | `smallint` | NOT NULL | 표시 순서 | 1 |
| 6 | `row_hash` | `character varying(64)` | NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | fa2831109cd802856b21681d1f46452c1bd… |
| 7 | `loaded_at` | `timestamp with time zone` | NOT NULL | 마지막 확인/적재 시각 (기본: now()) | 2026-12-10 21:22:33.310139+09:00 |
| 8 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 21:22:33.310139+09:00 |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_ingr_order` | CHECK | `CHECK ((display_order >= 1))` |
| `ck_ingr_role` | CHECK | `CHECK (((role)::text = ANY ((ARRAY['MAIN'::character varying, 'ADDITIVE'::character varying])::text[])))` |
| `ck_ingr_row_hash` | CHECK | `CHECK (((row_hash IS NULL) OR ((row_hash)::text ~ '^[0-9a-f]{64}$'::text)))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `drug_ingredients_pkey` | PK | BTREE | `(item_seq, role, raw_code, ingr_name)` |
| `idx_core_ingr_item_role` | INDEX | BTREE | `(item_seq, role, display_order)` |
| `idx_core_ingr_name_trgm` | INDEX | GIN | `(ingr_name gin_trgm_ops)` |
| `idx_core_ingr_raw_code` | INDEX | BTREE | `(raw_code) WHERE ((raw_code)::text <> ''::text)` |
| `idx_core_ingr_role_name` | INDEX | BTREE | `(role, ingr_name)` |

### `core.drug_materials`

> **설명:** 원료약품 및 분량 반정형 문자열의 행 단위 표 분해
> **유형:** Table · **컬럼 수:** 11 · **적재 건수:** 94,069 · **용량:** 23 MB · **PK:** `item_seq`, `seq_no` · **갱신:** 일간/주간 부분 재파싱

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `seq_no` | `smallint` | PK | 원료 분량 행 순번 | 1 |
| 3 | `total_qty` | `text` | NULL | 기준 총량 (예: 1정 중) | 1정 (103.00 mg) 중 |
| 4 | `ingr_name` | `text` | NOT NULL | 성분명 (국문) | 아토르바스타틴칼슘삼수화물 |
| 5 | `amount` | `character varying(100)` | NULL | 함량 | 10.85 |
| 6 | `unit` | `character varying(100)` | NULL | 단위 | 밀리그램 |
| 7 | `standard` | `character varying(100)` | NULL | 규격 (KP/USP/EP 등) | EP |
| 8 | `ingr_info` | `text` | NULL | 원료 추가 설명 | 아토르바스타틴으로서 10 mg |
| 9 | `row_hash` | `character varying(64)` | NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | a5983b501b086cfd5260296d8c8ce07d70c… |
| 10 | `loaded_at` | `timestamp with time zone` | NOT NULL | 마지막 확인/적재 시각 (기본: now()) | 2026-12-10 21:22:33.310139+09:00 |
| 11 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 21:22:33.310139+09:00 |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_materials_row_hash` | CHECK | `CHECK (((row_hash IS NULL) OR ((row_hash)::text ~ '^[0-9a-f]{64}$'::text)))` |
| `ck_materials_seq` | CHECK | `CHECK ((seq_no >= 1))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `drug_materials_pkey` | PK | BTREE | `(item_seq, seq_no)` |
| `idx_core_materials_name` | INDEX | BTREE | `(ingr_name)` |

### `core.drug_monograph_links`

> **설명:** 국내 품목(item_seq) ↔ 해외 FDA 모노그래프(monograph_key) 1:N 연결
> **유형:** Table · **컬럼 수:** 7 · **적재 건수:** 46,926 · **용량:** 11 MB · **PK:** `item_seq`, `monograph_key` · **갱신:** 일간/주간 부분 + 해외 전량

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `monograph_key` | `character varying(255)` | PK | 해외 모노그래프 고유 식별자 (UNII/RxCUI 기반) | 48A5M73Z4Q |
| 3 | `raw_ingr_norm` | `character varying(255)` | NOT NULL | 정규화된 국내 영문 주성분 토큰 | atorvastatin calcium trihydrate |
| 4 | `display_order` | `smallint` | NOT NULL | 표시 순서 (기본: 1) | 1 |
| 5 | `row_hash` | `character varying(64)` | NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 014c5d9cb17717c19841576ed6514f7528b… |
| 6 | `loaded_at` | `timestamp with time zone` | NOT NULL | 마지막 확인/적재 시각 (기본: now()) | 2026-12-11 00:35:36.768110+09:00 |
| 7 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-11 00:35:36.768110+09:00 |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mono_order` | CHECK | `CHECK ((display_order >= 1))` |
| `ck_mono_row_hash` | CHECK | `CHECK (((row_hash IS NULL) OR ((row_hash)::text ~ '^[0-9a-f]{64}$'::text)))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `drug_monograph_links_pkey` | PK | BTREE | `(item_seq, monograph_key)` |
| `idx_core_mono_links_item` | INDEX | BTREE | `(item_seq, display_order)` |
| `idx_core_mono_links_key` | INDEX | BTREE | `(monograph_key)` |

### `core.drug_sections`

> **설명:** 효능·용법·주의·전문가 원문 문단 분해 + 신장애·간장애 키워드/발췌
> **유형:** Table · **컬럼 수:** 14 · **적재 건수:** 458,787 · **용량:** 680 MB · **PK:** `item_seq`, `doc_type`, `section_seq` · **갱신:** 일간/주간 부분 재파싱

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | PK | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `doc_type` | `character varying(10)` | PK | 문서 유형 (EE 효능 / UD 용법 / NB 주의 / PN 전문가) | NB |
| 3 | `section_seq` | `smallint` | PK | 문서 내 섹션 순번 | 3 |
| 4 | `section_code` | `character varying(30)` | NOT NULL | 섹션 분류 코드 | CAUTION |
| 5 | `section_group` | `character varying(10)` | NOT NULL | 섹션 상위 그룹 | DETAIL |
| 6 | `section_title` | `text` | NOT NULL | 섹션 제목 | 다음 환자에는 신중히 투여할 것. |
| 7 | `content` | `text` | NOT NULL | 파싱된 섹션 본문 | 1) 알코올 중독자 또는 간질환의 병력이 있는 환자(‘ 4. 이… |
| 8 | `has_renal_info` | `boolean` | NOT NULL | 신장애 관련 정보 포함 여부 (기본: false) | True |
| 9 | `has_hepatic_info` | `boolean` | NOT NULL | 간장애 관련 정보 포함 여부 (기본: false) | True |
| 10 | `renal_snippet` | `text` | NULL | 신장애 환자 투여 주의 발췌문 | (1) 신기능 손상 또는 신장애 병력이 있는 환자 |
| 11 | `hepatic_snippet` | `text` | NULL | 간장애 환자 투여 주의 발췌문 | 1) 알코올 중독자 또는 간질환의 병력이 있는 환자(‘ 4. 이… |
| 12 | `row_hash` | `character varying(64)` | NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | 2d98dffa9fca80fb61352d5605013451f3f… |
| 13 | `loaded_at` | `timestamp with time zone` | NOT NULL | 마지막 확인/적재 시각 (기본: now()) | 2026-12-10 21:22:33.310139+09:00 |
| 14 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | 2026-12-10 21:22:33.310139+09:00 |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_sections_doc_type` | CHECK | `CHECK (((doc_type)::text = ANY ((ARRAY['EE'::character varying, 'UD'::character varying, 'NB'::character varying, 'PN'::character varying])::text[])))` |
| `ck_sections_group` | CHECK | `CHECK (((section_group)::text = ANY ((ARRAY['SUMMARY'::character varying, 'DETAIL'::character varying])::text[])))` |
| `ck_sections_hepatic_flag` | CHECK | `CHECK ((((NOT has_hepatic_info) AND (hepatic_snippet IS NULL)) OR (has_hepatic_info AND (hepatic_snippet IS NOT NULL) AND (btrim(hepatic_snippet) <> ''::text))))` |
| `ck_sections_renal_flag` | CHECK | `CHECK ((((NOT has_renal_info) AND (renal_snippet IS NULL)) OR (has_renal_info AND (renal_snippet IS NOT NULL) AND (btrim(renal_snippet) <> ''::text))))` |
| `ck_sections_row_hash` | CHECK | `CHECK (((row_hash IS NULL) OR ((row_hash)::text ~ '^[0-9a-f]{64}$'::text)))` |
| `ck_sections_seq` | CHECK | `CHECK ((section_seq >= 1))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `drug_sections_pkey` | PK | BTREE | `(item_seq, doc_type, section_seq)` |
| `idx_core_sections_code` | INDEX | BTREE | `(section_code)` |
| `idx_core_sections_hepatic` | INDEX | BTREE | `(item_seq) WHERE has_hepatic_info` |
| `idx_core_sections_item_group` | INDEX | BTREE | `(item_seq, section_group, doc_type)` |
| `idx_core_sections_renal` | INDEX | BTREE | `(item_seq) WHERE has_renal_info` |

### `core.ingr_monograph_summaries`

> **설명:** OpenFDA 영문 모노그래프의 LLM 국문 JSON 요약 캐시 (선택적)
> **유형:** Table · **컬럼 수:** 6 · **적재 건수:** 0 · **용량:** 16 kB · **PK:** `monograph_key` · **갱신:** 온디맨드 배치

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `monograph_key` | `character varying(255)` | PK | 해외 모노그래프 고유 식별자 (UNII/RxCUI 기반) | - |
| 2 | `summary_kor` | `jsonb` | NOT NULL | LLM 생성 국문 JSON 요약 | - |
| 3 | `model_name` | `character varying(64)` | NULL | 국문 요약 생성 모델명 | - |
| 4 | `row_hash` | `character varying(64)` | NULL | 행 변경 감지용 SHA-256 해시 (Zero-WAL 차등 적재) | - |
| 5 | `loaded_at` | `timestamp with time zone` | NOT NULL | 마지막 확인/적재 시각 (기본: now()) | - |
| 6 | `updated_at` | `timestamp with time zone` | NOT NULL | 마지막 데이터 변경 시각 (기본: now()) | - |

**제약조건 목록**

| 제약명 | 구분 | 정의 |
| --- | --- | --- |
| `ck_mono_sum_row_hash` | CHECK | `CHECK (((row_hash IS NULL) OR ((row_hash)::text ~ '^[0-9a-f]{64}$'::text)))` |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `ingr_monograph_summaries_pkey` | PK | BTREE | `(monograph_key)` |

## `gold` 스키마 상세 (30개)

### `gold.mv_drug_code_packages`

> **설명:** [마트 Step 1] 포장단위별 표준코드(바코드)·EDI·급여·약가 사전 조인 마트
> **유형:** Materialized View · **컬럼 수:** 18 · **적재 건수:** 330,813 · **용량:** 73 MB · **PK:** - · **갱신:** 매 배치 CONCURRENTLY
> **의존 원천 (`pg_depend`):** `gold.v_hira_dgamt_latest`, `gold.v_kpis_latest_codes`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | 원천 CSV: 품목기준코드 | 200410090 |
| 2 | `kd_barcode` | `character varying(13)` | NULL | 원천 CSV: 표준코드 (13자리 바코드) | 8800734003405 |
| 3 | `edi_code` | `character varying(9)` | NULL | 원천: 제품코드 (9자리 zfill 복원) | 073400340 |
| 4 | `std_name` | `text` | NULL | 표준코드 제품명 | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 5 | `pack_total_qty` | `integer` | NULL | 포장 총수량 | 0 |
| 6 | `kpis_max_price` | `bigint` | NULL | KPIS 상한가 (원) | 638 |
| 7 | `kpis_pay_type_code` | `character varying(2)` | NULL | KPIS 급여구분 코드 | 0 |
| 8 | `hira_pay_type` | `character varying(20)` | NULL | 심평원 급여구분 | 급여 |
| 9 | `hira_max_price` | `bigint` | NULL | 심평원 상한가 (원) | 638 |
| 10 | `hira_spec` | `character varying(50)` | NULL | 심평원 기준 규격 | 1 |
| 11 | `hira_unit` | `character varying(30)` | NULL | 심평원 기준 단위 | 정 |
| 12 | `subst_possible_type` | `character varying(30)` | NULL | 원천: sbstPsblTpNm (대체가능구분명) | 생동대조 |
| 13 | `sell_expect_date` | `date` | NULL | 원천: sellEptDd (판매예정일자) | - |
| 14 | `low_price_ess_type` | `character varying(30)` | NULL | 원천: lprcEssTpNm (저가필수구분명) | - |
| 15 | `is_safety_otc` | `boolean` | NULL | 안전상비의약품 여부 | False |
| 16 | `is_special_drug` | `boolean` | NULL | 특수약품 여부 | False |
| 17 | `apply_start_date` | `date` | NULL | 원천: adtStaDd (적용시작일자) | 2026-01-01 |
| 18 | `apply_end_date` | `date` | NULL | 적용 종료일자 | 9999-12-31 |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `idx_gold_mv_drug_code_packages_pk` | UNIQUE | BTREE | `(kd_barcode)` |
| `idx_gold_mv_drug_code_packages_edi` | INDEX | BTREE | `(edi_code) WHERE (edi_code IS NOT NULL)` |
| `idx_gold_mv_drug_code_packages_item` | INDEX | BTREE | `(item_seq, apply_start_date DESC NULLS LAST)` |

### `gold.mv_drug_dur_combo`

> **설명:** [마트 Step 1] 품목별 DUR 병용금기(단일/복합 교차오염 차단 완료)
> **유형:** Materialized View · **컬럼 수:** 12 · **적재 건수:** 280,827 · **용량:** 113 MB · **PK:** - · **갱신:** 매 배치 CONCURRENTLY
> **의존 원천 (`pg_depend`):** `gold.v_dur_combo_bidirectional`, `src.mfds_drug_main_ingrs`, `src.mfds_drugs`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `item_name` | `text` | NULL | 제품명 (국문) | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 3 | `combo_key` | `character varying(32)` | NULL | 병용금기 규칙 고유 키 | f50ffa6c93200eba53dd5ee50b4db76c |
| 4 | `base_ingr_code` | `character varying(20)` | NULL | 기준 성분 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | D000455 |
| 5 | `base_ingr_kor_name` | `text` | NULL | 기준 성분 ingr_kor_name | 아토르바스타틴 |
| 6 | `target_ingr_code` | `character varying(20)` | NULL | 상대(금기) 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | D001362 |
| 7 | `target_ingr_kor_name` | `text` | NULL | 상대(금기) ingr_kor_name | 글레카프레비르 |
| 8 | `target_ingr_eng_name` | `text` | NULL | 상대(금기) 성분명 (영문) | Glecaprevir |
| 9 | `target_class` | `text` | NULL | 상대(금기) class | [06290]기타의 화학요법제 |
| 10 | `prohibit_content` | `text` | NULL | 금기/주의 상세 사유 | 횡문근융해증을 비롯한 근육질환 등 중증 이상반응 |
| 11 | `remark` | `text` | NULL | 비고/참고사항 | - |
| 12 | `notice_date` | `date` | NULL | 공고/고시 일자 | 2020-12-28 |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `idx_gold_mv_drug_dur_combo_pk` | UNIQUE | BTREE | `(item_seq, combo_key, base_ingr_code, target_ingr_code)` |
| `idx_gold_mv_drug_dur_combo_base` | INDEX | BTREE | `(base_ingr_code, item_seq)` |
| `idx_gold_mv_drug_dur_combo_item` | INDEX | BTREE | `(item_seq, notice_date DESC NULLS LAST)` |
| `idx_gold_mv_drug_dur_combo_target` | INDEX | BTREE | `(target_ingr_code)` |

### `gold.mv_drug_flags`

> **설명:** [마트 Step 2] 품목별 1:N 건수·배지 및 안전나라 RMP·HTML표·변경이력 사전 집계
> **유형:** Materialized View · **컬럼 수:** 17 · **적재 건수:** 42,670 · **용량:** 6288 kB · **PK:** - · **갱신:** 매 배치 CONCURRENTLY
> **의존 원천 (`pg_depend`):** `core.drug_disease_links`, `core.drug_ingredients`, `core.drug_monograph_links`, `core.drug_sections`, `gold.mv_drug_dur_combo`, `src.mfds_drug_recalls`, `src.mfds_drugs`, `src.nedrug_change_history`, `src.nedrug_item_enrichment`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `recall_count` | `integer` | NULL | 누적 회수 명령 건수 | 0 |
| 3 | `has_active_recall` | `boolean` | NULL | 활성 회수 진행 여부 (스냅샷) | False |
| 4 | `latest_recall_date` | `date` | NULL | 최근 회수 명령일자 | - |
| 5 | `has_renal_info` | `boolean` | NULL | 신장애 관련 정보 포함 여부 | True |
| 6 | `has_hepatic_info` | `boolean` | NULL | 간장애 관련 정보 포함 여부 | True |
| 7 | `parsed_main_ingr_count` | `integer` | NULL | 파싱된 주성분 개수 | 1 |
| 8 | `additive_count` | `integer` | NULL | 파싱된 첨가제 개수 | 9 |
| 9 | `dur_combo_count` | `integer` | NULL | 병용금기 상대 고유 성분 수 | 6 |
| 10 | `disease_link_count` | `integer` | NULL | 연결된 KCD 상병 건수 | 14 |
| 11 | `monograph_count` | `integer` | NULL | 연결된 해외 FDA 모노그래프 건수 | 1 |
| 12 | `has_monograph` | `boolean` | NULL | 해외 FDA 모노그래프 보유 여부 | True |
| 13 | `is_rmp_target` | `boolean` | NULL | RMP(위해성관리계획) 대상 의약품 여부 | False |
| 14 | `has_nedrug_html_table` | `boolean` | NULL | 안전나라 살균 허가원문 HTML 표 보유 여부 | True |
| 15 | `has_nedrug_enrichment` | `boolean` | NULL | 안전나라 품목 보강 데이터 정상 수집(OK) 여부 | True |
| 16 | `nedrug_change_count` | `integer` | NULL | 안전나라 허가 변경이력 누적 건수 | 40 |
| 17 | `latest_nedrug_change_date` | `date` | NULL | 안전나라 최근 허가 변경일자 | 2026-03-03 |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `idx_gold_mv_drug_flags_pk` | UNIQUE | BTREE | `(item_seq)` |
| `idx_gold_mv_drug_flags_active_recall` | INDEX | BTREE | `(item_seq) WHERE has_active_recall` |
| `idx_gold_mv_drug_flags_monograph` | INDEX | BTREE | `(item_seq) WHERE has_monograph` |
| `idx_gold_mv_drug_flags_rmp` | INDEX | BTREE | `(item_seq) WHERE is_rmp_target` |

### `gold.mv_drug_master`

> **설명:** [마트 Step 1] 품목 통합 마스터(허가+약가+성분+ATC+낱알+DUR+생산실적 랭킹, 인덱스 21개)
> **유형:** Materialized View · **컬럼 수:** 79 · **적재 건수:** 42,670 · **용량:** 75 MB · **PK:** - · **갱신:** 매 배치 CONCURRENTLY
> **의존 원천 (`pg_depend`):** `gold.v_dur_rules_all`, `gold.v_hira_dgamt_latest`, `src.hira_atc_master`, `src.hira_ingr_master`, `src.kpis_standard_codes`, `src.mfds_drug_bioeq`, `src.mfds_drug_comp`, `src.mfds_drug_guides`, `src.mfds_drug_idents`, `src.mfds_drug_prmsn_list`, `src.mfds_drugs`, `src.nedrug_production_records`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `item_name` | `text` | NULL | 제품명 (국문) | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 3 | `item_eng_name` | `text` | NULL | 제품명 (영문) | Lipitor Tab. 10mg |
| 4 | `entp_name` | `text` | NULL | 제조/수입 업체명 (국문) | 비아트리스코리아(주) |
| 5 | `entp_eng_name` | `text` | NULL | 업체명 (영문) | Viatris |
| 6 | `etc_otc_name` | `text` | NULL | 전문/일반의약품 구분명 | 전문의약품 |
| 7 | `cancel_status` | `character varying(20)` | NULL | 허가 상태 (정상/취하/취소 등) | 정상 |
| 8 | `is_active_permit` | `boolean` | NULL | 정상 허가 품목 여부 (cancel_status='정상') | True |
| 9 | `permit_date` | `date` | NULL | 품목 허가일자 | 2004-11-25 |
| 10 | `cancel_date` | `date` | NULL | 허가 취소/취하 일자 | - |
| 11 | `change_date` | `date` | NULL | 최종 허가 변경일자 | 2026-03-03 |
| 12 | `is_rare_drug` | `boolean` | NULL | 희귀의약품 여부 | False |
| 13 | `appearance` | `text` | NULL | 의약품 성상 설명 | 흰색의 원형 필름코팅정 |
| 14 | `package_unit` | `text` | NULL | 포장단위 | 28정(7정/블리스터X4), 90정/병 |
| 15 | `storage_method` | `text` | NULL | 저장방법 | 기밀용기, 실온보관 |
| 16 | `validity_period` | `text` | NULL | 유효기간 | 제조일로부터 36 개월 |
| 17 | `main_ingr_kor` | `text` | NULL | 주성분 원문 문자열 (국문, [Mxxxxxx] 포함) | [M215219]아토르바스타틴칼슘삼수화물 |
| 18 | `main_ingr_eng` | `text` | NULL | 주성분 영문명 문자열 | Atorvastatin Calcium Trihydrate |
| 19 | `main_ingr_count` | `integer` | NULL | 주성분 개수 | 1 |
| 20 | `edi_code` | `character varying(9)` | NULL | 심평원 보험코드 (9자리) | 073400340 |
| 21 | `pay_type` | `character varying(20)` | NULL | 심평원 급여구분 (급여/비급여/삭제 등) | 급여 |
| 22 | `max_price` | `bigint` | NULL | 상한금액 (원) | 638 |
| 23 | `price_apply_date` | `date` | NULL | 대표 약가 적용일자 | 2026-01-01 |
| 24 | `hira_spec` | `character varying(50)` | NULL | 심평원 기준 규격 | 1 |
| 25 | `hira_unit` | `character varying(30)` | NULL | 심평원 기준 단위 | 정 |
| 26 | `subst_possible_type` | `character varying(30)` | NULL | 대체조제 가능 구분 | 생동대조 |
| 27 | `edi_count` | `integer` | NULL | 보유 고유 보험코드 수 | 8 |
| 28 | `barcode_count` | `integer` | NULL | 보유 고유 표준바코드 수 | 8 |
| 29 | `ingr_code` | `character varying` | NULL | 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | 111501ATB |
| 30 | `ingr_base_code` | `text` | NULL | 심평원 주성분 앞 4자리 (동일성분 그룹 키) | 1115 |
| 31 | `kfdc_class_no` | `text` | NULL | 식약처 약효분류번호 (5자리) | 02180 |
| 32 | `meft_div_no` | `text` | NULL | 심평원 약효분류번호 (3자리) | 218 |
| 33 | `class_name` | `text` | NULL | 약효분류명 | 동맥경화용제 |
| 34 | `route` | `character varying` | NULL | 투여경로 (내복/외용/주사 등) | 내복 |
| 35 | `form_name` | `text` | NULL | 제형 구분명 | 정제,저작정 |
| 36 | `hira_ingr_summary` | `text` | NULL | 심평원 주성분 함량 요약 문자열 | atorvastatin calcium (as atorvastat… |
| 37 | `atc_code` | `character varying` | NULL | WHO ATC 코드 (최대 7자리) | C10AA05 |
| 38 | `atc_lvl4` | `text` | NULL | WHO ATC 4단계 코드 (앞 5자리, 동일 약효군) | C10AA |
| 39 | `atc_name` | `text` | NULL | WHO ATC 약효군명 | atorvastatin |
| 40 | `item_image` | `text` | NULL | 대표 이미지 URL (낱알 → 큰이미지 → e약은요 3단 폴백) | https://nedrug.mfds.go.kr/pbp/cmn/i… |
| 41 | `has_pill_ident` | `boolean` | NULL | 낱알식별 정보 보유 여부 | True |
| 42 | `drug_shape` | `text` | NULL | 제형 모양 (원형/타원형 등) | 원형 |
| 43 | `color_front` | `text` | NULL | 앞면 색상 | 하양 |
| 44 | `color_back` | `text` | NULL | 뒷면 색상 | - |
| 45 | `print_front` | `text` | NULL | 앞면 식별 각인 | ATV |
| 46 | `print_back` | `text` | NULL | 뒷면 식별 각인 | 10 |
| 47 | `line_front` | `text` | NULL | 앞면 분할선 | - |
| 48 | `line_back` | `text` | NULL | 뒷면 분할선 | - |
| 49 | `length_long` | `text` | NULL | 장축 크기 (mm) | 5.5 |
| 50 | `length_short` | `text` | NULL | 단축 크기 (mm) | 5.5 |
| 51 | `thickness` | `text` | NULL | 두께 (mm) | 3.5 |
| 52 | `has_easy_guide` | `boolean` | NULL | e약은요 복약안내 보유 여부 | False |
| 53 | `is_bioeq` | `boolean` | NULL | 생동성 인정 품목 여부 | False |
| 54 | `is_comp_drug` | `boolean` | NULL | 식약처 지정 대조약 여부 | True |
| 55 | `consign_manufacturer` | `text` | NULL | 위탁제조업체 | Viatris Pharmaceuticals LLC, Pfizer… |
| 56 | `permit_kind_name` | `character varying(50)` | NULL | 허가/신고 구분명 | 허가 |
| 57 | `product_category` | `character varying(50)` | NULL | 완제/원료 구분 | 완제의약품 |
| 58 | `industry_type` | `character varying(100)` | NULL | 업종 구분 (제조/수입 등) | 의약품 및 의약외품 수입업 |
| 59 | `new_drug_class` | `character varying(100)` | NULL | 신약 분류명 | - |
| 60 | `narcotic_kind` | `character varying(100)` | NULL | 마약류 구분 (마약/향정/한외마약) | - |
| 61 | `is_narcotic` | `boolean` | NULL | 마약류 여부 | False |
| 62 | `is_new_drug` | `boolean` | NULL | 신약 여부 | False |
| 63 | `is_imported` | `boolean` | NULL | 수입 의약품 여부 | True |
| 64 | `has_pn_doc` | `boolean` | NULL | 전문가용 주의사항 보유 여부 | False |
| 65 | `dur_rule_count` | `integer` | NULL | 품목 단위 DUR 7종 규칙 건수 | 2 |
| 66 | `dur_type_codes` | `text[]` | NULL | 적용된 DUR 유형 코드 배열 | ['efficacy_dup', 'pregnancy'] |
| 67 | `dur_type_names` | `text[]` | NULL | 적용된 DUR 유형 국문명 배열 | ['임부금기', '효능군중복'] |
| 68 | `has_dur_pregnancy` | `boolean` | NULL | DUR 임부금기 해당 여부 | True |
| 69 | `has_dur_age` | `boolean` | NULL | DUR 특정연령대금기 해당 여부 | False |
| 70 | `has_dur_elderly` | `boolean` | NULL | DUR 노인주의 해당 여부 | False |
| 71 | `has_dur_dosage` | `boolean` | NULL | DUR 용량주의 해당 여부 | False |
| 72 | `has_dur_duration` | `boolean` | NULL | DUR 투여기간주의 해당 여부 | False |
| 73 | `has_dur_efficacy_dup` | `boolean` | NULL | DUR 효능군중복 해당 여부 | True |
| 74 | `has_dur_split` | `boolean` | NULL | DUR 분할주의 해당 여부 | False |
| 75 | `latest_prod_year` | `smallint` | NULL | 최근 생산실적 집계 연도 | - |
| 76 | `latest_prod_amount` | `bigint` | NULL | 최근 연도 생산실적 금액 (단위: 천원) | - |
| 77 | `avg_3y_prod_amount` | `bigint` | NULL | 최근 3개년 평균 생산실적 (단위: 천원) | - |
| 78 | `prod_year_count` | `integer` | NULL | 생산실적 집계 연도 수 | 0 |
| 79 | `prod_rank_score` | `double precision` | NULL | 검색·대체약 랭킹 가중치 점수 (`LN(1 + latest_prod_amount)`) | 0.0 |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `idx_gold_mv_drug_master_pk` | UNIQUE | BTREE | `(item_seq)` |
| `idx_gold_mv_drug_master_active` | INDEX | BTREE | `(permit_date DESC NULLS LAST, item_seq) WHERE is_active_permit` |
| `idx_gold_mv_drug_master_atc` | INDEX | BTREE | `(atc_code, is_active_permit) WHERE (atc_code IS NOT NULL)` |
| `idx_gold_mv_drug_master_atc_lvl4` | INDEX | BTREE | `(atc_lvl4, is_active_permit) WHERE (atc_lvl4 IS NOT NULL)` |
| `idx_gold_mv_drug_master_atc_name_trgm` | INDEX | GIN | `(atc_name gin_trgm_ops) WHERE (atc_name IS NOT NULL)` |
| `idx_gold_mv_drug_master_class_name_trgm` | INDEX | GIN | `(class_name gin_trgm_ops) WHERE (class_name IS NOT NULL)` |
| `idx_gold_mv_drug_master_edi` | INDEX | BTREE | `(edi_code) WHERE (edi_code IS NOT NULL)` |
| `idx_gold_mv_drug_master_entp_name_trgm` | INDEX | GIN | `(entp_name gin_trgm_ops) WHERE (entp_name IS NOT NULL)` |
| `idx_gold_mv_drug_master_hira_ingr_trgm` | INDEX | GIN | `(hira_ingr_summary gin_trgm_ops) WHERE (hira_ingr_summary IS NOT NULL)` |
| `idx_gold_mv_drug_master_ingr` | INDEX | BTREE | `(ingr_code, is_active_permit) WHERE (ingr_code IS NOT NULL)` |
| `idx_gold_mv_drug_master_ingr_base` | INDEX | BTREE | `(ingr_base_code, is_active_permit) WHERE (ingr_base_code IS NOT NULL)` |
| `idx_gold_mv_drug_master_ingr_eng_trgm` | INDEX | GIN | `(main_ingr_eng gin_trgm_ops) WHERE (main_ingr_eng IS NOT NULL)` |
| `idx_gold_mv_drug_master_ingr_kor_trgm` | INDEX | GIN | `(main_ingr_kor gin_trgm_ops) WHERE (main_ingr_kor IS NOT NULL)` |
| `idx_gold_mv_drug_master_item_eng_trgm` | INDEX | GIN | `(item_eng_name gin_trgm_ops) WHERE (item_eng_name IS NOT NULL)` |
| `idx_gold_mv_drug_master_item_name_trgm` | INDEX | GIN | `(item_name gin_trgm_ops) WHERE (item_name IS NOT NULL)` |
| `idx_gold_mv_drug_master_kfdc_class` | INDEX | BTREE | `(kfdc_class_no) WHERE (kfdc_class_no IS NOT NULL)` |
| `idx_gold_mv_drug_master_meft_div` | INDEX | BTREE | `(meft_div_no) WHERE (meft_div_no IS NOT NULL)` |
| `idx_gold_mv_drug_master_pill_shape_color` | INDEX | BTREE | `(drug_shape, color_front, color_back) WHERE has_pill_ident` |
| `idx_gold_mv_drug_master_print_back_trgm` | INDEX | GIN | `(print_back gin_trgm_ops) WHERE (print_back IS NOT NULL)` |
| `idx_gold_mv_drug_master_print_front_trgm` | INDEX | GIN | `(print_front gin_trgm_ops) WHERE (print_front IS NOT NULL)` |
| `idx_gold_mv_drug_master_prod_rank` | INDEX | BTREE | `(prod_rank_score DESC, item_seq) WHERE (latest_prod_amount IS NOT NULL)` |

### `gold.mv_dur_ingr_drugs`

> **설명:** [마트 Step 2] DUR 성분코드(Dxxxxxx) → 국내 품목 역매핑 인덱스
> **유형:** Materialized View · **컬럼 수:** 2 · **적재 건수:** 15,674 · **용량:** 2112 kB · **PK:** - · **갱신:** 매 배치 CONCURRENTLY
> **의존 원천 (`pg_depend`):** `gold.mv_drug_dur_combo`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `dur_ingr_code` | `character varying(20)` | NULL | DUR 성분코드 (Dxxxxxx) | D000455 |
| 2 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |

**인덱스 목록**

| 인덱스명 | 구분 | 방식 | 정의 (컬럼 / 조건) |
| --- | --- | --- | --- |
| `idx_gold_mv_dur_ingr_drugs_pk` | UNIQUE | BTREE | `(dur_ingr_code, item_seq)` |
| `idx_gold_mv_dur_ingr_drugs_item` | INDEX | BTREE | `(item_seq, dur_ingr_code)` |

### `gold.v_drug_alternatives`

> **설명:** [서빙 뷰] 4단계 상호배타 대체약 (WHERE source_item_seq + LIMIT 필수)
> **유형:** View · **컬럼 수:** 21 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `gold.mv_drug_master`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `source_item_seq` | `character varying(20)` | NULL | 기준 의약품 품목기준코드 (필수 필터 키) | 200410090 |
| 2 | `alt_type` | `text` | NULL | 대체약 단계 (SAME_INGR_EXACT/BASE/ATC7/ATC4) | SAME_INGR_EXACT |
| 3 | `match_key` | `character varying` | NULL | 대체약 매칭에 사용된 코드값 | 111501ATB |
| 4 | `alt_item_seq` | `character varying(20)` | NULL | 대체약 식약처 품목기준코드 (전체 허브 키) | 201307038 |
| 5 | `alt_item_name` | `text` | NULL | 대체약 제품명 (국문) | 아토타틴정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 6 | `alt_entp_name` | `text` | NULL | 대체약 제조/수입 업체명 (국문) | (주)일화 |
| 7 | `alt_etc_otc_name` | `text` | NULL | 대체약 전문/일반의약품 구분명 | 전문의약품 |
| 8 | `alt_edi_code` | `character varying(9)` | NULL | 대체약 심평원 보험코드 (9자리) | 640902490 |
| 9 | `alt_pay_type` | `character varying(20)` | NULL | 대체약 심평원 급여구분 (급여/비급여/삭제 등) | 급여 |
| 10 | `alt_max_price` | `bigint` | NULL | 대체약 상한금액 (원) | 663 |
| 11 | `alt_ingr_code` | `character varying` | NULL | 대체약 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | 111501ATB |
| 12 | `alt_atc_code` | `character varying` | NULL | 대체약 WHO ATC 코드 (최대 7자리) | C10AA05 |
| 13 | `alt_item_image` | `text` | NULL | 대체약 대표 이미지 URL (낱알 → 큰이미지 → e약은요 3단 폴백) | https://nedrug.mfds.go.kr/pbp/cmn/i… |
| 14 | `alt_is_bioeq` | `boolean` | NULL | 대체약 생동성 인정 품목 여부 | True |
| 15 | `alt_is_comp_drug` | `boolean` | NULL | 대체약 식약처 지정 대조약 여부 | False |
| 16 | `source_max_price` | `bigint` | NULL | 기준 의약품 상한가 (원) | 638 |
| 17 | `price_diff` | `bigint` | NULL | 기준 약가 대비 가격 차이 (alt - source, 원) | 25 |
| 18 | `alt_hira_ingr_summary` | `text` | NULL | 대체약 심평원 주성분 함량 요약 문자열 | atorvastatin calcium (as atorvastat… |
| 19 | `alt_latest_prod_year` | `smallint` | NULL | 대체약 최근 생산실적 집계 연도 | 2025 |
| 20 | `alt_latest_prod_amount` | `bigint` | NULL | 대체약 최근 연도 생산실적 금액 (단위: 천원) | 235393 |
| 21 | `alt_prod_rank_score` | `double precision` | NULL | 대체약 생산실적 랭킹 가중치 점수 | 12.369 |

### `gold.v_drug_change_history`

> **설명:** [서빙 뷰] 품목별·문서별 허가 변경이력 타임라인
> **유형:** View · **컬럼 수:** 8 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰 (src.nedrug_change_history 조회)
> **의존 원천 (`pg_depend`):** `src.nedrug_change_history`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `change_key` | `character varying(64)` | NULL | 품목·문서구분·변경일·요약 기반 결정적 SHA-256 고유 키 | 82d37f58627df7c44f44dfce34cddf3bea6… |
| 2 | `item_seq` | `character varying(20)` | NULL | 원천 CSV: 품목기준코드 | 200410090 |
| 3 | `doc_scope` | `character varying(16)` | NULL | 변경 문서 구분 (ALL / EE / UD / NB) | NB |
| 4 | `change_date` | `date` | NULL | 최종 허가 변경일자 | 2026-03-03 |
| 5 | `change_date_raw` | `character varying(40)` | NULL | 원문 변경일자 문자열 | 2026-03-03 |
| 6 | `change_type` | `text` | NULL | 허가 변경 유형/구분명 | 사용상주의사항변경(부작용포함) |
| 7 | `change_summary` | `text` | NULL | 허가 변경 상세 요약 내용 | - |
| 8 | `detail_url` | `text` | NULL | 안전나라 변경이력 원문 상세 URL | - |

### `gold.v_drug_code_packages`

> **설명:** [서빙 뷰] 포장별 표준코드(바코드)·EDI·급여·약가 목록
> **유형:** View · **컬럼 수:** 18 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `gold.mv_drug_code_packages`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `kd_barcode` | `character varying(13)` | NULL | KPIS 의약품 표준코드 (13자리 바코드) | 8800734003405 |
| 3 | `edi_code` | `character varying(9)` | NULL | 심평원 보험코드 (9자리) | 073400340 |
| 4 | `std_name` | `text` | NULL | 표준코드 제품명 | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 5 | `pack_total_qty` | `integer` | NULL | 포장 총수량 | 0 |
| 6 | `kpis_max_price` | `bigint` | NULL | KPIS 상한가 (원) | 638 |
| 7 | `kpis_pay_type_code` | `character varying(2)` | NULL | KPIS 급여구분 코드 | 0 |
| 8 | `hira_pay_type` | `character varying(20)` | NULL | 심평원 급여구분 | 급여 |
| 9 | `hira_max_price` | `bigint` | NULL | 심평원 상한가 (원) | 638 |
| 10 | `hira_spec` | `character varying(50)` | NULL | 심평원 기준 규격 | 1 |
| 11 | `hira_unit` | `character varying(30)` | NULL | 심평원 기준 단위 | 정 |
| 12 | `subst_possible_type` | `character varying(30)` | NULL | 대체조제 가능 구분 | 생동대조 |
| 13 | `sell_expect_date` | `date` | NULL | 판매예정일자 | - |
| 14 | `low_price_ess_type` | `character varying(30)` | NULL | 퇴장방지의약품 구분 | - |
| 15 | `is_safety_otc` | `boolean` | NULL | 안전상비의약품 여부 | False |
| 16 | `is_special_drug` | `boolean` | NULL | 특수약품 여부 | False |
| 17 | `apply_start_date` | `date` | NULL | 적용/고시 시작일자 | 2026-01-01 |
| 18 | `apply_end_date` | `date` | NULL | 적용 종료일자 | 9999-12-31 |

### `gold.v_drug_detail`

> **설명:** [서빙 뷰] 상세 페이지 1:1 종합(LATERAL LIMIT 1 팬아웃 차단)
> **유형:** View · **컬럼 수:** 104 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `gold.v_drug_master`, `gold.v_hira_dgamt_latest`, `src.mfds_drug_bioeq`, `src.mfds_drug_comp`, `src.mfds_drug_prmsn_list`, `src.mfds_drugs`, `src.nedrug_item_enrichment`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `item_name` | `text` | NULL | 제품명 (국문) | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 3 | `item_eng_name` | `text` | NULL | 제품명 (영문) | Lipitor Tab. 10mg |
| 4 | `entp_name` | `text` | NULL | 제조/수입 업체명 (국문) | 비아트리스코리아(주) |
| 5 | `entp_eng_name` | `text` | NULL | 업체명 (영문) | Viatris |
| 6 | `entp_no` | `character varying(30)` | NULL | 업체 허가번호 | 933 |
| 7 | `biz_reg_no` | `character varying(20)` | NULL | 사업자등록번호 | 3158601434 |
| 8 | `permit_no` | `character varying(50)` | NULL | 품목 허가번호 | 34 |
| 9 | `etc_otc_name` | `text` | NULL | 전문/일반의약품 구분명 | 전문의약품 |
| 10 | `cancel_status` | `character varying(20)` | NULL | 허가 상태 (정상/취하/취소 등) | 정상 |
| 11 | `is_active_permit` | `boolean` | NULL | 정상 허가 품목 여부 (cancel_status='정상') | True |
| 12 | `permit_date` | `date` | NULL | 품목 허가일자 | 2004-11-25 |
| 13 | `cancel_date` | `date` | NULL | 허가 취소/취하 일자 | - |
| 14 | `change_date` | `date` | NULL | 최종 허가 변경일자 | 2026-03-03 |
| 15 | `is_rare_drug` | `boolean` | NULL | 희귀의약품 여부 | False |
| 16 | `appearance` | `text` | NULL | 의약품 성상 설명 | 흰색의 원형 필름코팅정 |
| 17 | `total_content` | `text` | NULL | 총량 | 1정 (103.00 mg) 중 |
| 18 | `package_unit` | `text` | NULL | 포장단위 | 28정(7정/블리스터X4), 90정/병 |
| 19 | `storage_method` | `text` | NULL | 저장방법 | 기밀용기, 실온보관 |
| 20 | `validity_period` | `text` | NULL | 유효기간 | 제조일로부터 36 개월 |
| 21 | `change_history` | `text` | NULL | 허가 변경 이력 요약 | 사용상주의사항변경(부작용포함), 2026-03-03/사용상주의사… |
| 22 | `reexam_target` | `text` | NULL | 재심사 대상 구분 | - |
| 23 | `reexam_period` | `text` | NULL | 재심사 기간 | - |
| 24 | `data_protect_start_date` | `date` | NULL | 자료보호 시작일 | - |
| 25 | `data_protect_end_date` | `date` | NULL | 자료보호 종료일 | - |
| 26 | `ee_doc_url` | `text` | NULL | 효능효과 문서(PDF/HTML) URL | HTTPS://NEDRUG.MFDS.GO.KR/PBP/CMN/P… |
| 27 | `ud_doc_url` | `text` | NULL | 용법용량 문서 URL | HTTPS://NEDRUG.MFDS.GO.KR/PBP/CMN/P… |
| 28 | `nb_doc_url` | `text` | NULL | 주의사항 문서 URL | HTTPS://NEDRUG.MFDS.GO.KR/PBP/CMN/P… |
| 29 | `insert_file_url` | `text` | NULL | 첨부문서 파일 URL | - |
| 30 | `main_ingr_kor` | `text` | NULL | 주성분 원문 문자열 (국문, [Mxxxxxx] 포함) | [M215219]아토르바스타틴칼슘삼수화물 |
| 31 | `main_ingr_eng` | `text` | NULL | 주성분 영문명 문자열 | Atorvastatin Calcium Trihydrate |
| 32 | `main_ingr_count` | `integer` | NULL | 주성분 개수 | 1 |
| 33 | `edi_code` | `character varying(9)` | NULL | 심평원 보험코드 (9자리) | 073400340 |
| 34 | `pay_type` | `character varying(20)` | NULL | 심평원 급여구분 (급여/비급여/삭제 등) | 급여 |
| 35 | `max_price` | `bigint` | NULL | 상한금액 (원) | 638 |
| 36 | `price_apply_date` | `date` | NULL | 대표 약가 적용일자 | 2026-01-01 |
| 37 | `hira_spec` | `character varying(50)` | NULL | 심평원 기준 규격 | 1 |
| 38 | `hira_unit` | `character varying(30)` | NULL | 심평원 기준 단위 | 정 |
| 39 | `subst_possible_type` | `character varying(30)` | NULL | 대체조제 가능 구분 | 생동대조 |
| 40 | `sell_expect_date` | `date` | NULL | 판매예정일자 | - |
| 41 | `low_price_ess_type` | `character varying(30)` | NULL | 퇴장방지의약품 구분 | - |
| 42 | `low_price_ess_add_price` | `bigint` | NULL | 퇴장방지 가산금액 | - |
| 43 | `opt_compound_type` | `character varying(50)` | NULL | 임의조제 구분 | - |
| 44 | `edi_count` | `integer` | NULL | 보유 고유 보험코드 수 | 8 |
| 45 | `barcode_count` | `integer` | NULL | 보유 고유 표준바코드 수 | 8 |
| 46 | `ingr_code` | `character varying` | NULL | 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | 111501ATB |
| 47 | `ingr_base_code` | `text` | NULL | 심평원 주성분 앞 4자리 (동일성분 그룹 키) | 1115 |
| 48 | `kfdc_class_no` | `text` | NULL | 식약처 약효분류번호 (5자리) | 02180 |
| 49 | `meft_div_no` | `text` | NULL | 심평원 약효분류번호 (3자리) | 218 |
| 50 | `class_name` | `text` | NULL | 약효분류명 | 동맥경화용제 |
| 51 | `route` | `character varying` | NULL | 투여경로 (내복/외용/주사 등) | 내복 |
| 52 | `form_name` | `text` | NULL | 제형 구분명 | 정제,저작정 |
| 53 | `hira_ingr_summary` | `text` | NULL | 심평원 주성분 함량 요약 문자열 | atorvastatin calcium (as atorvastat… |
| 54 | `atc_code` | `character varying` | NULL | WHO ATC 코드 (최대 7자리) | C10AA05 |
| 55 | `atc_lvl4` | `text` | NULL | WHO ATC 4단계 코드 (앞 5자리, 동일 약효군) | C10AA |
| 56 | `atc_name` | `text` | NULL | WHO ATC 약효군명 | atorvastatin |
| 57 | `item_image` | `text` | NULL | 대표 이미지 URL (낱알 → 큰이미지 → e약은요 3단 폴백) | https://nedrug.mfds.go.kr/pbp/cmn/i… |
| 58 | `big_image_url` | `text` | NULL | 식약처 허가목록 큰 이미지 URL | https://nedrug.mfds.go.kr/pbp/cmn/i… |
| 59 | `has_pill_ident` | `boolean` | NULL | 낱알식별 정보 보유 여부 | True |
| 60 | `has_easy_guide` | `boolean` | NULL | e약은요 복약안내 보유 여부 | False |
| 61 | `is_bioeq` | `boolean` | NULL | 생동성 인정 품목 여부 | False |
| 62 | `bioeq_notice_date` | `date` | NULL | 생동성 인정 공고일 | - |
| 63 | `is_comp_drug` | `boolean` | NULL | 식약처 지정 대조약 여부 | True |
| 64 | `comp_drug_type` | `text` | NULL | 대조약 구분 | 생동대조약 |
| 65 | `comp_notice_date` | `date` | NULL | 대조약 지정 공고일 | 2002-11-22 |
| 66 | `consign_manufacturer` | `text` | NULL | 위탁제조업체 | Viatris Pharmaceuticals LLC, Pfizer… |
| 67 | `permit_kind_name` | `character varying(50)` | NULL | 허가/신고 구분명 | 허가 |
| 68 | `product_category` | `character varying(50)` | NULL | 완제/원료 구분 | 완제의약품 |
| 69 | `industry_type` | `character varying(100)` | NULL | 업종 구분 (제조/수입 등) | 의약품 및 의약외품 수입업 |
| 70 | `new_drug_class` | `character varying(100)` | NULL | 신약 분류명 | - |
| 71 | `narcotic_kind` | `character varying(100)` | NULL | 마약류 구분 (마약/향정/한외마약) | - |
| 72 | `is_narcotic` | `boolean` | NULL | 마약류 여부 | False |
| 73 | `is_new_drug` | `boolean` | NULL | 신약 여부 | False |
| 74 | `is_imported` | `boolean` | NULL | 수입 의약품 여부 | True |
| 75 | `has_pn_doc` | `boolean` | NULL | 전문가용 주의사항 보유 여부 | False |
| 76 | `dur_rule_count` | `integer` | NULL | 품목 단위 DUR 7종 규칙 건수 | 2 |
| 77 | `dur_type_codes` | `text[]` | NULL | 적용된 DUR 유형 코드 배열 | ['efficacy_dup', 'pregnancy'] |
| 78 | `dur_type_names` | `text[]` | NULL | 적용된 DUR 유형 국문명 배열 | ['임부금기', '효능군중복'] |
| 79 | `recall_count` | `integer` | NULL | 누적 회수 명령 건수 | 0 |
| 80 | `has_active_recall` | `boolean` | NULL | 활성 회수 진행 여부 (스냅샷) | False |
| 81 | `latest_recall_date` | `date` | NULL | 최근 회수 명령일자 | - |
| 82 | `has_renal_info` | `boolean` | NULL | 신장애 관련 정보 포함 여부 | True |
| 83 | `has_hepatic_info` | `boolean` | NULL | 간장애 관련 정보 포함 여부 | True |
| 84 | `parsed_main_ingr_count` | `integer` | NULL | 파싱된 주성분 개수 | 1 |
| 85 | `additive_count` | `integer` | NULL | 파싱된 첨가제 개수 | 9 |
| 86 | `dur_combo_count` | `integer` | NULL | 병용금기 상대 고유 성분 수 | 6 |
| 87 | `disease_link_count` | `integer` | NULL | 연결된 KCD 상병 건수 | 14 |
| 88 | `monograph_count` | `integer` | NULL | 연결된 해외 FDA 모노그래프 건수 | 1 |
| 89 | `has_monograph` | `boolean` | NULL | 해외 FDA 모노그래프 보유 여부 | True |
| 90 | `latest_prod_year` | `smallint` | NULL | 최근 생산실적 집계 연도 | - |
| 91 | `latest_prod_amount` | `bigint` | NULL | 최근 연도 생산실적 금액 (단위: 천원) | - |
| 92 | `avg_3y_prod_amount` | `bigint` | NULL | 최근 3개년 평균 생산실적 (단위: 천원) | - |
| 93 | `prod_year_count` | `integer` | NULL | 생산실적 집계 연도 수 | 0 |
| 94 | `prod_rank_score` | `double precision` | NULL | 검색·대체약 랭킹 가중치 점수 (`LN(1 + latest_prod_amount)`) | 0.0 |
| 95 | `is_rmp_target` | `boolean` | NULL | RMP(위해성관리계획) 대상 의약품 여부 | False |
| 96 | `has_nedrug_html_table` | `boolean` | NULL | 안전나라 살균 허가원문 HTML 표 보유 여부 | True |
| 97 | `has_nedrug_enrichment` | `boolean` | NULL | 안전나라 품목 보강 데이터 정상 수집(OK) 여부 | True |
| 98 | `nedrug_change_count` | `integer` | NULL | 안전나라 허가 변경이력 누적 건수 | 40 |
| 99 | `latest_nedrug_change_date` | `date` | NULL | 안전나라 최근 허가 변경일자 | 2026-03-03 |
| 100 | `rmp_summary` | `text` | NULL | RMP(위해성관리계획) 요약 내용 | - |
| 101 | `unit_weight_text` | `text` | NULL | 단위총중량 원문 텍스트 | 1정 (103.00 mg) 중 |
| 102 | `pack_detail_text` | `text` | NULL | 세부 포장단위 원문 텍스트 | 28정(7정/블리스터X4), 90정/병 |
| 103 | `eguide_video_url` | `text` | NULL | e약은요 복약안내 동영상 URL | - |
| 104 | `insert_pdf_url` | `text` | NULL | 의약품 첨부문서 PDF URL | - |

### `gold.v_drug_diseases`

> **설명:** [서빙 뷰] 허가 효능 기반 KCD-8 연관 상병코드
> **유형:** View · **컬럼 수:** 11 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `core.drug_disease_links`, `src.hira_disease_master`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `disease_code` | `character varying(20)` | NULL | KCD-8 상병코드 | A319 |
| 3 | `disease_cat3` | `character varying(3)` | NULL | KCD-8 3단 분류 코드 | A31 |
| 4 | `disease_kor_name` | `text` | NULL | 상병 국문명 | 상세불명의 마이코박테리아감염 |
| 5 | `disease_eng_name` | `text` | NULL | 상병 영문명 | Mycobacterial infection, unspecified |
| 6 | `matched_term` | `text` | NULL | 효능 원문에서 매칭된 상병 키워드 | 비정형마이코박테륨증, 가족형, X연관 |
| 7 | `match_source` | `character varying(10)` | NULL | 매칭 출처 (PRIMARY/SYNONYM) | SYNONYM |
| 8 | `match_score` | `smallint` | NULL | 매칭 신뢰도 점수 | 35 |
| 9 | `complete_flag` | `character varying(10)` | NULL | 완전코드 여부 | - |
| 10 | `main_disease_flag` | `character varying(20)` | NULL | 주상병 사용 가능 여부 | - |
| 11 | `infect_type` | `character varying(30)` | NULL | 법정감염병 구분 | - |

### `gold.v_drug_dur_combo`

> **설명:** [서빙 뷰] 품목별 DUR 병용금기 상대 성분 목록
> **유형:** View · **컬럼 수:** 12 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `gold.mv_drug_dur_combo`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `item_name` | `text` | NULL | 제품명 (국문) | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 3 | `combo_key` | `character varying(32)` | NULL | 병용금기 규칙 고유 키 | f50ffa6c93200eba53dd5ee50b4db76c |
| 4 | `base_ingr_code` | `character varying(20)` | NULL | 기준 성분 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | D000455 |
| 5 | `base_ingr_kor_name` | `text` | NULL | 기준 성분 ingr_kor_name | 아토르바스타틴 |
| 6 | `target_ingr_code` | `character varying(20)` | NULL | 상대(금기) 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | D001362 |
| 7 | `target_ingr_kor_name` | `text` | NULL | 상대(금기) ingr_kor_name | 글레카프레비르 |
| 8 | `target_ingr_eng_name` | `text` | NULL | 상대(금기) 성분명 (영문) | Glecaprevir |
| 9 | `target_class` | `text` | NULL | 상대(금기) class | [06290]기타의 화학요법제 |
| 10 | `prohibit_content` | `text` | NULL | 금기/주의 상세 사유 | 횡문근융해증을 비롯한 근육질환 등 중증 이상반응 |
| 11 | `remark` | `text` | NULL | 비고/참고사항 | - |
| 12 | `notice_date` | `date` | NULL | 공고/고시 일자 | 2020-12-28 |

### `gold.v_drug_dur_combo_drugs`

> **설명:** [서빙 뷰] 병용금기 상대 실제 의약품 (WHERE source_item_seq + LIMIT 필수)
> **유형:** View · **컬럼 수:** 17 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `gold.mv_drug_dur_combo`, `gold.mv_drug_master`, `gold.mv_dur_ingr_drugs`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `source_item_seq` | `character varying(20)` | NULL | 기준 의약품 품목기준코드 (필수 필터 키) | 200410090 |
| 2 | `target_item_seq` | `character varying(20)` | NULL | 상대 의약품 품목기준코드 | 199000035 |
| 3 | `target_item_name` | `text` | NULL | 상대(금기) 제품명 (국문) | 안타나졸크림(케토코나졸)(수출용) |
| 4 | `target_entp_name` | `text` | NULL | 상대(금기) 제조/수입 업체명 (국문) | 신풍제약(주) |
| 5 | `target_etc_otc_name` | `text` | NULL | 상대(금기) 전문/일반의약품 구분명 | 일반의약품 |
| 6 | `target_edi_code` | `character varying(9)` | NULL | 상대(금기) 심평원 보험코드 (9자리) | 648502622 |
| 7 | `target_pay_type` | `character varying(20)` | NULL | 상대(금기) 심평원 급여구분 (급여/비급여/삭제 등) | 삭제 |
| 8 | `target_max_price` | `bigint` | NULL | 상대(금기) 상한금액 (원) | - |
| 9 | `target_item_image` | `text` | NULL | 상대(금기) 대표 이미지 URL (낱알 → 큰이미지 → e약은요 3단 폴백) | - |
| 10 | `base_ingr_code` | `character varying(20)` | NULL | 기준 성분 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | D000455 |
| 11 | `base_ingr_kor_name` | `text` | NULL | 기준 성분 ingr_kor_name | 아토르바스타틴 |
| 12 | `target_ingr_code` | `character varying(20)` | NULL | 상대(금기) 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | D000769 |
| 13 | `target_ingr_kor_name` | `text` | NULL | 상대(금기) ingr_kor_name | 케토코나졸 |
| 14 | `target_ingr_eng_name` | `text` | NULL | 상대(금기) 성분명 (영문) | Ketoconazole |
| 15 | `target_class` | `text` | NULL | 상대(금기) class | [02650]기생성 피부질환용제/[06290]기타의 화학요법제/… |
| 16 | `prohibit_content` | `text` | NULL | 금기/주의 상세 사유 | 근육병증 |
| 17 | `notice_date` | `date` | NULL | 공고/고시 일자 | 2009-03-03 |

### `gold.v_drug_dur_details`

> **설명:** [서빙 뷰] 품목 단위 DUR 7종 상세 규칙
> **유형:** View · **컬럼 수:** 17 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `gold.v_dur_rules_all`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | NULL | DUR 규칙 고유 해시 키 | 411409f9c67eae7449591acc606ed540 |
| 2 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 3 | `dur_type` | `text` | NULL | DUR 유형 코드 (age/pregnancy/elderly/dosage/duration/efficacy_dup/split) | pregnancy |
| 4 | `type_name` | `text` | NULL | DUR 유형 국문명 | 임부금기 |
| 5 | `ingr_code` | `text` | NULL | 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | D000455 |
| 6 | `ingr_name` | `text` | NULL | 성분명 (국문) | 아토르바스타틴 |
| 7 | `ingr_eng_name` | `text` | NULL | 성분명 (영문) | Atorvastatin |
| 8 | `mix_type` | `text` | NULL | 단일/복합 구분 | 단일 |
| 9 | `mix_ingr` | `text` | NULL | 복합제 구성 성분 정보 | - |
| 10 | `main_ingr` | `text` | NULL | 주성분 문자열 | [M215219]아토르바스타틴칼슘삼수화물 |
| 11 | `effect_group_name` | `text` | NULL | 효능군 중복 그룹명 | - |
| 12 | `series_name` | `text` | NULL | 계열명 | - |
| 13 | `prohibit_content` | `text` | NULL | 금기/주의 상세 사유 | 임부에 대한 안전성 미확립. |
| 14 | `remark` | `text` | NULL | 비고/참고사항 | - |
| 15 | `permit_date` | `date` | NULL | 품목 허가일자 | 2004-11-25 |
| 16 | `notice_date` | `date` | NULL | 공고/고시 일자 | 2008-12-11 |
| 17 | `change_date` | `date` | NULL | 최종 허가 변경일자 | 2026-03-03 |

### `gold.v_drug_easy_guide`

> **설명:** [서빙 뷰] e약은요 환자용 쉬운 복약안내
> **유형:** View · **컬럼 수:** 13 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `src.mfds_drug_guides`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 197900277 |
| 2 | `item_name` | `text` | NULL | 제품명 (국문) | 게보린정(수출명:돌로린정) |
| 3 | `entp_name` | `text` | NULL | 제조/수입 업체명 (국문) | 삼진제약(주) |
| 4 | `efficacy_text` | `text` | NULL | 쉬운 복약안내 — 효능 | 이 약은 두통, 치통, 발치(이를 뽑음)후 동통(통증), 인후(… |
| 5 | `usage_text` | `text` | NULL | 쉬운 복약안내 — 사용법 | 성인은 1회 1정 1일 3회까지 공복시를 피해 복용합니다. 복용… |
| 6 | `warning_text` | `text` | NULL | 쉬운 복약안내 — 경고 | 매일 세잔 이상 정기적 음주자가 이 약 또는 다른 해열진통제를 … |
| 7 | `precaution_text` | `text` | NULL | 쉬운 복약안내 — 주의사항 | 이 약에 과민증 또는 경험자, 다른 해열진통제(비스테로이드성 소… |
| 8 | `interaction_text` | `text` | NULL | 쉬운 복약안내 — 상호작용 | 아세트아미노펜을 포함하는 다른 제품, 바르비탈계 약물, 삼환계 … |
| 9 | `side_effect_text` | `text` | NULL | 쉬운 복약안내 — 이상반응 | 쇽 증상(호흡곤란, 온몸이 붉어짐, 혈관부기, 두드러기 등), … |
| 10 | `storage_text` | `text` | NULL | 쉬운 복약안내 — 보관법 | 습기와 빛을 피해 실온에서 보관하십시오. 어린이의 손이 닿지 않… |
| 11 | `image_url` | `text` | NULL | 의약품 이미지 URL | https://nedrug.mfds.go.kr/pbp/cmn/i… |
| 12 | `open_date` | `date` | NULL | 공개일자 | 2020-12-24 |
| 13 | `update_date` | `date` | NULL | 수정일자 | 2026-10-23 |

### `gold.v_drug_ident`

> **설명:** [서빙 뷰] 낱알식별·각인·분할선·마크 상세
> **유형:** View · **컬럼 수:** 26 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `src.mfds_drug_idents`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `appearance` | `text` | NULL | 의약품 성상 설명 | 흰색의 원형 필름코팅정 |
| 3 | `image_url` | `text` | NULL | 의약품 이미지 URL | https://nedrug.mfds.go.kr/pbp/cmn/i… |
| 4 | `print_front` | `text` | NULL | 앞면 식별 각인 | ATV |
| 5 | `print_back` | `text` | NULL | 뒷면 식별 각인 | 10 |
| 6 | `drug_shape` | `text` | NULL | 제형 모양 (원형/타원형 등) | 원형 |
| 7 | `color_front` | `text` | NULL | 앞면 색상 | 하양 |
| 8 | `color_back` | `text` | NULL | 뒷면 색상 | - |
| 9 | `line_front` | `text` | NULL | 앞면 분할선 | - |
| 10 | `line_back` | `text` | NULL | 뒷면 분할선 | - |
| 11 | `length_long` | `text` | NULL | 장축 크기 (mm) | 5.5 |
| 12 | `length_short` | `text` | NULL | 단축 크기 (mm) | 5.5 |
| 13 | `thickness` | `text` | NULL | 두께 (mm) | 3.5 |
| 14 | `dosage_form_name` | `text` | NULL | 제형명 | 필름코팅정 |
| 15 | `class_no` | `text` | NULL | 식약처 분류번호 (5자리) | 02180 |
| 16 | `class_name` | `text` | NULL | 약효분류명 | 동맥경화용제 |
| 17 | `etc_otc_name` | `text` | NULL | 전문/일반의약품 구분명 | 전문의약품 |
| 18 | `mark_front_desc` | `text` | NULL | 앞면 마크 설명 | - |
| 19 | `mark_back_desc` | `text` | NULL | 뒷면 마크 설명 | - |
| 20 | `mark_front_img_url` | `text` | NULL | 앞면 마크 이미지 URL | - |
| 21 | `mark_back_img_url` | `text` | NULL | 뒷면 마크 이미지 URL | - |
| 22 | `mark_front_code` | `text` | NULL | 앞면 마크 코드 | - |
| 23 | `mark_back_code` | `text` | NULL | 뒷면 마크 코드 | - |
| 24 | `permit_date` | `date` | NULL | 품목 허가일자 | 2004-11-25 |
| 25 | `image_regist_date` | `date` | NULL | 낱알 이미지 등록일자 | 2012-11-22 |
| 26 | `change_date` | `date` | NULL | 최종 허가 변경일자 | 2026-03-03 |

### `gold.v_drug_ingredients`

> **설명:** [서빙 뷰] 파싱 정규화 주성분·첨가제 목록
> **유형:** View · **컬럼 수:** 5 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `core.drug_ingredients`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `role` | `character varying(10)` | NULL | 성분 역할 (MAIN 주성분 / ADDITIVE 첨가제) | ADDITIVE |
| 3 | `raw_code` | `character varying(20)` | NULL | 추출된 원료코드 (Mxxxxxx) | M040826 |
| 4 | `ingr_name` | `text` | NULL | 성분명 (국문) | 히드록시프로필셀룰로오스 |
| 5 | `display_order` | `smallint` | NULL | 표시 순서 | 1 |

### `gold.v_drug_main_ingrs`

> **설명:** [서빙 뷰] 식약처 공식 1:N 주성분·원료코드·함량
> **유형:** View · **컬럼 수:** 10 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `src.mfds_drug_main_ingrs`, `src.mfds_drugs`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `ingr_key` | `character varying(32)` | NULL | 주성분 행 고유 해시 키 | dc507a102d10a23277b27c92f1e8d894 |
| 2 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 3 | `total_amount_seq` | `character varying(20)` | NULL | 총량 순번 | 1 |
| 4 | `material_seq` | `character varying(20)` | NULL | 원료 순번 | 1 |
| 5 | `material_code` | `character varying(30)` | NULL | 식약처 원료코드 (Mxxxxxx) | M215219 |
| 6 | `material_name` | `text` | NULL | 원료/주성분명 | 아토르바스타틴칼슘삼수화물 |
| 7 | `quantity` | `text` | NULL | 함량 수치 | 10.85 |
| 8 | `unit_name` | `character varying(50)` | NULL | 함량 단위 | 밀리그램 |
| 9 | `main_ingr_eng` | `text` | NULL | 주성분 영문명 문자열 | Atorvastatin Calcium Trihydrate |
| 10 | `active_content_note` | `text` | NULL | 유효성분 함량 비고 | - |

### `gold.v_drug_master`

> **설명:** [서빙 뷰] 검색·목록·필터용 통합 마스터 (mv_drug_master + mv_drug_flags)
> **유형:** View · **컬럼 수:** 95 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `gold.mv_drug_flags`, `gold.mv_drug_master`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `item_name` | `text` | NULL | 제품명 (국문) | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 3 | `item_eng_name` | `text` | NULL | 제품명 (영문) | Lipitor Tab. 10mg |
| 4 | `entp_name` | `text` | NULL | 제조/수입 업체명 (국문) | 비아트리스코리아(주) |
| 5 | `entp_eng_name` | `text` | NULL | 업체명 (영문) | Viatris |
| 6 | `etc_otc_name` | `text` | NULL | 전문/일반의약품 구분명 | 전문의약품 |
| 7 | `cancel_status` | `character varying(20)` | NULL | 허가 상태 (정상/취하/취소 등) | 정상 |
| 8 | `is_active_permit` | `boolean` | NULL | 정상 허가 품목 여부 (cancel_status='정상') | True |
| 9 | `permit_date` | `date` | NULL | 품목 허가일자 | 2004-11-25 |
| 10 | `cancel_date` | `date` | NULL | 허가 취소/취하 일자 | - |
| 11 | `change_date` | `date` | NULL | 최종 허가 변경일자 | 2026-03-03 |
| 12 | `is_rare_drug` | `boolean` | NULL | 희귀의약품 여부 | False |
| 13 | `appearance` | `text` | NULL | 의약품 성상 설명 | 흰색의 원형 필름코팅정 |
| 14 | `package_unit` | `text` | NULL | 포장단위 | 28정(7정/블리스터X4), 90정/병 |
| 15 | `storage_method` | `text` | NULL | 저장방법 | 기밀용기, 실온보관 |
| 16 | `validity_period` | `text` | NULL | 유효기간 | 제조일로부터 36 개월 |
| 17 | `main_ingr_kor` | `text` | NULL | 주성분 원문 문자열 (국문, [Mxxxxxx] 포함) | [M215219]아토르바스타틴칼슘삼수화물 |
| 18 | `main_ingr_eng` | `text` | NULL | 주성분 영문명 문자열 | Atorvastatin Calcium Trihydrate |
| 19 | `main_ingr_count` | `integer` | NULL | 주성분 개수 | 1 |
| 20 | `edi_code` | `character varying(9)` | NULL | 심평원 보험코드 (9자리) | 073400340 |
| 21 | `pay_type` | `character varying(20)` | NULL | 심평원 급여구분 (급여/비급여/삭제 등) | 급여 |
| 22 | `max_price` | `bigint` | NULL | 상한금액 (원) | 638 |
| 23 | `price_apply_date` | `date` | NULL | 대표 약가 적용일자 | 2026-01-01 |
| 24 | `hira_spec` | `character varying(50)` | NULL | 심평원 기준 규격 | 1 |
| 25 | `hira_unit` | `character varying(30)` | NULL | 심평원 기준 단위 | 정 |
| 26 | `subst_possible_type` | `character varying(30)` | NULL | 대체조제 가능 구분 | 생동대조 |
| 27 | `edi_count` | `integer` | NULL | 보유 고유 보험코드 수 | 8 |
| 28 | `barcode_count` | `integer` | NULL | 보유 고유 표준바코드 수 | 8 |
| 29 | `ingr_code` | `character varying` | NULL | 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | 111501ATB |
| 30 | `ingr_base_code` | `text` | NULL | 심평원 주성분 앞 4자리 (동일성분 그룹 키) | 1115 |
| 31 | `kfdc_class_no` | `text` | NULL | 식약처 약효분류번호 (5자리) | 02180 |
| 32 | `meft_div_no` | `text` | NULL | 심평원 약효분류번호 (3자리) | 218 |
| 33 | `class_name` | `text` | NULL | 약효분류명 | 동맥경화용제 |
| 34 | `route` | `character varying` | NULL | 투여경로 (내복/외용/주사 등) | 내복 |
| 35 | `form_name` | `text` | NULL | 제형 구분명 | 정제,저작정 |
| 36 | `hira_ingr_summary` | `text` | NULL | 심평원 주성분 함량 요약 문자열 | atorvastatin calcium (as atorvastat… |
| 37 | `atc_code` | `character varying` | NULL | WHO ATC 코드 (최대 7자리) | C10AA05 |
| 38 | `atc_lvl4` | `text` | NULL | WHO ATC 4단계 코드 (앞 5자리, 동일 약효군) | C10AA |
| 39 | `atc_name` | `text` | NULL | WHO ATC 약효군명 | atorvastatin |
| 40 | `item_image` | `text` | NULL | 대표 이미지 URL (낱알 → 큰이미지 → e약은요 3단 폴백) | https://nedrug.mfds.go.kr/pbp/cmn/i… |
| 41 | `has_pill_ident` | `boolean` | NULL | 낱알식별 정보 보유 여부 | True |
| 42 | `drug_shape` | `text` | NULL | 제형 모양 (원형/타원형 등) | 원형 |
| 43 | `color_front` | `text` | NULL | 앞면 색상 | 하양 |
| 44 | `color_back` | `text` | NULL | 뒷면 색상 | - |
| 45 | `print_front` | `text` | NULL | 앞면 식별 각인 | ATV |
| 46 | `print_back` | `text` | NULL | 뒷면 식별 각인 | 10 |
| 47 | `line_front` | `text` | NULL | 앞면 분할선 | - |
| 48 | `line_back` | `text` | NULL | 뒷면 분할선 | - |
| 49 | `length_long` | `text` | NULL | 장축 크기 (mm) | 5.5 |
| 50 | `length_short` | `text` | NULL | 단축 크기 (mm) | 5.5 |
| 51 | `thickness` | `text` | NULL | 두께 (mm) | 3.5 |
| 52 | `has_easy_guide` | `boolean` | NULL | e약은요 복약안내 보유 여부 | False |
| 53 | `is_bioeq` | `boolean` | NULL | 생동성 인정 품목 여부 | False |
| 54 | `is_comp_drug` | `boolean` | NULL | 식약처 지정 대조약 여부 | True |
| 55 | `consign_manufacturer` | `text` | NULL | 위탁제조업체 | Viatris Pharmaceuticals LLC, Pfizer… |
| 56 | `permit_kind_name` | `character varying(50)` | NULL | 허가/신고 구분명 | 허가 |
| 57 | `product_category` | `character varying(50)` | NULL | 완제/원료 구분 | 완제의약품 |
| 58 | `industry_type` | `character varying(100)` | NULL | 업종 구분 (제조/수입 등) | 의약품 및 의약외품 수입업 |
| 59 | `new_drug_class` | `character varying(100)` | NULL | 신약 분류명 | - |
| 60 | `narcotic_kind` | `character varying(100)` | NULL | 마약류 구분 (마약/향정/한외마약) | - |
| 61 | `is_narcotic` | `boolean` | NULL | 마약류 여부 | False |
| 62 | `is_new_drug` | `boolean` | NULL | 신약 여부 | False |
| 63 | `is_imported` | `boolean` | NULL | 수입 의약품 여부 | True |
| 64 | `has_pn_doc` | `boolean` | NULL | 전문가용 주의사항 보유 여부 | False |
| 65 | `dur_rule_count` | `integer` | NULL | 품목 단위 DUR 7종 규칙 건수 | 2 |
| 66 | `dur_type_codes` | `text[]` | NULL | 적용된 DUR 유형 코드 배열 | ['efficacy_dup', 'pregnancy'] |
| 67 | `dur_type_names` | `text[]` | NULL | 적용된 DUR 유형 국문명 배열 | ['임부금기', '효능군중복'] |
| 68 | `has_dur_pregnancy` | `boolean` | NULL | DUR 임부금기 해당 여부 | True |
| 69 | `has_dur_age` | `boolean` | NULL | DUR 특정연령대금기 해당 여부 | False |
| 70 | `has_dur_elderly` | `boolean` | NULL | DUR 노인주의 해당 여부 | False |
| 71 | `has_dur_dosage` | `boolean` | NULL | DUR 용량주의 해당 여부 | False |
| 72 | `has_dur_duration` | `boolean` | NULL | DUR 투여기간주의 해당 여부 | False |
| 73 | `has_dur_efficacy_dup` | `boolean` | NULL | DUR 효능군중복 해당 여부 | True |
| 74 | `has_dur_split` | `boolean` | NULL | DUR 분할주의 해당 여부 | False |
| 75 | `recall_count` | `integer` | NULL | 누적 회수 명령 건수 | 0 |
| 76 | `has_active_recall` | `boolean` | NULL | 활성 회수 진행 여부 (스냅샷) | False |
| 77 | `latest_recall_date` | `date` | NULL | 최근 회수 명령일자 | - |
| 78 | `has_renal_info` | `boolean` | NULL | 신장애 관련 정보 포함 여부 | True |
| 79 | `has_hepatic_info` | `boolean` | NULL | 간장애 관련 정보 포함 여부 | True |
| 80 | `parsed_main_ingr_count` | `integer` | NULL | 파싱된 주성분 개수 | 1 |
| 81 | `additive_count` | `integer` | NULL | 파싱된 첨가제 개수 | 9 |
| 82 | `dur_combo_count` | `integer` | NULL | 병용금기 상대 고유 성분 수 | 6 |
| 83 | `disease_link_count` | `integer` | NULL | 연결된 KCD 상병 건수 | 14 |
| 84 | `monograph_count` | `integer` | NULL | 연결된 해외 FDA 모노그래프 건수 | 1 |
| 85 | `has_monograph` | `boolean` | NULL | 해외 FDA 모노그래프 보유 여부 | True |
| 86 | `latest_prod_year` | `smallint` | NULL | 최근 생산실적 집계 연도 | - |
| 87 | `latest_prod_amount` | `bigint` | NULL | 최근 연도 생산실적 금액 (단위: 천원) | - |
| 88 | `avg_3y_prod_amount` | `bigint` | NULL | 최근 3개년 평균 생산실적 (단위: 천원) | - |
| 89 | `prod_year_count` | `integer` | NULL | 생산실적 집계 연도 수 | 0 |
| 90 | `prod_rank_score` | `double precision` | NULL | 검색·대체약 랭킹 가중치 점수 (`LN(1 + latest_prod_amount)`) | 0.0 |
| 91 | `is_rmp_target` | `boolean` | NULL | RMP(위해성관리계획) 대상 의약품 여부 | False |
| 92 | `has_nedrug_html_table` | `boolean` | NULL | 안전나라 살균 허가원문 HTML 표 보유 여부 | True |
| 93 | `has_nedrug_enrichment` | `boolean` | NULL | 안전나라 품목 보강 데이터 정상 수집(OK) 여부 | True |
| 94 | `nedrug_change_count` | `integer` | NULL | 안전나라 허가 변경이력 누적 건수 | 40 |
| 95 | `latest_nedrug_change_date` | `date` | NULL | 안전나라 최근 허가 변경일자 | 2026-03-03 |

### `gold.v_drug_materials`

> **설명:** [서빙 뷰] 원료약품 및 분량 표
> **유형:** View · **컬럼 수:** 8 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `core.drug_materials`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `seq_no` | `smallint` | NULL | 원료 분량 행 순번 | 1 |
| 3 | `total_qty` | `text` | NULL | 기준 총량 (예: 1정 중) | 1정 (103.00 mg) 중 |
| 4 | `ingr_name` | `text` | NULL | 성분명 (국문) | 아토르바스타틴칼슘삼수화물 |
| 5 | `amount` | `character varying(100)` | NULL | 함량 | 10.85 |
| 6 | `unit` | `character varying(100)` | NULL | 단위 | 밀리그램 |
| 7 | `standard` | `character varying(100)` | NULL | 규격 (KP/USP/EP 등) | EP |
| 8 | `ingr_info` | `text` | NULL | 원료 추가 설명 | 아토르바스타틴으로서 10 mg |

### `gold.v_drug_monographs`

> **설명:** [서빙 뷰] 품목별 해외 FDA 19섹션 모노그래프 + 국문 요약
> **유형:** View · **컬럼 수:** 41 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `core.drug_monograph_links`, `core.ingr_monograph_summaries`, `src.ext_ingr_monographs`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `display_order` | `smallint` | NULL | 표시 순서 | 1 |
| 3 | `raw_ingr_norm` | `character varying(255)` | NULL | 정규화된 국내 영문 주성분 토큰 | atorvastatin calcium trihydrate |
| 4 | `monograph_key` | `character varying(255)` | NULL | 해외 모노그래프 고유 식별자 (UNII/RxCUI 기반) | 48A5M73Z4Q |
| 5 | `unii` | `character varying(20)` | NULL | FDA 고유 물질 식별자 (UNII) | 48A5M73Z4Q |
| 6 | `rxcui` | `character varying(20)` | NULL | NLM RxNorm 개념 식별자 (RxCUI) | 1297766 |
| 7 | `canonical_name` | `text` | NULL | 표준 영문 성분명 | atorvastatin calcium trihydrate |
| 8 | `synonyms` | `jsonb` | NULL | 영문 동의어 목록 | ['atorvastatin calcium trihydrate',… |
| 9 | `pharm_class_epc` | `jsonb` | NULL | FDA 확립 약리학적 분류 (EPC) | - |
| 10 | `pharm_class_moa` | `jsonb` | NULL | FDA 작용기전 분류 (MoA) | - |
| 11 | `pharm_class_cs` | `jsonb` | NULL | FDA 화학구조 분류 (CS) | - |
| 12 | `fda_set_id` | `character varying(64)` | NULL | OpenFDA SPL Set ID | 10e766cc-c3fd-4584-a0d7-652c516e828c |
| 13 | `fda_effective_date` | `date` | NULL | FDA 라벨 발효일자 | 2026-10-08 |
| 14 | `fda_product_type` | `character varying(60)` | NULL | FDA 의약품 유형 (처방/OTC) | HUMAN PRESCRIPTION DRUG |
| 15 | `fda_brand_name` | `text` | NULL | FDA 대표 브랜드명 | ATORVASTATIN CALCIUM |
| 16 | `fda_generic_name` | `text` | NULL | FDA 대표 제네릭명 | ATORVASTATIN CALCIUM |
| 17 | `fda_route` | `jsonb` | NULL | FDA 투여경로 | ['ORAL'] |
| 18 | `is_single_ingredient_label` | `boolean` | NULL | 단일성분 라벨 여부 | True |
| 19 | `section_score` | `smallint` | NULL | FDA 라벨 섹션 충실도 점수 | 61 |
| 20 | `boxed_warning` | `text` | NULL | FDA 블랙박스 경고 (최고 등급 경고) | - |
| 21 | `description` | `text` | NULL | 성분·제제 개요 | 11 DESCRIPTION Atorvastatin calcium… |
| 22 | `indications_and_usage` | `text` | NULL | 적응증 및 용도 (FDA) | 1 INDICATIONS AND USAGE Atorvastati… |
| 23 | `dosage_and_administration` | `text` | NULL | 용법·용량 (FDA) | 2 DOSAGE AND ADMINISTRATION Take or… |
| 24 | `contraindications` | `text` | NULL | 금기 (FDA) | 4 CONTRAINDICATIONS Acute liver fai… |
| 25 | `warnings_and_cautions` | `text` | NULL | 경고 및 주의사항 (FDA) | 5 WARNINGS AND PRECAUTIONS Myopathy… |
| 26 | `adverse_reactions` | `text` | NULL | 이상반응 (FDA) | 6 ADVERSE REACTIONS The following i… |
| 27 | `drug_interactions` | `text` | NULL | 약물 상호작용 (FDA) | 7 DRUG INTERACTIONS See full prescr… |
| 28 | `use_in_specific_populations` | `text` | NULL | 특수 집단 투여 (신/간장애·고령 등) | 8 USE IN SPECIFIC POPULATIONS Pregn… |
| 29 | `pregnancy` | `text` | NULL | 임부 투여 (FDA) | 8.1 Pregnancy Risk Summary Disconti… |
| 30 | `pediatric_use` | `text` | NULL | 소아 투여 (FDA) | 8.4 Pediatric Use The safety and ef… |
| 31 | `geriatric_use` | `text` | NULL | 고령자 투여 (FDA) | 8.5 Geriatric Use Of the total numb… |
| 32 | `overdosage` | `text` | NULL | 과량 투여 시 처치 (FDA) | 10 OVERDOSAGE No specific antidotes… |
| 33 | `clinical_pharmacology` | `text` | NULL | 임상약리 (FDA) | 12 CLINICAL PHARMACOLOGY 12.1 Mecha… |
| 34 | `mechanism_of_action` | `text` | NULL | 작용기전 (FDA) | 12.1 Mechanism of Action Atorvastat… |
| 35 | `pharmacodynamics` | `text` | NULL | 약력학 (FDA) | 12.2 Pharmacodynamics Atorvastatin … |
| 36 | `pharmacokinetics` | `text` | NULL | 약동학 — 흡수·분포·대사·배설 (FDA) | 12.3 Pharmacokinetics Absorption At… |
| 37 | `nonclinical_toxicology` | `text` | NULL | 비임상 독성 (FDA) | 13 NONCLINICAL TOXICOLOGY 13.1 Carc… |
| 38 | `clinical_studies` | `text` | NULL | 임상시험 결과 (FDA) | 14 CLINICAL STUDIES Prevention of C… |
| 39 | `recent_major_changes` | `text` | NULL | 최근 주요 라벨 변경사항 (FDA) | - |
| 40 | `summary_kor` | `jsonb` | NULL | LLM 생성 국문 JSON 요약 | - |
| 41 | `summary_model_name` | `character varying(64)` | NULL | 국문 요약 생성 모델명 | - |

### `gold.v_drug_nedrug_docs`

> **설명:** [서빙 뷰] 의약품안전나라 살균 허가원문 HTML(표 보존) 및 보강 메타
> **유형:** View · **컬럼 수:** 11 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰 (src.nedrug_item_enrichment 조회)
> **의존 원천 (`pg_depend`):** `src.nedrug_item_enrichment`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | 원천 CSV: 품목기준코드 | 200410090 |
| 2 | `ee_html` | `text` | NULL | 효능·효과 살균 원문 HTML (nh3, 표 보존) | <p>1. 다음의 심장혈관 질환에 대한 위험성감소</p> <p>… |
| 3 | `ud_html` | `text` | NULL | 용법·용량 살균 원문 HTML (nh3, 표 보존) | <p>아토르바스타틴을 투여전 및 투여중인 환자는 표준 콜레스테롤… |
| 4 | `nb_html` | `text` | NULL | 사용상의 주의사항 살균 원문 HTML (nh3, 표 보존) | <p>1. 경고</p> <p>현저한 크레아틴키나아제(CK) 레벨… |
| 5 | `has_html_table` | `boolean` | NULL | 허가원문 내 HTML 표(`<table>`) 포함 여부 | True |
| 6 | `unit_weight_text` | `text` | NULL | 단위총중량 원문 텍스트 | 1정 (103.00 mg) 중 |
| 7 | `pack_detail_text` | `text` | NULL | 세부 포장단위 원문 텍스트 | 28정(7정/블리스터X4), 90정/병 |
| 8 | `eguide_video_url` | `text` | NULL | e약은요 복약안내 동영상 URL | - |
| 9 | `insert_pdf_url` | `text` | NULL | 의약품 첨부문서 PDF URL | - |
| 10 | `source_url` | `text` | NULL | 의약품안전나라 품목상세 조회 URL | https://nedrug.mfds.go.kr/pbp/CCBBB… |
| 11 | `last_checked_at` | `timestamp with time zone` | NULL | 안전나라 최종 확인 시각 | 2026-12-13 05:36:38.169504+09:00 |

### `gold.v_drug_organ_dosing`

> **설명:** [서빙 뷰] 신장애·간장애 환자 투여 주의 발췌 전용
> **유형:** View · **컬럼 수:** 9 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `core.drug_sections`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `doc_type` | `character varying(10)` | NULL | 문서 유형 (EE 효능 / UD 용법 / NB 주의 / PN 전문가) | NB |
| 3 | `section_seq` | `smallint` | NULL | 문서 내 섹션 순번 | 3 |
| 4 | `section_code` | `character varying(30)` | NULL | 섹션 분류 코드 | CAUTION |
| 5 | `section_title` | `text` | NULL | 섹션 제목 | 다음 환자에는 신중히 투여할 것. |
| 6 | `has_renal_info` | `boolean` | NULL | 신장애 관련 정보 포함 여부 | True |
| 7 | `renal_snippet` | `text` | NULL | 신장애 환자 투여 주의 발췌문 | (1) 신기능 손상 또는 신장애 병력이 있는 환자 |
| 8 | `has_hepatic_info` | `boolean` | NULL | 간장애 관련 정보 포함 여부 | True |
| 9 | `hepatic_snippet` | `text` | NULL | 간장애 환자 투여 주의 발췌문 | 1) 알코올 중독자 또는 간질환의 병력이 있는 환자(‘ 4. 이… |

### `gold.v_drug_price_history`

> **설명:** [서빙 뷰] 보험코드별 약가·급여 변동 시계열 (SCD2)
> **유형:** View · **컬럼 수:** 15 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `src.hira_dgamt`, `src.kpis_standard_codes`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `edi_code` | `character varying(9)` | NULL | 심평원 보험코드 (9자리) | 073400340 |
| 3 | `apply_start_date` | `date` | NULL | 적용/고시 시작일자 | 2026-01-01 |
| 4 | `pay_type` | `character varying(20)` | NULL | 심평원 급여구분 (급여/비급여/삭제 등) | 급여 |
| 5 | `max_price` | `bigint` | NULL | 상한금액 (원) | 638 |
| 6 | `spec` | `character varying(50)` | NULL | 규격 | 1 |
| 7 | `unit` | `character varying(30)` | NULL | 단위 | 정 |
| 8 | `etc_otc` | `character varying(20)` | NULL | 심평원 전문/일반 구분 | 전문 |
| 9 | `subst_possible_type` | `character varying(30)` | NULL | 대체조제 가능 구분 | 생동대조 |
| 10 | `prev_edi_code` | `character varying(20)` | NULL | 변경 전 보험코드 | 648900250 |
| 11 | `next_edi_code` | `character varying(20)` | NULL | 변경 후 보험코드 | - |
| 12 | `hira_item_name` | `text` | NULL | 심평원 등록 품목명 | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물)_(10.85mg/… |
| 13 | `sell_expect_date` | `date` | NULL | 판매예정일자 | - |
| 14 | `low_price_ess_type` | `character varying(30)` | NULL | 퇴장방지의약품 구분 | - |
| 15 | `low_price_ess_add_price` | `bigint` | NULL | 퇴장방지 가산금액 | - |

### `gold.v_drug_production`

> **설명:** [서빙 뷰] 연도별 완제의약품 생산실적 시계열 (단위: 천원)
> **유형:** View · **컬럼 수:** 4 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰 (src.nedrug_production_records 조회)
> **의존 원천 (`pg_depend`):** `src.nedrug_production_records`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | 원천 CSV: 품목기준코드 | 197900277 |
| 2 | `prod_year` | `smallint` | NULL | 생산실적 집계 연도 | 2025 |
| 3 | `prod_amount_thousand` | `bigint` | NULL | 완제의약품 생산실적 금액 (단위: 천원) | 17709180 |
| 4 | `source_channel` | `character varying(20)` | NULL | 수집 출처 채널 (nedrug_html 등) | nedrug_page |

### `gold.v_drug_recalls`

> **설명:** [서빙 뷰] 위해의약품 회수·판매중지 이력 (is_active 실시간 판정)
> **유형:** View · **컬럼 수:** 13 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `src.mfds_drug_recalls`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `recall_key` | `character varying(32)` | NULL | 회수 명령 고유 해시 키 | f98ab4da4dace0a1a17a24b2dbd52c48 |
| 2 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200900384 |
| 3 | `item_name` | `text` | NULL | 제품명 (국문) | 드림아이알지피(폴리헥사메틸렌비구아니드염산염 액 20%) |
| 4 | `entp_name` | `text` | NULL | 제조/수입 업체명 (국문) | 주식회사 케이앤제이씨 |
| 5 | `recall_reason` | `text` | NULL | 회수·판매중지 사유 | 자진회수 |
| 6 | `lot_no` | `text` | NULL | 대상 제조번호(로트) | L025091001,L026090701 |
| 7 | `manufacture_date_raw` | `character varying(50)` | NULL | 제조일자 원문 | - |
| 8 | `shelf_life_raw` | `text` | NULL | 사용기한 원문 | 제조일로부터 36개월 |
| 9 | `package_unit` | `text` | NULL | 포장단위 | 자사포장 |
| 10 | `command_date` | `date` | NULL | 회수 명령일자 | 2026-12-08 |
| 11 | `open_end_date` | `date` | NULL | 회수 공개 종료일자 | 2029-12-07 |
| 12 | `is_active` | `boolean` | NULL | 현재 활성 회수 여부 (실시간 판정) | True |
| 13 | `remark` | `text` | NULL | 비고/참고사항 | - |

### `gold.v_drug_sections`

> **설명:** [서빙 뷰] 효능·용법·주의·전문가 구조화 문단
> **유형:** View · **컬럼 수:** 9 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `core.drug_sections`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 2 | `doc_type` | `character varying(10)` | NULL | 문서 유형 (EE 효능 / UD 용법 / NB 주의 / PN 전문가) | NB |
| 3 | `section_seq` | `smallint` | NULL | 문서 내 섹션 순번 | 3 |
| 4 | `section_code` | `character varying(30)` | NULL | 섹션 분류 코드 | CAUTION |
| 5 | `section_group` | `character varying(10)` | NULL | 섹션 상위 그룹 | DETAIL |
| 6 | `section_title` | `text` | NULL | 섹션 제목 | 다음 환자에는 신중히 투여할 것. |
| 7 | `content` | `text` | NULL | 파싱된 섹션 본문 | 1) 알코올 중독자 또는 간질환의 병력이 있는 환자(‘ 4. 이… |
| 8 | `has_renal_info` | `boolean` | NULL | 신장애 관련 정보 포함 여부 | True |
| 9 | `has_hepatic_info` | `boolean` | NULL | 간장애 관련 정보 포함 여부 | True |

### `gold.v_dur_combo_bidirectional`

> **설명:** [보조 뷰] 정상 병용금기(A↔B) 양방향 전개 + 정방향 우선 중복 제거
> **유형:** View · **컬럼 수:** 18 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `src.mfds_dur_ingr_combo`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `combo_key` | `character varying(32)` | NULL | 병용금기 규칙 고유 키 | bafbbc1d1132675cd5b4e8d8845f145c |
| 2 | `base_ingr_code` | `character varying(20)` | NULL | 기준 성분 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | D000003 |
| 3 | `base_ingr_kor_name` | `text` | NULL | 기준 성분 ingr_kor_name | 넬피나비어 |
| 4 | `base_ingr_eng_name` | `text` | NULL | 기준 성분 성분명 (영문) | Nelfinavir |
| 5 | `base_origin_raw` | `text` | NULL | 기준 성분 원료코드([Mxxxxxx]) 포함 기원 원문 | [M088546]메실산넬피나비어 |
| 6 | `base_class` | `text` | NULL | 기준 성분 class | [06290]기타의 화학요법제 |
| 7 | `target_ingr_code` | `character varying(20)` | NULL | 상대(금기) 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | D000007 |
| 8 | `target_ingr_kor_name` | `text` | NULL | 상대(금기) ingr_kor_name | 미다졸람 |
| 9 | `target_ingr_eng_name` | `text` | NULL | 상대(금기) 성분명 (영문) | Midazolam |
| 10 | `target_origin_raw` | `text` | NULL | 상대(금기) 원료코드([Mxxxxxx]) 포함 기원 원문 | [M088434]미다졸람/[M222760]미다졸람 |
| 11 | `target_class` | `text` | NULL | 상대(금기) class | [01120]최면진정제 |
| 12 | `prohibit_content` | `text` | NULL | 금기/주의 상세 사유 | 진정작용의 증가 및 연장, 호흡저하판막심장병 위험 |
| 13 | `remark` | `text` | NULL | 비고/참고사항 | - |
| 14 | `notice_date` | `date` | NULL | 공고/고시 일자 | 2010-05-25 |
| 15 | `base_mix_type` | `text` | NULL | 기준 성분 단일/복합 구분 | 단일 |
| 16 | `base_mix_ingr` | `text` | NULL | 기준 성분 복합제 구성 성분 정보 | - |
| 17 | `target_mix_type` | `text` | NULL | 상대(금기) 단일/복합 구분 | 단일 |
| 18 | `target_mix_ingr` | `text` | NULL | 상대(금기) 복합제 구성 성분 정보 | - |

### `gold.v_dur_rules_all`

> **설명:** [보조 뷰] 품목 DUR 7개 원천 테이블 UNION ALL 표준 통합
> **유형:** View · **컬럼 수:** 17 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `src.mfds_dur_age`, `src.mfds_dur_dosage`, `src.mfds_dur_duration`, `src.mfds_dur_efficacy_dup`, `src.mfds_dur_elderly`, `src.mfds_dur_pregnancy`, `src.mfds_dur_split`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `rule_key` | `character varying(32)` | NULL | DUR 규칙 고유 해시 키 | 411409f9c67eae7449591acc606ed540 |
| 2 | `dur_type` | `text` | NULL | DUR 유형 코드 (age/pregnancy/elderly/dosage/duration/efficacy_dup/split) | pregnancy |
| 3 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 4 | `type_name` | `text` | NULL | DUR 유형 국문명 | 임부금기 |
| 5 | `ingr_code` | `text` | NULL | 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | D000455 |
| 6 | `ingr_name` | `text` | NULL | 성분명 (국문) | 아토르바스타틴 |
| 7 | `ingr_eng_name` | `text` | NULL | 성분명 (영문) | Atorvastatin |
| 8 | `mix_type` | `text` | NULL | 단일/복합 구분 | 단일 |
| 9 | `mix_ingr` | `text` | NULL | 복합제 구성 성분 정보 | - |
| 10 | `main_ingr` | `text` | NULL | 주성분 문자열 | [M215219]아토르바스타틴칼슘삼수화물 |
| 11 | `effect_group_name` | `text` | NULL | 효능군 중복 그룹명 | - |
| 12 | `series_name` | `text` | NULL | 계열명 | - |
| 13 | `prohibit_content` | `text` | NULL | 금기/주의 상세 사유 | 임부에 대한 안전성 미확립. |
| 14 | `remark` | `text` | NULL | 비고/참고사항 | - |
| 15 | `permit_date` | `date` | NULL | 품목 허가일자 | 2004-11-25 |
| 16 | `notice_date` | `date` | NULL | 공고/고시 일자 | 2008-12-11 |
| 17 | `change_date` | `date` | NULL | 최종 허가 변경일자 | 2026-03-03 |

### `gold.v_hira_dgamt_latest`

> **설명:** [보조 뷰] 심평원 보험코드(edi_code)별 최신 약가·급여 1건 추출
> **유형:** View · **컬럼 수:** 19 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `src.hira_dgamt`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `edi_code` | `character varying(9)` | NULL | 심평원 보험코드 (9자리) | 050100010 |
| 2 | `apply_start_date` | `date` | NULL | 적용/고시 시작일자 | 2026-01-01 |
| 3 | `item_name` | `text` | NULL | 제품명 (국문) | 아셀렉스캡슐2밀리그램(폴마콕시브)_(2mg/1캡슐) |
| 4 | `entp_name` | `text` | NULL | 제조/수입 업체명 (국문) | 크리스탈지노믹스(주) |
| 5 | `ingr_code` | `character varying(20)` | NULL | 주성분코드 (심평원 9자리 또는 DUR 성분코드 Dxxxxxx) | 636401ACH |
| 6 | `meft_div_no` | `character varying(10)` | NULL | 심평원 약효분류번호 (3자리) | 114 |
| 7 | `route` | `character varying(20)` | NULL | 투여경로 (내복/외용/주사 등) | 내복 |
| 8 | `spec` | `character varying(50)` | NULL | 규격 | 1 |
| 9 | `unit` | `character varying(30)` | NULL | 단위 | 캡슐 |
| 10 | `max_price` | `bigint` | NULL | 상한금액 (원) | 469 |
| 11 | `pay_type` | `character varying(20)` | NULL | 심평원 급여구분 (급여/비급여/삭제 등) | 급여 |
| 12 | `etc_otc` | `character varying(20)` | NULL | 심평원 전문/일반 구분 | 전문 |
| 13 | `subst_possible_type` | `character varying(30)` | NULL | 대체조제 가능 구분 | - |
| 14 | `low_price_ess_type` | `character varying(30)` | NULL | 퇴장방지의약품 구분 | - |
| 15 | `low_price_ess_add_price` | `bigint` | NULL | 퇴장방지 가산금액 | - |
| 16 | `opt_compound_type` | `character varying(50)` | NULL | 임의조제 구분 | - |
| 17 | `prev_edi_code` | `character varying(20)` | NULL | 변경 전 보험코드 | - |
| 18 | `next_edi_code` | `character varying(20)` | NULL | 변경 후 보험코드 | - |
| 19 | `sell_expect_date` | `date` | NULL | 판매예정일자 | - |

### `gold.v_kpis_latest_codes`

> **설명:** [보조 뷰] KPIS 바코드(kd_barcode)별 최신 적용 스냅샷 1건 추출
> **유형:** View · **컬럼 수:** 18 · **적재 건수:** - · **용량:** - · **PK:** - · **갱신:** 실시간 뷰
> **의존 원천 (`pg_depend`):** `src.kpis_standard_codes`

| No | 컬럼명 | 타입 | 제약 | 한글 설명 | 샘플 데이터 |
| --- | --- | --- | --- | --- | --- |
| 1 | `kd_barcode` | `character varying(13)` | NULL | KPIS 의약품 표준코드 (13자리 바코드) | 8800734003405 |
| 2 | `apply_start_date` | `date` | NULL | 적용/고시 시작일자 | 2026-01-01 |
| 3 | `apply_end_date` | `date` | NULL | 적용 종료일자 | 9999-12-31 |
| 4 | `edi_code` | `character varying(9)` | NULL | 심평원 보험코드 (9자리) | 073400340 |
| 5 | `item_seq` | `character varying(20)` | NULL | 식약처 품목기준코드 (전체 허브 키) | 200410090 |
| 6 | `std_name` | `text` | NULL | 표준코드 제품명 | 리피토정10밀리그램(아토르바스타틴칼슘삼수화물) |
| 7 | `transfer_start_date` | `date` | NULL | 양도양수 적용 시작일 | 2022-03-31 |
| 8 | `transfer_end_date` | `date` | NULL | 양도양수 적용 종료일 | 9999-12-31 |
| 9 | `pack_total_qty` | `integer` | NULL | 포장 총수량 | 0 |
| 10 | `max_price` | `bigint` | NULL | 상한금액 (원) | 638 |
| 11 | `pay_type_code` | `character varying(2)` | NULL | KPIS 급여구분 코드 | 0 |
| 12 | `is_safety_otc` | `boolean` | NULL | 안전상비의약품 여부 | False |
| 13 | `etc_otc_code` | `character varying(2)` | NULL | 전문/일반 구분 원본값 | 2 |
| 14 | `is_special_drug` | `boolean` | NULL | 특수약품 여부 | False |
| 15 | `mfds_cancel_date` | `date` | NULL | 식약처 취소일자 (KPIS 기준) | - |
| 16 | `serial_excl_code` | `character varying(2)` | NULL | 일련번호 제외 코드 | 0 |
| 17 | `serial_excl_reason_code` | `character varying(4)` | NULL | 일련번호 제외 사유 코드 | - |
| 18 | `reader_type_code` | `character varying(2)` | NULL | 바코드 리더 구분 코드 | 0 |

### `gold.v_atc_hierarchy`

> **유형:** View · **컬럼:** 6개
> **의존 원천 (`pg_depend`):** `src.ext_atc_classes`, `src.hira_atc_master`
> **설명:** WHO ATC 1~5단계 통합 계층 조회 뷰 (1~4단계 NLM RxClass + 5단계 HIRA 우선 / Wikidata CC0 1.0 폴백)

| 컬럼명 | 타입 | NULL | 기본값 | 설명 |
|---|---|---|---|---|
| `atc_code` | `character varying(20)` | YES | `-` | - |
| `atc_level` | `smallint` | YES | `-` | - |
| `parent_code` | `character varying(20)` | YES | `-` | - |
| `atc_name_en` | `text` | YES | `-` | - |
| `atc_name_ko` | `text` | YES | `-` | - |
| `source_system` | `character varying(30)` | YES | `-` | - |
