# yak — 정식 공공 API 기반 의약품 통합 정보 플랫폼

> **최종 동기화:** 2026-12-18 22:28:51 KST · 정상 유통 **35,193품목** (전체 허가 42,684품목) · **DB 78개 오브젝트** · **API 35개** · **백엔드 회귀 테스트 70건**

수동 CSV 업로드·웹 크롤링·제3자 독점 라이선스를 배제하고, 식약처(MFDS) · 심평원(HIRA) · 통계청(KCD-8) 및 미국 NIH NLM RxNorm(비독점) · FDA openFDA 정식 REST API만으로 구축한 의약품 통합 데이터·검색·임상 점검 플랫폼입니다.

## 1. 현재 구현 현황 및 아키텍처 (에이전트 온보딩 요약)

- **Database (PostgreSQL 18):** 4-Schema 총 **78개 오브젝트** — `ops`(2) → `src`(32) → `core`(8) → `gold`(36, 마트 5 + 뷰 31) / 물리 테이블 42종. `yak_api` 읽기 전용 Role 격리 및 2단계 `CONCURRENTLY` 무중단 갱신.
- **Backend (FastAPI · Python 3.14 · SQLAlchemy Core · psycopg 3 · Redis):** 총 **35개 엔드포인트**(시스템 2 + `/api/v1/*` 33). Redis `yak:cache:ver` O(1) 세대 캐시 무효화.
- **Frontend (React 19 · TypeScript · Vite 8 · Tailwind CSS v4 · TanStack Query):**
  - **상세 7탭 구조:** 허가사항(중복 배지 제거·신/간장애 헤더 배지·표 보존·공식 PDF) · 주성분/첨가제 · DUR/금기(8대 점검 매트릭스·병용금기 적용 조건 `remark` 노출·허가 원문 금기/상호작용 접이식 참고) · 급여/포장(단일 고시 1건 표 숨김·4칸 요약·구코드 전환·포장 환산 약가·바코드 1클릭 복사) · 상병코드(계층형 세부코드) · 복약/식별(e약은요 문장 불릿 분절·연속 중복 정제·이상반응 토글) · 특수/회수/특허/FDA 모노그래프 + 하단 대체약/위수탁 묶음.
  - **안전·수급 센터 4탭:** 회수·판매중지 · 공급부족 보고 · 행정처분 · 안전성 서한.
  - **이미지 표시 정책:** Nginx `/mfds-img/` 캐시 프록시 + **단일 대표 이미지 1.8:1 와이드 스마트 피팅**(상하 여백 제거, 확대 모달 `contain`) + 사진 미등록 품목 **단일 무채색 슬레이트 제형 아이콘 타일**.
- **다음 개발 예정 (Phase 1):** 실무 워크플로우 기능 4종 착수 예정.

## 2. 디렉터리 구조

```text
yak/
├── sql/                # 00_init_schemas ~ 07_api_role DDL (04c 수급/DUR정량/행정처분, 06 gold 서빙)
├── src/yak/etl/        # 식약처·심평원·해외 API 수집, 텍스트 파싱, KCD-8 매핑, sync 오케스트레이터
├── src/yak/api/        # FastAPI 라우터(/api/v1/*), 서비스, 리포지토리, Pydantic 스키마
├── frontend/           # React SPA (src/api/schema.d.ts 자동 생성, src/features/*, src/pages/*)
├── tests/              # pytest 회귀 테스트 (실DB 연동 포함 70건)
├── scripts/            # sync_docs.py (실DB·OpenAPI 기반 문서 5종 자동 동기화)
└── docs/               # 4종 상세 설계 문서 (api_spec, table_structure_guide, schema_spec, refresh_plan)
```

## 3. 빠른 실행 및 표준 검증 명령

```bash
# 컨테이너 기동 및 재빌드 (Postgres · Redis · FastAPI · Nginx :8080)
docker compose -f compose.yaml up -d --build

# 데이터 동기화 및 마트 갱신
uv run yak status
uv run yak sync daily          # 일간 증분
uv run yak refresh             # gold 마트 2단계 CONCURRENTLY 갱신 + Redis 캐시 무효화

# 코드·API·프론트·문서 표준 검증
uv run ruff check src/ tests/
uv run pytest -W error -q
(cd frontend && npm run lint && npm run build)
uv run python scripts/sync_docs.py
```

## 4. 상세 설계 문서 (문서 5종 체계)

- [`README.md`](README.md) — 프로젝트 개요, 현재 구현 상태, 디렉터리 구조, 표준 실행·검증 가이드
- [`docs/api_spec.md`](docs/api_spec.md) — 백엔드 35개 엔드포인트 전체 계약 및 응답 규약
- [`docs/table_structure_guide.md`](docs/table_structure_guide.md) — 4계층 78개 DB 오브젝트 설계 원칙 및 `pg_depend` 의존성 매트릭스
- [`docs/schema_spec.md`](docs/schema_spec.md) — PostgreSQL 18 실DB 카탈로그 자동 추출 전체 컬럼·제약·인덱스·건수 명세서
- [`docs/refresh_plan.md`](docs/refresh_plan.md) — 무인 정기 배치 스케줄, 4중 무결성 가드, 최근 배치 성공 스냅샷
