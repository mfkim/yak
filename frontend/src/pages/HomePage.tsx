import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertOctagon,
  ArrowRight,
  Building2,
  Clock,
  Megaphone,
  Pill,
  Search,
  ShieldAlert,
  Star,
} from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { YakLogo } from "@/components/layout/YakLogo";
import { Badge } from "@/components/ui/Badge";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Skeleton } from "@/components/ui/Skeleton";
import { SearchAutocompleteBox } from "@/features/search/SearchAutocompleteBox";
import { formatDate, formatNumber } from "@/lib/format";
import { useRecentStore } from "@/stores/useRecentStore";
import { useWatchlistStore } from "@/stores/useWatchlistStore";

const QUICK_ACTIONS = [
  {
    to: "/drugs/advanced",
    label: "약품 상세 검색",
    icon: Search,
  },
  {
    to: "/ident",
    label: "약품 식별 검색",
    icon: Pill,
  },
  {
    to: "/dur",
    label: "다제 DUR 점검",
    icon: ShieldAlert,
  },
] as const;

const SMART_SUGGESTED_QUERIES = [
  "고지혈증",
  "고혈압",
  "당뇨",
  "위식도역류",
  "알레르기비염",
  "편두통",
] as const;

export function HomePage() {
  const [heroSmartMode, setHeroSmartMode] = useState(false);
  const recentDrugs = useRecentStore((s) => s.recentDrugs);
  const watchDrugCount = useWatchlistStore((s) => s.drugs.length);
  const watchIngrCount = useWatchlistStore((s) => s.ingredients.length);
  const watchCompanyCount = useWatchlistStore((s) => s.companies.length);
  const watchlistTotal = watchDrugCount + watchIngrCount + watchCompanyCount;

  useEffect(() => {
    function handleSmartMode(event: Event) {
      setHeroSmartMode(Boolean((event as CustomEvent<boolean>).detail));
    }
    window.addEventListener("yak:hero-smart-mode", handleSmartMode);
    return () =>
      window.removeEventListener("yak:hero-smart-mode", handleSmartMode);
  }, []);
  const metaQuery = useQuery({
    queryKey: queryKeys.metaFilters(),
    staleTime: 5 * 60_000,
    queryFn: async () =>
      unwrapApi(await apiClient.GET("/api/v1/meta/filters")).data,
  });

  const updatesSummaryQuery = useQuery({
    queryKey: queryKeys.updates.summary(),
    staleTime: 5 * 60_000,
    queryFn: async () =>
      unwrapApi(await apiClient.GET("/api/v1/updates/summary")).data,
  });

  const recallsQuery = useQuery({
    queryKey: queryKeys.recalls.list({ active_only: true, page: 1, size: 3 }),
    staleTime: 5 * 60_000,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/recalls", {
          params: { query: { active_only: true, page: 1, size: 3 } },
        }),
      ),
  });

  const safetyLettersQuery = useQuery({
    queryKey: queryKeys.safetyLetters.list({ page: 1, size: 3 }),
    staleTime: 5 * 60_000,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/safety-letters", {
          params: { query: { page: 1, size: 3 } },
        }),
      ),
  });

  const suggested = metaQuery.data?.suggested_queries ?? [
    "리피토",
    "로수젯",
    "케이캡",
    "노바스크",
    "메트포르민",
    "아스피린",
    "타이레놀",
  ];

  const recallList = recallsQuery.data?.data ?? [];
  const safetyLetterList = safetyLettersQuery.data?.data ?? [];
  const updatesSummary = updatesSummaryQuery.data;

  return (
    <div className="hero-radial-bg pb-16">
      <section className="mx-auto max-w-5xl px-4 pb-12 pt-14 text-center sm:px-6 sm:pt-20">
        <YakLogo size="lg" className="mb-5 justify-center" />
        <h1 className="text-2xl font-bold leading-snug tracking-tight text-slate-900 sm:text-3xl">
          필요한 의약품 정보를
          <br />
          한 곳에서 빠르게
        </h1>
        <p className="mx-auto mt-3 max-w-xl text-sm leading-relaxed text-slate-500 sm:text-base">
          제품명과 성분명부터 질환별 정보와 안전 알림까지 간편하게 찾아보세요.
        </p>

        <div className="mt-7 rounded-3xl border border-line bg-white/95 p-4 text-left shadow-[var(--shadow-search)] backdrop-blur-sm sm:mt-9 sm:p-6">
          <SearchAutocompleteBox variant="hero" />

          <div className="mt-4 grid grid-cols-1 gap-2.5 sm:grid-cols-3">
            {QUICK_ACTIONS.map((item) => {
              const Icon = item.icon;
              return (
                <Link
                  key={item.to}
                  to={item.to}
                  className="flex h-11 items-center justify-center gap-2 rounded-full border border-slate-200/90 bg-white px-4 text-sm font-medium text-slate-700 transition hover:border-brand-200 hover:bg-brand-50/50 hover:text-brand-700"
                >
                  <Icon className="h-4 w-4 text-brand-600" />
                  {item.label}
                </Link>
              );
            })}
          </div>

          <div className="mt-5 flex flex-wrap items-center gap-2 border-t border-line pt-4">
            <span className="mr-1 text-xs font-semibold text-slate-500">
              {heroSmartMode ? "연관 검색 예시" : "예시 검색어"}
            </span>
            {(heroSmartMode ? SMART_SUGGESTED_QUERIES : suggested).map((kw) => (
              <Link
                key={kw}
                to={
                  heroSmartMode
                    ? `/drugs?q=${encodeURIComponent(kw)}&mode=smart`
                    : `/drugs?q=${encodeURIComponent(kw)}`
                }
                className="rounded-full bg-brand-50/90 px-3 py-1 text-xs font-medium text-brand-700 transition hover:bg-brand-100"
              >
                {kw}
              </Link>
            ))}
          </div>
        </div>

        {metaQuery.isError && (
          <div className="mt-4 text-left">
            <ErrorBanner
              error={metaQuery.error}
              onRetry={() => void metaQuery.refetch()}
            />
          </div>
        )}

        {(recentDrugs.length > 0 || watchlistTotal > 0) && (
          <div className="mt-5 flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-line bg-white/85 px-4 py-3 text-left shadow-xs">
            <div className="flex min-w-0 flex-1 flex-wrap items-center gap-1.5">
              <span className="inline-flex items-center gap-1 text-xs font-semibold text-slate-500">
                <Clock className="h-3.5 w-3.5 text-slate-400" />
                최근 본 약
              </span>
              {recentDrugs.length > 0 ? (
                recentDrugs.slice(0, 4).map((drug) => (
                  <Link
                    key={drug.item_seq}
                    to={`/drugs/${drug.item_seq}`}
                    className="max-w-[14rem] truncate rounded-full border border-line bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700 transition hover:border-brand-200 hover:bg-brand-50/70 hover:text-brand-700"
                  >
                    {drug.item_name}
                  </Link>
                ))
              ) : (
                <span className="text-xs text-slate-400">
                  아직 조회한 품목이 없습니다
                </span>
              )}
            </div>

            {watchlistTotal > 0 && (
              <button
                type="button"
                onClick={() =>
                  window.dispatchEvent(new Event("yak:open-watchlist-drawer"))
                }
                className="inline-flex shrink-0 items-center gap-1.5 rounded-full border border-amber-200 bg-amber-50/80 px-3 py-1 text-xs font-semibold text-amber-800 transition hover:bg-amber-100/80"
              >
                <Star className="h-3.5 w-3.5 fill-amber-500 text-amber-500" />
                <span>내 관심 {formatNumber(watchlistTotal)}</span>
              </button>
            )}
          </div>
        )}
      </section>

      {updatesSummary && (
        <section className="mx-auto max-w-5xl px-4 pb-5 sm:px-6">
          <div className="rounded-2xl border border-line bg-white p-4 shadow-[var(--shadow-card)] sm:px-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
                  <Activity className="h-4 w-4" />
                </span>
                <div>
                  <h2 className="text-sm font-bold text-slate-900">
                    허가 · 약가 · 특허 변동 현황
                  </h2>
                  <p className="text-xs text-slate-500">
                    실무 변동 모니터링 및 제약사·CMO 포트폴리오
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <Link
                  to="/companies"
                  className="inline-flex items-center gap-1 text-xs font-semibold text-slate-600 transition hover:text-brand-700"
                >
                  <Building2 className="h-3.5 w-3.5" />
                  제약사·CMO
                </Link>
                <Link
                  to="/updates"
                  className="inline-flex items-center gap-1 text-xs font-semibold text-brand-700 transition hover:text-brand-600"
                >
                  변동 보드
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            </div>

            <div className="mt-3.5 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
              <Link
                to="/updates?tab=permits"
                className="rounded-xl bg-slate-50/90 px-3 py-2.5 transition hover:bg-brand-50/60"
              >
                <p className="text-[11px] font-medium text-slate-500">
                  최근 30일 신규 허가
                </p>
                <p className="mt-0.5 font-mono text-base font-extrabold text-slate-900">
                  {formatNumber(updatesSummary.recent_permits_30d)}
                  <span className="ml-0.5 font-sans text-xs font-semibold text-slate-500">
                    건
                  </span>
                </p>
              </Link>
              <Link
                to="/updates?tab=changes"
                className="rounded-xl bg-slate-50/90 px-3 py-2.5 transition hover:bg-brand-50/60"
              >
                <p className="text-[11px] font-medium text-slate-500">
                  최근 30일 허가 변경
                </p>
                <p className="mt-0.5 font-mono text-base font-extrabold text-slate-900">
                  {formatNumber(updatesSummary.recent_changes_30d)}
                  <span className="ml-0.5 font-sans text-xs font-semibold text-slate-500">
                    건
                  </span>
                </p>
              </Link>
              <Link
                to="/updates?tab=pricing"
                className="rounded-xl bg-slate-50/90 px-3 py-2.5 transition hover:bg-brand-50/60"
              >
                <p className="text-[11px] font-medium text-slate-500">
                  최신 고시 약가
                  {updatesSummary.latest_price_apply_date
                    ? ` (${formatDate(updatesSummary.latest_price_apply_date)})`
                    : ""}
                </p>
                <p className="mt-0.5 font-mono text-base font-extrabold text-slate-900">
                  {formatNumber(updatesSummary.latest_price_notice_count)}
                  <span className="ml-0.5 font-sans text-xs font-semibold text-slate-500">
                    건
                  </span>
                </p>
              </Link>
              <Link
                to="/updates?tab=exclusivity"
                className="rounded-xl bg-slate-50/90 px-3 py-2.5 transition hover:bg-brand-50/60"
              >
                <p className="text-[11px] font-medium text-slate-500">
                  3년 내 독점권 만료
                </p>
                <p className="mt-0.5 font-mono text-base font-extrabold text-slate-900">
                  {formatNumber(updatesSummary.expiring_exclusivity_36m)}
                  <span className="ml-0.5 font-sans text-xs font-semibold text-slate-500">
                    건
                  </span>
                </p>
              </Link>
            </div>
          </div>
        </section>
      )}

      <section className="mx-auto grid max-w-5xl grid-cols-1 gap-4 px-4 pb-12 sm:px-6 lg:grid-cols-2">
        {/* 1) 회수·판매중지 알림 */}
        <div className="rounded-2xl border border-line bg-white p-4 shadow-[var(--shadow-card)] sm:p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-rose-50 text-rose-600">
                <AlertOctagon className="h-4 w-4" />
              </span>
              <div>
                <h2 className="text-sm font-bold text-slate-900">
                  회수·판매중지 알림
                </h2>
                <p className="text-xs text-slate-500">
                  식약처 위해의약품 최신 명령
                </p>
              </div>
              {recallsQuery.data && (
                <Badge variant="rose">
                  활성 {formatNumber(recallsQuery.data.pagination.total)}건
                </Badge>
              )}
            </div>
            <Link
              to="/recalls"
              className="inline-flex items-center gap-1 text-xs font-semibold text-brand-700 transition hover:text-brand-600"
            >
              전체 보기
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          {recallsQuery.isError ? (
            <div className="mt-4">
              <ErrorBanner
                error={recallsQuery.error}
                onRetry={() => void recallsQuery.refetch()}
              />
            </div>
          ) : recallsQuery.isPending ? (
            <div className="mt-3 space-y-3">
              {Array.from({ length: 2 }).map((_, index) => (
                <div key={index} className="border-t border-line pt-3">
                  <Skeleton className="h-4 w-2/3" />
                  <Skeleton className="mt-2 h-3 w-1/2" />
                </div>
              ))}
            </div>
          ) : recallList.length > 0 ? (
            <div className="mt-3 divide-y divide-slate-100">
              {recallList.map((recall) => {
                const content = (
                  <>
                    <p className="truncate text-sm font-semibold text-slate-800 group-hover:text-brand-700">
                      {recall.item_name ?? "품목명 미상"}
                    </p>
                    <p className="mt-1 flex flex-wrap items-center justify-between gap-x-3 gap-y-1 text-xs text-slate-500">
                      <span className="min-w-0 truncate">
                        {recall.entp_name ?? "업체 정보 없음"} ·{" "}
                        {recall.recall_reason ?? "회수·판매중지"}
                      </span>
                      <span className="shrink-0 font-mono">
                        {formatDate(recall.command_date)}
                      </span>
                    </p>
                  </>
                );

                return recall.item_seq ? (
                  <Link
                    key={recall.recall_key}
                    to={`/drugs/${recall.item_seq}`}
                    className="group block py-3 first:pt-1"
                  >
                    {content}
                  </Link>
                ) : (
                  <div
                    key={recall.recall_key}
                    className="block py-3 first:pt-1"
                  >
                    {content}
                  </div>
                );
              })}
            </div>
          ) : (
            <p className="mt-4 border-t border-line pt-4 text-sm text-slate-500">
              현재 활성 회수·판매중지 정보가 없습니다.
            </p>
          )}
        </div>

        {/* 2) 식약처 안전성 서한·속보 */}
        <div className="rounded-2xl border border-line bg-white p-4 shadow-[var(--shadow-card)] sm:p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-amber-50 text-amber-600">
                <Megaphone className="h-4 w-4" />
              </span>
              <div>
                <h2 className="text-sm font-bold text-slate-900">
                  의약품 안전성 서한·속보
                </h2>
                <p className="text-xs text-slate-500">
                  식약처 공식 안전성 긴급 공지
                </p>
              </div>
              {safetyLettersQuery.data && (
                <Badge variant="amber">
                  총 {formatNumber(safetyLettersQuery.data.pagination.total)}건
                </Badge>
              )}
            </div>
            <Link
              to="/safety-letters"
              className="inline-flex items-center gap-1 text-xs font-semibold text-brand-700 transition hover:text-brand-600"
            >
              전체 보기
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          {safetyLettersQuery.isError ? (
            <div className="mt-4">
              <ErrorBanner
                error={safetyLettersQuery.error}
                onRetry={() => void safetyLettersQuery.refetch()}
              />
            </div>
          ) : safetyLettersQuery.isPending ? (
            <div className="mt-3 space-y-3">
              {Array.from({ length: 2 }).map((_, index) => (
                <div key={index} className="border-t border-line pt-3">
                  <Skeleton className="h-4 w-3/4" />
                  <Skeleton className="mt-2 h-3 w-1/2" />
                </div>
              ))}
            </div>
          ) : safetyLetterList.length > 0 ? (
            <div className="mt-3 divide-y divide-slate-100">
              {safetyLetterList.map((sl) => (
                <Link
                  key={sl.letter_no}
                  to={`/safety-letters?q=${encodeURIComponent(sl.title.slice(0, 24))}`}
                  className="group block py-3 first:pt-1"
                >
                  <p className="truncate text-sm font-semibold text-slate-800 group-hover:text-brand-700">
                    {sl.title}
                  </p>
                  <p className="mt-1 flex flex-wrap items-center justify-between gap-x-3 gap-y-1 text-xs text-slate-500">
                    <span className="min-w-0 truncate">
                      {sl.div_name ?? "안전성서한"}
                      {sl.dept_name ? ` · ${sl.dept_name}` : ""}
                    </span>
                    <span className="shrink-0 font-mono">
                      {formatDate(sl.notice_date)}
                    </span>
                  </p>
                </Link>
              ))}
            </div>
          ) : (
            <p className="mt-4 border-t border-line pt-4 text-sm text-slate-500">
              등록된 의약품 안전성 서한·속보가 없습니다.
            </p>
          )}
        </div>
      </section>
    </div>
  );
}
