# yak — 정식 공공 API 기반 의약품 통합 정보 · 임상/시장 분석 플랫폼

<p align="left">
  <img src="https://img.shields.io/badge/Python-3.14-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.14" />
  <img src="https://img.shields.io/badge/FastAPI-0.165-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/PostgreSQL-18-4169E1?style=flat-square&logo=postgresql&logoColor=white" alt="PostgreSQL 18" />
  <img src="https://img.shields.io/badge/Redis-8.2-DC382D?style=flat-square&logo=redis&logoColor=white" alt="Redis 8.2" />
  <img src="https://img.shields.io/badge/SQLAlchemy-Core_2-D71F00?style=flat-square&logo=sqlalchemy&logoColor=white" alt="SQLAlchemy" />
  <img src="https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react&logoColor=black" alt="React 19" />
  <img src="https://img.shields.io/badge/TypeScript-7-3178C6?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript" />
  <img src="https://img.shields.io/badge/Vite-8-646CFF?style=flat-square&logo=vite&logoColor=white" alt="Vite 8" />
  <img src="https://img.shields.io/badge/Tailwind_CSS-v4-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white" alt="Tailwind CSS v4" />
  <img src="https://img.shields.io/badge/TanStack_Query-v5-FF4154?style=flat-square&logo=reactquery&logoColor=white" alt="TanStack Query" />
  <img src="https://img.shields.io/badge/Docker_Compose-4_Services-2496ED?style=flat-square&logo=docker&logoColor=white" alt="Docker Compose" />
  <img src="https://img.shields.io/badge/Nginx-Cache_Proxy-009639?style=flat-square&logo=nginx&logoColor=white" alt="Nginx" />
</p>

<!-- SYNC:METRICS:START -->
> **최종 동기화:** 2026-12-21 22:06:43 KST · 정상 유통 **35,171품목** (전체 허가 42,653품목) · **DB 78개 오브젝트** · **API 48개** · **백엔드 회귀 테스트 102건**
<!-- SYNC:METRICS:END -->

수동 CSV 업로드·웹 크롤링·제3자 독점 라이선스를 배제하고, **식약처(MFDS) · 심평원(HIRA) · 통계청(KCD-8) · 미국 NIH NLM RxNorm(비독점) · FDA openFDA** 정식 REST API만으로 구축한 의약품 통합 검색 · 조제/DUR 검수 · 제약 시장 인텔리전스 플랫폼입니다.

---

## 1. 시스템 아키텍처

```mermaid
flowchart LR
    API_SRC["공공 REST API<br/>MFDS · HIRA · KCD-8<br/>RxNorm · openFDA"] -->|ETL + WAP 4중 가드<br/>Advisory Lock| DB_SRC["PostgreSQL 18<br/>ops(2) · src(32)"]
    DB_SRC -->|XML 파싱 · KCD Trie<br/>서한/처분/FDA 브리지| DB_CORE["core(8)"]
    DB_CORE -->|2단계 CONCURRENTLY| DB_GOLD["gold(36)<br/>마트 5 + 뷰 31"]
    DB_GOLD -->|yak_api 읽기 전용<br/>statement_timeout 10s| BACKEND["FastAPI<br/>48개 엔드포인트"]
    REDIS["Redis 8.2<br/>yak:cache:ver O(1)"] <--> BACKEND
    BACKEND <--> NGINX["Nginx :8080<br/>API · /mfds-img · /mfds-pdf<br/>Rate Limit · CSP"]
    NGINX <--> FRONTEND["React 19 SPA<br/>조제 · 시장 · 워치리스트/CSV"]
```

### 공공 데이터 원천 (100% 정식 REST API)

| 기관 / 출처 | 수집 범위 | 적재 계층 및 특징 |
| --- | --- | --- |
| **식품의약품안전처 (MFDS)** | 품목 허가목록/상세, 주성분, 낱알식별, e약은요, 생동성, 대조약, 품목 DUR 7종, 성분 병용금기·정량규칙 6종, 회수·공급부족·행정처분·안전성 서한, 묶음의약품, 등재/국내 특허, 재평가 | `src.mfds_*` 24종 · SHA-256 `row_hash` 차등 Upsert + Soft Delete |
| **건강보험심사평가원 (HIRA)** | 약가기준정보(SCD Type 2 이력), 성분·약효 마스터, ATC 매핑, KCD-8 상병마스터, 의약품표준코드(KD↔EDI 공식 브리지), 공급중단 보고대상 지정 목록 | `src.hira_*` 6종 · `odcloud` 최신 UDDI 자동 탐색 지원 |
| **미국 NIH NLM / FDA** | 비독점 RxNorm 성분 정규화 + openFDA Drug Label(SPL) 단일 주성분 19섹션 임상약리 모노그래프 | `src.ext_*` 2종 · 독점 엔드포인트 코드 레벨 차단 + 법적 출처 고지 |

---

## 2. 핵심 구현 기능 (Phase 1 · Phase 2 · Track A 완료)

### 조제 · 복약지도 워크플로우 (Phase 1)
- **단일 통합 검색 & 바코드 입력 (`UnifiedDrugSearchBar`):** 약품명·성분명·코드 자동완성, 청구프로그램(PM+20/EMR) 다중 줄 붙여넣기, USB 핸드 바코드 스캐너, 카메라/사진 실시간 바코드 스캔(브라우저 `BarcodeDetector` + 자체 EAN-13 스캔라인 디코더 폴백)을 `/dur`·`/compare` 단일 입력창으로 통합
- **다중 코드·GS1-128 일괄 리졸버 (`POST /api/v1/drugs/resolve-codes`):** 9자리 보험코드(EDI)·13자리 표준바코드(KD)·약통 GS1-128(`(01)` GTIN-14 추출 및 박스 EAN-13 검증번호 복원)·구 보험코드(`prev_edi_code`) 최대 50토큰 일괄 해석
- **반알 분할 vs 산제(가루약) 분쇄 분리 신호등 (`dispense_signal`):** 식약처 DUR 분할주의·제형(장용/서방/연질/설하/발포/구강붕해)·낱알 분할선(`line_front`/`line_back`)을 결합해 분할과 분쇄 가능 여부를 독립 판정
- **원클릭 안심 대체조제 & 식약처 주의 첨가제 8종 레이더:** 동일성분·함량 + 정상 `급여` + 생동/대조/동일제조 + 활성 회수/최근 1년 공급부족 미보고 필터(`safe_subst_only`) 및 8종 주의 첨가제(유당·아스파탐·타르색소·벤조산/파라벤·아황산류·벤잘코늄·벤질알코올·소르비톨/과당) 감지·제외 필터(원문 미기재 품목 안전 격리)
- **최근 DUR 점검 이력 & 임상 단위 정규화:** `useDurHistoryStore` 이력 관리 및 1클릭 되돌리기(Undo), DUR 정량 단위(`mg`)·한자 단위(`1주`)·병용금기 조건부 비고(`remark`)·e약은요 연속 중복 구절 자동 정제

### 시장 · 제약/RA 인텔리전스 (Phase 2)
- **성분 단위 약가 분포 & 실제 제조소(CMO) 클러스터 맵 (`/market-spectrum`):** 동일 주성분·함량(`ingr_code`) 최빈 기준 규격 상한가 분포 바(최저·중앙·최고·현재 위치) 및 클릭형 실제 제조소 필터
- **독점권 만료 D-Day 타임라인 (`/exclusivity`):** 등재특허(최단~최장 만료일)·재심사(PMS)·의약품 자료보호 만료일과 동일성분 기진입 경쟁 품목 수 통합 시각화
- **허가 · 약가 · 특허 변동 현황 보드 (`/updates`):** 신규 허가/취하, 문장 내 슬래시 보존 날짜 정규식 기반 허가사항 변경 타임라인, 심평원 약가 고시 적용일별 등락, 향후 1·3·5년 독점권 만료 예정(단독 품목 필터) 탐색
- **제약사 · CMO 포트폴리오 및 규제 리포트 (`/companies`, `/companies/:identifier`):** 사업자등록번호(`biz_reg_no`) 기준 복수 업허가(`entp_no`) 통합, 자사 허가 vs 타사 수탁생산(CMO) 분리, 주력 약효군, 최근 4개년 인허가 추세, 활성/종료 분리 규제 현황

### 실무 워치리스트 · CSV 내보내기 · 대체조제 통보 (Track A)
- **비로그인 Local-First ★ 관심 목록 (`useWatchlistStore` · `WatchlistDrawer` · `WatchlistQuickPicker`):** 품목(최대 300건)·성분(50건)·제약사(50건)를 브라우저 `localStorage`(`yak-watchlist-v1`)에 저장하고, 보험코드(EDI)·표준바코드 다중 붙여넣기 일괄 등록 및 JSON 백업/병합 복원(향후 로그인 동기화 확장 가능 스키마)을 제공합니다. 또한 드로어에서 DUR 점검함/비교함으로 바로 담거나 실행할 수 있고, `/dur`·`/compare` 화면의 `WatchlistQuickPicker`에서 관심 품목을 개별/일괄로 불러오는 양방향 빠른 연동을 지원합니다.
- **`/updates` · `/recalls` `[★ 내 관심만]` 서버 필터 (`POST /api/v1/watchlist/updates`, `/safety`):** `yak_api` 읽기 전용 구조를 유지한 채 워치리스트 범위 기준 정확한 탭별 카운트와 교차 페이지네이션을 서버에서 필터링합니다.
- **MS Excel 완벽 호환 원클릭 CSV 내보내기 (`lib/csv.ts` · `CsvExportButton`):** UTF-8 BOM(`\uFEFF`)·코드값 지수/0 소실 방지(`="064890013"`)·수식 인젝션 방어·분당/일일 추출 빈도 제한을 적용하며, 화면 성격별 한도를 분리합니다(탐색 목록 상위 100건 + 안내 토스트 / 내 워치리스트 최대 300건 / `/compare` 비교 품목 전체).
- **대체조제 사후통보 문구 원클릭 복사 (`lib/substNotice.ts`):** 대체 의약품 카드에서 원 처방약·대체 의약품·보험코드(EDI)·상한가 차액을 포함한 표준 대체조제 사후통보 문구를 클릭 한 번으로 복사합니다.

### 상세 7탭 · 안전 알림 센터 · 이미지/PDF 정책
- **의약품 상세 7탭:** 허가사항(공식 PDF 인라인 미리보기/저장 프록시) · 복약/식별 · 성분/FDA · DUR/금기(허가원문 금기/상호작용 참고 포함) · 급여/포장(단일 고시 압축 · 구코드 전환 · 포장 환산 약가 · 바코드 복사) · 상병코드(KCD-8 계층형 세부코드) · 규제/특허/수급(3장 압축 카드)
- **안전 알림 센터 4탭:** 위해의약품 회수·판매중지(`/recalls`) · 공급부족 보고(`/supply-shortages`) · 행정처분(`/admin-dispositions`) · 안전성 서한(`/safety-letters`)
- **이미지 · 보안 정책:** Nginx `/mfds-img/` 캐시 프록시(30일 캐시 · Rate Limit) + 비율별 스마트 피팅 및 404 깜빡임 차단 제형 타일(`DrugThumb`) + 라우트 에러 경계(`RouteErrorBoundary`) + CSP 보안 헤더

---

## 3. 디렉터리 구조

```text
yak/
├── compose.yaml              # Postgres 18(pgvector) · Redis 8.2 · FastAPI · Nginx 4컨테이너 구성
├── docker/nginx/conf.d/      # API/이미지/PDF 캐시 프록시 · Rate Limit · CSP 보안 헤더 설정
├── sql/                      # 00_init_schemas ~ 07_api_role DDL (4-Schema · yak_api 격리)
├── src/yak/
│   ├── ops.py                # ETL 실행 로그 · WAP 품질 게이트 · PG Advisory Lock(pipeline_lock)
│   ├── etl/                  # 식약처·심평원·해외 API 수집, XML 파싱, KCD-8 Trie 매핑, sync 오케스트레이터
│   └── api/                  # FastAPI 라우터(/api/v1/* 46개), 서비스, 리포지토리, Pydantic 스키마
├── frontend/                 # React 19 SPA (schema.d.ts 자동 생성, /dur · /compare · /updates · /companies 등)
├── tests/                    # pytest 회귀 테스트 (실DB 연동 포함)
├── scripts/sync_docs.py      # 실DB(pg_catalog/pg_depend) · OpenAPI 기반 문서 6종 마커 자동 동기화
└── docs/                     # 상세 설계 문서 (api_spec, table_structure_guide, schema_spec, refresh_plan)
```

---

## 4. 빠른 시작 및 표준 검증 명령

### 초기 환경 구성 & 컨테이너 기동

```bash
# 1. 환경 변수 준비 (.env.example 참고 후 API 키·비밀번호 기입)
cp .env.example .env

# 2. 4컨테이너 기동 및 빌드 (Postgres · Redis · FastAPI · Nginx :8080)
docker compose -f compose.yaml up -d --build

# 3. 4-Schema DDL 및 yak_api 읽기 전용 계정 초기화
uv run yak init-db
```

### 데이터 동기화 및 마트 갱신

```bash
uv run yak status               # 4-Schema 전체 테이블·마트 적재 현황 확인
uv run yak sync daily           # 일간 증분 (허가 변경·회수·공급부족·서한 + 마트 갱신)
uv run yak sync weekly          # 주간 증분 (List-Diff·부가4종·DUR 9종·특허·묶음·행정처분 + 마트)
uv run yak sync monthly         # 월간 증분 (심평원 약가·성분·ATC·상병·표준코드·보고대상 + 마트)
uv run yak sync core            # core 파생 5단계 전체 재구축 + 마트 갱신
uv run yak refresh              # gold 마트 2단계 CONCURRENTLY 무중단 갱신 + Redis 캐시 무효화
```

### 코드 · API · 프론트엔드 · 문서 표준 검증

```bash
uv run ruff check src/ tests/ scripts/
uv run pytest -W error -q
(cd frontend && npm run lint && npx tsc -b --noEmit && npm run build)
uv run python scripts/sync_docs.py
```

---

## 5. 상세 설계 문서 (문서 6종 체계)

| 문서 | 역할 | 동기화 방식 |
| --- | --- | --- |
| [`AGENTS.md`](AGENTS.md) | AI 에이전트·개발자 진입점 (현황, 아키텍처 불변 규칙, 검증 체크리스트, 향후 로드맵) | 수동 관리 (계획 확정 시 갱신) |
| [`README.md`](README.md) | 프로젝트 개요, 아키텍처, Phase 1·2·Track A 기능, 디렉터리 구조, 실행·검증 가이드 | 핵심 지표 자동 동기화 |
| [`docs/api_spec.md`](docs/api_spec.md) | 백엔드 48개 엔드포인트 계약, 응답/에러(RFC 9457)·캐시 TTL·도메인 규약 | FastAPI OpenAPI 자동 동기화 |
| [`docs/table_structure_guide.md`](docs/table_structure_guide.md) | 4계층 아키텍처, ER 조인 허브, 마트/인덱스 전략, `pg_depend` 의존성 매트릭스 | `pg_depend` 자동 동기화 |
| [`docs/schema_spec.md`](docs/schema_spec.md) | PostgreSQL 18 실DB 78개 오브젝트 전체 컬럼·PK/FK/CHECK·보조 인덱스 명세서 | `pg_catalog` 전수 자동 추출 |
| [`docs/refresh_plan.md`](docs/refresh_plan.md) | 정기 배치 스케줄, 4중 무결성 가드·Advisory Lock, 장애 복구 런북, 배치 스냅샷 | `ops.etl_run_logs` 자동 동기화 |
| [`frontend/README.md`](frontend/README.md) | React 19 SPA 라우트, 폴더 구조, 상태 관리, OpenAPI 타입 동기화 및 개발 가이드 | 동기화 시각 자동 갱신 |
