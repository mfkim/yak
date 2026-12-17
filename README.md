# yak — 정식 공공 API 기반 의약품 통합 정보 플랫폼

식약처(MFDS 24개 테이블) · 심평원(HIRA 6개 테이블) · 통계청(KCD) 및 미국 NIH NLM RxNorm(비독점) · FDA openFDA(2개 테이블) 정식 REST API를 통합해, 다중 조건 검색·낱알식별·허가원문(표 보존 및 공식 PDF)·위수탁 묶음·대체약 약가 비교·독립 상병코드 계층 조회·정량 기준 결합 DUR 점검·수급불안정(공급부족/보고대상)·행정처분·회수·안전성 서한·등재특허·재평가·해외 임상 모노그래프를 제공하는 의약품 정보 플랫폼입니다.

## 아키텍처 요약

- **4-Schema 78개 DB 오브젝트 & 35개 API:** `ops`(2) → `src`(32) → `core`(8) → `gold`(보조 5 + 마트 5 + 서빙 26 = 36), `yak_api` 읽기 전용 격리, `REFRESH MATERIALIZED VIEW CONCURRENTLY` 및 Redis `yak:cache:ver` O(1) 세대 무효화.
- **7탭 상세 구조 & 4탭 안전·수급 센터:** 고대비 캡슐형 임상 배지, 독립 `상병코드` 탭(하위 세부 완전코드 펼침), `회수·판매중지` · `공급부족 보고` · `행정처분` · `안전성 서한` 통합 안전·수급 센터 제공.

## 상세 설계 문서

- [`docs/api_spec.md`](docs/api_spec.md) — 백엔드 35개 엔드포인트(시스템 2 + `/api/v1/*` 33개) 명세서
- [`docs/table_structure_guide.md`](docs/table_structure_guide.md) — 4계층 78개 DB 오브젝트 의존성 가이드
- [`docs/schema_spec.md`](docs/schema_spec.md) — PostgreSQL 18 실DB 카탈로그 자동 추출 전체 컬럼·제약 명세서
- [`docs/refresh_plan.md`](docs/refresh_plan.md) — 4계층 무인 정기 배치 스케줄
