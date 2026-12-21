import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Link,
  useLocation,
  useNavigate,
  useSearchParams,
} from "react-router-dom";
import {
  AlertOctagon,
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  FileDown,
  Gavel,
  Megaphone,
  Search,
  Star,
} from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import type { WatchlistSafetyRequest } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { ImeInput } from "@/components/ui/ImeInput";
import { Pagination } from "@/components/ui/Pagination";
import { Skeleton } from "@/components/ui/Skeleton";
import { useDebounce } from "@/hooks/useDebounce";
import { cn } from "@/lib/cn";
import { formatDate, formatNumber, formatPrice } from "@/lib/format";
import { useWatchlistStore } from "@/stores/useWatchlistStore";

type SafetyCenterTab =
  | "recalls"
  | "supply-shortages"
  | "admin-dispositions"
  | "safety-letters";

function parsePage(raw: string | null): number {
  const n = Number(raw);
  return Number.isInteger(n) && n >= 1 ? n : 1;
}

function resolveTab(pathname: string, tabParam: string | null): SafetyCenterTab {
  if (pathname === "/supply-shortages" || tabParam === "supply-shortages") {
    return "supply-shortages";
  }
  if (pathname === "/admin-dispositions" || tabParam === "admin-dispositions") {
    return "admin-dispositions";
  }
  if (pathname === "/safety-letters" || tabParam === "safety-letters") {
    return "safety-letters";
  }
  return "recalls";
}

export function RecallsPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const [expandedLetters, setExpandedLetters] = useState<
    Record<string, boolean>
  >({});

  const activeTab = resolveTab(location.pathname, searchParams.get("tab"));
  const watchOnly = searchParams.get("watch") === "1";

  const watchDrugs = useWatchlistStore((s) => s.drugs);
  const watchIngredients = useWatchlistStore((s) => s.ingredients);
  const watchCompanies = useWatchlistStore((s) => s.companies);
  const toApiScope = useWatchlistStore((s) => s.toApiScope);

  const watchlistTotal =
    watchDrugs.length + watchIngredients.length + watchCompanies.length;
  const watchlistScope = useMemo(
    () => toApiScope(),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [watchDrugs, watchIngredients, watchCompanies, toApiScope],
  );

  const q = searchParams.get("q") ?? "";
  const activeOnly = searchParams.get("active_only") !== "0";
  const drugsOnly = searchParams.get("drugs_only") !== "0";
  const page = parsePage(searchParams.get("page"));
  const debouncedQ = useDebounce(q.trim(), 250);

  const recallParams = {
    active_only: activeOnly,
    q: debouncedQ || undefined,
    page: activeTab === "recalls" ? page : 1,
    size: 20,
  };

  const shortageParams = {
    recent_only: activeOnly,
    q: debouncedQ || undefined,
    page: activeTab === "supply-shortages" ? page : 1,
    size: 20,
  };

  const adminDispParams = {
    active_only: activeOnly,
    drugs_only: drugsOnly,
    q: debouncedQ || undefined,
    page: activeTab === "admin-dispositions" ? page : 1,
    size: 20,
  };

  const letterParams = {
    q: debouncedQ || undefined,
    page: activeTab === "safety-letters" ? page : 1,
    size: 20,
  };

  const recallsQuery = useQuery({
    queryKey: queryKeys.recalls.list(recallParams),
    enabled: !watchOnly && activeTab === "recalls",
    placeholderData: (prev) => prev,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/recalls", {
          params: { query: recallParams },
        }),
      ),
  });

  const shortagesQuery = useQuery({
    queryKey: queryKeys.supplyShortages.list(shortageParams),
    enabled: !watchOnly && activeTab === "supply-shortages",
    placeholderData: (prev) => prev,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/supply-shortages", {
          params: { query: shortageParams },
        }),
      ),
  });

  const adminDispsQuery = useQuery({
    queryKey: queryKeys.adminDispositions.list(adminDispParams),
    enabled: !watchOnly && activeTab === "admin-dispositions",
    placeholderData: (prev) => prev,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/admin-dispositions", {
          params: { query: adminDispParams },
        }),
      ),
  });

  const safetyLettersQuery = useQuery({
    queryKey: queryKeys.safetyLetters.list(letterParams),
    enabled: !watchOnly && activeTab === "safety-letters",
    placeholderData: (prev) => prev,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/safety-letters", {
          params: { query: letterParams },
        }),
      ),
  });

  const watchlistSafetyBody: WatchlistSafetyRequest = {
    scope: watchlistScope,
    tab: activeTab,
    active_only: activeOnly,
    recent_only: activeOnly,
    drugs_only: drugsOnly,
    q: debouncedQ || null,
    page,
    size: 20,
  };

  const watchlistSafetyQuery = useQuery({
    queryKey: queryKeys.watchlist.safety(watchlistSafetyBody),
    enabled: watchOnly && watchlistTotal > 0,
    placeholderData: (prev) => prev,
    queryFn: async () =>
      unwrapApi(
        await apiClient.POST("/api/v1/watchlist/safety", {
          body: watchlistSafetyBody,
        }),
      ),
  });

  // 상단 탭 배지용 경량 카운트 쿼리
  const recallTotalQuery = useQuery({
    queryKey: queryKeys.recalls.list({ active_only: true, page: 1, size: 1 }),
    enabled: !watchOnly,
    staleTime: 5 * 60_000,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/recalls", {
          params: { query: { active_only: true, page: 1, size: 1 } },
        }),
      ),
  });

  const shortageTotalQuery = useQuery({
    queryKey: queryKeys.supplyShortages.list({
      recent_only: true,
      page: 1,
      size: 1,
    }),
    enabled: !watchOnly,
    staleTime: 5 * 60_000,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/supply-shortages", {
          params: { query: { recent_only: true, page: 1, size: 1 } },
        }),
      ),
  });

  const adminDispTotalQuery = useQuery({
    queryKey: queryKeys.adminDispositions.list({
      active_only: true,
      drugs_only: true,
      page: 1,
      size: 1,
    }),
    enabled: !watchOnly,
    staleTime: 5 * 60_000,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/admin-dispositions", {
          params: {
            query: { active_only: true, drugs_only: true, page: 1, size: 1 },
          },
        }),
      ),
  });

  const letterTotalQuery = useQuery({
    queryKey: queryKeys.safetyLetters.list({ page: 1, size: 1 }),
    enabled: !watchOnly,
    staleTime: 5 * 60_000,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/safety-letters", {
          params: { query: { page: 1, size: 1 } },
        }),
      ),
  });

  function switchTab(nextTab: SafetyCenterTab) {
    if (nextTab === activeTab) {
      return;
    }
    const routeMap: Record<SafetyCenterTab, string> = {
      recalls: "/recalls",
      "supply-shortages": "/supply-shortages",
      "admin-dispositions": "/admin-dispositions",
      "safety-letters": "/safety-letters",
    };
    navigate(`${routeMap[nextTab]}${watchOnly ? "?watch=1" : ""}`);
  }

  function update(updates: Record<string, string | null>, resetPage = true) {
    const next = new URLSearchParams(searchParams);
    next.delete("tab");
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

  function toggleLetterExpand(letterNo: string) {
    setExpandedLetters((prev) => ({ ...prev, [letterNo]: !prev[letterNo] }));
  }

  const headerMeta: Record<
    SafetyCenterTab,
    { title: string; desc: string; placeholder: string }
  > = {
    recalls: {
      title: "회수 · 판매중지 의약품",
      desc: "품목명, 업체명, 회수사유 또는 제조번호(Lot)로 위해의약품 회수 명령을 조회합니다.",
      placeholder: "품목명 · 업체명 · 회수사유 · 제조번호 검색",
    },
    "supply-shortages": {
      title: "식약처 공급부족 보고 의약품",
      desc: "제약사·수입사가 식약처에 보고한 의약품 공급부족 내역과 동일제조 묶음 대체 가능 여부를 확인합니다.",
      placeholder: "품목명 · 업체명 · 품목코드 · 표준코드 검색",
    },
    "admin-dispositions": {
      title: "식약처 의약품 행정처분",
      desc: "약사법 및 GMP 위반 등에 따른 식약처 행정처분 확정 내역과 대상 품목을 조회합니다.",
      placeholder: "업체명 · 품목명 · 처분내용 · 위반법령 검색",
    },
    "safety-letters": {
      title: "의약품 안전성 서한 · 속보",
      desc: "식약처가 발령한 긴급 의약품 안전성 서한·속보 원문과 의료인·환자 조치사항을 확인합니다.",
      placeholder: "제목 · 성분명 · 요약 · 본문 키워드 검색",
    },
  };

  const watchCounts = watchlistSafetyQuery.data?.counts;
  const recallBadgeCount = watchOnly
    ? watchlistTotal === 0
      ? 0
      : watchCounts?.recalls
    : recallTotalQuery.data?.pagination.total;
  const shortageBadgeCount = watchOnly
    ? watchlistTotal === 0
      ? 0
      : watchCounts?.supply_shortages
    : shortageTotalQuery.data?.pagination.total;
  const adminDispBadgeCount = watchOnly
    ? watchlistTotal === 0
      ? 0
      : watchCounts?.admin_dispositions
    : adminDispTotalQuery.data?.pagination.total;
  const letterBadgeCount = watchOnly
    ? watchlistTotal === 0
      ? 0
      : watchCounts?.safety_letters
    : letterTotalQuery.data?.pagination.total;

  const recallItems = watchOnly
    ? (watchlistSafetyQuery.data?.recalls ?? [])
    : (recallsQuery.data?.data ?? []);
  const recallPagination = watchOnly
    ? watchlistSafetyQuery.data?.pagination
    : recallsQuery.data?.pagination;

  const shortageItems = watchOnly
    ? (watchlistSafetyQuery.data?.supply_shortages ?? [])
    : (shortagesQuery.data?.data ?? []);
  const shortagePagination = watchOnly
    ? watchlistSafetyQuery.data?.pagination
    : shortagesQuery.data?.pagination;

  const adminDispItems = watchOnly
    ? (watchlistSafetyQuery.data?.admin_dispositions ?? [])
    : (adminDispsQuery.data?.data ?? []);
  const adminDispPagination = watchOnly
    ? watchlistSafetyQuery.data?.pagination
    : adminDispsQuery.data?.pagination;

  const letterItems = watchOnly
    ? (watchlistSafetyQuery.data?.safety_letters ?? [])
    : (safetyLettersQuery.data?.data ?? []);
  const letterPagination = watchOnly
    ? watchlistSafetyQuery.data?.pagination
    : safetyLettersQuery.data?.pagination;

  const watchEmpty = watchOnly && watchlistTotal === 0;

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:px-6">
      <div>
        <span className="inline-flex items-center gap-1.5 text-xs font-bold text-rose-600">
          <AlertOctagon className="h-4 w-4" />
          식약처 의약품 안전 · 수급 센터
        </span>
        <h1 className="mt-1 text-2xl font-extrabold tracking-tight text-slate-900">
          {headerMeta[activeTab].title}
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          {headerMeta[activeTab].desc}
        </p>
      </div>

      {/* 상단 4탭 전환 바 */}
      <div
        role="tablist"
        aria-label="의약품 안전 및 수급 정보 구분"
        className="no-scrollbar flex items-center gap-5 overflow-x-auto overflow-y-hidden border-b border-line"
      >
        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "recalls"}
          onClick={() => switchTab("recalls")}
          className={cn(
            "relative -mb-px inline-flex shrink-0 items-center gap-2 border-b-2 pb-3 text-sm font-bold transition",
            activeTab === "recalls"
              ? "border-rose-600 text-rose-700"
              : "border-transparent text-slate-500 hover:text-slate-800",
          )}
        >
          <AlertOctagon className="h-4 w-4" />
          <span>회수·판매중지</span>
          {recallBadgeCount !== undefined && (
            <Badge
              variant={activeTab === "recalls" ? "rose" : "slate"}
              emphasis={activeTab === "recalls" ? "solid" : "soft"}
            >
              {formatNumber(recallBadgeCount)}
            </Badge>
          )}
        </button>

        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "supply-shortages"}
          onClick={() => switchTab("supply-shortages")}
          className={cn(
            "relative -mb-px inline-flex shrink-0 items-center gap-2 border-b-2 pb-3 text-sm font-bold transition",
            activeTab === "supply-shortages"
              ? "border-amber-600 text-amber-800"
              : "border-transparent text-slate-500 hover:text-slate-800",
          )}
        >
          <AlertTriangle className="h-4 w-4" />
          <span>공급부족 보고</span>
          {shortageBadgeCount !== undefined && (
            <Badge
              variant={activeTab === "supply-shortages" ? "amber" : "slate"}
              emphasis={activeTab === "supply-shortages" ? "solid" : "soft"}
            >
              최근 {formatNumber(shortageBadgeCount)}
            </Badge>
          )}
        </button>

        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "admin-dispositions"}
          onClick={() => switchTab("admin-dispositions")}
          className={cn(
            "relative -mb-px inline-flex shrink-0 items-center gap-2 border-b-2 pb-3 text-sm font-bold transition",
            activeTab === "admin-dispositions"
              ? "border-rose-600 text-rose-700"
              : "border-transparent text-slate-500 hover:text-slate-800",
          )}
        >
          <Gavel className="h-4 w-4" />
          <span>행정처분</span>
          {adminDispBadgeCount !== undefined && (
            <Badge
              variant={activeTab === "admin-dispositions" ? "rose" : "slate"}
              emphasis={activeTab === "admin-dispositions" ? "solid" : "soft"}
            >
              {formatNumber(adminDispBadgeCount)}
            </Badge>
          )}
        </button>

        <button
          type="button"
          role="tab"
          aria-selected={activeTab === "safety-letters"}
          onClick={() => switchTab("safety-letters")}
          className={cn(
            "relative -mb-px inline-flex shrink-0 items-center gap-2 border-b-2 pb-3 text-sm font-bold transition",
            activeTab === "safety-letters"
              ? "border-amber-600 text-amber-800"
              : "border-transparent text-slate-500 hover:text-slate-800",
          )}
        >
          <Megaphone className="h-4 w-4" />
          <span>안전성 서한</span>
          {letterBadgeCount !== undefined && (
            <Badge
              variant={activeTab === "safety-letters" ? "amber" : "slate"}
              emphasis={activeTab === "safety-letters" ? "solid" : "soft"}
            >
              {formatNumber(letterBadgeCount)}
            </Badge>
          )}
        </button>
      </div>

      {/* 필터 & 검색 바 */}
      <Card className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            aria-pressed={watchOnly}
            title="내 관심 목록 항목만 보기"
            onClick={() => update({ watch: watchOnly ? null : "1" })}
            className={cn(
              "inline-flex items-center gap-1 rounded-full border px-3 py-1.5 text-xs font-bold transition",
              watchOnly
                ? "border-amber-500 bg-amber-500/15 text-amber-800 dark:text-amber-300"
                : "border-slate-200 bg-white text-slate-600 hover:border-amber-300 hover:text-amber-700",
            )}
          >
            <Star
              className={cn(
                "h-3.5 w-3.5",
                watchOnly ? "fill-amber-500 text-amber-500" : "text-slate-400",
              )}
            />
            <span>관심</span>
            {watchlistTotal > 0 && (
              <span className="font-mono text-[11px] opacity-80">
                {watchlistTotal}
              </span>
            )}
          </button>

          {activeTab === "recalls" && (
            <>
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
            </>
          )}

          {activeTab === "supply-shortages" && (
            <>
              <button
                type="button"
                onClick={() => update({ active_only: null })}
                className={cn(
                  "rounded-full border px-3.5 py-1.5 text-xs font-bold transition",
                  activeOnly
                    ? "border-amber-600 bg-amber-600 text-white"
                    : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50",
                )}
              >
                최근 1년 보고만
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
                전체 누적 이력
              </button>
            </>
          )}

          {activeTab === "admin-dispositions" && (
            <>
              <button
                type="button"
                onClick={() => update({ active_only: null })}
                className={cn(
                  "rounded-full border px-3 py-1.5 text-xs font-bold transition",
                  activeOnly
                    ? "border-rose-600 bg-rose-600 text-white"
                    : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50",
                )}
              >
                공개 진행 중
              </button>
              <button
                type="button"
                onClick={() => update({ active_only: "0" })}
                className={cn(
                  "rounded-full border px-3 py-1.5 text-xs font-bold transition",
                  !activeOnly
                    ? "border-brand-600 bg-brand-600 text-white"
                    : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50",
                )}
              >
                전체 처분
              </button>
              <button
                type="button"
                onClick={() => update({ drugs_only: drugsOnly ? "0" : null })}
                className={cn(
                  "rounded-full border px-3 py-1.5 text-xs font-bold transition",
                  drugsOnly
                    ? "border-brand-500 bg-brand-50 text-brand-700"
                    : "border-slate-200 bg-white text-slate-500 hover:bg-slate-50",
                )}
              >
                허가 의약품만
              </button>
            </>
          )}

          {activeTab === "safety-letters" && (
            <span className="ml-1 text-xs font-medium text-slate-500">
              성분명·제품명·부작용 키워드로 발령 서한을 검색할 수 있습니다.
            </span>
          )}
        </div>

        <div className="relative w-full sm:w-80">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <ImeInput
            type="search"
            value={q}
            onValueChange={(value) => update({ q: value || null })}
            placeholder={headerMeta[activeTab].placeholder}
            className="h-9 w-full rounded-xl border border-slate-200 bg-surface-card pl-9 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none"
          />
        </div>
      </Card>

      {watchEmpty ? (
        <EmptyState
          icon={<Star className="h-6 w-6 text-amber-500" />}
          title="저장된 관심 목록이 없습니다"
          description="관심 품목·성분·제약사를 등록하면 해당 범위의 회수·공급부족·행정처분·안전성 서한만 모아볼 수 있습니다."
          action={
            <button
              type="button"
              onClick={() =>
                window.dispatchEvent(new CustomEvent("yak:open-watchlist-drawer"))
              }
              className="inline-flex items-center gap-1.5 rounded-xl bg-brand-600 px-4 py-2 text-xs font-bold text-white transition hover:bg-brand-700"
            >
              <Star className="h-3.5 w-3.5" />
              관심 목록 열기
            </button>
          }
        />
      ) : null}

      {/* 1. 회수·판매중지 목록 */}
      {!watchEmpty &&
        activeTab === "recalls" &&
        ((watchOnly ? watchlistSafetyQuery.isError : recallsQuery.isError) ? (
          <ErrorBanner
            error={watchOnly ? watchlistSafetyQuery.error : recallsQuery.error}
            onRetry={() =>
              void (watchOnly
                ? watchlistSafetyQuery.refetch()
                : recallsQuery.refetch())
            }
          />
        ) : (
            watchOnly ? watchlistSafetyQuery.isPending : recallsQuery.isPending
          ) ? (
          <div className="space-y-3">
            {Array.from({ length: 5 }).map((_, i) => (
              <Skeleton key={i} className="h-28 rounded-2xl" />
            ))}
          </div>
        ) : recallItems.length === 0 ? (
          <EmptyState title="조건에 해당하는 회수·판매중지 이력이 없습니다" />
        ) : (
          <div className="space-y-3">
            <p className="text-xs font-semibold text-slate-500">
              총{" "}
              <strong className="text-slate-900">
                {formatNumber(recallPagination?.total)}
              </strong>
              건
            </p>

            {recallItems.map((rec) => (
              <Card
                key={rec.recall_key}
                className={cn(
                  "space-y-2.5",
                  rec.is_active && "border-rose-200 bg-rose-50/20",
                )}
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge
                      variant={rec.is_active ? "rose" : "slate"}
                      emphasis={rec.is_active ? "solid" : "soft"}
                    >
                      {rec.is_active ? "진행 중" : "종료"}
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
                    {rec.open_end_date
                      ? ` ~ ${formatDate(rec.open_end_date)}`
                      : ""}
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

            {recallPagination && recallPagination.total_pages > 1 && (
              <Pagination
                page={recallPagination.page}
                totalPages={recallPagination.total_pages}
                onChange={(p) => update({ page: String(p) }, false)}
              />
            )}
          </div>
        ))}

      {/* 2. 공급부족 보고 목록 */}
      {!watchEmpty &&
        activeTab === "supply-shortages" &&
        ((watchOnly ? watchlistSafetyQuery.isError : shortagesQuery.isError) ? (
          <ErrorBanner
            error={
              watchOnly ? watchlistSafetyQuery.error : shortagesQuery.error
            }
            onRetry={() =>
              void (watchOnly
                ? watchlistSafetyQuery.refetch()
                : shortagesQuery.refetch())
            }
          />
        ) : (
            watchOnly
              ? watchlistSafetyQuery.isPending
              : shortagesQuery.isPending
          ) ? (
          <div className="space-y-3">
            {Array.from({ length: 5 }).map((_, i) => (
              <Skeleton key={i} className="h-24 rounded-2xl" />
            ))}
          </div>
        ) : shortageItems.length === 0 ? (
          <EmptyState title="조건에 해당하는 식약처 공급부족 보고 이력이 없습니다" />
        ) : (
          <div className="space-y-3">
            <p className="text-xs font-semibold text-slate-500">
              총{" "}
              <strong className="text-slate-900">
                {formatNumber(shortagePagination?.total)}
              </strong>
              건
            </p>

            {shortageItems.map((sh) => (
              <Card
                key={sh.shortage_key}
                className={cn(
                  "space-y-2",
                  sh.is_recent && "border-amber-200 bg-amber-50/20",
                )}
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <Badge
                      variant={sh.is_recent ? "amber" : "slate"}
                      emphasis={sh.is_recent ? "solid" : "soft"}
                    >
                      {sh.is_recent ? "최근 1년 보고" : "과거 이력"}
                    </Badge>
                    {sh.etc_otc_name && (
                      <Badge
                        variant={
                          sh.etc_otc_name === "전문의약품" ? "blue" : "sky"
                        }
                      >
                        {sh.etc_otc_name === "전문의약품" ? "전문" : "일반"}
                      </Badge>
                    )}
                    {sh.has_drug_detail && sh.item_seq ? (
                      <Link
                        to={`/drugs/${sh.item_seq}`}
                        className="text-sm font-extrabold text-slate-900 hover:text-brand-700 hover:underline"
                      >
                        {sh.item_name ?? sh.item_seq}
                      </Link>
                    ) : (
                      <span className="text-sm font-extrabold text-slate-900">
                        {sh.item_name ?? sh.item_seq ?? "품목명 미상"}
                      </span>
                    )}
                    <span className="text-xs text-slate-500">
                      {sh.entp_name ?? "-"}
                    </span>
                  </div>

                  <span className="font-mono text-xs text-slate-500">
                    보고일 {formatDate(sh.report_date)}
                  </span>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-xs">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <Badge
                      variant={
                        sh.pay_type_label === "급여" ? "emerald" : "slate"
                      }
                    >
                      {sh.pay_type_label}
                      {sh.max_price && sh.max_price > 0
                        ? ` ${formatPrice(sh.max_price)}`
                        : ""}
                    </Badge>
                    {sh.bundle_count > 0 && sh.item_seq && (
                      <Link to={`/drugs/${sh.item_seq}`}>
                        <Badge variant="blue">
                          동일제조 묶음 {sh.bundle_count}품목 →
                        </Badge>
                      </Link>
                    )}
                    {sh.std_codes_raw && (
                      <span className="truncate font-mono text-[11px] text-slate-400">
                        바코드: {sh.std_codes_raw}
                      </span>
                    )}
                  </div>

                  {sh.has_drug_detail && sh.item_seq && (
                    <Link
                      to={`/drugs/${sh.item_seq}`}
                      className="font-bold text-brand-700 hover:underline"
                    >
                      대체·상세 보기 →
                    </Link>
                  )}
                </div>
              </Card>
            ))}

            {shortagePagination && shortagePagination.total_pages > 1 && (
              <Pagination
                page={shortagePagination.page}
                totalPages={shortagePagination.total_pages}
                onChange={(p) => update({ page: String(p) }, false)}
              />
            )}
          </div>
        ))}

      {/* 3. 행정처분 목록 */}
      {!watchEmpty &&
        activeTab === "admin-dispositions" &&
        ((watchOnly ? watchlistSafetyQuery.isError : adminDispsQuery.isError) ? (
          <ErrorBanner
            error={
              watchOnly ? watchlistSafetyQuery.error : adminDispsQuery.error
            }
            onRetry={() =>
              void (watchOnly
                ? watchlistSafetyQuery.refetch()
                : adminDispsQuery.refetch())
            }
          />
        ) : (
            watchOnly
              ? watchlistSafetyQuery.isPending
              : adminDispsQuery.isPending
          ) ? (
          <div className="space-y-3">
            {Array.from({ length: 5 }).map((_, i) => (
              <Skeleton key={i} className="h-28 rounded-2xl" />
            ))}
          </div>
        ) : adminDispItems.length === 0 ? (
          <EmptyState title="조건에 해당하는 식약처 행정처분 내역이 없습니다" />
        ) : (
          <div className="space-y-3">
            <p className="text-xs font-semibold text-slate-500">
              총{" "}
              <strong className="text-slate-900">
                {formatNumber(adminDispPagination?.total)}
              </strong>
              건
            </p>

            {adminDispItems.map((ad) => (
              <Card
                key={ad.adm_disps_seq}
                className={cn(
                  "space-y-2.5",
                  ad.is_active && "border-rose-200 bg-rose-50/15",
                )}
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <Badge
                      variant={ad.is_active ? "rose" : "slate"}
                      emphasis={ad.is_active ? "solid" : "soft"}
                    >
                      {ad.is_active ? "공개 중" : "공개 종료"}
                    </Badge>
                    <span className="text-sm font-extrabold text-slate-900">
                      {ad.entp_name ?? "업체명 미상"}
                    </span>
                    {ad.entp_addr && (
                      <span className="text-xs text-slate-400">
                        ({ad.entp_addr})
                      </span>
                    )}
                  </div>
                  <span className="font-mono text-xs text-slate-500">
                    처분일 {formatDate(ad.settle_date)}
                    {ad.open_end_date
                      ? ` ~ ${formatDate(ad.open_end_date)}`
                      : ""}
                  </span>
                </div>

                {ad.disposition_detail && (
                  <p className="whitespace-pre-line text-xs font-semibold leading-relaxed text-slate-800">
                    {ad.disposition_detail}
                  </p>
                )}

                {ad.violated_law && (
                  <p className="whitespace-pre-line text-xs leading-relaxed text-slate-500">
                    {ad.violated_law}
                  </p>
                )}

                {ad.linked_drugs && ad.linked_drugs.length > 0 ? (
                  <div className="flex flex-wrap items-center gap-1.5 pt-1">
                    <span className="text-[11px] font-semibold text-slate-400">
                      연결 의약품:
                    </span>
                    {ad.linked_drugs.map((ld) => (
                      <Link
                        key={`${ad.adm_disps_seq}-${ld.item_seq}`}
                        to={`/drugs/${ld.item_seq}`}
                      >
                        <Badge variant="blue">{ld.item_name}</Badge>
                      </Link>
                    ))}
                  </div>
                ) : (
                  ad.item_name_raw && (
                    <p className="text-xs text-slate-500">
                      대상 품목: {ad.item_name_raw}
                    </p>
                  )
                )}
              </Card>
            ))}

            {adminDispPagination && adminDispPagination.total_pages > 1 && (
              <Pagination
                page={adminDispPagination.page}
                totalPages={adminDispPagination.total_pages}
                onChange={(p) => update({ page: String(p) }, false)}
              />
            )}
          </div>
        ))}

      {/* 4. 안전성 서한 목록 */}
      {!watchEmpty &&
        activeTab === "safety-letters" &&
        ((
          watchOnly ? watchlistSafetyQuery.isError : safetyLettersQuery.isError
        ) ? (
          <ErrorBanner
            error={
              watchOnly ? watchlistSafetyQuery.error : safetyLettersQuery.error
            }
            onRetry={() =>
              void (watchOnly
                ? watchlistSafetyQuery.refetch()
                : safetyLettersQuery.refetch())
            }
          />
        ) : (
            watchOnly
              ? watchlistSafetyQuery.isPending
              : safetyLettersQuery.isPending
          ) ? (
          <div className="space-y-3">
            {Array.from({ length: 5 }).map((_, i) => (
              <Skeleton key={i} className="h-32 rounded-2xl" />
            ))}
          </div>
        ) : letterItems.length === 0 ? (
          <EmptyState
            icon={<Megaphone className="h-6 w-6 text-amber-600" />}
            title="조건에 일치하는 의약품 안전성 서한·속보가 없습니다"
            description="다른 성분명이나 키워드로 다시 검색해 보세요."
          />
        ) : (
          <div className="space-y-3">
            <p className="text-xs font-semibold text-slate-500">
              총{" "}
              <strong className="text-slate-900">
                {formatNumber(letterPagination?.total)}
              </strong>
              건
            </p>

            {letterItems.map((sl) => {
              const isExpanded = Boolean(expandedLetters[sl.letter_no]);
              const hasMoreDetail = Boolean(
                (sl.content && sl.content !== sl.summary) || sl.action_detail,
              );
              const previewText = sl.summary ?? sl.content;

              return (
                <Card
                  key={sl.letter_no}
                  className="space-y-3 border-amber-200/80 bg-amber-50/15"
                >
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <Badge variant="amber" emphasis="solid">
                          {sl.div_name ?? "안전성서한"}
                        </Badge>
                        {sl.notice_no && (
                          <Badge variant="slate">{sl.notice_no}</Badge>
                        )}
                        {sl.dept_name && (
                          <span className="text-xs text-slate-500">
                            {sl.dept_name}
                          </span>
                        )}
                      </div>
                      <h2 className="text-sm font-extrabold leading-snug text-slate-900 sm:text-base">
                        {sl.title}
                      </h2>
                    </div>

                    <span className="shrink-0 font-mono text-xs text-slate-500">
                      공고일 {formatDate(sl.notice_date)}
                    </span>
                  </div>

                  {previewText && (
                    <p
                      className={cn(
                        "whitespace-pre-line text-xs leading-relaxed text-slate-700",
                        !isExpanded && "line-clamp-3",
                      )}
                    >
                      {previewText}
                    </p>
                  )}

                  {isExpanded && (
                    <div className="space-y-2.5 rounded-xl border border-amber-200/70 bg-white p-3.5 text-xs">
                      {sl.content && sl.content !== sl.summary && (
                        <div>
                          <p className="font-bold text-slate-800">상세 내용</p>
                          <p className="mt-1 whitespace-pre-line leading-relaxed text-slate-700">
                            {sl.content}
                          </p>
                        </div>
                      )}
                      {sl.action_detail && (
                        <div className="rounded-lg bg-amber-50/70 p-3">
                          <p className="font-bold text-amber-900">
                            주요 조치 및 당부사항
                          </p>
                          <p className="mt-1 whitespace-pre-line leading-relaxed text-slate-800">
                            {sl.action_detail}
                          </p>
                        </div>
                      )}
                    </div>
                  )}

                  <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                    <div className="flex flex-wrap items-center gap-2">
                      {sl.attach_file_url && (
                        <a
                          href={sl.attach_file_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1.5 rounded-lg border border-amber-300 bg-white px-3 py-1.5 text-xs font-semibold text-amber-900 transition hover:bg-amber-50"
                        >
                          <FileDown className="h-3.5 w-3.5" />
                          식약처 서한 원문 다운로드
                        </a>
                      )}
                      <Link
                        to="/drugs?has_safety_letter=true"
                        className="inline-flex items-center rounded-lg px-2.5 py-1.5 text-xs font-semibold text-brand-700 transition hover:bg-brand-50"
                      >
                        연관 의약품 모아보기
                      </Link>
                    </div>

                    {hasMoreDetail && (
                      <button
                        type="button"
                        onClick={() => toggleLetterExpand(sl.letter_no)}
                        className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs font-semibold text-slate-600 transition hover:bg-slate-100 hover:text-slate-900"
                      >
                        {isExpanded ? (
                          <>
                            접기
                            <ChevronUp className="h-3.5 w-3.5" />
                          </>
                        ) : (
                          <>
                            전문 · 조치사항 보기
                            <ChevronDown className="h-3.5 w-3.5" />
                          </>
                        )}
                      </button>
                    )}
                  </div>
                </Card>
              );
            })}

            {letterPagination && letterPagination.total_pages > 1 && (
              <Pagination
                page={letterPagination.page}
                totalPages={letterPagination.total_pages}
                onChange={(p) => update({ page: String(p) }, false)}
              />
            )}
          </div>
        ))}
    </div>
  );
}
