import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import { AlertOctagon, Search } from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Pagination } from "@/components/ui/Pagination";
import { Skeleton } from "@/components/ui/Skeleton";
import { useDebounce } from "@/hooks/useDebounce";
import { cn } from "@/lib/cn";
import { formatDate, formatNumber } from "@/lib/format";

function parsePage(raw: string | null): number {
  const n = Number(raw);
  return Number.isInteger(n) && n >= 1 ? n : 1;
}

export function RecallsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const q = searchParams.get("q") ?? "";
  const activeOnly = searchParams.get("active_only") !== "0";
  const page = parsePage(searchParams.get("page"));
  const debouncedQ = useDebounce(q.trim(), 250);

  const params = {
    active_only: activeOnly,
    q: debouncedQ || undefined,
    page,
    size: 20,
  };

  const recallsQuery = useQuery({
    queryKey: queryKeys.recalls.list(params),
    placeholderData: (prev) => prev,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/recalls", {
          params: { query: params },
        }),
      ),
  });

  function update(updates: Record<string, string | null>, resetPage = true) {
    const next = new URLSearchParams(searchParams);
    for (const [k, v] of Object.entries(updates)) {
      if (v === null || v === "") {
        next.delete(k);
      } else {
        next.set(k, v);
      }
    }
    if (resetPage) {
      next.delete("page");
    }
    setSearchParams(next, { replace: true });
  }

  const items = recallsQuery.data?.data ?? [];
  const pagination = recallsQuery.data?.pagination;

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:px-6">
      <div>
        <span className="inline-flex items-center gap-1.5 text-xs font-bold text-rose-600">
          <AlertOctagon className="h-4 w-4" />
          식약처 위해의약품 안전 알림
        </span>
        <h1 className="mt-1 text-2xl font-extrabold tracking-tight text-slate-900">
          회수 · 판매중지 의약품
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          품목명, 업체명, 회수사유 또는 제조번호(Lot)로 회수 명령 이력을 조회할 수 있습니다.
        </p>
      </div>

      {/* 필터 바 */}
      <Card className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => update({ active_only: null })}
            className={cn(
              "rounded-full border px-3.5 py-1.5 text-xs font-bold transition",
              activeOnly
                ? "border-rose-600 bg-rose-600 text-white"
                : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50",
            )}
          >
            활성 회수만
          </button>
          <button
            type="button"
            onClick={() => update({ active_only: "0" })}
            className={cn(
              "rounded-full border px-3.5 py-1.5 text-xs font-bold transition",
              !activeOnly
                ? "border-brand-600 bg-brand-600 text-white"
                : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50",
            )}
          >
            전체 이력
          </button>
        </div>

        <div className="relative w-full sm:w-80">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="search"
            value={q}
            onChange={(e) => update({ q: e.target.value || null })}
            placeholder="품목명 · 업체명 · 회수사유 · 제조번호 검색"
            className="h-9 w-full rounded-xl border border-slate-200 bg-slate-50/70 pl-9 pr-3 text-xs focus:border-brand-500 focus:bg-white focus:outline-none"
          />
        </div>
      </Card>

      {/* 목록 */}
      {recallsQuery.isError ? (
        <ErrorBanner
          error={recallsQuery.error}
          onRetry={() => void recallsQuery.refetch()}
        />
      ) : recallsQuery.isPending ? (
        <div className="space-y-3">
          {Array.from({ length: 5 }).map((_, i) => (
            <Skeleton key={i} className="h-28 rounded-2xl" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <EmptyState title="조건에 해당하는 회수·판매중지 이력이 없습니다" />
      ) : (
        <div className="space-y-3">
          <p className="text-xs font-semibold text-slate-500">
            총 <strong className="text-slate-900">{formatNumber(pagination?.total)}</strong>건
          </p>

          {items.map((rec) => (
            <Card
              key={rec.recall_key}
              className={cn(
                "space-y-2.5",
                rec.is_active && "border-rose-200 bg-rose-50/20",
              )}
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant={rec.is_active ? "rose" : "slate"}>
                    {rec.is_active ? "진행 중(활성)" : "공개 종료"}
                  </Badge>
                  {rec.item_seq ? (
                    <Link
                      to={`/drugs/${rec.item_seq}`}
                      className="text-sm font-extrabold text-slate-900 hover:text-brand-700 hover:underline"
                    >
                      {rec.item_name ?? rec.item_seq}
                    </Link>
                  ) : (
                    <span className="text-sm font-extrabold text-slate-900">
                      {rec.item_name ?? "품목명 미상"}
                    </span>
                  )}
                  <span className="text-xs text-slate-500">
                    {rec.entp_name ?? "-"}
                  </span>
                </div>
                <span className="font-mono text-xs text-slate-500">
                  명령일 {formatDate(rec.command_date)}
                  {rec.open_end_date ? ` ~ ${formatDate(rec.open_end_date)}` : ""}
                </span>
              </div>

              {rec.recall_reason && (
                <p className="text-xs font-semibold text-rose-800">
                  회수사유: {rec.recall_reason}
                </p>
              )}

              <dl className="grid grid-cols-1 gap-2 rounded-xl bg-white/80 p-3 text-xs sm:grid-cols-3">
                <div>
                  <dt className="text-slate-400">제조번호(Lot)</dt>
                  <dd className="mt-0.5 break-all font-mono text-slate-800">
                    {rec.lot_no ?? "-"}
                  </dd>
                </div>
                <div>
                  <dt className="text-slate-400">사용기한</dt>
                  <dd className="mt-0.5 text-slate-800">
                    {rec.shelf_life_raw ?? "-"}
                  </dd>
                </div>
                <div>
                  <dt className="text-slate-400">포장단위</dt>
                  <dd className="mt-0.5 text-slate-800">
                    {rec.package_unit ?? "-"}
                  </dd>
                </div>
              </dl>
            </Card>
          ))}

          {pagination && pagination.total_pages > 1 && (
            <Pagination
              page={pagination.page}
              totalPages={pagination.total_pages}
              onChange={(p) => update({ page: String(p) }, false)}
            />
          )}
        </div>
      )}
    </div>
  );
}
