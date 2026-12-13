# Pharma Integrated Data Platform

![PostgreSQL 18](https://img.shields.io/badge/PostgreSQL-18-336791?logo=postgresql&logoColor=white)
![Python 3.14](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-SQLAlchemy%20Core-009688?logo=fastapi&logoColor=white)
![Redis 8.2](https://img.shields.io/badge/Redis-8.2-DC382D?logo=redis&logoColor=white)
![React 19](https://img.shields.io/badge/React-19%20%7C%20Vite%208-61DAFB?logo=react&logoColor=black)
![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

식약처 · 심평원 · KPIS · 의약품안전나라 · 해외 NIH/FDA 등 **5개 채널에 상이한 코드 체계로 분산된 26종 의약품 공공데이터를 단일 품목(`item_seq`) 기준의 4계층 데이터베이스로 통합**하고, 무중단·무오삭제 자동 갱신 및 읽기 전용 서빙까지 엔드투엔드(E2E)로 구축한 데이터 플랫폼입니다.

---

## Key Metrics (핵심 성과 지표)

| 영역 | 실측 지표 |
| :--- | :--- |
| **원천 · DB 규모** | **5개 채널 · 26종 원천** → PostgreSQL 18 **4계층 64개 오브젝트**(물리 34 · MV 5 · 뷰 25) · **컬럼 1,361개 · 인덱스 148개** |
| **적재 데이터** | 품목 마스터 **42,687** · KPIS 바코드 **513,841** · 약가 이력(SCD2) **94,433** · 허가 문단 **458,970** · DUR 병용금기 **280,832** · KCD-8 상병 매핑 **170,661** |
| **데이터 품질 개선** | KCD-8 상병 매핑 실데이터 감사로 오매칭 **25,090건 일괄 정제**(`195,751 → 170,661`) · 대표 오매칭 7종 **0건** · 전량 재매핑 **~25초** |
| **리니지 · 거버넌스** | `pg_depend` **72개 의존성 엣지** 기반 2단계 `CONCURRENTLY` 마트 갱신 · 실DB/OpenAPI/CLI 대비 문서 **드리프트 0건** 자동 검증 |
| **서빙 · 최적화** | FastAPI **29개 엔드포인트**(ORM 미사용) · Redis **O(1) 세대 캐시 무효화** · 프론트 메인 번들 **29.7% 감축**(`515.88 kB → 362.62 kB`) |
| **테스트 · 빌드** | Backend `ruff` + `pytest -W error` **61+ tests 0 warnings** · Frontend `tsc -b` + `oxlint` + `vite build` **0 warnings / 0 errors** |

---

## System & Data Architecture

```mermaid
flowchart LR
    subgraph EXT["External Sources (5 Channels · 26 Datasets)"]
        S1["MFDS Open API (16)<br/>허가 · 주성분 · 낱알 · DUR · 회수"]
        S2["nedrug Enrichment (3)<br/>HTML 표 · 생산실적 · 변경이력 · RMP"]
        S3["HIRA · KPIS (5)<br/>약가(SCD2) · 성분 · ATC · KCD-8 · CSV"]
        S4["NIH RxNorm · OpenFDA (2)<br/>영문 성분 매핑 · 임상 라벨 19섹션"]
    end

    BRZ["Bronze Archive<br/>jsonl.gz (Atomic Rename)"]

    subgraph PG["PostgreSQL 18 (4 Schemas · 64 Objects)"]
        OPS["ops (2 Tables · 6 Idx)<br/>배치 로그 · 워터마크 · WAP 가드"]
        SRC["src (26 Tables · 89 Idx)<br/>SHA-256 차등 적재 · Soft Delete / SCD2"]
        CORE["core (6 Tables · 19 Idx)<br/>원문 파싱 · Trie 매핑 · Stale Pruning"]
        GOLD["gold (4 Helper · 5 MV · 21 Serving)<br/>2-Step CONCURRENTLY Refresh"]
    end

    subgraph SERVE["E2E Serving & Verification"]
        API["FastAPI (29 APIs · Read-Only)<br/>SQLAlchemy Core · RFC 9457"]
        REDIS["Redis 8.2 (256MB LRU)<br/>0.5s Fail-Open · O(1) Version Key"]
        UI["Nginx 1.30 + React 19 UI<br/>Rate Limit · Route Code Splitting"]
    end

    S1 & S2 & S3 & S4 --> BRZ --> SRC
    OPS -. "Audit · Watermark · Guard" .-> SRC & CORE
    SRC --> CORE
    SRC & CORE --> GOLD --> API
    API <--> REDIS
    API --> UI
```

### 4계층 스키마 설계 및 마트 갱신 DAG

| 스키마 | 구성 | 핵심 설계 원칙 |
| :--- | :--- | :--- |
| **`ops`** | 물리 2 | 배치 감사 로그(`etl_run_logs`), 증분 워터마크 및 직전 건수 기준(`etl_watermarks`)으로 WAP 급감 가드 통제 |
| **`src`** | 물리 26 | 결정적 **SHA-256 `row_hash`**로 변경 행만 수정(Zero-WAL). 일반 마스터는 **Soft Delete**, 약가(`hira_dgamt`)는 **SCD Type 2**로 이력 정책 분리 |
| **`core`** | 물리 6 | 비정형 허가 원문 문단·성분·분량 표 분해, 신·간장애 태깅, KCD-8 최장일치 Trie 매핑, FDA 모노그래프 연결. 변경 품목만 `pg_temp` 대조 **Stale Pruning** |
| **`gold`** | 보조 4 · MV 5 · 서빙 21 | `pg_depend` 72개 리니지 기준 **Step 1(`mv_drug_master` · `mv_drug_dur_combo` · `mv_drug_code_packages`) → Step 2(`mv_dur_ingr_drugs` · `mv_drug_flags`)** 무중단 갱신. 소비 계층은 서빙 뷰 21종만 읽기 전용 조회 |

* **5대 이기종 조인 키 통합:** `item_seq`(식약처 허브) → `kpis_standard_codes`(바코드↔EDI 공식 브리지) → `edi_code`(심평원 약가·ATC) → `ingr_code`/`Mxxxxxx`/`Dxxxxxx`(주성분·DUR) → `disease_code`/`monograph_key`(KCD-8·FDA).
* **5계층 주기별 스케줄 (`flock` 단독 실행):** 안전나라 독립 증분(매일 01:00) · 해외 모노그래프(월 1회 02:00) · 일간 증분(매일 03:00, ~2분) · 주간 정합성 대조(일 04:00, ~10분) · 월간 약가/마스터(매월 2일 05:00, ~45분).

---

## Key Engineering Troubleshooting

| 문제 상황 (Problem) | 구조적 해결 (Solution) | 정량 성과 (Impact) |
| :--- | :--- | :--- |
| **1. 식약처 API 등록 시차 & 장애 오삭제 위험**<br/>허가목록·상세·주성분 간 1~10일 반영 시차 존재. API 부분 응답 장애 시 운영 DB 수만 건 오삭제 위험 | 일간 변경일(2일)+허가일(7일) 병행 조회, 주간 목록↔상세 `List-Diff` + 30일 주성분 0건 백필 구현. **4중 오삭제 차단 가드**(WAP 급감 · Zero-Transform · 삭제 상한 500건 + 단건 API 0건 재확인 · 서킷브레이커) 구축 | 매일 4.2만 건 전량 수집 없이 **일간 ~2분** 증분 완료, 지연 신약 누락 및 장애 오삭제 원천 차단 |
| **2. KCD-8 상병 매핑 대규모 오매칭 & 주적응증 누락**<br/>쉼표(`,`) 무조건 분절로 `혼합형`·`가족형`·`폐쇄성` 등 아형 수식어가 무관한 질환에 대량 매칭. 기관 간 용어 차이로 `E78`(고지혈증) 누락 | 쉼표 무조건 분절 제거(2분절 바이러스 구문만 예외) + 관형어(`~의`)·세균명(`~균`)·경계 패턴 가드 추가. 식약처↔KCD-8 임상 동의어 브리지 보강 및 단위 회귀 테스트 고정 | 오매칭 **25,090건 정제**(`195,751 → 170,661`), 대표 오매칭 7종 **0건**. 리피토정 상위 1~3위 주적응증(`E7800`·`E782`·`E780`) 정확 정렬 |
| **3. DUR 병용금기 교차오염 & 역조회 지연**<br/>병용금기(`mfds_dur_ingr_combo`)는 성분 쌍(`Dxxxxxx`)으로만 제공되어 복합제 규정이 단일제에 오염될 위험 존재 | `v_dur_combo_bidirectional` 양방향 전개 후 품목 원료코드(`[Mxxxxxx]`) 배열 포함 연산으로 단일/복합 조건을 사전 확정(`mv_drug_dur_combo`)하고 성분→품목 역인덱스(`mv_dur_ingr_drugs`) 분리 | **280,832건** 교차오염 차단 확정, 2~20개 다제 처방점검 실시간 응답 구현 |
| **4. 1:N 팬아웃 & 대용량 HTML I/O 병목**<br/>다수의 1:N 하위 테이블 조인 시 행 뻥튀기 및 살균 HTML 본문(`ee`/`ud`/`nb_html`)으로 인한 조회 지연 | 1:N 9개 테이블 건수·배지를 `mv_drug_flags`에 사전 집계, `v_drug_detail`에 `LATERAL LIMIT 1` 적용, HTML 본문은 `v_drug_nedrug_docs`로 분리. `mv_drug_master`에 **BTREE 11 + GIN 10(21개 인덱스)** 구성 | 1품목=1행 무결성 보장 및 검색·상세 조회 시 대용량 TOAST I/O 제거 |
| **5. 스키마·리니지·API·CLI 문서 드리프트**<br/>원천·마트·엔드포인트 확장 시 수작업 명세와 실운영 DB 간 불일치 누적 위험 | PostgreSQL `pg_catalog`·`pg_depend`, FastAPI `app.openapi()`, CLI 파서를 직접 읽어 문서 4종을 생성하고 교차 단언하는 자동 감사 파이프라인 구축 | 64개 오브젝트 · 1,361개 컬럼(누락 0건) · 72개 리니지 · 29개 API · 39개 테이블/마트 **드리프트 0건** 유지 |

---

## E2E Serving & Quality Gate

* **Backend (`FastAPI` · `SQLAlchemy Core`):** ORM 없이 실행계획 직접 통제, `SELECT *` 금지, 읽기 전용 DB 계정(`statement_timeout 10s`), RFC 9457 표준 에러 및 `X-Request-ID` 전파.
* **Caching (`Redis 8.2`):** 0.5초 소켓 타임아웃 Fail-Open(장애 시 PostgreSQL 즉시 폴백). 마트 갱신 직후 `INCR` 1회로 **O(1) 세대 캐시 무효화**(`KEYS`/`SCAN` 블로킹 제거).
* **Frontend (`React 19` · `TypeScript` · `Vite 8`):** OpenAPI 자동 생성 타입 계약, TanStack Query 탭 지연 로딩, `nh3` 살균 HTML 표 렌더링, 10개 페이지 `React.lazy` 코드 스플리팅 적용.

---

## Documentation

모든 설계 문서는 PostgreSQL 18 실DB 카탈로그 및 FastAPI OpenAPI 스펙과 자동 교차 검증되어 있습니다.

* [`docs/table_structure_guide.md`](docs/table_structure_guide.md) — 4계층 아키텍처, 5대 조인 키, 64개 오브젝트 사전 및 `pg_depend` 72개 리니지 매트릭스
* [`docs/v3_schema_spec.md`](docs/v3_schema_spec.md) — `pg_catalog` 직접 추출 기반 전체 64개 오브젝트 · 1,361개 컬럼 · 제약조건 · 148개 인덱스 상세 명세서
* [`docs/refresh_plan.md`](docs/refresh_plan.md) — 5계층 주기별 갱신 계획, 4대 운영 시나리오, 39개 물리 테이블·마트 매트릭스 및 장애 복구 Runbook
* [`docs/api_spec.md`](docs/api_spec.md) — FastAPI 29개 엔드포인트 계약, Redis O(1) 무효화 전략, RFC 9457 에러 규격 및 해외 데이터 출처 고지 계약