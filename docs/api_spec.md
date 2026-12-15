# yak 백엔드 API 명세서 (Backend · Frontend 공용 계약서)

> **최종 동기화:** 2026-12-15 22:46:00 KST · FastAPI `app.openapi()` 1:1 교차 검증 완료
> **기준 스택:** FastAPI (Python 3.14) · SQLAlchemy Core (psycopg 3) · PostgreSQL 18 (`yak_api` 읽기 전용) · Redis 8.2 (`allkeys-lru` Fail-Open) · Nginx 1.30
> **데이터 범위:** `gold` 스키마 18개 서빙 뷰 100% 매핑 — **총 26개 엔드포인트 (시스템 2 + `/api/v1/*` 24개)**
> **설계 원칙:** 정식 공공 API 100% 기반(크롤링·독점 라이선스 0건) · ORM 미사용 · `SELECT *` 금지 · 탭 지연 로딩 · RFC 9457 표준 에러 · O(1) 세대(`yak:cache:ver`) 캐시 무효화

---

## 1. 전체 서빙 아키텍처

```mermaid
flowchart LR
    FE["Frontend (React 19 · Vite 8) / Swagger / Client"]
    NGINX["Nginx 1.30 (:8080)<br/>Gzip · 보안 헤더 · Rate Limit (30r/s, burst=80)<br/>X-Request-ID 발급"]
    API["FastAPI (Python 3.14 · Non-Root)<br/>Middleware → Router → Service → Repository"]
    REDIS["Redis 8.2 (256MB LRU)<br/>Fail-Open · yak:cache:ver 무효화"]
    PG["PostgreSQL 18 (yak_api)<br/>gold 스키마 18개 서빙 뷰<br/>READ-ONLY · timeout 10s"]
    FE --> NGINX --> API
    API -- "1차 조회 (0.5s timeout)" --> REDIS
    API -- "캐시 미스 / 폴백" --> PG
```

---

## 2. 공통 규격 (응답 · 페이지네이션 · 에러 · 추적)

- **Base URL:** `/api/v1` (시스템 헬스체크 `/healthz`, `/readyz` 제외)
- **요청 추적:** `X-Request-ID`를 응답 헤더(`X-Request-ID`, `X-Process-Time-Ms`), `meta.request_id`, 구조화 액세스 로그에 동일 전파
- **에러 응답 (RFC 9457 `application/problem+json`):** `400 INVALID_PARAMETER`, `404 DRUG_NOT_FOUND`, `404 RESOURCE_NOT_FOUND`, `422 VALIDATION_ERROR`, `429 RATE_LIMIT_EXCEEDED`, `500 INTERNAL_SERVER_ERROR`, `503 SERVICE_UNAVAILABLE`

---

## 3. Redis 8.2 캐싱 및 O(1) 무효화 전략

- **키 포맷:** `yak:v1:{ver}:{domain}:{identifier_or_sha256_16}` (`yak:cache:ver` 로컬 3초 캐싱)
- **무효화:** `uv run yak refresh`가 `gold` 5개 마트 `CONCURRENTLY` 갱신 직후 `INCR yak:cache:ver` 1회 호출
- **TTL 정책:** `meta/filters` 12시간 · 품목 상세/문단/모노그래프/DUR/대체약 6시간 · 바코드/EDI 역조회 1시간 · 검색/자동완성/회수 15분 · 미존재 품목 Negative Cache 60초

---

## 4. 전체 26개 엔드포인트 상세 명세 (시스템 2 + `/api/v1/*` 24개)

### 4-1. 시스템 · 메타데이터 (3개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 및 주요 파라미터 |
| --- | --- | --- | --- |
| `GET` | `/healthz` | 없음 | 컨테이너 생존 확인 (Rate Limit 제외) |
| `GET` | `/readyz` | `v_drug_master` | PostgreSQL(`yak_api`) 및 Redis 준비 상태 점검 (실패 시 `503`) |
| `GET` | `/api/v1/meta/filters` | `v_drug_master`, `v_drug_ident` | 홈 예시 검색어, 낱알 모양·색상·제형 옵션, 전체 품목 수 및 기준일 |

### 4-2. 의약품 검색 · 코드 역조회 · 다중 비교 (4개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 및 주요 파라미터 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/drugs` | `v_drug_master`, `v_drug_diseases`, `v_drug_code_packages` | 통합 검색(`q`, `mode=standard/smart`) + 필터(`etc_otc`, `is_active_permit`, `pay_type`, `has_dur_pregnancy`, `has_active_recall`, `atc_lvl4`, `is_bioeq`, `is_narcotic`, `is_rare_drug`, `has_monograph`) + 정렬(`relevance`/`name_asc`/`name_desc`/`price_asc`/`price_desc`/`permit_date_desc`) + `facets` |
| `GET` | `/api/v1/drugs/autocomplete` | `v_drug_master` | 검색창 자동완성 (`q` 최소 2글자, `limit<=15`, `active_only`, 공정 `rank_score` 타이브레이커) |
| `GET` | `/api/v1/drugs/by-code/{code}` | `v_drug_code_packages`, `v_drug_master` | 13자리 표준바코드(`kd_barcode`) · 9자리 보험코드(`edi_code`) · 품목코드 역조회 |
| `POST` | `/api/v1/drugs/compare` | `v_drug_detail`, `v_drug_code_packages` | 2~5개 `item_seqs` 나란히 비교 |

### 4-3. 품목 상세 및 기본 탭 (3개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 및 주요 파라미터 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/drugs/{item_seq}` | `v_drug_detail`, `v_drug_code_packages` | 상세 히어로 + 정규화 PDF URL(`/pbp/cmn/pdf/drb/{item_seq}/{EE|UD|NB}`) + `special_flags` + `safety_brief` + `tab_counts` |
| `GET` | `/api/v1/drugs/{item_seq}/ident` | `v_drug_ident` | 낱알 이미지, 모양·색상·각인·분할선·크기(mm)·마크 상세 |
| `GET` | `/api/v1/drugs/{item_seq}/easy-guide` | `v_drug_easy_guide` | e약은요 환자용 쉬운 복약안내 7개 항목 |

### 4-4. 허가 원문(표 HTML 보존) · 성분 · 해외 모노그래프 (4개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 및 주요 파라미터 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/drugs/{item_seq}/sections` | `v_drug_sections` | 식약처 정식 XML 구조화 문단 + `content_html`(`nh3` 살균 `<table>` 표 보존) (`doc_type=EE/UD/NB/PN`, `organ_only`) |
| `GET` | `/api/v1/drugs/{item_seq}/organ-dosing` | `v_drug_organ_dosing`, `v_drug_monographs` | 신장애·간장애 투여 주의 발췌 + FDA 특수환자군 참고 |
| `GET` | `/api/v1/drugs/{item_seq}/ingredients` | `v_drug_main_ingrs`, `v_drug_ingredients`, `v_drug_materials` | 공식 주성분 + 파싱 주성분·첨가제 + 원료약품 및 분량 표 3단 통합 |
| `GET` | `/api/v1/drugs/{item_seq}/monographs` | `v_drug_monographs` | OpenFDA 19개 임상 섹션 + `boxed_warning` + `summary_kor` + `attribution` (`summary_only`) |

### 4-5. 약가 · 포장 · 대체가능 의약품 (3개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 및 주요 파라미터 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/drugs/{item_seq}/packages` | `v_drug_code_packages` | 포장별 표준바코드·EDI·급여구분·상한가·퇴장방지/대체조제 정보 |
| `GET` | `/api/v1/drugs/{item_seq}/price-history` | `v_drug_price_history` | SCD Type 2 약가·급여 변동 시계열 (`edi_code` 필터 + 직전 대비 증감액/증감률) |
| `GET` | `/api/v1/drugs/{item_seq}/alternatives` | `v_drug_alternatives` | 동일성분/동일약효 탭(`group`), 단계별 `counts`, 정렬(`default`/`price_asc`/`price_desc`/`bioeq_first`/`name_asc`), 30일 예상 절감액 |

### 4-6. DUR · 연관 상병 · 품목 회수 (4개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 및 주요 파라미터 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/drugs/{item_seq}/dur` | `v_drug_dur_details`, `v_drug_dur_combo` | 품목 단위 DUR 7종 상세 규칙 + 병용금기 상대 성분 요약 |
| `GET` | `/api/v1/drugs/{item_seq}/dur/combo-drugs` | `v_drug_dur_combo_drugs` | 병용금기 상대 성분의 실제 국내 의약품 (`target_ingr_code`, `q`, `size<=50`) |
| `GET` | `/api/v1/drugs/{item_seq}/diseases` | `v_drug_diseases` | KCD-8 연관 상병 (`q` 결과 내 재검색 + 페이징) |
| `GET` | `/api/v1/drugs/{item_seq}/recalls` | `v_drug_recalls` | 품목별 위해의약품 회수·판매중지 이력 (`is_active` 실시간 판정) |

### 4-7. 크로스 도메인 역검색 · 다제 처방점검 (5개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 및 주요 파라미터 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/ident/search` | `v_drug_ident`, `v_drug_master` | 알약 외형 역검색 (`shape`, `color`, `print_text`, `line`, `dosage_form`) |
| `GET` | `/api/v1/diseases/search` | `v_drug_diseases` | KCD-8 상병코드·한글/영문 상병명 사전 검색 (`q`) |
| `GET` | `/api/v1/diseases/{disease_code}/drugs` | `v_drug_diseases`, `v_drug_master` | 특정 KCD-8 상병코드의 치료약 역검색 (`active_only`) |
| `POST` | `/api/v1/dur/check` | `v_drug_dur_details`, `v_drug_dur_combo_drugs`, `v_drug_master` | `item_seqs` 2~20개 다제 병용금기·주성분 중복·효능군 중복·개별 DUR 통합 판정 |
| `GET` | `/api/v1/recalls` | `v_drug_recalls`, `v_drug_master` | 최근 활성 회수 전체 목록 (`active_only`, `only_finished_drugs`, `q`) |

---

## 5. 국내 공공누리 및 해외 데이터(RxNorm · OpenFDA) 상업 출처 고지 계약

- **국내 공공누리(KOGL):** 식품의약품안전처(MFDS), 건강보험심사평가원(HIRA), 의약품관리종합정보센터(KPIS), 통계청(KCD-8) 개방 정식 데이터만 수집하며 공통 푸터에 출처와 의료 면책 문구를 상시 표기합니다.
- **NIH NLM RxNorm & FDA openFDA:** 비독점 `SAB=RXNORM` 엔드포인트만 호출(`/proprietary`, `/rxclass` 코드 레벨 차단)하며 모노그래프 응답 `attribution` 및 푸터에 NLM 공식 비보증 영문 문구와 OpenFDA CC0 1.0 면책 고지를 함께 표기합니다.
