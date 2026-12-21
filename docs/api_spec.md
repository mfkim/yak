# yak 백엔드 API 명세서 (Backend · Frontend 공용 계약서)

<!-- SYNC:META:START -->
> **최종 동기화:** 2026-12-21 14:06:50 KST · FastAPI `app.openapi()` 교차 검증 완료
> **데이터 범위:** `gold` 스키마 31개 뷰(`yak_api` 읽기 전용 격리) 매핑 — **총 48개 엔드포인트 (시스템 2 + `/api/v1/*` 46개)**
<!-- SYNC:META:END -->

---

## 1. 공통 프로토콜 · 응답 · 에러 규약

- **정적 타입 계약:** `frontend/src/api/schema.d.ts`는 FastAPI `app.openapi()`에서 `openapi-typescript@7.13.0`으로 자동 생성합니다.
- **표준 응답 헤더:** 모든 API 응답에 `X-Request-ID`(요청 추적 UUID), `X-Process-Time-Ms`(서버 처리 시간), `X-Cache`(`HIT` / `MISS`)를 포함합니다.
- **단건 / 목록 응답 래퍼:**
  - 단건 응답: `{ "data": <Payload>, "meta": { "request_id": "...", "cached": true } }`
  - 목록 응답: `{ "data": [...], "pagination": { "page": 1, "size": 20, "total": 100, "total_pages": 5, "has_next": true, "has_prev": false }, ... }`

### 표준 에러 응답 (RFC 9457 · `application/problem+json`)

```json
{
  "type": "https://yak.internal/errors/drug-not-found",
  "title": "의약품을 찾을 수 없습니다",
  "status": 404,
  "code": "DRUG_NOT_FOUND",
  "detail": "식별자 '202099999'에 해당하는 의약품이 존재하지 않습니다.",
  "instance": "/api/v1/drugs/202099999",
  "request_id": "a1b2c3d4..."
}
```

| HTTP 상태 | 에러 코드 (`code`) | 발생 조건 |
| :---: | --- | --- |
| `400` | `INVALID_PARAMETER` | 도메인 파라미터 범위·조합 오류(예: DUR 2~20건 초과, 알 수 없는 첨가제 제외 코드) |
| `404` | `DRUG_NOT_FOUND` / `COMPANY_NOT_FOUND` | 존재하지 않는 `item_seq` 또는 제약사 `identifier` 조회 |
| `422` | `VALIDATION_ERROR` | Pydantic 타입·형식 검증 실패 (`errors[]` 상세 위치 포함) |
| `429` | `RATE_LIMIT_EXCEEDED` | Nginx Rate Limit 초과 |
| `503` | `SERVICE_UNAVAILABLE` | DB/Redis 준비 상태 이상(`/readyz` degraded 등) |

---

## 2. 캐시 · 프록시 · Rate Limit 정책

- **Redis O(1) 세대 무효화:** 모든 캐시 키는 `yak:v1:<ver>:<domain>:<hash>` 형식이며, 배치·DDL 갱신 완료 시 `yak:cache:ver`를 `INCR` 1회 호출해 전체 캐시를 즉시 무효화합니다. (Redis 장애 시 자동 Fail-Open으로 DB 직접 서빙)

| 캐시 도메인 / 설정 | 기본 TTL | 적용 대상 |
| --- | :---: | --- |
| `CACHE_TTL_META` | **12시간** (`43,200s`) | `/meta/filters`, 제약사·CMO 마스터 인덱스(`companies:master_index`) |
| `CACHE_TTL_DETAIL` | **6시간** (`21,600s`) | 품목 상세·7탭 하위 데이터·제약사 상세 리포트 |
| `CACHE_TTL_CODE` | **1시간** (`3,600s`) | `/drugs/by-code/{code}` 바코드/보험코드 역조회 |
| `CACHE_TTL_SEARCH` / `RECALL` | **15분** (`900s`) | 통합 검색·자동완성·DUR 점검·`/updates/*`·안전 알림 목록 |
| `CACHE_TTL_NEGATIVE` | **60초** (`60s`) | 미존재 품목(`__YAK_NOT_FOUND__`) 음수 캐시 |

- **Nginx 프록시 & Rate Limit (`docker/nginx/conf.d/default.conf`):**
  - API (`/api/*`): `30r/s`, `burst=80 nodelay` (병원·약국 공인 IP 공유 환경 고려)
  - 식약처 이미지 프록시 (`/mfds-img/`): `GET/HEAD` 전용 · `20r/s`, `burst=60` · 디스크 캐시 30일(512MB)
  - 식약처 PDF 프록시 (`/mfds-pdf/view/`, `/mfds-pdf/download/`): `GET/HEAD` 전용 · `20r/s`, `burst=20` · 디스크 캐시 1일(256MB) · 인라인 미리보기용 `SAMEORIGIN` + CSP 적용

---

## 3. 핵심 도메인 계약 (Phase 1 · Phase 2)

- **Phase 1 — 조제 · 복약지도 워크플로우:**
  - `POST /api/v1/drugs/resolve-codes`: 보험코드(EDI)·13자리 표준바코드(KD)·약통 GS1-128(`(01)` GTIN-14 추출 및 박스 포장 EAN-13 검증번호 복원)·품목기준코드·구 보험코드(`prev_edi_code` 전환) 다중 입력(최대 50토큰)을 일괄 해석하고 중복·미인식·취하 품목 피드백을 반환합니다. (`GET /api/v1/drugs/autocomplete` 역시 코드·바코드 즉시 매칭 지원)
  - **산제(분쇄) · 반알 분할 분리 시그널 (`dispense_signal`):** `GET /drugs/{item_seq}`, `POST /drugs/compare`, `POST /dur/check`, `POST /drugs/resolve-codes` 응답에 포함되며, 식약처 DUR 분할주의(`mfds_dur_split`)·제형(장용/서방/연질/설하/발포/구강붕해)·낱알 분할선(`line_front`/`line_back`)을 결합해 반알 분할(`split_status`)과 가루 분쇄(`crush_status`)를 독립 판정합니다.
  - **안심 대체조제 · 주의 첨가제 레이더:** `GET /drugs/{item_seq}/alternatives`는 원클릭 안심 대체조제(`safe_subst_only`: 동일성분·함량 + 정상 `급여` + 생동/대조/동일제조 + 활성 회수·최근 1년 공급부족 미보고), 식약처 주의 첨가제 8종 제외 필터(`exclude_additives`, 원문 첨가제 미기재 품목 안전 제외), 실제 제조소 필터(`cmo_key`), 동일제조 브리프(`twin_brief`)를 제공합니다. `GET /drugs/{item_seq}/ingredients`는 `has_additive_data` 및 8종 주의 첨가제(`caution_additives`: 유당·아스파탐·타르색소·벤조산/파라벤·아황산류·벤잘코늄·벤질알코올·소르비톨/과당) 감지 결과를 반환합니다.
  - **임상 단위 및 이력 정제:** DUR 정량 용량 기준(`2,000밀리그램` → `2,000mg`)·한자 단위(`1週` → `1주`) 정규화, 병용금기 조건부 비고(`remark`) 노출, 약가 이력(`price-history`) 0원 삭제 구코드 분리(`code_transitions`), e약은요 연속 중복 구절 정제가 기본 적용됩니다.
- **Phase 2 — 시장 · 업계 인텔리전스:**
  - `GET /api/v1/drugs/{item_seq}/market-spectrum`: 동일 주성분·함량(`ingr_code`) 내 최빈 기준 규격 급여 상한가 스펙트럼(최저·중앙·최고·현재 위치) 및 법인·핵심 제조공정 정규화 기준 실제 제조소(CMO) 점유 클러스터를 반환합니다.
  - `GET /api/v1/drugs/{item_seq}/exclusivity`: 등재특허(최단~최장 만료일)·재심사(PMS)·의약품 자료보호 만료일 D-Day와 동일성분 기진입 경쟁 품목 수를 통합 반환합니다.
  - `GET /api/v1/updates/*` (5종): 인허가 변동(`/permits`), 문장 내 슬래시 보존 날짜 정규식 기반 허가사항 변경 타임라인(`/changes`), 심평원 고시 적용일별 약가·등락(`/pricing`), 향후 1·3·5년 특허·자료보호 만료 예정 탐색(`/exclusivity`, `unentered_only` 단독 품목 필터), 핵심 지표 요약(`/summary`)을 제공합니다.
  - `GET /api/v1/companies/*` (3종): 사업자등록번호(`biz_reg_no`) 기준 동일 법인의 복수 업허가(`entp_no`)를 통합한 제약사·CMO 디렉터리(`/companies`), 자사 허가 vs 타사 수탁생산(CMO) 분리 리포트·주력 약효군·최근 4개년 인허가 추세·활성/종료 분리 규제 현황(`/companies/{identifier}`, 미존재 시 `404 COMPANY_NOT_FOUND`), 파이프라인 탭별 품목 목록(`/companies/{identifier}/drugs`)을 제공합니다.

- **Track A — 실무 워치리스트 서버 필터 (Stateless Read-Only):**
  - `POST /api/v1/watchlist/updates`: 클라이언트의 Local-First 관심 목록(`WatchlistScope`: 품목 최대 300 · 성분 50 · 제약사 50)을 받아 `/updates` 4탭(`permits`/`changes`/`pricing`/`exclusivity`)의 교차 페이지네이션 목록(최대 `size=300` CSV 일괄 추출 지원)과 탭별 관심 건수를 반환합니다.
  - `POST /api/v1/watchlist/safety`: 동일 `WatchlistScope` 기준으로 안전 알림 센터 4탭(`recalls`/`supply-shortages`/`admin-dispositions`/`safety-letters`)의 필터링된 목록과 탭별 건수를 반환하며, 구조화 감사 로그(`yak.api.watchlist`)와 Redis 캐시를 적용합니다.

---

<!-- SYNC:ENDPOINTS:START -->
## 4. 전체 48개 엔드포인트 계약 목록

| 태그 | 메서드 | 경로 | 파라미터 | 응답 스키마 | 설명 |
| --- | :---: | --- | --- | --- | --- |
| `system` | `GET` | `/healthz` | - | `HealthResponse` | 컨테이너 생존 확인 |
| `system` | `GET` | `/readyz` | - | `ReadyResponse` | DB · Redis 준비 상태 확인 |
| `safety-center` | `GET` | `/api/v1/admin-dispositions` | active_only(query), drugs_only(query), q(query), page(query), size(query) | `AdminDispositionListResponse` | 식약처 의약품 등 행정처분 목록 조회 |
| `companies` | `GET` | `/api/v1/companies` | q(query), sort(query), has_cmo(query), has_new_or_comp(query), page(query), size(query) | `CompanyListResponse` | 제약사 · 수탁제조소(CMO) 디렉터리 검색 및 포트폴리오 규모별 랭킹 |
| `companies` | `GET` | `/api/v1/companies/{identifier}` | identifier(path) | `ApiResponse<CompanyDetailResponse>` | 제약사 종합 포트폴리오 · CMO 수탁 현황 · 인허가 추세 · 규제/수급 리포트 |
| `companies` | `GET` | `/api/v1/companies/{identifier}/drugs` | identifier(path), scope(query), etc_otc(query), q(query), sort(query), page(query), size(query) | `CompanyDrugsResponse` | 제약사 보유 파이프라인(정상·신약/대조약·취하) 및 타사 수탁생산(CMO) 품목 목록 |
| `diseases` | `GET` | `/api/v1/diseases/search` | q(query), page(query), size(query) | `DiseaseSearchResponse` | 상병코드 · 상병명 검색 |
| `diseases` | `GET` | `/api/v1/diseases/{disease_code}/drugs` | disease_code(path), active_only(query), page(query), size(query) | `DiseaseDrugsResponse` | 특정 상병코드의 연관 의약품 역조회 |
| `drugs` | `GET` | `/api/v1/drugs` | q(query), mode(query), etc_otc(query), is_active_permit(query), pay_type(query), has_dur_pregnancy(query), has_active_recall(query), atc_lvl4(query), ingr_code(query), is_bioeq(query), is_narcotic(query), is_rare_drug(query), has_monograph(query), is_safety_otc(query), has_bundle(query), has_patent(query), has_supply_shortage(query), is_supply_report_target(query), has_safety_letter(query), sort(query), page(query), size(query) | `DrugSearchResponse` | 의약품 통합 검색 (standard/smart) · 필터 · 유통 중/중지 Facet |
| `drugs` | `GET` | `/api/v1/drugs/autocomplete` | q(query), limit(query), active_only(query) | `ApiResponse<list[DrugAutocompleteItem]>` | 검색창 의약품 자동완성 |
| `drugs` | `GET` | `/api/v1/drugs/by-code/{code}` | code(path) | `ApiResponse<DrugByCodeResponse>` | 13자리 표준바코드 / 9자리 보험코드 역조회 |
| `drugs` | `POST` | `/api/v1/drugs/compare` | - | `ApiResponse<DrugCompareResponse>` | 다중 의약품 비교 (2~5개) |
| `drugs` | `POST` | `/api/v1/drugs/resolve-codes` | - | `ApiResponse<DrugResolveCodesResponse>` | 처방전 다중 코드(EDI·표준바코드·GS1-128·품목코드) 일괄 해석 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}` | item_seq(path) | `ApiResponse<DrugDetailResponse>` | 의약품 상세 히어로 · 특수의약품 · 안전 요약 · 탭 건수 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/admin-dispositions` | item_seq(path) | `ApiResponse<DrugAdminDispositionsResponse>` | 품목별 식약처 의약품 행정처분 이력 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/alternatives` | item_seq(path), group(query), sort(query), q(query), safe_subst_only(query), exclude_additives(query), cmo_key(query), page(query), size(query) | `DrugAlternativesResponse` | 대체가능 의약품 (동일성분 / 동일약효 2탭 · 절감액 · 페이징) |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/bundles` | item_seq(path) | `ApiResponse<DrugBundlesResponse>` | 묶음의약품(위수탁·동일 제조소 대표 및 쌍둥이약 클러스터) 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/diseases` | item_seq(path), q(query), parent_code(query), page(query), size(query) | `DrugDiseasesResponse` | 연관 상병코드 (대표 상병 + 하위 세부코드 계층 펼침 · 재검색) |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/dur` | item_seq(path) | `ApiResponse<DrugDurResponse>` | 품목 DUR 7종 상세 규칙 + 병용금기 상대 성분 요약 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/dur/combo-drugs` | item_seq(path), target_ingr_code(query), q(query), page(query), size(query) | `DrugDurComboDrugsResponse` | 병용금기 상대 성분에 해당하는 실제 국내 의약품 목록 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/easy-guide` | item_seq(path) | `ApiResponse<Optional[DrugEasyGuideResponse]>` | e약은요 환자용 쉬운 복약안내 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/exclusivity` | item_seq(path) | `ApiResponse<DrugExclusivityResponse>` | 독점권 보호·만료 통합 타임라인 (특허 · PMS 재심사 · 의약품 자료보호 · 경쟁 진입 현황) |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/ident` | item_seq(path) | `ApiResponse<Optional[DrugIdentResponse]>` | 낱알식별 상세 정보 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/ingredients` | item_seq(path) | `ApiResponse<DrugIngredientsResponse>` | 공식 주성분 · 파싱 성분/첨가제 · 원료약품 분량표 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/market-spectrum` | item_seq(path) | `ApiResponse<DrugMarketSpectrumResponse>` | 동일 주성분·함량(ingr_code) 약가 분포 스펙트럼 및 실제 제조소(CMO) 클러스터 맵 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/monographs` | item_seq(path), summary_only(query) | `ApiResponse<DrugMonographsResponse>` | 해외 FDA 19섹션 모노그래프 + 국문 요약 + 법적 출처 고지 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/organ-dosing` | item_seq(path) | `ApiResponse<DrugOrganDosingResponse>` | 신장애·간장애 투여 주의 발췌 (+ FDA 특수환자군 참고) |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/packages` | item_seq(path) | `ApiResponse<DrugPackagesResponse>` | 포장별 표준바코드 · 보험코드 · 급여/약가 목록 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/patents` | item_seq(path) | `ApiResponse<DrugPatentsResponse>` | 식약처 등재특허 · 국내 특허현황 및 존속만료일 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/price-history` | item_seq(path), edi_code(query) | `ApiResponse<DrugPriceHistoryResponse>` | 보험코드별 약가·급여 SCD Type 2 변동 시계열 (+ 직전 대비 증감) |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/recalls` | item_seq(path) | `ApiResponse<DrugRecallsResponse>` | 품목별 위해의약품 회수·판매중지 이력 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/revaluations` | item_seq(path) | `ApiResponse<DrugRevaluationsResponse>` | 식약처 의약품 재평가(문헌·생동·임상) 결과 이력 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/safety-letters` | item_seq(path) | `ApiResponse<DrugSafetyLettersResponse>` | 품목 연관 식약처 의약품 안전성 서한·속보 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/sections` | item_seq(path), doc_type(query), organ_only(query) | `ApiResponse<DrugSectionsResponse>` | 허가 원문 구조화 문단 조회 (EE/UD/NB/PN) |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/supply-shortages` | item_seq(path) | `ApiResponse<DrugSupplyShortagesResponse>` | 품목별 식약처 의약품 공급부족 보고 이력 조회 |
| `dur` | `POST` | `/api/v1/dur/check` | - | `ApiResponse<DurCheckResponse>` | 다제 처방 DUR 통합 점검 (2~20개: 병용금기 · 효능군중복 · 동일성분 · 개별 DUR) |
| `ident` | `GET` | `/api/v1/ident/search` | shape(query), color(query), print_text(query), line(query), dosage_form(query), active_only(query), page(query), size(query) | `PillIdentSearchResponse` | 알약 외형(모양·색상·분할선·각인·제형) 역검색 |
| `meta` | `GET` | `/api/v1/meta/filters` | - | `ApiResponse<FilterMetaResponse>` | 홈 통계 · 기준일 · 필터 드롭다운 옵션 조회 |
| `recalls` | `GET` | `/api/v1/recalls` | active_only(query), q(query), page(query), size(query) | `RecallListResponse` | 전체 위해의약품 회수·판매중지 목록 조회 |
| `safety-letters` | `GET` | `/api/v1/safety-letters` | q(query), page(query), size(query) | `SafetyLetterListResponse` | 식약처 의약품 안전성 서한·속보 전체 목록 및 키워드 검색 |
| `safety-center` | `GET` | `/api/v1/supply-shortages` | recent_only(query), q(query), page(query), size(query) | `SupplyShortageListResponse` | 식약처 의약품 공급부족 보고 목록 조회 |
| `updates` | `GET` | `/api/v1/updates/changes` | days(query), category(query), active_only(query), q(query), page(query), size(query) | `UpdatesChangesResponse` | 허가사항 변경 현황 및 항목별 날짜 타임라인 |
| `updates` | `GET` | `/api/v1/updates/exclusivity` | horizon_months(query), barrier(query), unentered_only(query), q(query), page(query), size(query) | `UpdatesExclusivityResponse` | 특허 · 의약품 자료보호 만료 예정 품목 현황 |
| `updates` | `GET` | `/api/v1/updates/permits` | kind(query), days(query), etc_otc(query), only_new_or_comp(query), q(query), page(query), size(query) | `UpdatesPermitsResponse` | 신규 허가 · 취하/취소 품목 변동 목록 |
| `updates` | `GET` | `/api/v1/updates/pricing` | apply_date(query), days(query), pay_type(query), q(query), page(query), size(query) | `UpdatesPricingResponse` | 심평원 약가 고시 적용일별 품목 및 상한가 변동 현황 |
| `updates` | `GET` | `/api/v1/updates/summary` | - | `ApiResponse<UpdatesSummaryResponse>` | 허가 · 약가 · 특허 만료 변동 현황 핵심 지표 요약 |
| `watchlist` | `POST` | `/api/v1/watchlist/safety` | - | `WatchlistSafetyResponse` | 관심 목록(품목·성분·제약사) 기반 회수·공급부족·행정처분·안전성 서한 필터링 |
| `watchlist` | `POST` | `/api/v1/watchlist/updates` | - | `WatchlistUpdatesResponse` | 관심 목록(품목·성분·제약사) 기반 허가·변경·약가·독점권 변동 필터링 |
<!-- SYNC:ENDPOINTS:END -->
