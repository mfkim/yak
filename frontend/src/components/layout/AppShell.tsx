import { useEffect } from "react";
import { Outlet, useLocation } from "react-router-dom";
import { usePageMeta } from "@/hooks/usePageMeta";
import { FloatingTrayBar } from "./FloatingTrayBar";
import { Footer } from "./Footer";
import { RouteErrorBoundary } from "./RouteErrorBoundary";
import { TopHeader } from "./TopHeader";

const ROUTE_PAGE_META: Record<string, { title: string; description: string }> = {
  "/": {
    title: "YAK · 의약품 통합 검색 · 조제/DUR · 제약 시장 분석",
    description:
      "식약처·심평원·FDA 공식 공공데이터 기반 의약품 통합 검색, 다제 DUR 점검, 반알 분할·산제 분쇄 판정, 안심 대체조제, 약가·CMO·특허 변동 분석 플랫폼.",
  },
  "/drugs": {
    title: "의약품 통합 검색 | YAK",
    description:
      "약품명·성분명·보험코드(EDI)·표준바코드(KD)로 국내 허가 의약품을 빠르게 검색합니다.",
  },
  "/drugs/advanced": {
    title: "의약품 상세 필터 검색 | YAK",
    description:
      "전문/일반, 급여, 생동성·대조약, 마약류·희귀약, DUR·회수·공급부족 조건으로 정밀 검색합니다.",
  },
  "/ident": {
    title: "알약 낱알 식별 검색 | YAK",
    description:
      "알약 모양·색상·분할선·각인 문자로 정제와 캡슐 의약품을 즉시 식별합니다.",
  },
  "/dur": {
    title: "다제 처방 DUR 점검 · 분할/분쇄 판정 | YAK",
    description:
      "EMR 다중 붙여넣기와 바코드 스캔으로 병용금기·효능군 중복·동일성분 중복·반알 분할 및 산제 분쇄 가능 여부를 일괄 점검합니다.",
  },
  "/compare": {
    title: "의약품 비교 매트릭스 | YAK",
    description:
      "최대 5개 의약품의 주성분·상한가·동일 제조소·분할/분쇄 신호·주의 첨가제·특허·DUR 정보를 비교합니다.",
  },
  "/diseases": {
    title: "KCD-8 상병코드 의약품 역검색 | YAK",
    description:
      "통계청 KCD-8 상병코드와 질환명으로 연관 허가 의약품을 역조회합니다.",
  },
  "/updates": {
    title: "허가 · 약가 · 특허 변동 현황 | YAK",
    description:
      "국내 의약품 신규 허가·취하, 허가사항 변경 타임라인, 심평원 약가 고시 등락, 특허·자료보호 만료 일정을 모니터링합니다.",
  },
  "/companies": {
    title: "제약사 · CMO 수탁제조소 디렉터리 | YAK",
    description:
      "사업자등록번호 기준으로 통합된 국내 제약사·수탁제조소(CMO) 포트폴리오와 규제 현황을 탐색합니다.",
  },
  "/recalls": {
    title: "위해의약품 회수 · 판매중지 알림 | YAK",
    description:
      "식약처 공식 위해의약품 회수·판매중지 명령 최신 이력을 확인합니다.",
  },
  "/supply-shortages": {
    title: "의약품 공급부족 보고 현황 | YAK",
    description:
      "식약처 의약품 공급부족 보고 이력과 동일성분 안심 대체 의약품을 확인합니다.",
  },
  "/admin-dispositions": {
    title: "의약품 행정처분 현황 | YAK",
    description:
      "식약처 의약품 등 행정처분 최신 내역과 연관 허가 의약품을 조회합니다.",
  },
  "/safety-letters": {
    title: "의약품 안전성 서한 · 속보 | YAK",
    description:
      "식약처 공식 의약품 안전성 서한·속보 공지와 연관 품목 목록을 확인합니다.",
  },
};

export function AppShell() {
  const { pathname } = useLocation();
  const routeMeta = ROUTE_PAGE_META[pathname] ?? ROUTE_PAGE_META["/"];

  usePageMeta({
    title: routeMeta.title,
    description: routeMeta.description,
    canonicalPath: pathname,
  });

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "instant" });
  }, [pathname]);

  return (
    <div className="flex min-h-dvh flex-col bg-surface text-slate-900">
      <TopHeader />
      <main className="min-w-0 flex-1">
        <RouteErrorBoundary key={pathname}>
          <Outlet />
        </RouteErrorBoundary>
      </main>
      <Footer />
      <FloatingTrayBar />
    </div>
  );
}
