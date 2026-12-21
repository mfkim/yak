# yak — 정식 공공 API 기반 의약품 통합 정보 · 임상/시장 분석 플랫폼

<!-- SYNC:METRICS:START -->
> **최종 동기화:** 2026-12-21 12:06:48 KST · 정상 유통 **35,171품목** (전체 허가 42,653품목) · **DB 78개 오브젝트** · **API 46개** · **백엔드 회귀 테스트 89건**
<!-- SYNC:METRICS:END -->

수동 CSV 업로드·웹 크롤링·제3자 독점 라이선스를 배제하고, 식약처(MFDS) · 심평원(HIRA) · 통계청(KCD-8) 및 미국 NIH NLM RxNorm(비독점) · FDA openFDA 정식 REST API만으로 구축한 의약품 통합 검색 · 조제/DUR 검수 · 제약 시장 인텔리전스 플랫폼입니다.

## 1. 현재 구현 현황 및 아키텍처 (에이전트 온보딩 요약)

- **Database (PostgreSQL 18):** 4-Schema 총 **78개 오브젝트** — `ops`(2) → `src`(32) → `core`(8) → `gold`(36, 마트 5 + 뷰 31) / 물리 테이블 42종. `yak_api` 읽기 전용 Role 격리, 식약처 주의 첨가제 8종(`caution_additive_codes`) 마트 사전 집계 및 2단계 `CONCURRENTLY` 무중단 갱신.
- **Backend (FastAPI · Python 3.14 · SQLAlchemy Core · psycopg 3 · Redis):** 총 **46개 엔드포인트**(시스템 2 + `/api/v1/*` 44). 다중 코드·바코드·GS1-128 일괄 리졸버(`/drugs/resolve-codes`), 반알 분할·산제 분쇄 임상 시그널(`dispense_signal`), 안심 대체조제·주의 첨가제·제조소(CMO) 필터, 성분 단위 약가·CMO 스펙트럼(`/market-spectrum`), 독점권 만료 타임라인(`/exclusivity`), 허가·약가·특허 변동 현황(`/updates/*` 5종), 사업자등록번호 기준 제약사·CMO 포트폴리오 리포트(`/companies/*` 3종) 및 Redis `yak:cache:ver` O(1) 세대 캐시 무효화.
- **Frontend (React 19 · TypeScript · Vite 8 · Tailwind CSS v4 · TanStack Query · Zustand):**
  - **조제 · 복약지도 워크플로우 (Phase 1):** `/dur` · `/compare` 단일 통합 검색창(`UnifiedDrugSearchBar`: 약품·성분·코드 자동완성 + 청구프로그램/EMR 다중 줄 붙여넣기 + 핸드 바코드 스캐너 + 카메라/사진 실시간 바코드 스캔), 최근 DUR 점검 내역(`useDurHistoryStore`) 및 1클릭 되돌리기(Undo), 경구제 반알 분할 vs 산제(가루약) 분쇄 분리 신호등(`DispenseSignalBadges`), 원클릭 안심 대체조제 후보 필터, 식약처 주의 첨가제 8종 레이더 및 제외 필터(원문 미기재 품목 안전 격리).
  - **시장 · 업계 인텔리전스 (Phase 2):** 동일 주성분·함량(`ingr_code`) 급여 약가 분포 바 & 클릭형 실제 제조소(CMO) 클러스터 맵(`MarketSpectrumCard`), 특허·PMS·자료보호 독점권 D-Day 타임라인(`ExclusivityTimelineBox`), 허가·약가 변동 현황 보드(`/updates` — 인허가 변동 · 허가사항 변경 타임라인 · 약가 고시 · 특허/독점 만료), 제약사·CMO 포트폴리오 및 규제 리포트(`/companies`, `/companies/:identifier`) 및 상세·검색·비교 전 화면 업체명 직결 링크.
  - **상세 7탭 · 안전 센터 · 이미지 정책:** 허가사항 · 복약/식별 · 성분/FDA(약전 표준 단위 `mg` 기호화) · DUR/금기(조건부 비고 `remark` · 용량 단위 `mg` 기호화 · 허가원문 금기/상호작용 참고) · 급여/포장(단일 고시 압축 · 구코드 전환 · 포장 환산 약가 · 바코드 복사) · 상병코드(계층형 세부코드) · 규제/특허/수급(3장 압축 카드) + 안전 알림 4탭(`/recalls` 외) + Nginx `/mfds-img/` 캐시 프록시 기반 1.8:1 스마트 피팅 및 404 깜빡임 방지 제형 타일(`DrugThumb`) + 라우트 에러 경계(`RouteErrorBoundary`).

## 2. 디렉터리 구조

```text
yak/
├── sql/                # 00_init_schemas ~ 07_api_role DDL (04c 수급/DUR정량/행정처분, 06 gold 서빙)
├── src/yak/etl/        # 식약처·심평원·해외 API 수집, 텍스트 파싱, KCD-8 매핑, sync 오케스트레이터
├── src/yak/api/        # FastAPI 라우터(/api/v1/* 44개), 도메인 서비스(dispense/additive/manuf/updates/companies)
├── frontend/           # React 19 SPA (schema.d.ts 자동 생성, /dur · /compare · /updates · /companies 등)
├── tests/              # pytest 회귀 테스트 (실DB 연동 포함)
├── scripts/            # sync_docs.py (실DB·OpenAPI 기반 문서 6종 자동 동기화)
└── docs/               # 상세 설계 문서 (api_spec, table_structure_guide, schema_spec, refresh_plan)
```

## 3. 빠른 실행 및 표준 검증 명령

```bash
# 컨테이너 기동 및 재빌드 (Postgres · Redis · FastAPI · Nginx :8080)
docker compose -f compose.yaml up -d --build

# 데이터 동기화 및 마트 갱신
uv run yak status
uv run yak sync daily          # 일간 증분
uv run yak sync weekly         # 주간 증분 (List-Diff · DUR · 특허 · 묶음 · 행정처분 등)
uv run yak refresh             # gold 마트 2단계 CONCURRENTLY 갱신 + Redis 캐시 무효화

# 코드·API·프론트·문서 표준 검증
uv run ruff check src/ tests/
uv run pytest -W error -q
(cd frontend && npm run lint && npx tsc -b --noEmit && npm run build)
uv run python scripts/sync_docs.py
```

## 4. 상세 설계 문서 (문서 6종 체계)

- [`README.md`](README.md) — 프로젝트 개요, 현재 구현 상태(Phase 1 · Phase 2), 디렉터리 구조, 표준 실행·검증 가이드
- [`docs/api_spec.md`](docs/api_spec.md) — 백엔드 46개 엔드포인트 전체 계약 및 도메인 응답 규약
- [`docs/table_structure_guide.md`](docs/table_structure_guide.md) — 4계층 78개 DB 오브젝트 설계 원칙 및 `pg_depend` 의존성 매트릭스
- [`docs/schema_spec.md`](docs/schema_spec.md) — PostgreSQL 18 실DB 카탈로그 자동 추출 전체 컬럼·제약·인덱스·건수 명세서
- [`docs/refresh_plan.md`](docs/refresh_plan.md) — 무인 정기 배치 스케줄, 4중 무결성 가드, 최근 배치 성공 스냅샷
- [`frontend/README.md`](frontend/README.md) — React 19 프론트엔드 라우트 구성, 조제·인텔리전스 핵심 컴포넌트, OpenAPI 타입 동기화 가이드
