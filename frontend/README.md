# yak Frontend — React 19 의약품 조제 · 시장 인텔리전스 SPA

<!-- SYNC:META:START -->
> **최종 동기화:** 2026-12-21 12:06:48 KST · React 19 · TypeScript · Vite 8 · Tailwind CSS v4 · TanStack Query v5 · Zustand · Oxlint
<!-- SYNC:META:END -->

백엔드 FastAPI OpenAPI 스키마(`src/api/schema.d.ts`)와 1:1 정적 타입으로 결합된 YAK 웹 클라이언트입니다.

## 1. 주요 라우트 구성 (`src/App.tsx`)

| 경로 | 페이지 컴포넌트 | 핵심 기능 |
| --- | --- | --- |
| `/` | `HomePage` | 통합 자동완성·연관 검색(`mode=smart`), 실무 주요 품목/질환 예시 칩, 최신 회수·안전성 서한 브리핑 |
| `/drugs`, `/drugs/advanced` | `SearchPage`, `AdvancedDrugSearchPage` | 다중 조건 필터, 유통 중/중지 Facet, DUR 점검함·비교함 즉시 담기 |
| `/drugs/:itemSeq` | `DrugDetailPage` | 상세 히어로(반알 분할·산제 분쇄 신호등, 업체 리포트 직결), 7탭 상세 정보, 약가·CMO 스펙트럼, 원클릭 안심 대체조제·주의 첨가제 제외 필터 |
| `/ident` | `PillIdentPage` | 모양·색상·제형·분할선·각인 기반 낱알 식별 역검색 |
| `/dur` | `DurCheckPage` | 단일 통합 입력창(약품명/코드/EMR 다중 줄 붙여넣기/핸드 스캐너/카메라 바코드 스캔), 병용금기·효능군/동일성분 중복·산제/분할 적합성 일괄 판정, 최근 점검 내역(`useDurHistoryStore`) |
| `/compare` | `ComparePage` | 최대 5개 의약품 스펙·상한가·동일제조·산제/분할선·주의 첨가제·특허·DUR 매트릭스 비교 |
| `/diseases` | `DiseaseSearchPage` | KCD-8 상병코드·질환명 기반 연관 의약품 역조회 |
| `/updates` | `UpdatesPage` | 허가·약가 변동 현황 (인허가 변동 · 허가사항 변경 타임라인 · 심평원 약가 고시 · 특허/독점 만료 탐색, `/radar` 리다이렉트 지원) |
| `/companies`, `/companies/:identifier` | `CompaniesPage`, `CompanyDetailPage` | 사업자등록번호 통합 제약사·CMO 디렉터리, 자사 허가 vs 타사 수탁(CMO) 파이프라인·주력 약효군·4개년 허가 추세·규제 리포트 |
| `/recalls` 외 3개 경로 | `RecallsPage` | 회수·판매중지, 공급부족 보고(`/supply-shortages`), 행정처분(`/admin-dispositions`), 안전성 서한(`/safety-letters`) 통합 안전 알림 센터 |

## 2. 핵심 공통 모듈

- `src/api/schema.d.ts` & `src/api/types.ts`: `openapi-typescript@7.13.0` 자동 생성 스키마 및 엔드포인트별 입출력 타입 별칭
- `src/features/common/UnifiedDrugSearchBar.tsx` & `CameraBarcodeDialog.tsx` & `src/lib/barcodeDecoder.ts`: 자동완성·다중 코드 붙여넣기·USB 스캐너·실시간 카메라/사진 바코드(브라우저 `BarcodeDetector` + 자체 EAN-13 스캔라인 디코더 폴백) 통합 입력기
- `src/features/common/DispenseSignalBadges.tsx`: 경구 고형제 반알 분할·산제 분쇄 임상 신호등 배지
- `src/features/drug-detail/MarketSpectrumCard.tsx` & `ExclusivityTimelineBox.tsx`: 성분 약가 분포·제조소(CMO) 클릭 필터 및 독점권 만료 D-Day 타임라인
- `src/components/ui/DrugThumb.tsx` & `src/components/layout/RouteErrorBoundary.tsx`: `/mfds-img/` 비율 스마트 피팅·404 재깜빡임 방지 썸네일 및 라우트 단위 런타임 오류 복구 경계

## 3. 개발 서버 실행 및 검증 명령

```bash
# 로컬 개발 서버 (:5173)
npm run dev

# OpenAPI 스키마 변경 시 타입 동기화 (프로젝트 루트 기준)
npx --yes openapi-typescript@7.13.0 ./openapi.tmp.json -o src/api/schema.d.ts

# 린트(Oxlint 경고 0건) · 타입체크 · 프로덕션 빌드 검증
npm run lint
npx tsc -b --noEmit
npm run build
```
