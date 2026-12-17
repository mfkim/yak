# yak 백엔드 API 명세서 (Backend · Frontend 공용 계약서)

> **최종 동기화:** 2026-12-17 09:51:07 KST · FastAPI `app.openapi()` 교차 검증 완료
> **기준 스택:** FastAPI (Python 3.14) · SQLAlchemy Core (`psycopg 3`) · PostgreSQL 18 (`yak_api` 읽기 전용 계정)
> **데이터 범위:** `gold` 스키마 23개 서빙 뷰(+ 보조 뷰) 매핑 — **총 31개 엔드포인트 (시스템 2 + `/api/v1/*` 29개)**
> **설계 원칙:** 정식 공공 REST API 기반(수동 CSV·크롤링·독점 라이선스 배제) · ORM 미사용 · `SELECT *` 금지 · 탭 단위 지연 로딩 · RFC 9457 에러 규격

---

## 1. 서빙 아키텍처 및 캐싱 전략

```mermaid
flowchart LR
  FE["Frontend (React 19 · Vite 8) / Client"] --> NGINX["Nginx 1.30 (:8080)<br/>Gzip · 보안 헤더 · Rate Limit (30r/s, burst=80)<br/>index.html no-cache · X-Request-ID"]
  NGINX --> API["FastAPI (Python 3.14 Non-Root)<br/>Middleware · Router · Service · Repository"]
  API -- "1차 조회 (0.5s timeout)" --> REDIS["Redis 8.2 (256MB LRU)<br/>Fail-Open · yak:cache:ver O(1) 무효화"]
  API -- "캐시 미스 / 폴백" --> PG["PostgreSQL 18 (yak_api)<br/>gold 스키마 읽기 전용 · timeout 10s"]
```

- **캐시 키 규격:** `yak:v1:{ver}:{domain}:{identifier_or_sha256_16}` (`yak refresh` 완료 직후 `INCR yak:cache:ver` 1회로 전체 세대 전환)
- **표준 에러 규격 (RFC 9457 `application/problem+json`):** `400 INVALID_PARAMETER`, `404 DRUG_NOT_FOUND` / `DISEASE_NOT_FOUND`, `422 VALIDATION_ERROR`, `429 RATE_LIMIT_EXCEEDED`, `500 INTERNAL_SERVER_ERROR`, `503 SERVICE_UNAVAILABLE`

---

## 2. 전체 31개 엔드포인트 상세 명세 (시스템 2 + `/api/v1/*` 29개)

### 2-1. 시스템 · 메타데이터 (3개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 |
| --- | --- | --- | --- |
| `GET` | `/healthz` | 없음 | 컨테이너 생존 확인 (Nginx Rate Limit 제외) |
| `GET` | `/readyz` | `v_drug_master` | PostgreSQL(`yak_api`) 및 Redis 준비 상태 점검 (실패 시 `503`) |
| `GET` | `/api/v1/meta/filters` | `v_drug_master`, `v_drug_ident` | 홈 추천 검색어, 낱알 모양·색상·제형 옵션, 전체 품목 건수 |

### 2-2. 의약품 검색 · 코드 역조회 · 다중 비교 (4개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 및 주요 파라미터 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/drugs` | `v_drug_master`, `v_drug_diseases`, `v_drug_code_packages` | 통합 검색(`q` 다중 어절 `AND` 매칭, `mode=standard/smart`) + 코드/분류 필터(`ingr_code`, `atc_lvl4` 1~5단계 접두사·코드) + 임상 필터(`etc_otc`, `is_active_permit`, `pay_type`, `is_bioeq`, `is_safety_otc`, `has_bundle`, `has_patent`, `has_monograph`, `has_dur_pregnancy`, `has_safety_letter`, `has_active_recall`, `is_rare_drug`, `is_narcotic`) + 정렬 + 유통 중/중지 Facet |
| `GET` | `/api/v1/drugs/autocomplete` | `v_drug_master` | 검색창 자동완성 (`q` 최소 2자, `limit<=15`, `active_only`, 공정 `rank_score` 반영) |
| `GET` | `/api/v1/drugs/by-code/{code}` | `v_drug_code_packages`, `v_drug_master` | 13자리 표준바코드(`kd_barcode`) · 9자리 보험코드(`edi_code`) · 품목기준코드 역조회 |
| `POST` | `/api/v1/drugs/compare` | `v_drug_detail`, `v_drug_code_packages`, `v_drug_bundles`, `v_drug_patents` | 2~5개 `item_seqs` 나란히 비교 (주성분·상한가·위수탁 제조소 묶음·등재특허/재평가·안전상비약·DUR/안전성 서한) |

### 2-3. 품목 상세 · 식별 · 복약안내 · 성분 (4개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/drugs/{item_seq}` | `v_drug_detail`, `v_drug_code_packages` | 상세 히어로 + 현행화 PDF URL(`/pbp/cmn/pdf/drb/...`) + `special_flags` + `safety_brief` + `tab_counts` |
| `GET` | `/api/v1/drugs/{item_seq}/ident` | `v_drug_ident` | 낱알 이미지, 모양·색상·각인·분할선·크기(mm)·마크 상세 |
| `GET` | `/api/v1/drugs/{item_seq}/easy-guide` | `v_drug_easy_guide` | e약은요 환자용 쉬운 복약안내 7개 문항 |
| `GET` | `/api/v1/drugs/{item_seq}/ingredients` | `v_drug_main_ingrs`, `v_drug_ingredients`, `v_drug_materials` | 공식 주성분 + 파싱 주성분·첨가제 + 원료약품 분량표 3단 통합 |

### 2-4. 허가 원문(표 HTML 보존) · 신/간장애 · 해외 모노그래프 (3개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/drugs/{item_seq}/sections` | `v_drug_sections` | 식약처 XML 구조화 문단 + `content_html`(`nh3` 살균 `<table>` 표 보존, `doc_type=EE/UD/NB/PN`, `organ_only`) |
| `GET` | `/api/v1/drugs/{item_seq}/organ-dosing` | `v_drug_organ_dosing`, `v_drug_monographs` | 신장애·간장애 투여 주의 발췌 + FDA 특수환자군 참고 |
| `GET` | `/api/v1/drugs/{item_seq}/monographs` | `v_drug_monographs` | OpenFDA 19개 임상 섹션 + `boxed_warning` + 법적 출처 고지 (`summary_only` 지원) |

### 2-5. 약가 · 포장 · 대체약 · 위수탁 묶음 (4개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/drugs/{item_seq}/packages` | `v_drug_code_packages` | 심평원 약가마스터 표준코드 API 기반 바코드·EDI·규격·포장형태·상한가·안전상비 여부 |
| `GET` | `/api/v1/drugs/{item_seq}/price-history` | `v_drug_price_history` | SCD Type 2 약가·급여 변동 시계열 (`edi_code` 필터 + 직전 대비 증감률) |
| `GET` | `/api/v1/drugs/{item_seq}/alternatives` | `v_drug_alternatives` | 동일성분/동일약효 대체약 + `alt_is_same_bundle`(동일제조 묶음 배지) + 30일 예상 절감액 |
| `GET` | `/api/v1/drugs/{item_seq}/bundles` | `v_drug_bundles` | 식약처 묶음의약품(수탁 제조원 대표 · 위탁 쌍둥이약 클러스터 및 실제 제조소) |

### 2-6. DUR · 계층형 상병 · 회수 · 안전성 서한 · 등재특허 · 재평가 (7개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/drugs/{item_seq}/dur` | `v_drug_dur_details`, `v_drug_dur_combo` | 품목 단위 DUR 7종 상세 규칙 + 병용금기 상대 성분 요약 |
| `GET` | `/api/v1/drugs/{item_seq}/dur/combo-drugs` | `v_drug_dur_combo_drugs` | 병용금기 상대 성분의 실제 국내 유통 의약품 (`target_ingr_code`, `q`) |
| `GET` | `/api/v1/drugs/{item_seq}/diseases` | `v_drug_diseases`, `v_disease_master` | 계층형 연관 상병코드 (상병코드 오름차순, `is_complete_code`, `subcode_count`, `parent_code` 세부코드 펼침, `q` 하위 부위명 통합 재검색) |
| `GET` | `/api/v1/drugs/{item_seq}/recalls` | `v_drug_recalls` | 품목별 위해의약품 회수·판매중지 이력 (`is_active` 실시간 판정) |
| `GET` | `/api/v1/drugs/{item_seq}/safety-letters` | `v_drug_safety_letters` | 품목 연관 식약처 의약품 안전성 서한·속보 및 원문 첨부파일 URL |
| `GET` | `/api/v1/drugs/{item_seq}/patents` | `v_drug_patents` | 식약처 등재특허 · 국내 특허현황 통합 및 존속만료일 |
| `GET` | `/api/v1/drugs/{item_seq}/revaluations` | `v_drug_revaluations` | 식약처 의약품 재평가(문헌·생동·임상) 연도 및 결과 공고일 |

### 2-7. 크로스 도메인 역검색 · 다제 처방점검 · 안전센터 공지 (6개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/ident/search` | `v_drug_ident`, `v_drug_master` | 알약 외형 역검색 (`shape`, `color`, `print_text`, `line`, `dosage_form`) |
| `GET` | `/api/v1/diseases/search` | `v_disease_master`, `v_drug_diseases` | 상병코드·한글/영문 상병명·동의어 사전 검색 (`q`, `is_complete_code`, 연관 의약품 건수) |
| `GET` | `/api/v1/diseases/{disease_code}/drugs` | `v_drug_diseases`, `v_drug_master` | 특정 상병코드(하위 세부코드 및 상위 대표분류 양방향 포함) 연관 의약품 역검색 (`active_only`) |
| `POST` | `/api/v1/dur/check` | `v_drug_dur_details`, `v_drug_dur_combo_drugs`, `v_drug_master` | `item_seqs` 2~20개 다제 병용금기 · 동일성분 중복 · 효능군 중복 · DUR 7종 · 활성 회수 통합 점검 |
| `GET` | `/api/v1/recalls` | `v_drug_recalls`, `v_drug_master` | 위해의약품 회수·판매중지 목록 (`active_only`, `q`) |
| `GET` | `/api/v1/safety-letters` | `v_safety_letters` | 식약처 의약품 안전성 서한·속보 전체 목록 및 키워드 검색 (`q`) |

---

## 3. 공공데이터 및 해외 비독점 데이터 출처 · 라이선스 고지

- **국내 공공누리(KOGL):** 식품의약품안전처(MFDS), 건강보험심사평가원(HIRA), 의약품관리종합정보센터(KPIS), 통계청(KCD) 정식 개방 데이터를 출처 표시 조건에 따라 활용합니다.
- **미국 NIH NLM & FDA openFDA:** 비독점 `SAB=RXNORM` 엔드포인트만 호출하며 제3자 저작권이 포함된 `/proprietary` 및 `/rxclass` 호출은 코드 레벨에서 차단합니다. 모노그래프 응답(`attribution.nlm`, `attribution.openfda`)과 공통 푸터에 법적 출처 및 의료 면책 고지를 상시 표기합니다.
