# Track B4 상세 설계서 — FDA 국문 임상약리 요약 & 선택적 로그인·동기화·변동 알림

> **작성일:** 2026-12-21
> **진행 순서:** **B4-1 (FDA 국문 임상약리 요약)** → **B4-2 (이메일 매직링크 로그인 · 워치리스트 동기화 · 변동 알림)**
> **핵심 원칙:** 비로그인 즉시 사용성 100% 유지 · 기존 `yak_api` (`gold` 읽기 전용) 보안 경계 절대 보존 · AI 요약은 원문 근거·해시 멱등성·환각 차단 가드 필수 적용

---

## 1. Track B4-1 — FDA 모노그래프 국문 임상약리 요약

### 1.1 실DB 현황 및 커버리지 전략
2026-12-21 PostgreSQL 18 실DB 기준 `src.ext_ingr_monographs` 1,248건(활성 품목 연동 1,216건, 26,272개 활성 품목 매핑)의 파레토 분포는 다음과 같습니다:

| 생성 범위 (연동 활성 품목 수 상위순) | 요약 대상 성분 수 | 커버되는 국내 활성 품목 수 | FDA 연동 품목 대비 커버리지 |
| --- | ---: | ---: | ---: |
| **1차 목표 (Top 200)** | 200건 | **20,901품목** | **79.6%** |
| **2차 목표 (Top 300)** | 300건 | **22,839품목** | **86.9%** |
| 전체 확장 (All Linked) | 1,216건 | 26,272품목 | 100.0% |

→ 상위 200~300개 성분만 선제 생성해도 국내 다빈도 처방약의 80~87%에 즉시 국문 임상약리 요약이 노출됩니다.

### 1.2 데이터 저장 구조 (`core.ingr_monograph_summaries` 무변경 재사용)
기존 `sql/05_core_derived.sql`에 이미 구축된 테이블과 `gold.v_drug_monographs` 조인을 **DDL 변경 없이 그대로 사용**합니다.

- `monograph_key VARCHAR(255) PRIMARY KEY`
- `summary_kor JSONB NOT NULL` — 아래 `SummaryKorV1` 스키마 강제
- `model_name VARCHAR(64)` — 예: `gemini-2.5-flash`
- `row_hash VARCHAR(64)` — 원문 섹션 + 프롬프트 버전 SHA-256 (멱등성·증분 재생성 기준)

#### `summary_kor` JSONB 계약 (`SummaryKorV1`, Pydantic 엄격 검증)
```json
{
  "schema_version": 1,
  "one_liner": "HMG-CoA 환원효소 억제제(스타틴)로 고지혈증 및 심혈관 질환 위험 감소에 사용",
  "mechanism": "간에서 콜레스테롤 합성의 속도제한 효소인 HMG-CoA 환원효소를 경쟁적으로 억제하여 LDL 수용체 발현을 증가시킵니다.",
  "boxed_warning_kor": null,
  "dosing_key_points": [
    "초기 용량은 심혈관 위험도에 따라 1일 1회 10~20mg, 식사와 무관하게 투여",
    "최대 1일 80mg까지 증량 가능하며 투여 2~4주 후 지질 수치 재평가"
  ],
  "organ_impairment": {
    "renal": "신장애 환자에서 별도 용량 조절 불필요(신배설 비율 극히 낮음)",
    "hepatic": "활동성 간질환 또는 원인 불명의 지속적 아미노전이효소 상승 시 투여 금기"
  },
  "special_populations": {
    "pregnancy": "임부 투여 중단 권고(태아 콜레스테롤 합성 저해 가능성)",
    "lactation": "모유 이행 가능성으로 수유 중 투여 비권장",
    "pediatric": "10세 이상 이형접합 가족성 고콜레스테롤혈증 소아에 허가",
    "geriatric": "고령(65세 이상)은 근육병증 위험 인자이므로 모니터링 필요"
  },
  "major_interactions": [
    "강력한 CYP3A4 억제제(클라리스로마이신·이트라코나졸 등): 혈중 농도 상승 및 횡문근융해증 위험 증가",
    "사이클로스포린·티프라나비르/리토나비르: 병용 피함"
  ],
  "common_adverse_reactions": [
    "근육통·관절통·근육병증(드물게 횡문근융해증)",
    "간효소(AST/ALT) 상승, 설사, 비인두염"
  ],
  "clinical_pearls": [
    "원인 불명의 근육통·압통·무력감이나 암갈색 소변 발생 시 즉시 진료 안내",
    "다량의 자몽주스(1일 1.2L 초과) 섭취 회피 안내"
  ],
  "source_sections_used": [
    "indications_and_usage",
    "dosage_and_administration",
    "warnings_and_cautions",
    "drug_interactions",
    "use_in_specific_populations",
    "adverse_reactions",
    "mechanism_of_action"
  ],
  "source_fda_effective_date": "2026-08-15"
}
```

### 1.3 정확성 · 환각 차단 5중 가드
1. **원문 부재 필드 강제 `null` 검증:** 원문 `src.ext_ingr_monographs.boxed_warning`이 `NULL`이면 `boxed_warning_kor`는 반드시 `null`이어야 하며, 생성 시 자동 검증·폐기합니다. (`pregnancy`, `pediatric_use`, `geriatric_use`, `drug_interactions` 등도 동일 원칙 적용)
2. **Gemini Structured JSON Output (`response_schema`) + Pydantic 검증:** 자유 텍스트 생성을 금지하고, 스키마·배열 최대 길이·문자 수 상한을 코드 레벨에서 검증합니다.
3. **추론·창작 금지 프롬프트:** "제공된 FDA SPL 원문에 명시된 사실만 한국어 의약학 표준 용어로 요약하고, 원문에 없는 수치·용량·금기는 절대 추론하지 말고 `null`로 반환" 원칙 고정.
4. **`row_hash` 기반 멱등성 · 증분 갱신:** `(PROMPT_VERSION, canonical_name, fda_effective_date, 주요 원문 섹션 텍스트)`의 SHA-256 해시를 저장해, 동일 원문은 재호출하지 않고(비용 0원) FDA 라벨 개정 시에만 재생성합니다.
5. **UI 투명성 및 원문 대조 동선:** 국문 요약 카드 하단에 **생성 모델명 · 참조 FDA 시행일 · 근거 섹션 뱃지 · "FDA 원문 기반 AI 구조화 참고 요약(임상 결정 시 원문 확인 필수)"** 면책 고지를 표시하고, 바로 아래 영문 원문 19섹션 아코디언으로 원클릭 대조할 수 있게 합니다.

### 1.4 백엔드 파이프라인 & 프론트엔드 UI 범위
- **환경변수 (`.env.example`):** `GEMINI_API_KEY`, `GEMINI_MODEL` (기본 `gemini-2.5-flash`)
- **백엔드 모듈 (`src/yak/etl/summarize_monographs.py`):**
  - 추가 SDK 없이 기존 `httpx`로 Gemini REST `generateContent` 호출 (`responseMimeType: "application/json"`, `responseSchema`, `temperature: 0.1`, 지수 백오프 재시도 · 429 처리)
  - `ops.etl_run("ingr_monograph_summaries", schema_name="core", run_mode="incremental")` 감사 로그 자동 기록
  - CLI 추가: `uv run yak sync summarize-monographs --top 200 --workers 4 [--dry-run] [--force] [--only KEY1,KEY2]`
  - `gold.v_drug_monographs`는 일반 뷰(`VIEW`)이므로 `core.ingr_monograph_summaries` 적재 후 Redis `yak:cache:ver` 무효화만으로 API 응답에 즉시 반영! (마트 재빌드 불필요)
- **프론트엔드 UI (`frontend/src/features/drug-detail/FdaKoreanSummaryCard.tsx` · `IngredientsFdaTab.tsx`):**
  - 기존 `JSON.stringify` 임시 표시를 구조화 임상 요약 카드로 교체:
    - 1줄 임상 요약 + 작용기전
    - 블랙박스 경고 국문 요약(존재 시 최상단 로즈 강조)
    - 2열 임상 카드: **신장애 · 간장애** / **특수환자군(임부·수유·소아·노인)** / **주요 약물상호작용** / **이상반응** / **복약·조제 포인트**
    - 국문 요약이 존재하는 모노그래프의 영문 19섹션 원문 아코디언은 기본 접힘 상태로 제공해 화면 스크롤 다이어트!

---

## 2. Track B4-2 — 선택적 이메일 매직링크 로그인 · 워치리스트 동기화 · 변동 알림

### 2.1 보안 · 4-Schema 불변 규칙 격리 아키텍처
```mermaid
flowchart LR
    SPA["React 19 SPA<br/>(비로그인 localStorage 100% 유지<br/>선택적 로그인 시 자동 동기화)"] --> NGINX["Nginx :8080"]
    NGINX --> API["FastAPI"]
    API -->|yak_api (READ-ONLY)<br/>statement_timeout 10s| GOLD["PostgreSQL: gold 스키마<br/>(의약품 31개 뷰 · 5대 마트)"]
    API -->|yak_app_rw (APP ONLY)<br/>gold/src/core/ops 접근 전면 차단| APP["PostgreSQL: app 스키마<br/>(users · tokens · sessions<br/>watchlists · alerts)"]
    BATCH["yak notify digest<br/>(일간/주간 무인 배치)"] --> GOLD
    BATCH --> APP
    BATCH --> CHANNEL["이메일(SMTP/Resend)<br/>Webhook(Slack/Discord)"]
```

- **절대 격리 원칙:**
  - `yak_api` 계정은 기존 그대로 `gold` 스키마 `SELECT` 전용(`default_transaction_read_only = on`)을 유지합니다.
  - 신규 `sql/08_app_auth_watchlist.sql`에서 5번째 스키마 `app`과 전용 Role `yak_app_rw`를 생성하며, `yak_app_rw`는 `app` 스키마 테이블만 CRUD 가능하고 `ops`/`src`/`core`/`gold` 접근 권한을 일절 부여하지 않습니다.
  - FastAPI에서 `APP_DB_PASSWORD`가 미설정된 환경(로컬 경량 실행 등)에서는 인증/동기화 기능을 graceful disable하고 기존 48개 읽기 전용 API가 100% 정상 동작합니다.

### 2.2 `app` 스키마 DDL 설계 (`sql/08_app_auth_watchlist.sql`)

| 테이블 | 핵심 컬럼 | 보안 · 운영 정책 |
| --- | --- | --- |
| `app.users` | `user_id UUID PK`, `email TEXT UNIQUE NOT NULL` (소문자 정규화), `display_name TEXT`, `tier VARCHAR(16) DEFAULT 'free'`, `is_active BOOLEAN DEFAULT TRUE`, `created_at`, `last_login_at` | 비밀번호 컬럼 없음 (Passwordless) |
| `app.magic_link_tokens` | `token_hash CHAR(64) PK`, `email TEXT NOT NULL`, `expires_at TIMESTAMPTZ NOT NULL`, `consumed_at TIMESTAMPTZ`, `request_ip INET`, `created_at` | 평문 토큰 DB 저장 금지(SHA-256 해시만 저장), 15분 만료, 1회성 소비(`consumed_at`) |
| `app.sessions` | `session_hash CHAR(64) PK`, `user_id UUID FK`, `expires_at TIMESTAMPTZ NOT NULL`, `revoked_at TIMESTAMPTZ`, `user_agent TEXT`, `created_at` | `HttpOnly; SameSite=Lax; Secure`(HTTPS) 쿠키, 30일 만료, 서버 즉시 폐기 가능 |
| `app.user_watchlists` | `user_id UUID PK FK`, `schema_version SMALLINT DEFAULT 1`, `snapshot JSONB NOT NULL`, `revision INTEGER DEFAULT 1`, `updated_at TIMESTAMPTZ` | 프론트 `WatchlistSnapshotV1`(`yak-watchlist-v1`)과 1:1 동일 JSONB 구조 |
| `app.alert_preferences` | `user_id UUID PK FK`, `enabled BOOLEAN DEFAULT FALSE`, `frequency VARCHAR(16) DEFAULT 'weekly'`, `email_enabled BOOLEAN DEFAULT TRUE`, `webhook_url TEXT`, `categories TEXT[]`, `last_sent_at TIMESTAMPTZ`, `updated_at` | `categories`: `recalls`, `shortages`, `admin_dispositions`, `safety_letters`, `permits`, `changes`, `pricing`, `exclusivity` |
| `app.alert_deliveries` | `delivery_id BIGSERIAL PK`, `user_id UUID FK`, `channel VARCHAR(16)`, `window_from TIMESTAMPTZ`, `window_to TIMESTAMPTZ`, `item_count INTEGER`, `status VARCHAR(16)`, `error_message TEXT`, `sent_at` | 중복 발송 차단 및 발송 이력 감사 로그 |

### 2.3 인증 · 동기화 API 계약 (`/api/v1/auth/*`, `/api/v1/me/*`)

| 메서드 | 경로 | 역할 | 보안 · UX 세부 |
| :---: | --- | --- | --- |
| `POST` | `/api/v1/auth/magic-link` | 이메일 매직링크 발송 요청 | 이메일/IP Rate Limit(분당 3회 · 시간당 10회), 계정 존재 여부 노출 없는 통일 응답, 개발 모드에서는 서버 로그에 링크 출력 옵션 |
| `GET` | `/api/v1/auth/verify` | 매직링크 검증 및 세션 쿠키 발급 | `token` 1회 검증·소비 후 `Set-Cookie: yak_session=...` 발급 및 `/` 리다이렉트 |
| `POST` | `/api/v1/auth/logout` | 현재 세션 서버 폐기 및 쿠키 삭제 | `app.sessions.revoked_at = NOW()` + `CSRF`/`Origin` 헤더 검증 |
| `GET` | `/api/v1/auth/me` | 로그인 상태 · 프로필 · 티어 상한 조회 | 비로그인 시 `200 { authenticated: false }` 반환(콘솔 401 노이즈 방지) |
| `GET` | `/api/v1/me/watchlist` | 서버 워치리스트 스냅샷 + `revision` 조회 | 로그인 필수(`401`) |
| `PUT` | `/api/v1/me/watchlist` | 로컬↔서버 워치리스트 동기화/병합 저장 | `mode: "merge" | "replace"`, `base_revision` 충돌 시 안전 합집합 병합 후 최신 `revision` 반환 |
| `GET` / `PUT` | `/api/v1/me/alerts` | 변동 알림 설정 조회·수정 | 빈도(`daily`/`weekly`), 이메일/Webhook 채널, 알림 카테고리 선택, Webhook 테스트 발송 버튼(`POST /api/v1/me/alerts/test`) |

### 2.4 Local-First 동기화 & 변동 알림 다이제스트 흐름
1. **비로그인 → 로그인 전환 시 무손실 병합:**
   - 사용자가 비로그인 상태에서 쌓아둔 `localStorage`(`yak-watchlist-v1`)가 로그인 직후 `PUT /api/v1/me/watchlist (mode="merge")`로 서버 스냅샷과 합집합 병합됩니다(중복 품목/성분/제약사 제거, 최신 `added_at` 보존, 티어 상한 적용).
   - 이후 `useWatchlistStore` 변경 시 800ms 디바운스로 백그라운드 자동 동기화되며, 오프라인·장애 시 로컬 상태가 그대로 유지됩니다.
2. **변동 알림 다이제스트 (`uv run yak notify digest --frequency daily|weekly`):**
   - `watchlist_service.py`의 기존 `gold` 필터링 로직(`query_watchlist_updates`, `query_watchlist_safety`)을 그대로 재사용해 코드 중복을 제거합니다.
   - 각 구독자의 `last_sent_at` 이후 신규 발생 건만 필터링하며, **변동 건수가 0건인 사용자에게는 발송하지 않아 알림 피로를 방지**합니다.
   - 발송 채널:
     - **이메일:** `SMTP_*` 또는 `RESEND_API_KEY` (선택형 어댑터, HTML + 플레인텍스트 템플릿, 각 품목 상세 `/drugs/:itemSeq` 딥링크 포함)
     - **Webhook:** Slack / Discord / 범용 JSON (기존 `ops.send_ops_alert` 포맷터 재사용)
   - `scripts/run_batch.sh daily` / `weekly` 완료 직후 자동 연계 실행.

---

## 3. 단계별 구현 마일스톤 & 완료 기준 (DoD)

### Milestone B4-1 (FDA 국문 임상약리 요약)
- [ ] `src/yak/etl/summarize_monographs.py`: Gemini Structured JSON 생성기 + 5중 환각 차단 가드 + `row_hash` 멱등성 + `ops.etl_run` 감사 로그
- [ ] `src/yak/cli.py`: `yak sync summarize-monographs` 서브커맨드 추가
- [ ] `frontend/src/features/drug-detail/FdaKoreanSummaryCard.tsx` + `IngredientsFdaTab.tsx` 구조화 국문 요약 카드 UI 및 원문 접힘 다이어트
- [ ] 단위·통합 회귀 테스트 (`tests/test_track_b4_monograph_summary.py`): 스키마 검증, 원문 부재 `boxed_warning` 강제 `null` 가드, `row_hash` 멱등성, API 응답 노출 검증
- [ ] 실제 상위 200~300개 다빈도 성분 배치 적재 및 품질 샘플 검수 (`GEMINI_API_KEY` 설정 시 실행)

### Milestone B4-2 (선택적 이메일 매직링크 로그인 · 워치리스트 동기화 · 변동 알림)
- [ ] `sql/08_app_auth_watchlist.sql` + `yak init-db` 연계 (`app` 스키마 · `yak_app_rw` 격리 권한 검증 테스트 포함)
- [ ] 백엔드 인증·세션·동기화·알림 API (`/api/v1/auth/*`, `/api/v1/me/*`) + CSRF/Origin 검증 + Rate Limit
- [ ] 이메일(SMTP/Resend) · Webhook 발송 어댑터 및 `uv run yak notify digest` CLI + `scripts/run_batch.sh` 연동
- [ ] 프론트엔드 로그인 모달(이메일 매직링크), 헤더/워치리스트 드로어 동기화 상태 표시, 알림 설정 UI(`WatchlistDrawer` 탭 또는 `/settings/alerts`), OpenAPI `schema.d.ts` 재생성
- [ ] 전체 검증 (`ruff`, `pytest -W error`, `oxlint`, `tsc`, `vite build`, `sync_docs.py`)
