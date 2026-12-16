# yak 백엔드 API 명세서 (Backend · Frontend 공용 계약서)

> **최종 동기화:** 2026-12-16 00:35:31 KST · FastAPI `app.openapi()` 1:1 교차 검증 완료
> **기준 스택:** FastAPI (Python 3.14) · SQLAlchemy Core (`psycopg 3`) · PostgreSQL 18 (`yak_api` 읽기 전용) · Redis 8.2 (`allkeys-lru` Fail-Open) · Nginx 1.30
> **데이터 범위:** `gold` 스키마 23개 서빙 뷰 100% 매핑 — **총 31개 엔드포인트 (시스템 2 + `/api/v1/*` 29개)**
> **설계 원칙:** 100% 정식 공공 REST API 기반(수동 CSV·크롤링·독점 라이선스 0건) · ORM 미사용 · `SELECT *` 금지 · 탭 지연 로딩 · RFC 9457 표준 에러 · O(1) 세대(`yak:cache:ver`) 캐시 무효화

---

## 1. 전체 31개 엔드포인트 상세 명세 (시스템 2 + `/api/v1/*` 29개)

### 1-1. 시스템 · 메타데이터 (3개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 |
| --- | --- | --- | --- |
| `GET` | `/healthz` | 없음 | 컨테이너 생존 확인 (Nginx Rate Limit 제외) |
| `GET` | `/readyz` | `v_drug_master` | PostgreSQL(`yak_api`) 및 Redis 준비 상태 점검 (실패 시 `503`) |
| `GET` | `/api/v1/meta/filters` | `v_drug_master`, `v_drug_ident` | 홈 예시 검색어, 낱알 모양·색상·제형 옵션, 전체 품목 수 및 기준일 |

### 1-2. 의약품 검색 · 코드 역조회 · 다중 비교 (4개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 및 주요 파라미터 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/drugs` (`is_safety_otc`, `has_bundle`, `has_patent`, `has_safety_letter` 포함) | `v_drug_master`, `v_drug_diseases`, `v_drug_code_packages` | 통합 검색(`q`, `mode=standard/smart`) + 임상 필터 + 정렬(`relevance`/`name_asc`/`name_desc`/`price_asc`/`price_desc`/`permit_date_desc`) + `facets` |
| `GET` | `/api/v1/drugs/autocomplete` | `v_drug_master` | 검색창 자동완성 (`q` 최소 2글자, `limit<=15`, `active_only`, 공정 `rank_score` 타이브레이커) |
| `GET` | `/api/v1/drugs/by-code/{code}` | `v_drug_code_packages`, `v_drug_master` | 13자리 표준바코드(`kd_barcode`) · 9자리 보험코드(`edi_code`) · 품목코드 역조회 |
| `POST` | `/api/v1/drugs/compare` | `v_drug_detail`, `v_drug_code_packages` | 2~5개 `item_seqs` 나란히 비교 |

### 1-3. 품목 상세 · 식별 · 복약안내 · 성분 (4개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/drugs/{item_seq}` | `v_drug_detail`, `v_drug_code_packages` | 상세 히어로 + 정규화 PDF URL(`/pbp/cmn/pdf/drb/{item_seq}/{EE|UD|NB}`) + `special_flags` + `safety_brief` + `tab_counts`(묶음·특허·재평가·서한 포함) |
| `GET` | `/api/v1/drugs/{item_seq}/ident` | `v_drug_ident` | 낱알 이미지, 모양·색상·각인·분할선·크기(mm)·마크 상세 |
| `GET` | `/api/v1/drugs/{item_seq}/easy-guide` | `v_drug_easy_guide` | e약은요 환자용 쉬운 복약안내 7개 항목 |
| `GET` | `/api/v1/drugs/{item_seq}/ingredients` | `v_drug_main_ingrs`, `v_drug_ingredients`, `v_drug_materials` | 공식 주성분 + 파싱 주성분·첨가제 + 원료약품 분량 표 |

### 1-4. 허가 원문(표 HTML 보존) · 신/간장애 · 해외 모노그래프 (3개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/drugs/{item_seq}/sections` | `v_drug_sections` | 식약처 정식 XML 구조화 문단 + `content_html`(`nh3` 살균 `<table>` 표 보존) |
| `GET` | `/api/v1/drugs/{item_seq}/organ-dosing` | `v_drug_organ_dosing`, `v_drug_monographs` | 신장애·간장애 투여 주의 발췌 + FDA 특수환자군 참고 |
| `GET` | `/api/v1/drugs/{item_seq}/monographs` | `v_drug_monographs` | OpenFDA 19개 임상 섹션 + `boxed_warning` + `summary_kor` + `attribution` |

### 1-5. 약가 · 포장 · 대체약 · 위수탁 묶음 (4개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/drugs/{item_seq}/packages` | `v_drug_code_packages` | 심평원 약가마스터 표준코드 API 기반 포장별 바코드·대표코드·규격·포장형태·상한가 |
| `GET` | `/api/v1/drugs/{item_seq}/price-history` | `v_drug_price_history` | SCD Type 2 약가·급여 변동 시계열 (`edi_code` 필터 + 직전 대비 증감액/증감률) |
| `GET` | `/api/v1/drugs/{item_seq}/alternatives` | `v_drug_alternatives` | 동일성분/동일약효 대체약 + **`alt_is_same_bundle`(동일 제조소 묶음 배지)** + 30일 절감액 |
| `GET` | `/api/v1/drugs/{item_seq}/bundles` | `v_drug_bundles` | **[신규]** 식약처 묶음의약품(수탁 제조원 대표 + 위탁 쌍둥이약 클러스터 및 실제 제조소) |

### 1-6. DUR · 상병 · 회수 · 안전성 서한 · 등재특허 · 재평가 (7개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/drugs/{item_seq}/dur` | `v_drug_dur_details`, `v_drug_dur_combo` | 품목 단위 DUR 7종 상세 규칙 + 병용금기 상대 성분 요약 |
| `GET` | `/api/v1/drugs/{item_seq}/dur/combo-drugs` | `v_drug_dur_combo_drugs` | 병용금기 상대 성분의 실제 국내 의약품 (`target_ingr_code`, `q`) |
| `GET` | `/api/v1/drugs/{item_seq}/diseases` | `v_drug_diseases` | KCD-8 연관 상병 (`q` 결과 내 재검색 + 페이징) |
| `GET` | `/api/v1/drugs/{item_seq}/recalls` | `v_drug_recalls` | 품목별 위해의약품 회수·판매중지 이력 (`is_active` 실시간 판정) |
| `GET` | `/api/v1/drugs/{item_seq}/safety-letters` | `v_drug_safety_letters` | **[신규]** 품목 연관 식약처 의약품 안전성 서한·속보 및 원문 첨부파일 다운로드 |
| `GET` | `/api/v1/drugs/{item_seq}/patents` | `v_drug_patents` | **[신규]** 식약처 등재특허 · 국내 특허현황 통합 (특허번호·발명명칭·특허권자·등록~만료일) |
| `GET` | `/api/v1/drugs/{item_seq}/revaluations` | `v_drug_revaluations` | **[신규]** 식약처 의약품 재평가(문헌·생동·임상) 연도 및 결과 공고일 |

### 1-7. 크로스 도메인 역검색 · 다제 처방점검 · 전체 공지 (6개)

| 메서드 | 엔드포인트 | 매핑 `gold` 뷰 | 설명 |
| --- | --- | --- | --- |
| `GET` | `/api/v1/ident/search` | `v_drug_ident`, `v_drug_master` | 알약 외형 역검색 (`shape`, `color`, `print_text`, `line`, `dosage_form`) |
| `GET` | `/api/v1/diseases/search` | `v_drug_diseases` | KCD-8 상병코드·한글/영문 상병명 사전 검색 (`q`) |
| `GET` | `/api/v1/diseases/{disease_code}/drugs` | `v_drug_diseases`, `v_drug_master` | 특정 KCD-8 상병코드의 치료약 역검색 (`active_only`) |
| `POST` | `/api/v1/dur/check` | `v_drug_dur_details`, `v_drug_dur_combo_drugs`, `v_drug_master` | `item_seqs` 2~20개 다제 병용금기·주성분 중복·효능군 중복·개별 DUR 통합 판정 |
| `GET` | `/api/v1/recalls` | `v_drug_recalls`, `v_drug_master` | 최근 활성 회수 전체 목록 (`active_only`, `only_finished_drugs`, `q`) |
| `GET` | `/api/v1/safety-letters` | `v_safety_letters` | **[신규]** 식약처 의약품 안전성 서한·속보 전체 목록 및 키워드 검색 (`q`) |
