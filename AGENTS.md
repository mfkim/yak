# AGENTS.md — yak 프로젝트 에이전트 작업 가이드 & 로드맵

이 문서는 새로운 AI 에이전트나 개발자가 `yak` 저장소를 열었을 때 **현재 진행 상황, 절대 지켜야 할 아키텍처 불변 규칙, 표준 검증 절차, 다음 작업 로드맵**을 즉시 파악할 수 있도록 정리한 진입점입니다.

---

## 1. 프로젝트 개요 & 필독 문서 지도

`yak`은 **수동 CSV·웹 크롤링·독점 라이선스 없이** 식약처(MFDS) · 심평원(HIRA) · 통계청(KCD-8) · 미국 NIH NLM RxNorm(비독점) · FDA openFDA **정식 REST API만**으로 구축한 의약품 통합 검색 · 조제/DUR 검수 · 제약 시장 인텔리전스 플랫폼입니다.

작업 영역에 따라 아래 문서를 먼저 확인하세요(6종 문서는 `scripts/sync_docs.py`로 실DB/OpenAPI와 자동 동기화됩니다):

| 작업 영역 | 먼저 읽을 문서 |
| --- | --- |
| 전체 구조 · 기능 현황 · 실행/검증 명령 | [`README.md`](README.md) |
| 백엔드 API 계약 · 에러(RFC 9457) · 캐시/Rate Limit | [`docs/api_spec.md`](docs/api_spec.md) |
| 4-Schema 설계 · 조인 키 허브 · 마트/인덱스 · `pg_depend` | [`docs/table_structure_guide.md`](docs/table_structure_guide.md) |
| PostgreSQL 18 실DB 전체 컬럼 · 제약 · 보조 인덱스 | [`docs/schema_spec.md`](docs/schema_spec.md) |
| 정기 배치 · 4중 무결성 가드 · Advisory Lock · 런북 | [`docs/refresh_plan.md`](docs/refresh_plan.md) |
| 프론트엔드 라우트 · 폴더 구조 · 상태 관리 · 타입 생성 | [`frontend/README.md`](frontend/README.md) |

---

## 2. 현재 진행 현황 (As-Is)

| 단계 | 상태 | 핵심 구현 내용 |
| --- | :---: | --- |
| **기반 구축** | 완료 | 4-Schema(`ops`/`src`/`core`/`gold`, 78개 오브젝트), 공공 API ETL(Hash-Diff Upsert · Soft Delete · SCD2 · WAP 가드), FastAPI + Redis + Nginx + React 19 SPA, Docker Compose 4컨테이너 |
| **Phase 1 (조제 · 복약지도)** | 완료 | 단일 통합 입력창(`UnifiedDrugSearchBar` · EMR 다중 붙여넣기 · 핸드/카메라 바코드), `POST /drugs/resolve-codes`(EDI/KD/GS1-128), 반알 분할 vs 산제 분쇄 분리 신호등(`dispense_signal`), 원클릭 안심 대체조제(`safe_subst_only`) & 주의 첨가제 8종 레이더, 최근 DUR 이력/Undo |
| **Phase 2 (시장 · 제약/RA)** | 완료 | 성분 약가 분포 & 실제 제조소(CMO) 클러스터(`/market-spectrum`), 독점권 만료 D-Day(`/exclusivity`), 허가·약가·특허 변동 보드(`/updates`), 사업자등록번호 통합 제약사·CMO 포트폴리오 리포트(`/companies`, `/companies/:identifier`) |
| **Hardening** | 완료 | `sync_docs.py` 마커 기반 무손실 동기화, PostgreSQL Advisory Lock(`pipeline_lock`), Phase 2 쿼리용 `mv_drug_master` 컬럼 승격(`entp_no`, `biz_reg_no`, `data_protect_*`) 및 인덱스 5종, Nginx CSP & 이미지/PDF 프록시 Rate Limit |
| **Track A (실무 워치리스트 · CSV · 통보)** | 완료 | 비로그인 Local-First 관심 목록(`useWatchlistStore` · `yak-watchlist-v1`, 품목 300/성분 50/제약사 50, JSON 백업/복원), `/updates`·`/recalls` `[★ 내 관심만]` 서버 필터(`POST /api/v1/watchlist/updates`, `/safety`), Excel BOM CSV 내보내기(`lib/csv.ts`), 대체조제 사후통보 문구 복사(`lib/substNotice.ts`), 관심 목록 ↔ DUR/비교 양방향 빠른 연동(`WatchlistDrawer` · `WatchlistQuickPicker`) |
| **Track B1 (정확성 · 신뢰 기반)** | 완료 | 실DB 35,171품목 전수 감사 기반 `dispense_logic`(경구/비경구·현탁액/산제 오분류 174건 → 0건) 및 `additive_radar`/`06_gold_serving.sql` 1:1 보완(`솔비톨`·`파라하이드록시벤조에이트`·`타르섹소`), `/api/v1/meta/filters` 6종 기준일·푸터/상세 노출, 비급여 `ingr_code` 미등재 빈 상태 정확화, `scripts/run_batch.sh`·`deploy/systemd/`·`cron.example`·`ALERT_WEBHOOK_URL` 실패/WAP 알림 훅 |
| **Track B2 (화면 다이어트 · 편리함)** | 완료 | `TopHeader` 데스크톱 중복 그리드 제거(`lg:hidden`), `DrugDetailHero` 핵심/보조 태그 분리 + 복약·실무 핵심 요약 1클릭 복사(`lib/drugSummaryCopy.ts`), 검색창 `연관` 칩 경량화 + `/`·`Ctrl/Cmd+K` 전역 단축키 + 최근 본 약/검색어(`useRecentStore`), 상세 `?tab=` URL 동기화, 홈 허가·약가·특허 변동 요약 & 최근/관심 스트립, A4 `@media print` 개선 |
| **Track B3 (검색 유입 · SEO · 공유)** | 완료 | 클라이언트 동적 메타(`usePageMeta` + `AppShell`), 경량 서버 HTML 메타/OG/Twitter/JSON-LD(`Drug`·`Organization`·`WebSite`) 주입(`routers/seo.py` · Nginx `X-Original-URI` · 미존재 품목 404/`noindex` · 장애 시 `/index.html` 폴백), `/robots.txt` · 분할 `/sitemap.xml`(`static` · `companies` · `drugs-{page}`) |

---

## 3. 향후 로드맵 & 계획 관리 (To-Be)

> **계획 동기화 원칙:** 중요한 설계/작업 계획(Plan)은 로컬 에이전트 대화에만 남기지 말고, [`docs/roadmap_plan.md`](docs/roadmap_plan.md)와 이 섹션에 기록해 Git으로 동기화합니다.

### 확정 마스터 플랜 (`docs/roadmap_plan.md`)
실무자(약사·병원·제약/RA) 1순위 기준으로 **덜어내기 + 정확성 + 편리함 + 유입/재방문**을 순차 고도화합니다:

1. **Track B1 — 의약품 데이터 정확성 · 신뢰 기반 (완료)**
   - 원천별 6종 데이터 기준일 노출, 비급여/일반약 `ingr_code` 미등재 빈 상태 정확화, `dispense_logic`/`additive_radar` 실DB 전수 감사 & 회귀 테스트 보강, `core.drug_sections` 무태그 회귀 검증, 무인 정기 배치 + 실패/WAP 알림 훅 완료.
2. **Track B2 — 화면 다이어트(덜어내기) & 실무 편리함 극대화 (완료)**
   - `TopHeader` 중복 메뉴 제거, `DrugDetailHero` 배지/액션 다이어트, 검색창 `mode=smart` 마찰 완화, 최근 본 약/검색어(`useRecentStore`), `/`·`Ctrl/Cmd+K` 단축키, 상세 `?tab=` URL 동기화, 홈 실무 진입점 정비, 복약요약 복사·A4 인쇄 개선 완료.
3. **Track B3 — 검색 유입(SEO) · 링크 공유 기반 구축 (완료)**
   - 라우트별 동적 `<title>`/`description`(`usePageMeta`), 크롤러·메신저(카카오톡·슬랙·네이버·구글)용 경량 서버 HTML 메타/OG/JSON-LD(`Drug`·`Organization`·`WebSite`) 주입, `/robots.txt` · 분할 `/sitemap.xml` 완료.
4. **Track B4 — 재방문 · 락인(Retention) 고도화 (설계 확정 · [`docs/track_b4_design.md`](docs/track_b4_design.md))**
   - **B4-1 (우선):** `core.ingr_monograph_summaries` 상위 200~300 다빈도 성분 Gemini Structured JSON 국문 임상약리 요약 파이프라인(5중 환각 차단 가드 + `row_hash` 멱등성 + `FdaKoreanSummaryCard` UI).
   - **B4-2 (후속):** 선택적 이메일 매직링크 로그인 · `WatchlistSnapshotV1` 클라우드 동기화 · 일간/주간 이메일·Webhook 변동 알림 (**주의:** 기존 `yak_api` read-only `gold` Role과 완전 분리된 `app` 스키마/`yak_app_rw` Role 사용).
   - (`pgvector` 확장 활성화 상태 — 추후 시맨틱 검색 고도화 확장 포인트 유지)

---

## 4. 아키텍처 불변 규칙 (절대 위반 금지)

1. **100% 정식 공공 REST API 원칙**
   - 웹 크롤링, 수동 CSV 업로드 의존, 독점 라이선스 API(예: RxNorm 독점 엔드포인트) 도입을 금지합니다.
2. **4-Schema 격리 & `yak_api` 읽기 전용**
   - FastAPI 리포지토리(`src/yak/api/repositories/`)는 **`gold` 스키마 `SELECT`만** 수행합니다(`ops`/`src`/`core` 직접 쿼리 금지).
   - `yak_api` 계정은 `default_transaction_read_only = on`, `statement_timeout = '10s'`가 강제됩니다.
   - `sql/06_gold_serving.sql` 수정 시 반드시 `uv run yak init-db`로 뷰·마트·`yak_api` 권한을 함께 반영하고 Redis 캐시 버전을 무효화합니다.
3. **마트 2단계 무중단 갱신 & Advisory Lock**
   - `gold` 마트 갱신 순서는 **Step 1**(`mv_drug_master`, `mv_drug_dur_combo`, `mv_drug_code_packages`) → **Step 2**(`mv_dur_ingr_drugs`, `mv_drug_flags`)를 유지합니다.
   - 모든 배치·갱신 경로는 `yak.ops.pipeline_lock()` 하에서 실행하며, 완료 시 Redis `yak:cache:ver`를 `INCR`합니다.
4. **대용량 자기조인 뷰 보호**
   - `gold.v_drug_alternatives`, `gold.v_drug_dur_combo_drugs` 조회 시 반드시 `WHERE source_item_seq = :item_seq`와 `LIMIT` 조건을 강제합니다.
5. **백엔드–프론트엔드 정적 타입 계약**
   - `frontend/src/api/schema.d.ts`는 **수동 편집하지 않습니다.** API 스키마 변경 시 로컬 API 기동 상태에서 `cd frontend && npm run gen:api`로 재생성합니다.
6. **프록시 경유 & 보안 헤더**
   - 프론트엔드에서 식약처 이미지/PDF 외부 URL을 직접 호출하지 않고 반드시 Nginx/Vite 프록시(`/mfds-img/`, `/mfds-pdf/view/`, `/mfds-pdf/download/`)를 경유합니다.
7. **프론트엔드 상태 분리**
   - 서버 데이터 = TanStack Query v5(`frontend/src/api/queryKeys.ts`), 브라우저 영속 상태(비교함/DUR함/워치리스트/최근 이력/테마) = Zustand(`frontend/src/stores/`).
8. **문서 자동 동기화 마커 보존**
   - `<!-- SYNC:*:START -->` ~ `<!-- SYNC:*:END -->` 블록은 `scripts/sync_docs.py`가 덮어쓰는 자동 영역입니다. 수동 서술은 반드시 마커 밖에 작성하고, `sync_docs.py` 실행 후 `git diff`로 의도치 않은 손실이 없는지 확인합니다.

---

## 5. 로컬 개발 · Docker 실행 주의사항

- **컨테이너 구성 (`compose.yaml`):** `yak-postgres`(5432), `yak-redis`(6379), `yak-api`(8000 내부), `yak-nginx`(8080 외부).
- **운영 모드 vs 개발 모드:**
  - `docker compose -f compose.yaml up -d --build`로 기동된 경우 `yak-api`와 `yak-nginx`는 이미지에 구워진 코드를 실행합니다(소스 변경 후 `docker compose -f compose.yaml up -d --build api nginx` 재빌드 필요).
  - 개발 핫리로드가 필요하면 `compose.override.yaml`이 자동 병합되는 `docker compose up -d`로 백엔드 `--reload`를 사용하고, 프론트엔드는 `cd frontend && npm run dev`(:5173)를 사용합니다.
- **프론트엔드 도구 체인:** 호스트 PATH에 `node`/`npm`이 없는 환경에서는 `docker compose -f compose.yaml build nginx`로 `tsc -b && vite build`를 검증하거나, Node 22 컨테이너(`docker run --rm -v "$PWD/frontend:/app" -w /app node:22-alpine ...`)를 활용할 수 있습니다.

---

## 6. 작업 완료 전 필수 검증 체크리스트 (Definition of Done)

변경 범위에 해당하는 모든 검증을 통과한 뒤 커밋합니다:

```bash
# 1. 백엔드 정적 검사 및 전체 회귀 테스트 (경고를 에러로 승격, 실DB 연동 포함)
uv run ruff check src/ tests/ scripts/
uv run pytest -W error -q

# 2. DB DDL(sql/*) 변경 시: 스키마/뷰/권한 반영 + Redis 캐시 무효화
uv run yak init-db
uv run yak refresh --quiet   # 또는 캐시 버전 무효화 확인

# 3. API 스키마 변경 시: 프론트엔드 OpenAPI 타입 재생성 (API :8080 기동 상태)
(cd frontend && npm run gen:api)

# 4. 프론트엔드 린트(Oxlint 0 warnings) · 타입체크 · 프로덕션 빌드
(cd frontend && npm run lint && npx tsc -b --noEmit && npm run build)

# 5. DB/API/테스트 수 변경 시: 문서 6종 자동 동기화 및 diff 검수
uv run python scripts/sync_docs.py
git diff --stat
```

### 커밋 컨벤션
- Conventional Commits 스타일을 따릅니다: `feat(<scope>): ...`, `fix(<scope>): ...`, `docs: ...`, `refactor(<scope>): ...`, `style(<scope>): ...`, `merge: ...`
- 기능 단위 작업은 feature 브랜치에서 구현·검증 후 `main`에 병합하고, 단순 문서 보정 등은 `main` 직접 커밋 가능합니다.
