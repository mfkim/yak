import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  AlertOctagon,
  ArrowRight,
  Pill,
  Search,
  ShieldAlert,
  Sparkles,
  Stethoscope,
} from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { YakLogo } from "@/components/layout/YakLogo";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Skeleton } from "@/components/ui/Skeleton";
import { SearchAutocompleteBox } from "@/features/search/SearchAutocompleteBox";
import { formatDate, formatNumber } from "@/lib/format";

const QUICK_ACTIONS = [
  {
    to: "/drugs",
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

export function HomePage() {
  const metaQuery = useQuery({
    queryKey: queryKeys.metaFilters(),
    staleTime: 5 * 60_000,
    queryFn: async () =>
      unwrapApi(await apiClient.GET("/api/v1/meta/filters")).data,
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

  const suggested = metaQuery.data?.suggested_queries ?? [
    "타이레놀",
    "리피토",
    "이부프로펜",
    "아스피린",
    "게보린",
    "나프록센",
  ];

  return (
    <div className="hero-radial-bg pb-12">
      {/* 상단 히어로 & 플로팅 검색 카드 */}
      <section className="mx-auto max-w-4xl px-4 pb-10 pt-14 text-center sm:px-6 sm:pt-20">
        <YakLogo size="lg" className="justify-center" />

        <h1 className="mt-5 text-2xl font-bold leading-snug tracking-tight text-slate-900 sm:text-[28px]">
          의약품 검색과 임상 안전 정보를
          <br />
          더 빠르고 정확하게
        </h1>

        <div className="mt-9 rounded-[28px] border border-white/80 bg-white/95 p-4 text-left shadow-[var(--shadow-search)] backdrop-blur-sm sm:p-6">
          <SearchAutocompleteBox variant="hero" />

          {/* 3개 퀵 액션 필 버튼 */}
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

          {/* 예시 검색어 칩 */}
          <div className="mt-5 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-4">
            <span className="mr-1 text-xs font-semibold text-slate-500">
              예시 검색어
            </span>
            {suggested.map((kw) => (
              <Link
                key={kw}
                to={`/drugs?q=${encodeURIComponent(kw)}`}
                className="rounded-full bg-brand-50/90 px-3 py-1 text-xs font-medium text-brand-700 transition hover:bg-brand-100"
              >
                {kw}
              </Link>
            ))}
            <Link
              to="/drugs?q=%EA%B3%A0%EC%A7%80%ED%98%88%EC%A6%9D&mode=smart"
              className="inline-flex items-center gap-1 rounded-full border border-brand-200/80 bg-white px-3 py-1 text-xs font-medium text-brand-700 transition hover:bg-brand-50"
            >
              <Sparkles className="h-3 w-3" />
              고지혈증(스마트)
            </Link>
          </div>
        </div>
      </section>

      {/* 하단 실시간 데이터 플랫폼 & 회수 알림 배너 */}
      <section className="mx-auto max-w-4xl px-4 sm:px-6">
        {metaQuery.isError && (
          <div className="mb-4">
            <ErrorBanner
              error={metaQuery.error}
              onRetry={() => void metaQuery.refetch()}
            />
          </div>
        )}

        <div className="grid gap-5 rounded-3xl border border-brand-100/80 bg-gradient-to-br from-brand-50/90 via-white to-slate-50 p-6 shadow-[var(--shadow-card)] lg:grid-cols-12 sm:p-8">
          <div className="flex flex-col justify-between lg:col-span-7">
            <div>
              <span className="inline-flex items-center gap-1.5 text-xs font-bold text-brand-600">
                <Sparkles className="h-3.5 w-3.5" />
                yak Clinical Intelligence
              </span>
              <h2 className="mt-2 text-xl font-bold tracking-tight text-slate-900 sm:text-2xl">
                국내 허가·급여·DUR부터 해외 FDA까지
              </h2>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-600">
                식약처 허가 원문, 심평원 약가 이력, KCD-8 상병 매핑, 다제 병용금기 점검과
                openFDA 19섹션 모노그래프를 한 화면에서 무료로 조회하세요.
              </p>

              {metaQuery.isPending ? (
                <div className="mt-5 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
                  {Array.from({ length: 4 }).map((_, i) => (
                    <Skeleton key={i} className="h-16 rounded-xl" />
                  ))}
                </div>
              ) : (
                metaQuery.data && (
                  <div className="mt-5 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
                    <div className="rounded-xl border border-white bg-white/90 p-3 shadow-2xs">
                      <p className="text-[11px] font-medium text-slate-500">전체 품목</p>
                      <p className="mt-0.5 text-base font-bold text-slate-900">
                        {formatNumber(metaQuery.data.counts.total_drugs)}
                      </p>
                    </div>
                    <div className="rounded-xl border border-white bg-white/90 p-3 shadow-2xs">
                      <p className="text-[11px] font-medium text-brand-600">유통 중</p>
                      <p className="mt-0.5 text-base font-bold text-brand-700">
                        {formatNumber(metaQuery.data.counts.active_permits)}
                      </p>
                    </div>
                    <div className="rounded-xl border border-white bg-white/90 p-3 shadow-2xs">
                      <p className="text-[11px] font-medium text-slate-500">낱알 식별</p>
                      <p className="mt-0.5 text-base font-bold text-slate-900">
                        {formatNumber(metaQuery.data.counts.with_pill_ident)}
                      </p>
                    </div>
                    <div className="rounded-xl border border-white bg-white/90 p-3 shadow-2xs">
                      <p className="text-[11px] font-medium text-emerald-700">FDA 라벨</p>
                      <p className="mt-0.5 text-base font-bold text-emerald-700">
                        {formatNumber(metaQuery.data.counts.with_monograph)}
                      </p>
                    </div>
                  </div>
                )
              )}
            </div>

            <div className="mt-5 flex flex-wrap items-center gap-2.5">
              <Link to="/dur">
                <Button variant="primary" size="md">
                  <ShieldAlert className="h-4 w-4" />
                  다제 처방 DUR 점검
                </Button>
              </Link>
              <Link to="/diseases">
                <Button variant="secondary" size="md">
                  <Stethoscope className="h-4 w-4" />
                  상병코드 역검색
                </Button>
              </Link>
              {metaQuery.data?.latest_change_date && (
                <span className="ml-auto text-xs text-slate-400">
                  기준일 {formatDate(metaQuery.data.latest_change_date)}
                </span>
              )}
            </div>
          </div>

          {/* 우측 최신 활성 회수·판매중지 실시간 카드 */}
          <div className="flex flex-col justify-between rounded-2xl border border-line bg-white p-4 shadow-2xs lg:col-span-5">
            <div>
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 text-xs font-bold text-rose-700">
                  <AlertOctagon className="h-4 w-4" />
                  최근 회수·판매중지 알림
                </span>
                {recallsQuery.data && (
                  <Badge variant="rose">
                    활성 {formatNumber(recallsQuery.data.pagination.total)}건
                  </Badge>
                )}
              </div>

              <div className="mt-3 divide-y divide-slate-100">
                {recallsQuery.isPending &&
                  Array.from({ length: 3 }).map((_, i) => (
                    <div key={i} className="py-2.5">
                      <Skeleton className="h-4 w-4/5" />
                      <Skeleton className="mt-1.5 h-3 w-1/2" />
                    </div>
                  ))}

                {recallsQuery.data?.data.map((rec) => {
                  const content = (
                    <>
                      <p className="line-clamp-1 text-xs font-semibold text-slate-800 group-hover:text-brand-700">
                        {rec.item_name ?? "품목명 미상"}
                      </p>
                      <p className="mt-0.5 flex items-center justify-between gap-2 text-[11px] text-slate-500">
                        <span className="truncate">
                          {rec.entp_name ?? "-"} · {rec.recall_reason ?? "회수"}
                        </span>
                        <span className="shrink-0 font-mono text-[10px] text-slate-400">
                          {formatDate(rec.command_date)}
                        </span>
                      </p>
                    </>
                  );

                  return rec.item_seq ? (
                    <Link
                      key={rec.recall_key}
                      to={`/drugs/${rec.item_seq}`}
                      className="group block py-2.5 transition"
                    >
                      {content}
                    </Link>
                  ) : (
                    <div key={rec.recall_key} className="py-2.5">
                      {content}
                    </div>
                  );
                })}
              </div>
            </div>

            <Link
              to="/recalls"
              className="mt-3 inline-flex items-center justify-end gap-1 text-xs font-semibold text-brand-600 transition hover:text-brand-700"
            >
              전체 회수 이력 보기
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
