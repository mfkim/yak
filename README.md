# yak — 100% 정식 공공 API 기반 의약품 통합 정보 플랫폼

식약처(MFDS 21종) · 심평원(HIRA 5종) · 통계청(KCD-8) 및 미국 NIH NLM RxNorm(비독점) · FDA openFDA 정식 REST API만 통합해, 검색·낱알식별·허가원문(표 보존 및 공식 PDF)·위수탁 묶음(동일제조 쌍둥이약)·대체약 약가 비교·다제 DUR 처방점검·안전성 서한·등재특허·재평가·해외 임상 모노그래프를 제공하는 의약품 정보 플랫폼입니다.

## 핵심 특징

- **수동 CSV · 웹 크롤링 · 독점 라이선스 Zero:** 수동 `StdCdList.csv`를 심평원 `약가마스터_의약품표준코드` REST API(최신 UDDI 자동 탐색)로 완전 대체하고, 비공식 크롤링 및 제3자 저작권 제한 어휘를 모두 배제한 상업적 클린 아키텍처입니다.
- **4-Schema 69개 DB 오브젝트 & 31개 API:** `ops`(2) → `src`(28) → `core`(7) → `gold`(보조 4 + 마트 5 + 서빙 23 = 32) 계층 분리 및 `REFRESH MATERIALIZED VIEW CONCURRENTLY` 무중단 갱신.
- **Druginfo 핵심 실무 커버리지 확보:** 식약처 XML 표(`<table>`) 살균 렌더링, 현행 원문 PDF 다운로드(`/pbp/cmn/pdf/drb/...`), 위수탁·동일제조소 묶음의약품, 긴급 안전성 서한·속보, 등재특허 만료일, 의약품 재평가 이력, OpenFDA 19섹션 모노그래프를 통합 제공합니다.

## 주요 실행 및 검증 명령어

```bash
uv run yak init-db
uv run yak status
uv run yak refresh
uv run ruff check src/ tests/
uv run pytest -W error -q
cd frontend && npm run lint && npm run build
```

## 상세 설계 문서

- [`docs/api_spec.md`](docs/api_spec.md) — 백엔드 31개 엔드포인트(시스템 2 + `/api/v1/*` 29개) 명세서
- [`docs/table_structure_guide.md`](docs/table_structure_guide.md) — 4계층 69개 DB 오브젝트 아키텍처 가이드
- [`docs/schema_spec.md`](docs/schema_spec.md) — PostgreSQL 18 실DB 카탈로그 자동 추출 전체 스키마 명세서
- [`docs/refresh_plan.md`](docs/refresh_plan.md) — 4계층 완전 무인 정기 배치 계획서
