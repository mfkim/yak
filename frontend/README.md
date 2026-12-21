# yak Frontend — React 19 의약품 조제 · 시장 인텔리전스 SPA

<p align="left">
  <img src="https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react&logoColor=black" alt="React 19" />
  <img src="https://img.shields.io/badge/TypeScript-7-3178C6?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript 7" />
  <img src="https://img.shields.io/badge/Vite-8-646CFF?style=flat-square&logo=vite&logoColor=white" alt="Vite 8" />
  <img src="https://img.shields.io/badge/Tailwind_CSS-v4-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white" alt="Tailwind CSS v4" />
  <img src="https://img.shields.io/badge/TanStack_Query-v5-FF4154?style=flat-square&logo=reactquery&logoColor=white" alt="TanStack Query v5" />
  <img src="https://img.shields.io/badge/Zustand-5-443E38?style=flat-square" alt="Zustand 5" />
  <img src="https://img.shields.io/badge/Oxlint-0_Warnings-22C55E?style=flat-square" alt="Oxlint" />
</p>

<!-- SYNC:META:START -->
> **최종 동기화:** 2026-12-21 22:06:43 KST · React 19 · TypeScript · Vite 8 · Tailwind CSS v4 · TanStack Query v5 · Zustand · Oxlint
<!-- SYNC:META:END -->

백엔드 FastAPI OpenAPI 스키마(`src/api/schema.d.ts`)와 `openapi-fetch`로 1:1 정적 타입 결합된 YAK 웹 클라이언트입니다.

---

## 1. 주요 라우트 구성 (`src/App.tsx`)

| 경로 | 페이지 컴포넌트 | 핵심 기능 |
| --- | --- | --- |
| `/` | `HomePage` | 통합 자동완성·연관 검색(`/`·`Ctrl/Cmd+K` 단축키, 최근 본 약·최근 검색어 드롭다운), 최근 본 약·관심 목록 빠른 스트립, 허가·약가·특허 변동 요약, 최신 회수·안전성 서한 브리핑 |
| `/drugs`, `/drugs/advanced` | `SearchPage`, `AdvancedDrugSearchPage` | 다중 조건 필터, 유통 중/중지 Facet, DUR 점검함·비교함 즉시 담기 |
| `/drugs/:itemSeq` | `DrugDetailPage` | 상세 히어로(핵심 배지·보조 태그 분리, 반알 분할·산제 분쇄 신호등, 복약·실무 핵심 요약 1클릭 복사, A4 인쇄, 업체 리포트 직결, ★ 관심 품목/성분), `?tab=` URL 동기화 7탭 상세 정보, 약가·CMO 스펙트럼, 원클릭 안심 대체조제·주의 첨가제 제외 필터·CSV(최대 100건)·대체조제 통보 문구 복사 |
| `/ident` | `PillIdentPage` | 모양·색상·제형·분할선·각인 기반 낱알 식별 역검색 |
| `/dur` | `DurCheckPage` | 단일 통합 입력창(약품명/코드/EMR 다중 줄 붙여넣기/핸드 스캐너/카메라 바코드 스캔), 관심 품목 빠른 담기(`WatchlistQuickPicker`), 병용금기·효능군/동일성분 중복·산제/분할 적합성 일괄 판정, 최근 점검 내역(`useDurHistoryStore`) |
| `/compare` | `ComparePage` | 최대 5개 의약품 스펙·상한가·동일제조·산제/분할선·주의 첨가제·특허·DUR 매트릭스 비교, 관심 품목 빠른 담기(`WatchlistQuickPicker`), 전체 CSV 내보내기 |
| `/diseases` | `DiseaseSearchPage` | KCD-8 상병코드·질환명 기반 연관 의약품 역조회 |
| `/updates` | `UpdatesPage` | 허가·약가 변동 현황 (인허가 변동 · 허가사항 변경 타임라인 · 심평원 약가 고시 · 특허/독점 만료 탐색, `[★ 내 관심만]` 필터, CSV 내보내기, `/radar` 리다이렉트 지원) |
| `/companies`, `/companies/:identifier` | `CompaniesPage`, `CompanyDetailPage` | 사업자등록번호 통합 제약사·CMO 디렉터리, ★ 관심 제약사, 자사 허가 vs 타사 수탁(CMO) 파이프라인·CSV(상위 100건)·주력 약효군·4개년 허가 추세·규제 리포트 |
| `/recalls` 외 3개 경로 | `RecallsPage` | 회수·판매중지, 공급부족 보고(`/supply-shortages`), 행정처분(`/admin-dispositions`), 안전성 서한(`/safety-letters`) 통합 안전 알림 센터 및 `[★ 내 관심만]` 필터 |

---

## 2. 디렉터리 구조 및 상태 관리 원칙

```text
frontend/src/
├── api/          # schema.d.ts(자동 생성), types.ts, client.ts(openapi-fetch + RFC 9457), queryKeys.ts
├── pages/        # 라우트별 Lazy-loaded 페이지 컴포넌트 13종
├── features/     # 도메인 기능 모듈 (common · search · drug-detail)
├── components/   # 공용 레이아웃(AppShell · TopHeader · FloatingTrayBar · RouteErrorBoundary) 및 UI 원자 컴포넌트
├── stores/       # Zustand 클라이언트 영속 상태 (useTrayStore: 비교함/DUR함 · useDurHistoryStore: 최근 점검 · useWatchlistStore: 관심 목록 · useRecentStore: 최근 본 약/검색어)
├── lib/          # 바코드 디코더(barcodeDecoder.ts), Excel CSV(csv.ts), 대체조제 문구(substNotice.ts), 복약 요약 복사(drugSummaryCopy.ts), 식약처/심평원/업체 유틸(mfds.ts, hira.ts, company.ts)
└── hooks/        # 공용 훅 (useDebounce · usePageMeta 등)
```

### 핵심 공통 모듈 및 UX 정책
- **서버 상태 vs 클라이언트 상태 분리:** 모든 API 응답은 TanStack Query v5(`queryKeys.ts`)로 캐싱하고, 브라우저 영속 상태(비교함 최대 5품목 · DUR 점검함 최대 20품목 · 워치리스트 품목 300/성분 50/제약사 50 · 최근 점검 이력 · 최근 본 약/검색어 · 라이트/다크 테마)만 Zustand/localStorage로 관리합니다.
- **실무 워치리스트 & Excel CSV (`WatchlistDrawer.tsx`, `WatchlistQuickPicker.tsx`, `CsvExportButton.tsx`, `lib/csv.ts`, `lib/substNotice.ts`):** 헤더 `★` 드로어에서 관심 품목·성분·제약사 관리, EDI 일괄 등록, JSON 백업/병합 복원, 전체 워치리스트 CSV(최대 300건) 및 DUR 점검함·비교함 바로 담기/실행을 지원하며, `/dur`·`/compare`에서는 `WatchlistQuickPicker`로 관심 품목을 개별/일괄 불러올 수 있습니다. CSV 내보내기에는 UTF-8 BOM, 코드값 텍스트 포맷(`="..."`), 분당/일일 추출 제한을 기본 적용합니다.
- **통합 바코드/코드 입력 (`UnifiedDrugSearchBar.tsx`, `CameraBarcodeDialog.tsx`, `barcodeDecoder.ts`):** 브라우저 `BarcodeDetector` API를 우선 사용하고, 미지원 브라우저(Safari 등)에서는 자체 EAN-13 스캔라인 디코더로 자동 폴백합니다.
- **이미지 · PDF 프록시 (`DrugThumb.tsx`, `MfdsPdfDialog.tsx`, `lib/mfds.ts`):** 모든 식약처 이미지(`/mfds-img/`)와 공식 PDF(`/mfds-pdf/view/`, `/mfds-pdf/download/`)는 Nginx(개발 시 Vite 프록시)를 경유해 교차 사이트 쿠키 경고·429·CORS를 차단합니다.
- **임상 신호등 & 인텔리전스 카드:** `DispenseSignalBadges.tsx`(분할/분쇄 분리 판정), `MarketSpectrumCard.tsx`(성분 약가 분포 · CMO 클릭 필터), `ExclusivityTimelineBox.tsx`(독점권 만료 D-Day).

---

## 3. 개발 서버 실행 및 검증 명령

```bash
# 로컬 개발 서버 (:5173, /api · /mfds-img · /mfds-pdf 자동 프록시)
npm run dev

# OpenAPI 스키마 변경 시 타입 동기화 (로컬 API 기동 상태 기준)
npm run gen:api

# 린트(Oxlint 경고 0건) · 타입체크 · 프로덕션 빌드 검증
npm run lint
npx tsc -b --noEmit
npm run build
```
