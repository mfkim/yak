# yak — 정식 공공 API 기반 의약품 통합 정보 플랫폼

식약처(MFDS 21종) · 심평원(HIRA 5종) · 통계청(KCD) 및 미국 NIH NLM RxNorm(비독점) · FDA openFDA 정식 REST API를 통합해, 다중 조건 검색·낱알식별·허가원문(표 보존 및 공식 PDF)·위수탁 묶음(동일제조 쌍둥이약)·대체약 약가 비교·계층형 상병 조회·다제 DUR 처방점검·안전성 서한·등재특허·재평가·해외 임상 모노그래프를 제공하는 의약품 정보 플랫폼입니다.

## 핵심 특징

- **수동 CSV · 웹 크롤링 · 독점 어휘 배제:** 심평원 `약가마스터_의약품표준코드`·`상병마스터` REST API(최신 UDDI 자동 탐색) 기반 무인 파이프라인으로 운영되며, 제3자 저작권 리스크가 있는 WHO ATC 계층 트리(`RxClass`) 및 `/proprietary` 엔드포인트를 사용하지 않습니다.
- **4-Schema 70개 DB 오브젝트 & 31개 API:** `ops`(2) → `src`(28) → `core`(7) → `gold`(보조 5 + 마트 5 + 서빙 23 = 33) 계층 분리, `yak_api` 읽기 전용 계정 격리, `REFRESH MATERIALIZED VIEW CONCURRENTLY` 및 Redis `yak:cache:ver` 세대 무효화를 적용했습니다.
- **실무 중심 임상·청구 UX:** 다중 어절 교차 검색, 주성분코드·전 단계 ATC 코드 필터, 대표 상병 + 하위 세부 완전코드 계층 펼침, 위수탁 동일 제조소 묶음 비교, 회수·안전성 서한 통합 안전센터를 제공합니다.

## 주요 실행 및 검증 명령어

```bash
# 1) 초기 4-Schema DDL(00~07) 일괄 부트스트랩 및 적재 현황·마트 갱신
uv run yak init-db
uv run yak status
uv run yak refresh

# 2) 백엔드 린트 & 전체 회귀 테스트 (-W error 경고 0건 검증)
uv run ruff check src/ tests/
uv run pytest -W error -q

# 3) 프론트엔드 린트(oxlint) & 프로덕션 빌드(tsc -b && vite build)
cd frontend && npm run lint && npm run build

# 4) 프로덕션 컨테이너 빌드·기동 (compose.override.yaml 개발 모드 제외)
docker compose -f compose.yaml up -d --build
```

## 상세 설계 문서

- [`docs/api_spec.md`](docs/api_spec.md) — 백엔드 31개 엔드포인트(시스템 2 + `/api/v1/*` 29개) 및 출처 고지 명세서
- [`docs/table_structure_guide.md`](docs/table_structure_guide.md) — 4계층 70개 DB 오브젝트 아키텍처 및 도메인 연결 가이드
- [`docs/schema_spec.md`](docs/schema_spec.md) — PostgreSQL 18 실DB 카탈로그 자동 추출 전체 컬럼·제약·인덱스 명세서
- [`docs/refresh_plan.md`](docs/refresh_plan.md) — 4계층 무인 정기 배치 스케줄 및 백업·아카이브 운영 계획서
