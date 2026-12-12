import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { YakLogo } from "@/components/layout/YakLogo";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Skeleton } from "@/components/ui/Skeleton";
import { formatDate, formatNumber } from "@/lib/format";

export function HomePage() {
  const metaQuery = useQuery({
    queryKey: queryKeys.metaFilters(),
    queryFn: async () =>
      unwrapApi(await apiClient.GET("/api/v1/meta/filters")).data,
  });

  return (
    <section className="hero-radial-bg pb-16 pt-16 sm:pt-24">
      <div className="mx-auto max-w-3xl px-4 text-center sm:px-6">
        <YakLogo size="lg" className="justify-center" />
        <p className="mt-5 text-xl font-bold tracking-tight text-slate-800 sm:text-2xl">
          의약품 검색과 임상 안전 정보를 더 빠르고 정확하게
        </p>

        <Card className="mt-8 text-left shadow-[var(--shadow-search)]">
          {metaQuery.isPending && (
            <div className="space-y-3">
              <Skeleton className="h-5 w-48" />
              <Skeleton className="h-10 w-full" />
            </div>
          )}

          {metaQuery.isError && (
            <ErrorBanner
              error={metaQuery.error}
              onRetry={() => void metaQuery.refetch()}
            />
          )}

          {metaQuery.data && (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-sm font-semibold text-slate-700">
                  실시간 공공 의약품 DB 연동 완료
                </p>
                <Badge variant="blue">
                  최신 변경일 {formatDate(metaQuery.data.latest_change_date)}
                </Badge>
              </div>

              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded-xl bg-slate-50 p-3">
                  <p className="text-xs text-slate-500">전체 품목</p>
                  <p className="mt-1 text-lg font-bold text-slate-900">
                    {formatNumber(metaQuery.data.counts.total_drugs)}
                  </p>
                </div>
                <div className="rounded-xl bg-blue-50/70 p-3">
                  <p className="text-xs text-blue-700">유통 중</p>
                  <p className="mt-1 text-lg font-bold text-blue-800">
                    {formatNumber(metaQuery.data.counts.active_permits)}
                  </p>
                </div>
                <div className="rounded-xl bg-slate-50 p-3">
                  <p className="text-xs text-slate-500">낱알 식별</p>
                  <p className="mt-1 text-lg font-bold text-slate-900">
                    {formatNumber(metaQuery.data.counts.with_pill_ident)}
                  </p>
                </div>
                <div className="rounded-xl bg-emerald-50/70 p-3">
                  <p className="text-xs text-emerald-700">FDA 모노그래프</p>
                  <p className="mt-1 text-lg font-bold text-emerald-800">
                    {formatNumber(metaQuery.data.counts.with_monograph)}
                  </p>
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2 pt-1">
                <span className="text-xs font-medium text-slate-400">예시 검색어</span>
                {metaQuery.data.suggested_queries.map((kw) => (
                  <Link
                    key={kw}
                    to={`/drugs?q=${encodeURIComponent(kw)}`}
                    className="rounded-full bg-brand-50 px-3 py-1 text-xs font-medium text-brand-700 transition hover:bg-brand-100"
                  >
                    {kw}
                  </Link>
                ))}
              </div>
            </div>
          )}
        </Card>
      </div>
    </section>
  );
}
