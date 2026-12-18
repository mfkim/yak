# yak 백엔드 API 명세서 (Backend · Frontend 공용 계약서)

> **최종 동기화:** 2026-12-18 22:28:51 KST · FastAPI `app.openapi()` 교차 검증 완료
> **데이터 범위:** `gold` 스키마 31개 뷰(`yak_api` 읽기 전용 격리) 매핑 — **총 35개 엔드포인트 (시스템 2 + `/api/v1/*` 33개)**

## 1. 공통 규약 (에이전트 · 프론트엔드 필독)

- **타입 생성 원본:** `frontend/src/api/schema.d.ts`는 FastAPI `app.openapi()`에서 `openapi-typescript@7.13.0`로 자동 생성합니다.
- **캐시 무효화:** Redis 키에 `yak:cache:ver` 세대 번호를 포함해 배치/DDL 갱신 직후 `INCR` 1회로 O(1) 일괄 무효화합니다.
- **이미지 단일 계약 & 프록시:** 상세·목록 모두 단일 대표 이미지(`item_image` / `big_image_url`, `image_gallery` 미사용)를 사용하며, 브라우저는 Nginx `/mfds-img/` 캐시 프록시로 식약처 이미지를 조회합니다.
- **최근 주요 응답 보강 (2026-12-18):**
  - `GET /api/v1/drugs`: 요약 카드에 `route`, `form_name` 포함 (비정제 모노톤 아이콘 분기용).
  - `GET /api/v1/drugs/{item_seq}/price-history`: `subst_possible_label`, `latest_*`, `code_transitions`(0원 삭제 구코드 분리), 자기참조 `prev_edi_code == edi_code` 제거.
  - `GET /api/v1/drugs/{item_seq}/dur` & `POST /api/v1/dur/check`: 병용금기 적용 조건 `remark`(한자 단위 `1週→1주`·따옴표·마침표 공백 정제) 노출.
  - `GET /api/v1/drugs/{item_seq}/easy-guide`: 식약처 원문 연속 중복 증상 구절(`clean_easy_guide_text`) 자동 정제.

## 2. 전체 35개 엔드포인트 계약 목록

| 태그 | 메서드 | 경로 | 파라미터 | 응답 스키마 | 설명 |
| --- | :---: | --- | --- | --- | --- |
| `system` | `GET` | `/healthz` | - | `HealthResponse` | 컨테이너 생존 확인 |
| `system` | `GET` | `/readyz` | - | `ReadyResponse` | DB · Redis 준비 상태 확인 |
| `safety-center` | `GET` | `/api/v1/admin-dispositions` | active_only(query), drugs_only(query), q(query), page(query), size(query) | `AdminDispositionListResponse` | 식약처 의약품 등 행정처분 목록 조회 |
| `diseases` | `GET` | `/api/v1/diseases/search` | q(query), page(query), size(query) | `DiseaseSearchResponse` | 상병코드 · 상병명 검색 |
| `diseases` | `GET` | `/api/v1/diseases/{disease_code}/drugs` | disease_code(path), active_only(query), page(query), size(query) | `DiseaseDrugsResponse` | 특정 상병코드의 연관 의약품 역조회 |
| `drugs` | `GET` | `/api/v1/drugs` | q(query), mode(query), etc_otc(query), is_active_permit(query), pay_type(query), has_dur_pregnancy(query), has_active_recall(query), atc_lvl4(query), ingr_code(query), is_bioeq(query), is_narcotic(query), is_rare_drug(query), has_monograph(query), is_safety_otc(query), has_bundle(query), has_patent(query), has_supply_shortage(query), is_supply_report_target(query), has_safety_letter(query), sort(query), page(query), size(query) | `DrugSearchResponse` | 의약품 통합 검색 (standard/smart) · 필터 · 유통 중/중지 Facet |
| `drugs` | `GET` | `/api/v1/drugs/autocomplete` | q(query), limit(query), active_only(query) | `ApiResponse_list_DrugAutocompleteItem__` | 검색창 의약품 자동완성 |
| `drugs` | `GET` | `/api/v1/drugs/by-code/{code}` | code(path) | `ApiResponse_DrugByCodeResponse_` | 13자리 표준바코드 / 9자리 보험코드 역조회 |
| `drugs` | `POST` | `/api/v1/drugs/compare` | - | `ApiResponse_DrugCompareResponse_` | 다중 의약품 나란히 비교 (2~5개) |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}` | item_seq(path) | `ApiResponse_DrugDetailResponse_` | 의약품 상세 히어로 · 특수의약품 · 안전 요약 · 탭 건수 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/admin-dispositions` | item_seq(path) | `ApiResponse_DrugAdminDispositionsResponse_` | 품목별 식약처 의약품 행정처분 이력 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/alternatives` | item_seq(path), group(query), sort(query), q(query), page(query), size(query) | `DrugAlternativesResponse` | 대체가능 의약품 (동일성분 / 동일약효 2탭 · 절감액 · 페이징) |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/bundles` | item_seq(path) | `ApiResponse_DrugBundlesResponse_` | 묶음의약품(위수탁·동일 제조소 대표 및 쌍둥이약 클러스터) 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/diseases` | item_seq(path), q(query), parent_code(query), page(query), size(query) | `DrugDiseasesResponse` | 연관 상병코드 (대표 상병 + 하위 세부코드 계층 펼침 · 재검색) |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/dur` | item_seq(path) | `ApiResponse_DrugDurResponse_` | 품목 DUR 7종 상세 규칙 + 병용금기 상대 성분 요약 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/dur/combo-drugs` | item_seq(path), target_ingr_code(query), q(query), page(query), size(query) | `DrugDurComboDrugsResponse` | 병용금기 상대 성분에 해당하는 실제 국내 의약품 목록 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/easy-guide` | item_seq(path) | `ApiResponse_Union_DrugEasyGuideResponse__NoneType__` | e약은요 환자용 쉬운 복약안내 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/ident` | item_seq(path) | `ApiResponse_Union_DrugIdentResponse__NoneType__` | 낱알식별 상세 정보 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/ingredients` | item_seq(path) | `ApiResponse_DrugIngredientsResponse_` | 공식 주성분 · 파싱 성분/첨가제 · 원료약품 분량표 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/monographs` | item_seq(path), summary_only(query) | `ApiResponse_DrugMonographsResponse_` | 해외 FDA 19섹션 모노그래프 + 국문 요약 + 법적 출처 고지 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/organ-dosing` | item_seq(path) | `ApiResponse_DrugOrganDosingResponse_` | 신장애·간장애 투여 주의 발췌 (+ FDA 특수환자군 참고) |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/packages` | item_seq(path) | `ApiResponse_DrugPackagesResponse_` | 포장별 표준바코드 · 보험코드 · 급여/약가 목록 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/patents` | item_seq(path) | `ApiResponse_DrugPatentsResponse_` | 식약처 등재특허 · 국내 특허현황 및 존속만료일 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/price-history` | item_seq(path), edi_code(query) | `ApiResponse_DrugPriceHistoryResponse_` | 보험코드별 약가·급여 SCD Type 2 변동 시계열 (+ 직전 대비 증감) |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/recalls` | item_seq(path) | `ApiResponse_DrugRecallsResponse_` | 품목별 위해의약품 회수·판매중지 이력 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/revaluations` | item_seq(path) | `ApiResponse_DrugRevaluationsResponse_` | 식약처 의약품 재평가(문헌·생동·임상) 결과 이력 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/safety-letters` | item_seq(path) | `ApiResponse_DrugSafetyLettersResponse_` | 품목 연관 식약처 의약품 안전성 서한·속보 조회 |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/sections` | item_seq(path), doc_type(query), organ_only(query) | `ApiResponse_DrugSectionsResponse_` | 허가 원문 구조화 문단 조회 (EE/UD/NB/PN) |
| `drugs` | `GET` | `/api/v1/drugs/{item_seq}/supply-shortages` | item_seq(path) | `ApiResponse_DrugSupplyShortagesResponse_` | 품목별 식약처 의약품 공급부족 보고 이력 조회 |
| `dur` | `POST` | `/api/v1/dur/check` | - | `ApiResponse_DurCheckResponse_` | 다제 처방 DUR 통합 점검 (2~20개: 병용금기 · 효능군중복 · 동일성분 · 개별 DUR) |
| `ident` | `GET` | `/api/v1/ident/search` | shape(query), color(query), print_text(query), line(query), dosage_form(query), active_only(query), page(query), size(query) | `PillIdentSearchResponse` | 알약 외형(모양·색상·분할선·각인·제형) 역검색 |
| `meta` | `GET` | `/api/v1/meta/filters` | - | `ApiResponse_FilterMetaResponse_` | 홈 통계 · 기준일 · 필터 드롭다운 옵션 조회 |
| `recalls` | `GET` | `/api/v1/recalls` | active_only(query), q(query), page(query), size(query) | `RecallListResponse` | 전체 위해의약품 회수·판매중지 목록 조회 |
| `safety-letters` | `GET` | `/api/v1/safety-letters` | q(query), page(query), size(query) | `SafetyLetterListResponse` | 식약처 의약품 안전성 서한·속보 전체 목록 및 키워드 검색 |
| `safety-center` | `GET` | `/api/v1/supply-shortages` | recent_only(query), q(query), page(query), size(query) | `SupplyShortageListResponse` | 식약처 의약품 공급부족 보고 목록 조회 |
