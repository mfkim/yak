# yak 백엔드 API 명세서 (Backend · Frontend 공용 계약서)

> **최종 동기화:** 2026-12-14 14:02:31 KST · FastAPI `app.openapi()` 1:1 교차 검증 완료
> **기준 스택:** FastAPI (Python 3.14) · SQLAlchemy Core (psycopg 3) · PostgreSQL 18 (`yak_api` 읽기 전용) · Redis 8.2 (`allkeys-lru` Fail-Open) · Nginx 1.30
> **데이터 범위:** `gold` 스키마 22개 서빙 뷰 100% 매핑 — **총 30개 엔드포인트 (시스템 2 + `/api/v1/*` 28개)**
> **설계 원칙:** ORM 미사용(실행계획 직접 통제) · `SELECT *` 금지 · 탭 단위 지연 로딩 · RFC 9457 표준 에러 · O(1) 세대(`yak:cache:ver`) 캐시 무효화

---

## 1. 전체 서빙 아키텍처

```mermaid
flowchart LR
    FE["Frontend (React 19 · Vite 8) / Swagger / Client"]
    NGINX["Nginx 1.30 (:8080)<br/>Gzip · 보안 헤더 · Rate Limit<br/>X-Request-ID 발급"]
    API["FastAPI (Python 3.14 · Non-Root)<br/>Middleware → Router → Service → Repository"]
    REDIS["Redis 8.2 (256MB LRU)<br/>Fail-Open · yak:cache:ver 무효화"]
    PG["PostgreSQL 18 (yak_api)<br/>gold 스키마 21개 서빙 뷰<br/>READ-ONLY · timeout 10s"]

    FE --> NGINX --> API
    API -- "1차 조회 (0.5s timeout)" --> REDIS
    API -- "캐시 미스 / 폴백" --> PG
```

---

## 2. 공통 규격 (응답 · 페이지네이션 · 에러 · 추적)

### 2-1. 기본 URL 및 헤더

- **Base URL:** `/api/v1` (시스템 헬스체크 `/healthz`, `/readyz` 제외)
- **요청 추적:** Nginx가 발급한 `X-Request-ID`를 FastAPI 미들웨어가 수신·검증해 응답 헤더(`X-Request-ID`, `X-Process-Time-Ms`), 응답 `meta.request_id`, 구조화 액세스 로그에 동일하게 전파
- **캐시 확인:** 모든 성공 응답의 `meta.cached` 불린 필드 및 개발 환경 `X-Cache: HIT / MISS / BYPASS` 헤더 제공

### 2-2. 표준 성공 응답 봉투 (`ApiResponse` · `PaginatedResponse`)

```json
// 단건 응답 (ApiResponse[T])
{
  "data": { "item_seq": "200410090", "item_name": "리피토정10밀리그램(아토르바스타틴칼슘삼수화물)" },
  "meta": {
    "request_id": "ac1a640a9460476460710b4521a78e2b",
    "cached": true,
    "timestamp": "2026-12-13T13:30:00+09:00"
  }
}

// 목록 응답 (PaginatedResponse[T])
{
  "data": [],
  "pagination": {
    "page": 1,
    "size": 20,
    "total": 142,
    "total_pages": 8,
    "has_next": true,
    "has_prev": false
  },
  "meta": {
    "request_id": "ac1a640a9460476460710b4521a78e2b",
    "cached": false,
    "timestamp": "2026-12-13T13:30:00+09:00"
  }
}
```

### 2-3. 표준 에러 응답 (RFC 9457 Problem Details, `application/problem+json`)

```json
{
  "type": "https://yak.internal/errors/drug-not-found",
  "title": "의약품을 찾을 수 없습니다",
  "status": 404,
  "code": "DRUG_NOT_FOUND",
  "detail": "품목기준코드 '999999999'에 해당하는 의약품이 존재하지 않습니다.",
  "instance": "/api/v1/drugs/999999999",
  "request_id": "ac1a640a9460476460710b4521a78e2b",
  "errors": null
}
```

| HTTP | 에러 코드 (`code`) | 발생 조건 |
| --- | --- | --- |
| `400` | `INVALID_PARAMETER` | 도메인 파라미터 규칙 위반 (예: 비교 품목 수 2~5개 범위 초과) |
| `404` | `DRUG_NOT_FOUND` | 존재하지 않는 `item_seq` 또는 코드 역조회 미일치 |
| `404` | `RESOURCE_NOT_FOUND` | 존재하지 않는 하위 리소스 또는 잘못된 경로 |
| `422` | `VALIDATION_ERROR` | FastAPI/Pydantic 쿼리·경로·바디 타입 및 제약 검증 실패 (`errors` 배열 포함) |
| `429` | `RATE_LIMIT_EXCEEDED` | Nginx Rate Limit (`20r/s`, `burst=40`) 초과 |
| `500` | `INTERNAL_SERVER_ERROR` | 예기치 않은 서버 오류 (운영 환경에서 내부 스택 숨김) |
| `503` | `SERVICE_UNAVAILABLE` | PostgreSQL 연결 불가 등 일시적 장애 |

---

## 3. Redis 8.2 캐싱 및 O(1) 무효화 전략

- **버전 키:** `yak:cache:ver` (초기값 `1`). 각 워커 프로세스는 버전 값을 로컬 메모리에 **3초간 캐싱**해 불필요한 Redis 왕복을 줄입니다.
- **키 포맷:** `yak:v1:{ver}:{domain}:{identifier_or_sha256_16}`
- **무효화 방식:** `uv run yak refresh`가 `gold` **5개 마트** `CONCURRENTLY` 갱신을 완료한 직후 `INCR yak:cache:ver` **1회만 호출**합니다. 구버전 키는 즉시 참조에서 끊기고 `allkeys-lru`와 TTL로 자동 회수됩니다.
- **Fail-Open 가드:** Redis 소켓 타임아웃은 **0.5초**로 제한하며, 장애·타임아웃 발생 시 경고 로그만 기록하고 즉시 PostgreSQL 직접 조회로 폴백합니다.

| 캐시 대상 | TTL | 키 설계 특이사항 |
| --- | --- | --- |
| 홈 메타 · 필터 옵션 (`meta/filters`) | 12시간 | 전체 건수 · 모양/색상/제형 드롭다운 |
| 품목 상세 · 성분 · 문단 · 안전나라 원문/생산실적/변경이력 · DUR · 대체약 · 모노그래프 | 6시간 | 배치 종료 시 `yak:cache:ver` 증가로 즉시 무효화 |
| 바코드 · 보험코드 역조회 (`by-code`) | 1시간 | 13자리 바코드 / 9자리 EDI 1:1 매핑 |
| 통합 검색 · 자동완성 · 낱알/상병 역검색 | 15분 | 정규화된 파라미터 JSON SHA-256 앞 16자리 해싱 |
| 회수 목록 (`recalls`) | 15분 | 키에 `YYYYMMDD` 포함 (자정 `CURRENT_DATE` 전환 즉시 반영) |
| 미존재 품목 Negative Cache | 60초 | 존재하지 않는 `item_seq` 반복 스캔 방어 |

---

## 4. 전체 30개 엔드포인트 상세 명세 (시스템 2 + `/api/v1/*` 28개)

### 4-1. 시스템 · 메타데이터 (3개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 및 주요 파라미터 |
| --- | --- | --- | --- |
| `GET` | `/healthz` | 없음 | 컨테이너 생존 확인 (외부 의존성 호출 없음, Nginx Rate Limit 제외) |
| `GET` | `/readyz` | `v_drug_master` | PostgreSQL(`yak_api`) 및 Redis 준비 상태 점검 (실패 시 `503`) |
| `GET` | `/api/v1/meta/filters` | `v_drug_master`, `v_drug_ident` | 홈 예시 검색어, 낱알 모양·색상·제형 실제 값 목록, 전체 품목 수 및 기준일 |

### 4-2. 의약품 검색 · 코드 역조회 · 다중 비교 (4개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 및 주요 파라미터 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/drugs` | `v_drug_master`, `v_drug_diseases`, `v_drug_code_packages` | 통합 검색(`q`, `mode=standard/smart`) + 필터(`etc_otc`, `is_active_permit`, `pay_type`, `has_dur_pregnancy`, `has_active_recall`, `atc_lvl4`, `is_bioeq`, `is_narcotic`, `is_rare_drug`, `has_monograph`, `is_rmp_target`) + 정렬(`relevance` · `prod_desc` · `name_asc/desc` · `price_asc/desc` · `permit_date_desc`) + 페이징(`size<=100`) + **`facets` (`유통 중/중지` 건수)** |
| `GET` | `/api/v1/drugs/autocomplete` | `v_drug_master` | 검색창 자동완성 (`q` 최소 2글자, `limit<=15`, `active_only`, 생산실적 랭킹 타이브레이커 반영) |
| `GET` | `/api/v1/drugs/by-code/{code}` | `v_drug_code_packages`, `v_drug_master` | 13자리 표준바코드(`kd_barcode`) · 9자리 보험코드(`edi_code`) · 품목코드 역조회 |
| `POST` | `/api/v1/drugs/compare` | `v_drug_detail`, `v_drug_code_packages` | **[플러스알파]** 2~5개 `item_seqs` 나란히 비교 (성분·약가·급여·생동성·제형·DUR·RMP·신/간장애) |

### 4-3. 품목 상세 및 기본 탭 (3개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 및 주요 파라미터 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/drugs/{item_seq}` | `v_drug_detail`, `v_drug_code_packages` | 상세 히어로 + 요약 메타 + 생산실적 요약(`latest_prod_year`/`amount`, `avg_3y_prod_amount`) + **`special_flags`(RMP 포함)** + **`safety_brief`** + **`tab_counts`** |
| `GET` | `/api/v1/drugs/{item_seq}/ident` | `v_drug_ident` | 낱알 이미지, 모양·색상·각인·분할선·크기(mm)·마크 상세 |
| `GET` | `/api/v1/drugs/{item_seq}/easy-guide` | `v_drug_easy_guide` | e약은요 환자용 쉬운 복약안내 7개 항목 |

### 4-4. 허가 원문 · 변경이력 · 성분 · 해외 모노그래프 (6개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 및 주요 파라미터 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/drugs/{item_seq}/sections` | `v_drug_sections` | 허가 원문 구조화 문단 아코디언 (`doc_type=EE/UD/NB/PN`, `organ_only` 필터 지원) |
| `GET` | `/api/v1/drugs/{item_seq}/nedrug-docs` | `v_drug_nedrug_docs` | **[신규 · 안전나라]** `nh3` 살균 허가원문 HTML(`ee_html`·`ud_html`·`nb_html`, 표 보존) 및 보강 메타(단위총중량·세부포장·동영상/PDF URL) |
| `GET` | `/api/v1/drugs/{item_seq}/change-history` | `v_drug_change_history` | **[신규 · 안전나라]** 품목별·문서별 허가 변경이력 타임라인 (`doc_scope=ALL/EE/UD/NB`, `counts_by_scope`, 페이징 `size<=100`) |
| `GET` | `/api/v1/atc/{atc_code}/hierarchy` | `v_atc_hierarchy` | **[신규 · ATC]** WHO ATC 1~5단계 계층 구조 조회 (1~4단계 RxClass + 5단계 HIRA 우선 / Wikidata CC0 폴백, 가변 1~5단계·Redis 캐시) |
| `GET` | `/api/v1/drugs/{item_seq}/organ-dosing` | `v_drug_organ_dosing`, `v_drug_monographs` | **[플러스알파]** 신장애·간장애 투여 주의 자동 발췌 + FDA 특수환자군 참고 |
| `GET` | `/api/v1/drugs/{item_seq}/ingredients` | `v_drug_main_ingrs`, `v_drug_ingredients`, `v_drug_materials` | 공식 주성분 + 파싱 주성분·첨가제 + 원료약품 및 분량 표 3단 통합 |
| `GET` | `/api/v1/drugs/{item_seq}/monographs` | `v_drug_monographs` | **[유료 성분정보 대체]** OpenFDA 19개 임상 섹션 아코디언 배열 + `boxed_warning` + `summary_kor` (`summary_only=true` 경량 모드 지원) |

### 4-5. 약가 · 포장 · 생산실적 · 대체가능 의약품 (4개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 및 주요 파라미터 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/drugs/{item_seq}/packages` | `v_drug_code_packages` | 포장별 표준바코드·EDI·급여구분·상한가·퇴장방지/대체조제 정보 |
| `GET` | `/api/v1/drugs/{item_seq}/price-history` | `v_drug_price_history` | SCD Type 2 약가·급여 변동 시계열 (`edi_code` 필터 + 직전 대비 증감액/증감률 계산) |
| `GET` | `/api/v1/drugs/{item_seq}/production` | `v_drug_production` | **[신규 · 안전나라]** 연도별 완제의약품 생산실적 시계열 (단위: 천원 · 3개년 평균 · 전년 대비 증감률 `yoy_change_pct`) |
| `GET` | `/api/v1/drugs/{item_seq}/alternatives` | `v_drug_alternatives` | **동일성분 / 동일약효 탭 분리** (`group=same_ingredient/same_efficacy/all`), 단계별 `counts`, 정렬(`default`/`prod_desc`/`price_asc`/`price_desc`/`bioeq_first`/`name_asc`), 30일 예상 절감액, 페이징(`size<=50`, `source_item_seq` 필수) |

### 4-6. DUR · 연관 상병 · 품목 회수 (4개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 및 주요 파라미터 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/drugs/{item_seq}/dur` | `v_drug_dur_details`, `v_drug_dur_combo` | 품목 단위 DUR 7종 상세 규칙 + 병용금기 상대 성분 요약 목록 |
| `GET` | `/api/v1/drugs/{item_seq}/dur/combo-drugs` | `v_drug_dur_combo_drugs` | 병용금기 상대 성분의 실제 국내 의약품 (`target_ingr_code`, `q` 필터, `source_item_seq` 필수 + `size<=50`) |
| `GET` | `/api/v1/drugs/{item_seq}/diseases` | `v_drug_diseases` | **[유료 상병코드 대체]** KCD-8 연관 상병 (`q` 결과 내 재검색 + 페이징, `match_score` 내림차순) |
| `GET` | `/api/v1/drugs/{item_seq}/recalls` | `v_drug_recalls` | 해당 품목의 위해의약품 회수·판매중지 이력 (`is_active` 실시간 판정) |

### 4-7. 크로스 도메인 역검색 · 다제 처방점검 (5개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 및 주요 파라미터 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/ident/search` | `v_drug_ident`, `v_drug_master` | 알약 외형 역검색 (`shape`, `color`, `print_text`, `line`, `dosage_form`, 페이징 `size<=50`) |
| `GET` | `/api/v1/diseases/search` | `v_drug_diseases` | KCD-8 상병코드·한글/영문 상병명 자동완성·사전 검색 (`q`, 페이징) |
| `GET` | `/api/v1/diseases/{disease_code}/drugs` | `v_drug_diseases`, `v_drug_master` | 특정 KCD-8 상병코드(접두사 포함)의 치료약 역검색 (`active_only`, 페이징) |
| `POST` | `/api/v1/dur/check` | `v_drug_dur_details`, `v_drug_dur_combo_drugs`, `v_drug_master` | **[플러스알파 · 처방점검]** `item_seqs` 2~20개 입력 시 쌍별 병용금기 + 동일 주성분 중복 + 효능군 중복 + 개별 DUR 7종 + 활성 회수 통합 판정 |
| `GET` | `/api/v1/recalls` | `v_drug_recalls`, `v_drug_master` | 최근 활성 회수 전체 목록 (`active_only`, `only_finished_drugs`, `q`, 페이징) |

---

## 5. 단계별 구현 마일스톤

| 마일스톤 | 구현 범위 | 검증 기준 |
| --- | --- | --- |
| **M1. 코어 프레임워크** | `core/`(config · database · cache · exceptions · middleware), `schemas/common.py`, `/healthz` · `/readyz` | `ruff` + 코어/캐시 Fail-Open/RFC 9457 단위 테스트 + Nginx 경유 라이브 검증 |
| **M2. 핵심 검색 · 기본 상세** | `/meta/filters`, `/drugs`, `/autocomplete`, `/by-code`, `/compare`, `/{item_seq}`, `/ident`, `/easy-guide`, `/ingredients` | 리피토정(`200410090`) · 타이레놀 · 나르펜정 실DB 통합 테스트 + Facet 검증 |
| **M3. 임상 · 약가 · 대체 · 모노그래프** | `/sections`, `/organ-dosing`, `/packages`, `/price-history`, `/alternatives`, `/dur`, `/dur/combo-drugs`, `/diseases`, `/recalls`, `/monographs` | 탭 분리 건수 · `LIMIT` 가드 · 결과 내 재검색 통합 테스트 |
| **M4. 역검색 · 처방점검 · 캐시 연동** | `/ident/search`, `/diseases/search`, `/diseases/{disease_code}/drugs`, `POST /dur/check`, `/recalls` + `yak refresh` 종료 시 `INCR yak:cache:ver` 연동 | 다제 병용금기 교차 판정 테스트 + 캐시 HIT/무효화 E2E 검증 |
| **M5. 의약품안전나라(`nedrug`) 보강** | `/nedrug-docs`, `/production`, `/change-history` 3종 추가 + 생산실적 랭킹(`prod_desc`, `relevance`·`alternatives` 타이브레이커) + `is_rmp_target` 필터 + `redis-py 6` 무경고 정리 | 전체 61개 테스트 `pytest -W error` 0 warnings 통과 + OpenAPI 29개 경로 전수 검증 |
| **M6. WHO ATC 계층 탐색** | `GET /api/v1/atc/{atc_code}/hierarchy` 추가 + `src.ext_atc_classes`(NLM RxClass L1~4 · Wikidata CC0 L5) + `gold.v_atc_hierarchy` + React 계층 모달·동일 계열 검색 연동 | 전체 68개 테스트 `pytest -W error` 0 warnings 통과 + OpenAPI 30개 경로 전수 검증 |

---

## 6. 해외 데이터(RxNorm · OpenFDA) 상업 출처 고지 및 참고 안내 계약

> **법적 준수:** 백엔드는 공개 비독점 RxNav REST API(`rxnav.nlm.nih.gov/REST`)와 OpenFDA SPL(`api.fda.gov/drug/label.json`, Public Domain / CC0 1.0)만 사용합니다. 상업 서비스 배포 시 아래 출처·비보증 문구와 기준일을 API 응답 및 프론트엔드 푸터에 반드시 표기합니다.

- **모노그래프 응답 필수 메타 (`GET /api/v1/drugs/{item_seq}/monographs`):**
  - **문서 식별 및 기준일:** `fda_set_id`, `fda_effective_date`(FDA 라벨 자체 효력 기준일) 제공
  - **공식 출처 및 경고 객체 (`attribution`):**
    - `nlm`: `"This product uses publicly available data from the U.S. National Library of Medicine (NLM), National Institutes of Health, Department of Health and Human Services; NLM is not responsible for the product and does not endorse or recommend this or any other product."`
    - `openfda`: `"Data provided by the U.S. Food and Drug Administration (FDA). Unless otherwise noted, openFDA content is public domain and made available under CC0 1.0. Label information is submitted to FDA by manufacturers and has not necessarily been verified by FDA. It may not reflect currently marketed products or identical approved labeling. Do not rely on this data to make medical care decisions."`
