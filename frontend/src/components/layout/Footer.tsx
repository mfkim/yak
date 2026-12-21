import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { formatDate } from "@/lib/format";
import { YakLogo } from "./YakLogo";

export function Footer() {
  const metaQuery = useQuery({
    queryKey: queryKeys.metaFilters(),
    staleTime: 10 * 60_000,
    retry: false,
    queryFn: async () =>
      unwrapApi(await apiClient.GET("/api/v1/meta/filters")).data,
  });

  const meta = metaQuery.data;
  const freshnessItems = meta
    ? ([
        meta.latest_permit_date
          ? `허가 ${formatDate(meta.latest_permit_date)}`
          : null,
        meta.latest_price_apply_date
          ? `약가고시 ${formatDate(meta.latest_price_apply_date)}`
          : null,
        meta.latest_recall_date
          ? `회수 ${formatDate(meta.latest_recall_date)}`
          : null,
        meta.latest_shortage_date
          ? `공급부족 ${formatDate(meta.latest_shortage_date)}`
          : null,
        meta.latest_safety_letter_date
          ? `안전성서한 ${formatDate(meta.latest_safety_letter_date)}`
          : null,
      ].filter(Boolean) as string[])
    : [];

  return (
    <footer className="mt-16 border-t border-line bg-white">
      <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-wrap items-center gap-5">
            <YakLogo size="sm" />
            <nav
              aria-label="푸터 링크"
              className="flex flex-wrap gap-4 text-xs text-slate-500"
            >
              <Link to="/drugs" className="hover:text-slate-900">
                통합 검색
              </Link>
              <Link to="/drugs/advanced" className="hover:text-slate-900">
                상세 검색
              </Link>
              <Link to="/ident" className="hover:text-slate-900">
                낱알 식별
              </Link>
              <Link to="/dur" className="hover:text-slate-900">
                다제 DUR 점검
              </Link>
              <Link to="/diseases" className="hover:text-slate-900">
                상병 역검색
              </Link>
              <Link to="/updates" className="hover:text-slate-900">
                허가·약가 변동
              </Link>
              <Link to="/companies" className="hover:text-slate-900">
                제약사·CMO
              </Link>
              <Link to="/recalls" className="hover:text-slate-900">
                회수·판매중지
              </Link>
              <Link to="/safety-letters" className="hover:text-slate-900">
                안전성 서한·속보
              </Link>
            </nav>
          </div>
          <p className="text-xs font-medium text-slate-500">
            공공데이터 출처: 식약처(MFDS) · 심평원(HIRA) · KPIS · KCD · U.S. NLM · openFDA
          </p>
        </div>

        {freshnessItems.length > 0 && (
          <div className="mt-4 flex flex-wrap items-center gap-x-2 gap-y-1 rounded-xl bg-slate-50/90 px-3 py-2 text-[11px] text-slate-500 dark:bg-slate-800/60">
            <span className="font-semibold text-slate-700">최신 데이터 기준</span>
            <span className="font-mono">{freshnessItems.join(" · ")}</span>
          </div>
        )}

        <div className="mt-4 space-y-1.5 border-t border-slate-100 pt-4 text-[11px] leading-relaxed text-slate-400">
          <p>
            국내 허가·낱알·DUR·회수·약가·표준코드·상병 정보는 식품의약품안전처,
            건강보험심사평가원, 의약품관리종합정보센터(KPIS) 및 통계청(KCD)이 개방한
            공공저작물(공공누리)을 출처 표시 조건에 따라 활용합니다.
          </p>
          <p>
            This product uses publicly available data from the U.S. National Library of
            Medicine (NLM), National Institutes of Health, Department of Health and Human
            Services; NLM is not responsible for the product and does not endorse or
            recommend this or any other product. OpenFDA drug label content is provided
            by the U.S. FDA under CC0 1.0 Public Domain.
          </p>
          <p>
            본 서비스가 제공하는 모든 의약품 정보는 참고 자료이며 의학적 진단·처방·복약
            지도를 대체하지 않습니다. 치료 및 복약 결정은 반드시 의사 또는 약사와
            상담하시기 바랍니다.
          </p>
        </div>
      </div>
    </footer>
  );
}
