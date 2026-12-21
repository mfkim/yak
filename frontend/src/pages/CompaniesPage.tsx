import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  AlertOctagon,
  Award,
  Building2,
  Factory,
  RotateCcw,
  Search,
} from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import type { CompanyListQuery } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { ImeInput } from "@/components/ui/ImeInput";
import { Pagination } from "@/components/ui/Pagination";
import { Skeleton } from "@/components/ui/Skeleton";
import { WatchlistButton } from "@/features/common/WatchlistButton";
import { useDebounce } from "@/hooks/useDebounce";
import { cn } from "@/lib/cn";
import { formatBizRegNo, toCompanyPath } from "@/lib/company";
import { formatNumber } from "@/lib/format";

type CompanySort = NonNullable<CompanyListQuery["sort"]>;
type FilterPreset = "all" | "cmo" | "new_comp";

export function CompaniesPage() {
  const [q, setQ] = useState("");
  const [preset, setPreset] = useState<FilterPreset>("all");
  const [sort, setSort] = useState<CompanySort>("active_desc");
  const [page, setPage] = useState(1);

  const debouncedQ = useDebounce(q.trim(), 220);

  const params: CompanyListQuery = {
    q: debouncedQ || undefined,
    sort,
    has_cmo: preset === "cmo" ? true : undefined,
    has_new_or_comp: preset === "new_comp" ? true : undefined,
    page,
    size: 16,
  };

  const listQuery = useQuery({
    queryKey:
      queryKeys.companies?.list(params) ??
      (["companies", "list", params] as const),
    placeholderData: (prev) => prev,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/companies", {
          params: { query: params },
        }),
      ),
  });

  const summary = listQuery.data?.summary;
  const items = listQuery.data?.data ?? [];
  const pagination = listQuery.data?.pagination;
  const hasFilter =
    Boolean(q.trim()) || preset !== "all" || sort !== "active_desc";

  return (
    <div className="mx-auto max-w-6xl space-y-5 px-4 py-6 sm:px-6">
      {/* 헤더 */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <span className="inline-flex items-center gap-1.5 text-xs font-bold text-brand-600">
            <Building2 className="h-4 w-4" />
            법인 · 제조소 통합 리포트
          </span>
          <h1 className="mt-1 text-2xl font-extrabold tracking-tight text-slate-900">
            제약사 · CMO 포트폴리오
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            사업자등록번호 기준으로 제조·수입 허가 파이프라인, 보유 신약·대조약,
            타사 위탁생산(CMO) 현황을 한눈에 파악합니다.
          </p>
        </div>

        {summary && (
          <div className="flex flex-wrap items-center gap-1.5 text-xs">
            <Badge variant="slate">
              허가 업체 {formatNumber(summary.total_active_companies)}곳
            </Badge>
            <Badge variant="blue">
              CMO 수탁 {formatNumber(summary.cmo_provider_companies)}곳
            </Badge>
            <Badge variant="violet">
              신약·대조약 {formatNumber(summary.new_or_comp_companies)}곳
            </Badge>
          </div>
        )}
      </div>

      {/* 검색 · 필터 바 */}
      <Card className="p-3.5 sm:p-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap items-center gap-1.5">
            {(
              [
                { key: "all", label: "전체 업체" },
                { key: "cmo", label: "CMO 수탁 보유" },
                { key: "new_comp", label: "신약 · 대조약 보유" },
              ] as const
            ).map((opt) => (
              <button
                key={opt.key}
                type="button"
                onClick={() => {
                  setPreset(opt.key);
                  if (opt.key === "cmo" && sort === "active_desc") {
                    setSort("cmo_desc");
                  } else if (opt.key === "new_comp" && sort === "cmo_desc") {
                    setSort("new_comp_desc");
                  }
                  setPage(1);
                }}
                className={cn(
                  "rounded-xl border px-3 py-1.5 text-xs font-bold transition",
                  preset === opt.key
                    ? "border-brand-600 bg-brand-600 text-white"
                    : "border-line bg-slate-50/90 text-slate-600 hover:text-slate-900",
                )}
              >
                {opt.label}
              </button>
            ))}

            <select
              aria-label="제약사 정렬 기준"
              value={sort}
              onChange={(e) => {
                setSort(e.target.value as CompanySort);
                setPage(1);
              }}
              className="h-8 rounded-xl border border-line bg-surface-card px-2.5 text-xs font-semibold text-slate-700 focus:border-brand-500 focus:outline-none"
            >
              <option value="active_desc">정상 허가 많은순</option>
              <option value="cmo_desc">CMO 수탁 품목순</option>
              <option value="new_comp_desc">신약 · 대조약 많은순</option>
              <option value="recent_permits_desc">최근 3년 신규 허가순</option>
              <option value="name_asc">업체명 가나다순</option>
            </select>
          </div>

          <div className="flex items-center gap-2">
            <div className="relative flex-1 lg:w-72">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-400" />
              <ImeInput
                type="search"
                value={q}
                onValueChange={(val) => {
                  setQ(val);
                  setPage(1);
                }}
                placeholder="제약사명(국·영문) 또는 사업자번호 검색"
                className="h-8.5 w-full rounded-xl border border-line bg-surface-card pl-8.5 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none"
              />
            </div>

            {hasFilter && (
              <button
                type="button"
                onClick={() => {
                  setQ("");
                  setPreset("all");
                  setSort("active_desc");
                  setPage(1);
                }}
                className="inline-flex h-8.5 shrink-0 items-center gap-1 rounded-xl border border-line bg-slate-50/90 px-2.5 text-xs font-semibold text-slate-600 transition hover:text-slate-900"
              >
                <RotateCcw className="h-3 w-3" />
                <span className="hidden sm:inline">초기화</span>
              </button>
            )}
          </div>
        </div>
      </Card>

      {/* 목록 본문 */}
      {listQuery.isError ? (
        <ErrorBanner
          error={listQuery.error}
          onRetry={() => void listQuery.refetch()}
        />
      ) : listQuery.isPending ? (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {Array.from({ length: 8 }).map((_, i) => (
            <Skeleton key={i} className="h-36 w-full rounded-2xl" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <EmptyState
          title="조건에 일치하는 제약사·제조소가 없습니다"
          description="검색어를 줄이거나 필터를 초기화해 다시 조회해 보세요."
        />
      ) : (
        <div
          className={cn(
            "grid grid-cols-1 gap-3 transition-opacity md:grid-cols-2",
            listQuery.isFetching && "opacity-75",
          )}
        >
          {items.map((c) => {
            const bizFormatted = formatBizRegNo(c.biz_reg_no);
            const flagshipCnt = c.new_drug_count + c.comp_drug_count;
            return (
              <div
                key={c.company_key}
                className="group relative flex flex-col justify-between rounded-2xl border border-line bg-surface-card p-4 transition hover:border-brand-300 hover:shadow-[var(--shadow-card)]"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <Link
                      to={toCompanyPath(c.company_key)}
                      className="min-w-0 flex-1"
                    >
                      <div className="flex flex-wrap items-center gap-1.5">
                        <h2 className="truncate text-base font-extrabold text-slate-900 group-hover:text-brand-700">
                          {c.display_name}
                        </h2>
                        {c.has_active_recall && (
                          <Badge variant="rose" emphasis="solid">
                            <AlertOctagon className="h-3 w-3" />
                            활성 회수
                          </Badge>
                        )}
                      </div>
                      <p className="mt-0.5 truncate text-[11px] text-slate-400">
                        {c.primary_entp_name}
                        {c.entp_eng_name ? ` · ${c.entp_eng_name}` : ""}
                        {bizFormatted ? ` · ${bizFormatted}` : ""}
                      </p>
                    </Link>
                    <WatchlistButton
                      target={{
                        kind: "company",
                        company_key: c.company_key,
                        display_name: c.display_name,
                        biz_reg_no: c.biz_reg_no,
                        entp_names: [c.primary_entp_name],
                      }}
                    />
                  </div>

                  {/* 3칸 핵심 포트폴리오 지표 */}
                  <Link
                    to={toCompanyPath(c.company_key)}
                    className="mt-3 grid grid-cols-3 gap-2 rounded-xl bg-slate-50/90 p-2.5 text-xs"
                  >
                    <div>
                      <p className="text-[11px] text-slate-400">정상 허가</p>
                      <p className="mt-0.5 font-mono text-sm font-extrabold text-slate-900">
                        {formatNumber(c.active_permit_count)}
                      </p>
                      <p className="text-[10px] text-slate-500">
                        전문 {formatNumber(c.etc_count)} · 일반{" "}
                        {formatNumber(c.otc_count)}
                      </p>
                    </div>

                    <div>
                      <p className="inline-flex items-center gap-1 text-[11px] text-slate-400">
                        <Award className="h-3 w-3 text-violet-500" />
                        신약·대조약
                      </p>
                      <p className="mt-0.5 font-mono text-sm font-extrabold text-slate-900">
                        {formatNumber(flagshipCnt)}
                      </p>
                      <p className="text-[10px] text-slate-500">
                        신약 {formatNumber(c.new_drug_count)} · 대조{" "}
                        {formatNumber(c.comp_drug_count)}
                      </p>
                    </div>

                    <div>
                      <p className="inline-flex items-center gap-1 text-[11px] text-slate-400">
                        <Factory className="h-3 w-3 text-brand-600" />
                        타사 수탁(CMO)
                      </p>
                      <p
                        className={cn(
                          "mt-0.5 font-mono text-sm font-extrabold",
                          c.cmo_client_drug_count > 0
                            ? "text-brand-700"
                            : "text-slate-400",
                        )}
                      >
                        {c.cmo_client_drug_count > 0
                          ? `${formatNumber(c.cmo_client_drug_count)}품목`
                          : "-"}
                      </p>
                      <p className="text-[10px] text-slate-500">
                        최근3년 허가 {formatNumber(c.recent_3y_permit_count)}
                      </p>
                    </div>
                  </Link>
                </div>

                <Link
                  to={toCompanyPath(c.company_key)}
                  className="mt-2.5 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500"
                >
                  <span className="truncate">
                    주력 약효군:{" "}
                    <strong className="font-semibold text-slate-700">
                      {c.top_class_name ?? "-"}
                    </strong>
                  </span>
                  <span className="shrink-0 font-semibold text-brand-600 group-hover:underline">
                    리포트 →
                  </span>
                </Link>
              </div>
            );
          })}
        </div>
      )}

      {pagination && pagination.total_pages > 1 && (
        <div className="pt-2">
          <Pagination
            page={pagination.page}
            totalPages={pagination.total_pages}
            onChange={setPage}
          />
        </div>
      )}
    </div>
  );
}
