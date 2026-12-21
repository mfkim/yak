# yak 서비스 고도화 마스터 플랜 (Roadmap Plan)

> **확정일:** 2026-12-21
> **핵심 타깃:** 약사 · 병원 · 제약/RA 실무자 1순위 (일반 복용자는 네이버/구글 검색 및 의약품 상세·식별 화면으로 자연 유입)
> **운영 원칙:** 기능을 무작정 늘리지 않고 **덜어낼 건 과감히 덜어내고**, **정확성 검증(B1) → 화면 다이어트·편리함(B2) → 검색 유입·공유(B3) → 재방문·락인(B4)** 순서로 트랙별 완결·검증 후 `main`에 병합합니다.

---

## 진행 현황 요약

| 트랙 | 목표 | 상태 |
| --- | --- | :---: |
| **Track B1** | 의약품 데이터 정확성 · 신뢰 기반 (기준일 · 임상판정 감사 · 파서 정제 · 무인배치/알림) | 완료 |
| **Track B2** | 화면 다이어트(덜어내기) & 실무 편리함 (헤더/히어로 정리 · `/` 단축키 · 최근 본 약 · `?tab=` URL) | 완료 |
| **Track B3** | 검색 유입(SEO) · 링크 공유 기반 (동적 타이틀 · 서버 메타/OG/JSON-LD 주입 · `robots.txt` · `sitemap.xml`) | 완료 |
| **Track B4** | 재방문 · 락인 고도화 (FDA 모노그래프 국문 임상약리 요약 · 선택적 로그인/워치리스트 동기화/변동 알림) | 다음 예정 |

---

## Track B1. 의약품 데이터 정확성 · 신뢰 기반

### 목표
- 실무자가 화면의 약가·허가·회수·DUR 정보가 **언제 기준의 데이터인지** 즉시 확인하고 신뢰할 수 있게 함.
- 반알 분할/산제 분쇄 판정, 주의 첨가제 8종, 원문 파싱의 **오탐·미탐·잔여 태그를 실DB 전수 샘플로 검증·보완**.
- 정기 배치를 무인 실행 + 실패/WAP 위반 알림 체계로 운영 가능하게 준비.

### 작업 항목
- [x] **데이터 기준일(Freshness) 노출**: `/api/v1/meta/filters`에 6종 원천 기준일(`latest_permit_date`, `latest_change_date`, `latest_price_apply_date`, `latest_recall_date`, `latest_shortage_date`, `latest_safety_letter_date`)을 추가하고 푸터·품목 상세 히어로(최근 변경일)에 간결히 노출
- [x] **비급여·일반약 빈 상태 안내 정확화**: 심평원 `ingr_code` 미등재 품목의 대체 의약품 영역에 정확한 사유 안내 추가
- [x] **임상 판정 엔진 정밀 감사 (`dispense_logic.py`)**: 실DB 35,171품목 전수 감사로 경구 정제 101건 비경구 오분류(`도네페질정`·`반젤리스정` 등) 및 현탁액·산제·경구젤리 73건 일반정제 오분류를 0건으로 교정, 회귀 테스트 추가
- [x] **주의 첨가제 레이더 감사 (`additive_radar.py` · `06_gold_serving.sql`)**: 실DB 8,355개 고유 첨가제 전수 감사로 `솔비톨`·`파라하이드록시벤조에이트`·`타르섹소` 등 누락 보완 및 Python↔SQL 1:1 일치 회귀 테스트 추가
- [x] **원문 파서 잔여 HTML/엔티티 검증**: `core.drug_sections` 전수 감사 결과 잔여 HTML/엔티티 0건 확인(기존 4건은 `<LLN`/`<ULN` 임상 부등호) 및 회귀 테스트 추가
- [x] **무인 정기 배치 & 실패 알림 훅**: `scripts/run_batch.sh`, `deploy/systemd/`, `deploy/cron.example`, `ops.send_ops_alert` (`ALERT_WEBHOOK_URL`, Slack/Discord/JSON Fail-Open) 구현 및 `docs/refresh_plan.md` 반영

### 완료 기준 (DoD)
- `uv run ruff check src/ tests/ scripts/` 및 `uv run pytest -W error -q` 전원 통과 (신규 임상·파서·알림 회귀 테스트 포함)
- `core.drug_sections` 잔여 HTML/엔티티 0건
- 프론트엔드 프로덕션 빌드 및 주요 화면 기준일·안내 문구 정상 노출 확인

---

## Track B2. 화면 다이어트(덜어내기) & 실무 편리함 극대화

### 덜어낼 것 (Cut / Simplify)
- [x] **`TopHeader` 중복 메뉴 제거**: 데스크톱(`lg+`)에서 7개 링크와 중복되던 우측 9점 그리드 메뉴를 모바일/태블릿 전용(`lg:hidden`)으로 제한
- [x] **`DrugDetailHero` 시각 다이어트**: 상단 배지 줄을 핵심 구분+중대 경고만 남기고 보조 분류(`대조약`·`생동인정`·`안전상비약`·`희귀의약품`·`안전성서한`)를 차분한 메타 행으로 분리
- [x] **검색창 `mode=smart` 마찰 완화**: 부피 큰 스위치 대신 가벼운 `연관` 컴팩트 칩으로 단순화

### 채워넣을 것 (Build / Polish)
- [x] **최근 본 의약품 & 최근 검색어 (`useRecentStore` · `yak-recent-v1`)**: 빈 검색창 포커스 즉시 1클릭 재진입 드롭다운 + 홈 화면 조건부 빠른 스트립(기록 없을 시 미노출)
- [x] **전역 키보드 단축키 (`/` · `Ctrl/Cmd+K`)**: PC 실무 환경에서 마우스 없이 즉시 검색 포커스 및 `/` 힌트 표시
- [x] **품목 상세 탭 URL 동기화 (`?tab=dur` 등)**: 특정 탭 공유 및 브라우저 뒤로가기 복원
- [x] **홈 화면 실무 진입점 정비**: 최근 30일 허가·변경, 최신 약가 고시, 3년 내 독점 만료 요약 카드(`/updates`·`/companies` 직결) 추가
- [x] **복약 핵심 요약 1클릭 복사 (`lib/drugSummaryCopy.ts`) & `@media print` A4 인쇄(다크모드 격리 · `FloatingTrayBar` 숨김 · 페이지 잘림 방지) 개선**

---

## Track B3. 검색 유입(SEO) · 링크 공유 기반 구축

- [x] **클라이언트 동적 메타 (`usePageMeta` · `AppShell` · 상세/검색 페이지)**: 모든 라우트별 고유 `<title>` · `<meta name="description">` · `og:*` · `canonical` 동적 반영
- [x] **경량 서버 메타/OG/JSON-LD 주입 (`routers/seo.py` · `seo_service.py` · Nginx `/_seo/render`)**: SSR 이관 없이 `/`, `/drugs/:itemSeq`, `/companies/:identifier`, `/updates`, `/recalls` 등 진입 시 실DB 기반 `<title>`, `description`, `og:*`, `canonical`, `schema.org/Drug`·`Organization`·`WebSite` JSON-LD 동적 주입 + 미존재 품목/제약사 HTTP 404(`noindex`) 및 백엔드 장애 시 `/index.html` 자동 폴백
- [x] **검색엔진 색인 엔드포인트**: `/robots.txt`, `/sitemap.xml` 인덱스, `/sitemap-static.xml`, `/sitemap-companies.xml`, 5,000품목 단위 분할 `/sitemap-drugs-{page}.xml` (Redis 캐싱 · gzip 압축)
- [x] **공유 URL 통일**: `/drugs/:seq?tab=...`, `/dur?items=...`, `/compare?items=...` 및 메신저(카카오톡·슬랙·네이버·구글) 프록시 이미지(`/mfds-img/...`) 미리보기 대응

---

## Track B4. 재방문 · 락인(Retention) 고도화

> **상세 설계서:** [`docs/track_b4_design.md`](track_b4_design.md) (B4-1 먼저 → B4-2 순차 진행 확정)

- [ ] **B4-1 · FDA 모노그래프 국문 임상약리 요약 (`core.ingr_monograph_summaries`):** 매핑된 26,272개 활성 품목(1,216개 연동 모노그래프) 중 다빈도 상위 200~300성분(활성 품목 79.6~86.9% 커버)부터 Gemini API Structured JSON 배치 생성 + 5중 환각 차단 가드 + `row_hash` 멱등성 + `FdaKoreanSummaryCard` 구조화 UI 구현
- [ ] **B4-2 · 선택적 이메일 매직링크 로그인 · 워치리스트 동기화 · 변동 알림:** 비로그인 즉시 사용 원칙을 100% 유지하면서, `yak_api`(read-only `gold`)와 완전 분리된 `app` 스키마/`yak_app_rw` Role 기반으로 비밀번호 없는 이메일 매직링크 로그인, `yak-watchlist-v1` 합집합 자동 동기화, 일간/주간 이메일·Webhook(Slack/Discord) 다이제스트 알림 제공
