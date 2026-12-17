# yak 백엔드 API 명세서 (Backend · Frontend 공용 계약서)

> **최종 동기화:** 2026-12-17 16:51:07 KST · FastAPI `app.openapi()` 교차 검증 완료
> **데이터 범위:** `gold` 스키마 26개 서빙 뷰(+ 보조 뷰 5종) 매핑 — **총 35개 엔드포인트 (시스템 2 + `/api/v1/*` 33개)**

---

## 전체 35개 엔드포인트 요약

| 구분 | 메서드 · 경로 | 매핑 `gold` 뷰 | 설명 |
| --- | --- | --- | --- |
| 시스템 | `GET /healthz`, `GET /readyz` | `v_drug_master` | 컨테이너 생존 및 PostgreSQL(`yak_api`)·Redis 준비 점검 |
| 메타 | `GET /api/v1/meta/filters` | `v_drug_master`, `v_drug_ident` | 홈 추천어·낱알 식별 필터 옵션·전체 품목 건수 |
| 검색·비교 | `GET /api/v1/drugs` 외 3종 | `v_drug_master`, `v_drug_detail` | 다중 어절 `AND` 검색, `ingr_code`·전 단계 `atc_lvl4`·`has_supply_shortage`·`is_supply_report_target` 필터, 자동완성, 바코드/EDI 역조회, 2~5품목 비교 |
| 상세·허가·FDA | `GET /api/v1/drugs/{item_seq}` 외 6종 | `v_drug_detail`, `v_drug_sections`, `v_drug_monographs` | 상세 히어로, 낱알식별, e약은요, 주성분/첨가제/분량표, XML 표 보존 허가원문, 신·간장애 주의, FDA 19섹션 모노그래프 |
| 급여·대체·묶음 | `GET /api/v1/drugs/{item_seq}/packages` 외 3종 | `v_drug_code_packages`, `v_drug_alternatives`, `v_drug_bundles` | 바코드·EDI 포장 목록, SCD2 약가 이력, 동일성분/동일약효 대체약, 위수탁 동일제조소 묶음 |
| DUR·상병·규제·수급 | `GET /api/v1/drugs/{item_seq}/dur` 외 8종 | `v_drug_dur_details`, `v_drug_diseases`, `v_drug_supply_shortages`, `v_drug_admin_dispositions` | 성분 정량 기준(임부 1·2등급/최대용량/기간/연령) 결합 DUR, 병용금기 품목, 계층형 상병코드, 공급부족 보고, 행정처분, 회수, 안전성 서한, 등재특허, 재평가 |
| 역검색·안전센터 | `GET /api/v1/recalls`, `/supply-shortages`, `/admin-dispositions`, `/safety-letters` 외 4종 | `v_drug_recalls`, `v_drug_supply_shortages`, `v_admin_dispositions`, `v_safety_letters` | 낱알 외형 역검색, 상병 사전·치료약 역검색, 다제 DUR 점검(2~20품목), 안전·수급 센터 4대 공지 목록 |
