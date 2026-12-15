# yak — 정식 공공데이터 기반 의약품 통합 정보 플랫폼

식약처(MFDS) · 심평원(HIRA) · KPIS · 통계청(KCD-8) 및 미국 NIH NLM RxNorm(비독점) · FDA openFDA 공식 데이터만 통합해, 검색·식별·허가원문(표 보존 및 공식 PDF)·대체약 약가 비교·다제 DUR 처방점검·해외 임상 모노그래프를 제공하는 의약품 정보 플랫폼입니다.

## 핵심 특징

- **상업적 라이선스 클린 아키텍처:** 비공식 웹 크롤링 및 제3자 독점 어휘(`RxClass` WHO ATC, `/proprietary`)를 완전히 배제하고 100% 정식 개방 공공데이터만 사용합니다.
- **4-Schema 58개 DB 오브젝트 파이프라인:** `ops`(2) → `src`(23) → `core`(6) → `gold`(보조 4 + 마트 5 + 서빙 18 = 27) 계층 분리 및 `REFRESH MATERIALIZED VIEW CONCURRENTLY` 무중단 마트 갱신.
- **식약처 공식 XML 표(`<table>`) 보존 & PDF 링크 정규화:** 식약처 허가상세 XML 내 표 마크업을 `nh3`로 살균해 `content_html`로 렌더링하고, 원문 PDF 다운로드 경로를 `/pbp/cmn/pdf/drb/{item_seq}/{EE|UD|NB}` 현행 규격으로 정규화합니다.
- **공정 임상·유통 랭킹 (`rank_score`):** 정상 허가·급여·대조약·생동성·낱알식별 등 공식 지표를 결합해 국산 제네릭과 수입 오리지널 의약품을 공정하게 정렬합니다.

## 주요 실행 및 검증 명령어

```bash
uv run yak status
uv run yak refresh
uv run ruff check src/ tests/
uv run pytest -W error -q
cd frontend && npm run lint && npm run build
```

## 상세 설계 문서

- [`docs/api_spec.md`](docs/api_spec.md) — 백엔드 26개 엔드포인트(시스템 2 + `/api/v1/*` 24개) 및 출처 고지 계약서
- [`docs/table_structure_guide.md`](docs/table_structure_guide.md) — 4계층 58개 DB 오브젝트 아키텍처 및 조인 키 가이드
- [`docs/schema_spec.md`](docs/schema_spec.md) — PostgreSQL 18 실DB 카탈로그 자동 추출 전체 컬럼·제약·인덱스 명세서
- [`docs/refresh_plan.md`](docs/refresh_plan.md) — 4계층 정기 배치 스케줄 및 운영 계획서
