import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  AlertOctagon,
  AlertTriangle,
  ArrowLeft,
  ArrowUpRight,
  Award,
  BarChart3,
  Building2,
  Factory,
  RotateCcw,
  Search,
  ShieldCheck,
} from "lucide-react";
import { ApiError, apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import type { CompanyDrugsQuery } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { DrugThumb } from "@/components/ui/DrugThumb";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { ImeInput } from "@/components/ui/ImeInput";
import { Pagination } from "@/components/ui/Pagination";
import { Skeleton } from "@/components/ui/Skeleton";
import { CsvExportButton } from "@/features/common/CsvExportButton";
import { WatchlistButton } from "@/features/common/WatchlistButton";
import { useDebounce } from "@/hooks/useDebounce";
import { usePageMeta } from "@/hooks/usePageMeta";
import { cn } from "@/lib/cn";
import { formatBizRegNo, toCompanyPath } from "@/lib/company";
import { CSV_EXPLORE_MAX_ROWS, downloadCsv } from "@/lib/csv";
import { formatDate, formatNumber, formatPrice } from "@/lib/format";

type DrugScope = NonNullable<CompanyDrugsQuery["scope"]>;
type DrugSort = NonNullable<CompanyDrugsQuery["sort"]>;

export function CompanyDetailPage() {
  const { identifier = "" } = useParams();
  return <CompanyDetailView key={identifier} identifier={identifier} />;
}

function CompanyDetailView({ identifier }: { identifier: string }) {
  const navigate = useNavigate();
  const [scope, setScope] = useState<DrugScope>("own");
  const [etcOtc, setEtcOtc] = useState("");
  const [sort, setSort] = useState<DrugSort>("default");
  const [q, setQ] = useState("");
  const [page, setPage] = useState(1);
  const [bannerNotice, setBannerNotice] = useState<{
    text: string;
    tone: "info" | "warn";
  } | null>(null);

  function showNotice(text: string, tone: "info" | "warn" = "info") {
    setBannerNotice({ text, tone });
    window.setTimeout(() => {
      setBannerNotice((cur) => (cur?.text === text ? null : cur));
    }, 4500);
  }

  const debouncedQ = useDebounce(q.trim(), 220);

  const detailQuery = useQuery({
    queryKey:
      queryKeys.companies?.detail(identifier) ??
      (["companies", "detail", identifier] as const),
    enabled: Boolean(identifier),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/companies/{identifier}", {
          params: { path: { identifier } },
        }),
      ).data,
  });

  const resolvedKey = detailQuery.data?.profile.company_key ?? identifier;
  const companyProfile = detailQuery.data?.profile;
  const companyPortfolio = detailQuery.data?.portfolio;

  usePageMeta({
    title: companyProfile
      ? `${companyProfile.display_name} — 의약품 허가·CMO 수탁·규제 리포트 | YAK`
      : "제약사 · CMO 포트폴리오 리포트 | YAK",
    description:
      companyProfile && companyPortfolio
        ? `${companyProfile.display_name} 정상 허가 의약품 ${formatNumber(companyPortfolio.active_permit_count)}품목(전체 ${formatNumber(companyPortfolio.active_permit_count + companyPortfolio.inactive_permit_count)}품목), CMO 수탁 현황, 주력 약효군 및 규제 리포트.`
        : undefined,
    canonicalPath: `/companies/${encodeURIComponent(resolvedKey)}`,
  });

  const drugsParams: CompanyDrugsQuery = {
    scope,
    etc_otc: etcOtc || undefined,
    q: debouncedQ || undefined,
    sort,
    page,
    size: 15,
  };

  const drugsQuery = useQuery({
    queryKey:
      queryKeys.companies?.drugs(resolvedKey, drugsParams) ??
      (["companies", "detail", resolvedKey, "drugs", drugsParams] as const),
    enabled: Boolean(detailQuery.data),
    placeholderData: (prev) => prev,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/companies/{identifier}/drugs", {
          params: { path: { identifier: resolvedKey }, query: drugsParams },
        }),
      ),
  });

  if (detailQuery.isPending) {
    return (
      <div className="mx-auto max-w-6xl space-y-5 px-4 py-6 sm:px-6">
        <Skeleton className="h-7 w-36 rounded-lg" />
        <Skeleton className="h-44 w-full rounded-2xl" />
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <Skeleton className="h-64 rounded-2xl" />
          <Skeleton className="h-64 rounded-2xl" />
        </div>
        <Skeleton className="h-72 w-full rounded-2xl" />
      </div>
    );
  }

  if (detailQuery.isError) {
    const isNotFound =
      detailQuery.error instanceof ApiError && detailQuery.error.status === 404;
    return (
      <div className="mx-auto max-w-4xl px-4 py-12 sm:px-6">
        {isNotFound ? (
          <EmptyState
            title={`'${identifier}' 제약사 정보를 찾을 수 없습니다`}
            description="해외 원료·제조원 등 국내 품목허가권자가 아닌 경우 제약사 디렉터리에서 검색하거나 통합 검색을 이용해 주세요."
            action={
              <div className="flex flex-wrap items-center justify-center gap-2">
                <Link to="/companies">
                  <Button variant="primary" size="sm">
                    제약사 디렉터리로 이동
                  </Button>
                </Link>
                <Link to={`/drugs?q=${encodeURIComponent(identifier)}`}>
                  <Button variant="secondary" size="sm">
                    의약품 통합 검색
                  </Button>
                </Link>
              </div>
            }
          />
        ) : (
          <ErrorBanner
            error={detailQuery.error}
            onRetry={() => void detailQuery.refetch()}
          />
        )}
      </div>
    );
  }

  const detail = detailQuery.data;
  const { profile, portfolio, cmo_summary, yearly_permits, regulatory } = detail;
  const bizFormatted = formatBizRegNo(profile.biz_reg_no);
  const maxYearCount = Math.max(
    1,
    ...yearly_permits.map((y) => Math.max(y.permit_count, y.cancel_count)),
  );
  const maxClassCount = Math.max(
    1,
    ...portfolio.top_therapeutic_classes.map((c) => c.drug_count),
  );

  const urgentRegDrugs = regulatory.flagged_drugs.filter(
    (d) =>
      d.has_active_recall ||
      d.has_recent_supply_shortage ||
      d.has_active_admin_disposition,
  );

  const drugList = drugsQuery.data?.data ?? [];
  const pagination = drugsQuery.data?.pagination;
  const hasListFilter =
    Boolean(q.trim()) || Boolean(etcOtc) || sort !== "default";

  return (
    <div className="mx-auto max-w-6xl space-y-5 px-4 py-6 sm:px-6">
      {/* 상단 내비게이션 */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <button
          type="button"
          onClick={() => {
            if (window.history.length > 1) {
              navigate(-1);
            } else {
              navigate("/companies");
            }
          }}
          className="inline-flex items-center gap-1.5 rounded-lg px-2 py-1 text-xs font-semibold text-slate-600 transition hover:bg-slate-200/60 hover:text-slate-900"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          제약사 목록
        </button>

        <span className="font-mono text-[11px] text-slate-400">
          {bizFormatted ? `사업자등록번호 ${bizFormatted}` : ""}
          {profile.entp_no_count > 1
            ? ` · 통합 업허가 ${profile.entp_no_count}건`
            : ""}
        </span>
      </div>

      {/* 1. 업체 히어로 & 4칸 KPI 요약 */}
      <Card className="p-4 sm:p-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-1.5">
              <Badge variant="blue">
                <Building2 className="h-3 w-3" />
                제약 · 제조사 리포트
              </Badge>
              {cmo_summary.cmo_client_drug_count > 0 && (
                <Badge variant="emerald">
                  <Factory className="h-3 w-3" />
                  CMO 수탁 생산사
                </Badge>
              )}
              {portfolio.new_drug_count > 0 && (
                <Badge variant="violet">
                  신약 보유 {formatNumber(portfolio.new_drug_count)}
                </Badge>
              )}
              {regulatory.active_recall_drugs > 0 && (
                <Badge variant="rose" emphasis="solid">
                  활성 회수 {regulatory.active_recall_drugs}품목
                </Badge>
              )}
            </div>

            <h1 className="mt-2 text-xl font-extrabold tracking-tight text-slate-900 sm:text-2xl">
              {profile.display_name}
            </h1>
            <p className="mt-0.5 text-xs text-slate-500">
              {profile.primary_entp_name}
              {profile.entp_eng_name ? ` (${profile.entp_eng_name})` : ""}
              {profile.entp_names.length > 1
                ? ` · 통합 표기 ${profile.entp_names.length}건`
                : ""}
            </p>
          </div>

          <div className="flex shrink-0 flex-wrap items-center gap-2 self-start">
            <WatchlistButton
              variant="pill"
              target={{
                kind: "company",
                company_key: profile.company_key,
                display_name: profile.display_name,
                biz_reg_no: profile.biz_reg_no,
                entp_names: profile.entp_names,
              }}
              onNotice={(msg) => showNotice(msg, "warn")}
            />
            <Link
              to={`/drugs?q=${encodeURIComponent(profile.primary_entp_name)}`}
              className="inline-flex h-8 shrink-0 items-center gap-1 rounded-xl border border-line bg-slate-50/90 px-3 text-xs font-semibold text-slate-700 transition hover:border-brand-200 hover:text-brand-700"
            >
              <span>통합 검색에서 보기</span>
              <ArrowUpRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>

        {bannerNotice && (
          <p
            className={cn(
              "mt-3 rounded-xl px-3.5 py-2 text-xs font-medium",
              bannerNotice.tone === "warn"
                ? "bg-amber-50 text-amber-800"
                : "bg-emerald-50 text-emerald-800",
            )}
          >
            {bannerNotice.text}
          </p>
        )}

        <div className="mt-5 grid grid-cols-2 gap-2.5 lg:grid-cols-4">
          <div className="rounded-xl bg-slate-50/90 px-3.5 py-3">
            <p className="text-[11px] font-medium text-slate-400">
              정상 허가 파이프라인
            </p>
            <p className="mt-1 font-mono text-lg font-extrabold text-slate-900">
              {formatNumber(portfolio.active_permit_count)}
              <span className="ml-0.5 font-sans text-xs font-semibold text-slate-500">
                품목
              </span>
            </p>
            <p className="mt-0.5 text-[11px] text-slate-500">
              전문 {portfolio.etc_ratio_pct}% · 급여{" "}
              {formatNumber(portfolio.reimbursed_count)}품목
            </p>
          </div>

          <div className="rounded-xl bg-slate-50/90 px-3.5 py-3">
            <p className="text-[11px] font-medium text-slate-400">
              보유 신약 · 대조약
            </p>
            <p className="mt-1 font-mono text-lg font-extrabold text-slate-900">
              {formatNumber(portfolio.new_drug_count + portfolio.comp_drug_count)}
              <span className="ml-0.5 font-sans text-xs font-semibold text-slate-500">
                품목
              </span>
            </p>
            <p className="mt-0.5 text-[11px] text-slate-500">
              신약 {formatNumber(portfolio.new_drug_count)} · 대조약{" "}
              {formatNumber(portfolio.comp_drug_count)} · 특허/보호{" "}
              {formatNumber(portfolio.active_exclusivity_count)}
            </p>
          </div>

          <div className="rounded-xl bg-slate-50/90 px-3.5 py-3">
            <p className="text-[11px] font-medium text-slate-400">
              자사 품목 생산 구조
            </p>
            <p className="mt-1 font-mono text-lg font-extrabold text-slate-900">
              자체 {formatNumber(portfolio.self_manufactured_count)}
            </p>
            <p className="mt-0.5 text-[11px] text-slate-500">
              타사위탁 {formatNumber(portfolio.outsourced_manufactured_count)} · 수입{" "}
              {formatNumber(portfolio.imported_count)}
            </p>
          </div>

          <div className="rounded-xl bg-slate-50/90 px-3.5 py-3">
            <p className="text-[11px] font-medium text-slate-400">
              타사 수탁 생산 (CMO)
            </p>
            <p
              className={cn(
                "mt-1 font-mono text-lg font-extrabold",
                cmo_summary.cmo_client_drug_count > 0
                  ? "text-brand-700"
                  : "text-slate-400",
              )}
            >
              {cmo_summary.cmo_client_drug_count > 0
                ? `${formatNumber(cmo_summary.cmo_client_drug_count)}품목`
                : "해당 없음"}
            </p>
            <p className="mt-0.5 text-[11px] text-slate-500">
              {cmo_summary.cmo_client_drug_count > 0
                ? `위탁 고객사 ${formatNumber(cmo_summary.client_company_count)}곳 · 묶음 ${formatNumber(cmo_summary.bundle_cluster_count)}`
                : "식약처 묶음·위탁제조 등재 기준"}
            </p>
          </div>
        </div>
      </Card>

      {/* 2. 주력 약효군 · 인허가 추세 & CMO · 규제 요약 (2열 구성) */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* 좌측: 주력 약효군 점유 + 최근 4개년 허가 추세 */}
        <Card className="space-y-5 lg:col-span-6">
          <div>
            <h2 className="flex items-center gap-2 text-sm font-extrabold text-slate-900">
              <BarChart3 className="h-4 w-4 text-brand-600" />
              주력 약효군 분포
            </h2>
            {portfolio.top_therapeutic_classes.length > 0 ? (
              <div className="mt-3 space-y-2">
                {portfolio.top_therapeutic_classes.map((cls) => {
                  const barPct = Math.max(
                    6,
                    Math.round((cls.drug_count / maxClassCount) * 100),
                  );
                  return (
                    <div key={`${cls.kfdc_class_no ?? ""}-${cls.class_name}`}>
                      <div className="flex items-center justify-between gap-2 text-xs">
                        <span className="truncate font-semibold text-slate-700">
                          {cls.kfdc_class_no ? `[${cls.kfdc_class_no}] ` : ""}
                          {cls.class_name}
                        </span>
                        <span className="shrink-0 font-mono text-[11px] text-slate-500">
                          {formatNumber(cls.drug_count)}품목 ({cls.share_pct}%)
                        </span>
                      </div>
                      <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                        <div
                          style={{ width: `${barPct}%` }}
                          className="h-full rounded-full bg-brand-600"
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <p className="mt-2 text-xs text-slate-400">
                약효분류 집계 데이터가 없습니다.
              </p>
            )}
          </div>

          <div className="border-t border-slate-100 pt-4 dark:border-slate-800">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-xs font-extrabold text-slate-800">
                최근 4개년 신규 허가 · 취하 추세
              </h3>
              <span className="text-[11px] text-slate-400">
                식약처 허가·취하일 기준
              </span>
            </div>

            <div className="mt-2.5 grid grid-cols-4 gap-2">
              {yearly_permits.map((yr) => {
                const hPct = Math.round(
                  (yr.permit_count / maxYearCount) * 100,
                );
                return (
                  <div
                    key={yr.year}
                    className="rounded-xl bg-slate-50/90 p-2.5 text-center text-xs"
                  >
                    <p className="font-mono text-[11px] font-bold text-slate-500">
                      {yr.year}년
                    </p>
                    <div className="mx-auto my-2 flex h-10 w-5 items-end justify-center rounded bg-slate-200/70 dark:bg-slate-800">
                      <div
                        style={{
                          height: `${yr.permit_count > 0 ? Math.max(14, hPct) : 0}%`,
                        }}
                        className="w-full rounded bg-brand-600"
                      />
                    </div>
                    <p className="font-mono font-extrabold text-slate-900">
                      +{formatNumber(yr.permit_count)}
                    </p>
                    <p className="mt-0.5 text-[10px] text-slate-400">
                      취하 {formatNumber(yr.cancel_count)}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>
        </Card>

        {/* 우측: CMO 수탁 생산 현황 + 안전·수급 리스크 이력 */}
        <Card className="space-y-5 lg:col-span-6">
          <div>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="flex items-center gap-2 text-sm font-extrabold text-slate-900">
                <Factory className="h-4 w-4 text-brand-600" />
                타사 수탁 생산 (CMO) 역량
              </h2>
              {cmo_summary.cmo_client_drug_count > 0 && (
                <button
                  type="button"
                  onClick={() => {
                    setScope("cmo");
                    setPage(1);
                    document
                      .getElementById("company-pipeline-section")
                      ?.scrollIntoView({ behavior: "smooth", block: "start" });
                  }}
                  className="text-xs font-bold text-brand-600 hover:underline"
                >
                  수탁 품목 전체 보기 ↓
                </button>
              )}
            </div>

            {cmo_summary.cmo_client_drug_count > 0 ? (
              <div className="mt-3 space-y-3 text-xs">
                {cmo_summary.plant_names.length > 0 && (
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="text-[11px] font-semibold text-slate-400">
                      생산 공장:
                    </span>
                    {cmo_summary.plant_names.map((pl) => (
                      <Badge key={pl} variant="slate">
                        {pl}
                      </Badge>
                    ))}
                  </div>
                )}

                <div>
                  <p className="mb-1.5 text-[11px] font-semibold text-slate-500">
                    주요 위탁 고객 제약사 (상위 {cmo_summary.top_clients.length}곳)
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {cmo_summary.top_clients.map((cl) =>
                      cl.company_key ? (
                        <Link
                          key={cl.entp_name}
                          to={toCompanyPath(cl.company_key)}
                          className="inline-flex items-center gap-1.5 rounded-xl border border-line bg-slate-50/90 px-2.5 py-1 text-xs font-semibold text-slate-700 transition hover:border-brand-300 hover:text-brand-700"
                        >
                          <span>{cl.display_name}</span>
                          <span className="font-mono text-[11px] text-brand-600">
                            {cl.drug_count}
                          </span>
                        </Link>
                      ) : (
                        <span
                          key={cl.entp_name}
                          className="inline-flex items-center gap-1.5 rounded-xl border border-line bg-slate-50/90 px-2.5 py-1 text-xs font-semibold text-slate-700"
                        >
                          <span>{cl.display_name}</span>
                          <span className="font-mono text-[11px] text-slate-500">
                            {cl.drug_count}
                          </span>
                        </span>
                      ),
                    )}
                  </div>
                </div>

                {cmo_summary.top_cmo_classes.length > 0 && (
                  <p className="text-[11px] leading-relaxed text-slate-500">
                    수탁 주력 분류:{" "}
                    {cmo_summary.top_cmo_classes
                      .slice(0, 3)
                      .map((c) => `${c.class_name}(${c.drug_count})`)
                      .join(" · ")}
                  </p>
                )}
              </div>
            ) : (
              <p className="mt-2.5 rounded-xl bg-slate-50/90 px-3.5 py-2.5 text-xs text-slate-500">
                식약처 묶음의약품·위탁제조원 기준 등록된 타사 수탁생산(CMO) 품목이
                없습니다.
              </p>
            )}
          </div>

          <div className="border-t border-slate-100 pt-4 dark:border-slate-800">
            <div className="flex items-center justify-between gap-2">
              <h3 className="flex items-center gap-1.5 text-xs font-extrabold text-slate-800">
                <ShieldCheck className="h-3.5 w-3.5 text-brand-600" />
                안전 · 수급 · 행정처분 현황
              </h3>
              <span className="text-[11px] text-slate-400">
                현재 활성 / 과거 종료 분리
              </span>
            </div>

            <div className="mt-2.5 grid grid-cols-3 gap-2 text-xs">
              <div className="rounded-xl bg-slate-50/90 p-2.5">
                <p className="text-[11px] text-slate-400">회수 · 판매중지</p>
                <p
                  className={cn(
                    "mt-0.5 font-mono text-sm font-extrabold",
                    regulatory.active_recall_drugs > 0
                      ? "text-rose-600"
                      : "text-slate-800",
                  )}
                >
                  활성 {regulatory.active_recall_drugs}
                </p>
                <p className="text-[10px] text-slate-400">
                  종료 이력 {regulatory.historical_recall_drugs}품목
                </p>
              </div>

              <div className="rounded-xl bg-slate-50/90 p-2.5">
                <p className="text-[11px] text-slate-400">공급부족 보고</p>
                <p
                  className={cn(
                    "mt-0.5 font-mono text-sm font-extrabold",
                    regulatory.recent_shortage_drugs > 0
                      ? "text-amber-600"
                      : "text-slate-800",
                  )}
                >
                  최근1년 {regulatory.recent_shortage_drugs}
                </p>
                <p className="text-[10px] text-slate-400">
                  과거 {regulatory.historical_shortage_drugs} · 의무보고{" "}
                  {regulatory.supply_report_target_drugs}
                </p>
              </div>

              <div className="rounded-xl bg-slate-50/90 p-2.5">
                <p className="text-[11px] text-slate-400">식약처 행정처분</p>
                <p
                  className={cn(
                    "mt-0.5 font-mono text-sm font-extrabold",
                    regulatory.active_admin_disp_drugs > 0
                      ? "text-rose-600"
                      : "text-slate-800",
                  )}
                >
                  공개중 {regulatory.active_admin_disp_drugs}
                </p>
                <p className="text-[10px] text-slate-400">
                  종료 이력 {regulatory.historical_admin_disp_drugs}품목
                </p>
              </div>
            </div>

            {urgentRegDrugs.length > 0 && (
              <div className="mt-2.5 space-y-1.5">
                {urgentRegDrugs.slice(0, 3).map((fd) => (
                  <Link
                    key={fd.item_seq}
                    to={`/drugs/${fd.item_seq}`}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-line bg-surface-card px-3 py-2 text-xs transition hover:border-brand-200"
                  >
                    <span className="truncate font-semibold text-slate-800">
                      {fd.item_name}
                    </span>
                    <span className="flex items-center gap-1">
                      {fd.has_active_recall && (
                        <Badge variant="rose" emphasis="solid">
                          <AlertOctagon className="h-3 w-3" />
                          회수중
                        </Badge>
                      )}
                      {fd.has_recent_supply_shortage && (
                        <Badge variant="amber">
                          <AlertTriangle className="h-3 w-3" />
                          공급부족
                        </Badge>
                      )}
                      {fd.has_active_admin_disposition && (
                        <Badge variant="rose">행정처분</Badge>
                      )}
                    </span>
                  </Link>
                ))}
              </div>
            )}
          </div>
        </Card>
      </div>

      {/* 3. 하단 품목 파이프라인 탐색 (보유 정상 / 신약·대조·특허 / CMO 수탁 / 취하) */}
      <section id="company-pipeline-section" className="pt-2 scroll-mt-24">
        <div className="no-scrollbar flex items-center gap-5 overflow-x-auto overflow-y-hidden border-b border-line">
          {(
            [
              {
                key: "own" as const,
                label: "보유 정상 허가",
                count: portfolio.active_permit_count,
              },
              {
                key: "flagship" as const,
                label: "신약 · 대조약 · 특허",
                count: undefined,
              },
              {
                key: "cmo" as const,
                label: "타사 수탁생산 (CMO)",
                count: cmo_summary.cmo_client_drug_count,
              },
              {
                key: "inactive" as const,
                label: "취하 · 취소 이력",
                count: portfolio.inactive_permit_count,
              },
            ] as const
          ).map((t) => {
            const active = scope === t.key;
            return (
              <button
                key={t.key}
                type="button"
                onClick={() => {
                  setScope(t.key);
                  setPage(1);
                }}
                className={cn(
                  "relative -mb-px inline-flex shrink-0 items-center gap-2 border-b-2 pb-2.5 text-sm font-bold transition",
                  active
                    ? "border-brand-600 text-brand-700"
                    : "border-transparent text-slate-500 hover:text-slate-800",
                )}
              >
                <span>{t.label}</span>
                {t.count !== undefined && (
                  <span
                    className={cn(
                      "rounded-full px-2 py-0.5 text-xs font-bold",
                      active
                        ? "bg-brand-600 text-white"
                        : "bg-slate-200/80 text-slate-600",
                    )}
                  >
                    {formatNumber(t.count)}
                  </span>
                )}
              </button>
            );
          })}
        </div>

        <div className="mt-3.5 flex flex-col gap-2.5 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="전문 일반 필터"
              value={etcOtc}
              onChange={(e) => {
                setEtcOtc(e.target.value);
                setPage(1);
              }}
              className="h-8.5 rounded-xl border border-line bg-surface-card px-2.5 text-xs font-semibold text-slate-700 focus:border-brand-500 focus:outline-none"
            >
              <option value="">전문·일반 전체</option>
              <option value="전문">전문의약품</option>
              <option value="일반">일반의약품</option>
            </select>

            <select
              aria-label="파이프라인 정렬 기준"
              value={sort}
              onChange={(e) => {
                setSort(e.target.value as DrugSort);
                setPage(1);
              }}
              className="h-8.5 rounded-xl border border-line bg-surface-card px-2.5 text-xs font-semibold text-slate-700 focus:border-brand-500 focus:outline-none"
            >
              <option value="default">주요 품목순 (신약·대조약 우선)</option>
              <option value="permit_desc">최신 허가일순</option>
              <option value="price_desc">상한가 높은순</option>
              <option value="price_asc">상한가 낮은순</option>
              <option value="name_asc">제품명 가나다순</option>
            </select>
          </div>

          <div className="flex items-center gap-2">
            <div className="relative flex-1 sm:w-64">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-400" />
              <ImeInput
                type="search"
                value={q}
                onValueChange={(val) => {
                  setQ(val);
                  setPage(1);
                }}
                placeholder={
                  scope === "cmo"
                    ? "품목명 · 성분 · 위탁 고객사 검색"
                    : "품목명 · 성분 · 약효군 · EDI 검색"
                }
                className="h-8.5 w-full rounded-xl border border-line bg-surface-card pl-8.5 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none"
              />
            </div>

            {hasListFilter && (
              <button
                type="button"
                onClick={() => {
                  setQ("");
                  setEtcOtc("");
                  setSort("default");
                  setPage(1);
                }}
                className="inline-flex h-8.5 shrink-0 items-center gap-1 rounded-xl border border-line bg-slate-50/90 px-2.5 text-xs font-semibold text-slate-600 transition hover:text-slate-900"
              >
                <RotateCcw className="h-3 w-3" />
                초기화
              </button>
            )}

            <CsvExportButton
              totalCount={pagination?.total ?? drugList.length}
              maxRows={CSV_EXPLORE_MAX_ROWS}
              onExport={async () => {
                const baseQ: CompanyDrugsQuery = {
                  scope,
                  etc_otc: etcOtc || undefined,
                  q: debouncedQ || undefined,
                  sort,
                  page: 1,
                  size: 50,
                };
                const p1 = unwrapApi(
                  await apiClient.GET("/api/v1/companies/{identifier}/drugs", {
                    params: {
                      path: { identifier: resolvedKey },
                      query: baseQ,
                    },
                  }),
                );
                let collected = [...p1.data];
                if (
                  p1.pagination.total > 50 &&
                  collected.length < CSV_EXPLORE_MAX_ROWS
                ) {
                  const p2 = unwrapApi(
                    await apiClient.GET("/api/v1/companies/{identifier}/drugs", {
                      params: {
                        path: { identifier: resolvedKey },
                        query: { ...baseQ, page: 2 },
                      },
                    }),
                  );
                  collected = [...collected, ...p2.data].slice(
                    0,
                    CSV_EXPLORE_MAX_ROWS,
                  );
                }
                downloadCsv(
                  `yak_company_${profile.display_name}_${scope}`,
                  [
                    { header: "품목기준코드", value: (d) => d.item_seq, asCode: true },
                    { header: "제품명", value: (d) => d.item_name },
                    { header: "허가권자", value: (d) => d.entp_name },
                    { header: "전문/일반", value: (d) => d.etc_otc_name },
                    { header: "허가상태", value: (d) => d.cancel_status },
                    { header: "허가일", value: (d) => d.permit_date },
                    { header: "보험코드(EDI)", value: (d) => d.edi_code, asCode: true },
                    { header: "급여구분", value: (d) => d.pay_type_label },
                    { header: "상한가(원)", value: (d) => d.max_price },
                    { header: "주성분", value: (d) => d.main_ingr_summary },
                    { header: "약효분류", value: (d) => d.class_name },
                    { header: "수탁공장", value: (d) => d.cmo_plant_name },
                    { header: "신약", value: (d) => d.is_new_drug },
                    { header: "대조약", value: (d) => d.is_comp_drug },
                    { header: "생동성", value: (d) => d.is_bioeq },
                  ],
                  collected,
                );
                return collected.length;
              }}
              onNotice={showNotice}
              className="h-8.5 shrink-0 rounded-xl"
            />
          </div>
        </div>

        <div className="mt-3.5">
          {drugsQuery.isError ? (
            <ErrorBanner
              error={drugsQuery.error}
              onRetry={() => void drugsQuery.refetch()}
            />
          ) : drugsQuery.isPending ? (
            <div className="space-y-2.5">
              {Array.from({ length: 5 }).map((_, i) => (
                <Skeleton key={i} className="h-20 w-full rounded-2xl" />
              ))}
            </div>
          ) : drugList.length === 0 ? (
            <EmptyState
              title="해당 탭·필터 조건에 일치하는 품목이 없습니다"
              description="다른 파이프라인 탭을 선택하거나 검색 필터를 초기화해 보세요."
            />
          ) : (
            <div
              className={cn(
                "space-y-2.5 transition-opacity",
                drugsQuery.isFetching && "opacity-75",
              )}
            >
              {drugList.map((d) => {
                const etcShort =
                  d.etc_otc_name === "전문의약품"
                    ? "전문"
                    : d.etc_otc_name === "일반의약품"
                      ? "일반"
                      : d.etc_otc_name;
                return (
                  <article
                    key={d.item_seq}
                    className="group flex flex-col gap-3 rounded-2xl border border-line bg-surface-card p-3.5 transition hover:border-brand-200 hover:shadow-[var(--shadow-card)] sm:flex-row sm:items-center sm:px-4"
                  >
                    <Link
                      to={`/drugs/${d.item_seq}`}
                      className="flex min-w-0 flex-1 items-center gap-3"
                    >
                      <DrugThumb
                        src={d.item_image}
                        alt={d.item_name}
                        size="sm"
                        formName={d.form_name}
                        route={d.route}
                      />
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-1.5">
                          {etcShort && (
                            <Badge
                              variant={etcShort === "전문" ? "blue" : "sky"}
                            >
                              {etcShort}
                            </Badge>
                          )}
                          {!d.is_active_permit && (
                            <Badge variant="rose" emphasis="solid">
                              {d.cancel_status ?? "취하"}
                            </Badge>
                          )}
                          {d.has_active_recall && (
                            <Badge variant="rose" emphasis="solid">
                              회수중
                            </Badge>
                          )}
                          {d.has_recent_supply_shortage && (
                            <Badge variant="amber">공급부족</Badge>
                          )}
                          {d.is_new_drug && (
                            <Badge variant="violet">신약</Badge>
                          )}
                          {d.is_comp_drug && (
                            <Badge variant="violet">대조약</Badge>
                          )}
                          {d.is_bioeq && <Badge variant="emerald">생동</Badge>}
                          {d.has_active_exclusivity && (
                            <Badge variant="amber">
                              <Award className="h-3 w-3" />
                              특허·자료보호
                            </Badge>
                          )}
                          <span className="truncate text-sm font-bold text-slate-900 group-hover:text-brand-700">
                            {d.item_name}
                          </span>
                        </div>

                        <p className="mt-1 truncate text-xs text-slate-500">
                          {scope === "cmo" && d.entp_name ? (
                            <>
                              위탁 고객사:{" "}
                              <strong className="font-semibold text-brand-700">
                                {d.entp_name}
                              </strong>
                              {d.cmo_plant_name
                                ? ` (${d.cmo_plant_name})`
                                : ""}
                              {" · "}
                            </>
                          ) : null}
                          {d.main_ingr_summary ?? d.class_name ?? "-"}
                          {d.edi_code ? ` · EDI ${d.edi_code}` : ""}
                        </p>
                      </div>
                    </Link>

                    <div className="flex items-center justify-between gap-3 border-t border-slate-100 pt-2.5 text-xs sm:flex-col sm:items-end sm:border-t-0 sm:pt-0 dark:border-slate-800">
                      <div className="flex items-center gap-1.5">
                        <Badge
                          variant={
                            d.pay_type_label === "급여" ? "emerald" : "slate"
                          }
                        >
                          {d.pay_type_label}
                        </Badge>
                        {d.max_price && d.max_price > 0 ? (
                          <span className="font-mono text-sm font-extrabold text-slate-900">
                            {formatPrice(d.max_price)}
                          </span>
                        ) : null}
                      </div>
                      {d.permit_date && (
                        <span className="font-mono text-[11px] text-slate-400">
                          허가 {formatDate(d.permit_date)}
                        </span>
                      )}
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </div>

        {pagination && pagination.total_pages > 1 && (
          <div className="mt-5">
            <Pagination
              page={pagination.page}
              totalPages={pagination.total_pages}
              onChange={setPage}
            />
          </div>
        )}
      </section>
    </div>
  );
}
