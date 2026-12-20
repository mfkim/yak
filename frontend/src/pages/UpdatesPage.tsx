import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import {
  Activity,
  AlertOctagon,
  Award,
  Clock,
  FileCheck2,
  History,
  Lock,
  RotateCcw,
  Search,
  TrendingDown,
  TrendingUp,
} from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import type {
  UpdatesChangesQuery,
  UpdatesExclusivityQuery,
  UpdatesPermitsQuery,
  UpdatesPricingQuery,
} from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { DrugThumb } from "@/components/ui/DrugThumb";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { ImeInput } from "@/components/ui/ImeInput";
import { Pagination } from "@/components/ui/Pagination";
import { Skeleton } from "@/components/ui/Skeleton";
import { useDebounce } from "@/hooks/useDebounce";
import { cn } from "@/lib/cn";
import {
  formatDate,
  formatNumber,
  formatPrice,
  formatSignedPrice,
} from "@/lib/format";

type UpdatesTabKey = "permits" | "changes" | "pricing" | "exclusivity";
type PermitKind = NonNullable<UpdatesPermitsQuery["kind"]>;
type ChangeCategory = NonNullable<UpdatesChangesQuery["category"]>;
type ExclusivityBarrier = NonNullable<UpdatesExclusivityQuery["barrier"]>;

function parseTabParam(raw: string | null): UpdatesTabKey {
  if (
    raw === "permits" ||
    raw === "changes" ||
    raw === "pricing" ||
    raw === "exclusivity"
  ) {
    return raw;
  }
  return "permits";
}

function changeBadgeTone(
  catLabel: string,
): "blue" | "emerald" | "amber" | "slate" {
  if (catLabel.includes("효능")) return "blue";
  if (catLabel.includes("용법") || catLabel.includes("용량")) return "emerald";
  if (catLabel.includes("주의") || catLabel.includes("부작용")) return "amber";
  return "slate";
}

export function UpdatesPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const activeTab = parseTabParam(searchParams.get("tab"));

  const [q, setQ] = useState("");
  const debouncedQ = useDebounce(q.trim(), 220);

  const [permitKind, setPermitKind] = useState<PermitKind>("permit");
  const [permitDays, setPermitDays] = useState(90);
  const [permitEtcOtc, setPermitEtcOtc] = useState("");
  const [onlyNewOrComp, setOnlyNewOrComp] = useState(false);

  const [changeCategory, setChangeCategory] = useState<ChangeCategory>("all");
  const [changeDays, setChangeDays] = useState(30);

  const [selectedApplyDate, setSelectedApplyDate] = useState("");
  const [pricingPayType, setPricingPayType] = useState("");

  const [horizonMonths, setHorizonMonths] = useState(36);
  const [barrierType, setBarrierType] = useState<ExclusivityBarrier>("all");
  const [unenteredOnly, setUnenteredOnly] = useState(false);

  const [page, setPage] = useState(1);

  function selectTab(next: UpdatesTabKey) {
    setPage(1);
    setSearchParams(next === "permits" ? {} : { tab: next });
  }

  const summaryQuery = useQuery({
    queryKey: queryKeys.updates.summary(),
    staleTime: 60_000,
    queryFn: async () =>
      unwrapApi(await apiClient.GET("/api/v1/updates/summary")).data,
  });

  const permitsParams: UpdatesPermitsQuery = {
    kind: permitKind,
    days: permitDays,
    etc_otc: permitEtcOtc || undefined,
    only_new_or_comp: onlyNewOrComp || undefined,
    q: debouncedQ || undefined,
    page,
    size: 15,
  };
  const permitsQuery = useQuery({
    queryKey: queryKeys.updates.permits(permitsParams),
    enabled: activeTab === "permits",
    placeholderData: (prev) => prev,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/updates/permits", {
          params: { query: permitsParams },
        }),
      ),
  });

  const changesParams: UpdatesChangesQuery = {
    days: changeDays,
    category: changeCategory,
    active_only: true,
    q: debouncedQ || undefined,
    page,
    size: 15,
  };
  const changesQuery = useQuery({
    queryKey: queryKeys.updates.changes(changesParams),
    enabled: activeTab === "changes",
    placeholderData: (prev) => prev,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/updates/changes", {
          params: { query: changesParams },
        }),
      ),
  });

  const pricingParams: UpdatesPricingQuery = {
    apply_date: selectedApplyDate || undefined,
    days: selectedApplyDate ? 0 : 120,
    pay_type: pricingPayType || undefined,
    q: debouncedQ || undefined,
    page,
    size: 15,
  };
  const pricingQuery = useQuery({
    queryKey: queryKeys.updates.pricing(pricingParams),
    enabled: activeTab === "pricing",
    placeholderData: (prev) => prev,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/updates/pricing", {
          params: { query: pricingParams },
        }),
      ),
  });

  const exclusivityParams: UpdatesExclusivityQuery = {
    horizon_months: horizonMonths,
    barrier: barrierType,
    unentered_only: unenteredOnly || undefined,
    q: debouncedQ || undefined,
    page,
    size: 15,
  };
  const exclusivityQuery = useQuery({
    queryKey: queryKeys.updates.exclusivity(exclusivityParams),
    enabled: activeTab === "exclusivity",
    placeholderData: (prev) => prev,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/updates/exclusivity", {
          params: { query: exclusivityParams },
        }),
      ),
  });

  const summary = summaryQuery.data;
  const permitList = permitsQuery.data?.data ?? [];
  const changeList = changesQuery.data?.data ?? [];
  const pricingList = pricingQuery.data?.data ?? [];
  const exclusivityList = exclusivityQuery.data?.data ?? [];

  const summaryCards: ReadonlyArray<{
    key: UpdatesTabKey;
    label: string;
    icon: typeof FileCheck2;
    metric: string;
    sub: string;
  }> = [
    {
      key: "permits",
      label: "인허가 변동",
      icon: FileCheck2,
      metric: summary
        ? `90일 허가 ${formatNumber(summary.recent_permits_90d)}건`
        : "…",
      sub: summary
        ? `30일 ${formatNumber(summary.recent_permits_30d)}건 · 취하 ${formatNumber(summary.recent_cancels_90d)}건`
        : "집계 중",
    },
    {
      key: "changes",
      label: "허가사항 변경",
      icon: History,
      metric: summary
        ? `30일 ${formatNumber(summary.recent_changes_30d)}품목`
        : "…",
      sub: summary?.latest_change_date
        ? `최근 변경 ${formatDate(summary.latest_change_date)}`
        : "집계 중",
    },
    {
      key: "pricing",
      label: "약가 · 급여 고시",
      icon: TrendingDown,
      metric: summary
        ? `최신 고시 ${formatNumber(summary.latest_price_notice_count)}품목`
        : "…",
      sub: summary?.latest_price_apply_date
        ? `적용일 ${formatDate(summary.latest_price_apply_date)}`
        : "집계 중",
    },
    {
      key: "exclusivity",
      label: "특허 · 독점 만료",
      icon: Lock,
      metric: summary
        ? `3년 내 ${formatNumber(summary.expiring_exclusivity_36m)}품목`
        : "…",
      sub: "등재특허 · 의약품 자료보호",
    },
  ];

  const activePagination =
    activeTab === "permits"
      ? permitsQuery.data?.pagination
      : activeTab === "changes"
        ? changesQuery.data?.pagination
        : activeTab === "pricing"
          ? pricingQuery.data?.pagination
          : exclusivityQuery.data?.pagination;

  const hasCustomFilter =
    Boolean(q.trim()) ||
    (activeTab === "permits" &&
      (permitKind !== "permit" ||
        permitDays !== 90 ||
        Boolean(permitEtcOtc) ||
        onlyNewOrComp)) ||
    (activeTab === "changes" &&
      (changeCategory !== "all" || changeDays !== 30)) ||
    (activeTab === "pricing" &&
      (Boolean(selectedApplyDate) || Boolean(pricingPayType))) ||
    (activeTab === "exclusivity" &&
      (horizonMonths !== 36 || barrierType !== "all" || unenteredOnly));

  function resetCurrentFilters() {
    setQ("");
    setPage(1);
    if (activeTab === "permits") {
      setPermitKind("permit");
      setPermitDays(90);
      setPermitEtcOtc("");
      setOnlyNewOrComp(false);
    } else if (activeTab === "changes") {
      setChangeCategory("all");
      setChangeDays(30);
    } else if (activeTab === "pricing") {
      setSelectedApplyDate("");
      setPricingPayType("");
    } else {
      setHorizonMonths(36);
      setBarrierType("all");
      setUnenteredOnly(false);
    }
  }

  return (
    <div className="mx-auto max-w-6xl space-y-5 px-4 py-6 sm:px-6">
      {/* 페이지 헤더 */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <span className="inline-flex items-center gap-1.5 text-xs font-bold text-brand-600">
            <Activity className="h-4 w-4" />
            식약처 · 심평원 고시 기준
          </span>
          <h1 className="mt-1 text-2xl font-extrabold tracking-tight text-slate-900">
            허가 · 약가 변동 현황
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            신규 허가·취하, 허가사항 변경 이력, 심평원 약가 고시, 특허·독점 만료
            예정 품목을 한곳에서 확인합니다.
          </p>
        </div>

        {summary && (
          <Link
            to="/recalls"
            className="inline-flex items-center gap-2 self-start rounded-xl border border-line bg-surface-card px-3 py-2 text-xs font-semibold text-slate-700 transition hover:border-brand-200 hover:text-brand-700 sm:self-auto"
          >
            <AlertOctagon className="h-3.5 w-3.5 text-rose-500" />
            <span>
              활성 회수{" "}
              <strong className="text-rose-600">
                {formatNumber(summary.active_recall_drugs)}
              </strong>{" "}
              · 공급부족{" "}
              <strong className="text-amber-600">
                {formatNumber(summary.recent_shortage_drugs)}
              </strong>
            </span>
          </Link>
        )}
      </div>

      {/* 상단 4칸 클릭형 요약 타일 (탭 스위처 겸용) */}
      <div className="grid grid-cols-2 gap-2.5 lg:grid-cols-4">
        {summaryCards.map((c) => {
          const Icon = c.icon;
          const selected = activeTab === c.key;
          return (
            <button
              key={c.key}
              type="button"
              onClick={() => selectTab(c.key)}
              className={cn(
                "rounded-2xl border p-3.5 text-left transition",
                selected
                  ? "border-brand-500 bg-brand-50/60 shadow-2xs ring-1 ring-brand-400/50"
                  : "border-line bg-surface-card hover:border-brand-200",
              )}
            >
              <div className="flex items-center justify-between gap-2">
                <span
                  className={cn(
                    "text-xs font-bold",
                    selected ? "text-brand-700" : "text-slate-600",
                  )}
                >
                  {c.label}
                </span>
                <Icon
                  className={cn(
                    "h-4 w-4 shrink-0",
                    selected ? "text-brand-600" : "text-slate-400",
                  )}
                />
              </div>
              <p className="mt-2 text-base font-extrabold tracking-tight text-slate-900 sm:text-lg">
                {c.metric}
              </p>
              <p className="mt-0.5 truncate text-[11px] text-slate-500">
                {c.sub}
              </p>
            </button>
          );
        })}
      </div>

      {/* 필터 & 검색 컨트롤 카드 */}
      <Card className="p-3.5 sm:p-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap items-center gap-1.5">
            {activeTab === "permits" && (
              <>
                {(
                  [
                    { key: "permit", label: "신규 허가" },
                    { key: "cancel", label: "취하·취소" },
                    { key: "all", label: "전체" },
                  ] as const
                ).map((opt) => (
                  <button
                    key={opt.key}
                    type="button"
                    onClick={() => {
                      setPermitKind(opt.key);
                      setPage(1);
                    }}
                    className={cn(
                      "rounded-xl border px-3 py-1.5 text-xs font-bold transition",
                      permitKind === opt.key
                        ? "border-brand-600 bg-brand-600 text-white"
                        : "border-line bg-slate-50/90 text-slate-600 hover:text-slate-900",
                    )}
                  >
                    {opt.label}
                  </button>
                ))}

                <select
                  aria-label="인허가 조회 기간"
                  value={permitDays}
                  onChange={(e) => {
                    setPermitDays(Number(e.target.value));
                    setPage(1);
                  }}
                  className="h-8 rounded-xl border border-line bg-surface-card px-2.5 text-xs font-semibold text-slate-700 focus:border-brand-500 focus:outline-none"
                >
                  <option value={30}>최근 30일</option>
                  <option value={90}>최근 90일</option>
                  <option value={365}>최근 1년</option>
                  <option value={0}>전체 기간</option>
                </select>

                <select
                  aria-label="전문 일반 구분"
                  value={permitEtcOtc}
                  onChange={(e) => {
                    setPermitEtcOtc(e.target.value);
                    setPage(1);
                  }}
                  className="h-8 rounded-xl border border-line bg-surface-card px-2.5 text-xs font-semibold text-slate-700 focus:border-brand-500 focus:outline-none"
                >
                  <option value="">전문·일반 전체</option>
                  <option value="전문">전문의약품</option>
                  <option value="일반">일반의약품</option>
                </select>

                <button
                  type="button"
                  aria-pressed={onlyNewOrComp}
                  onClick={() => {
                    setOnlyNewOrComp((prev) => !prev);
                    setPage(1);
                  }}
                  className={cn(
                    "rounded-xl border px-2.5 py-1.5 text-xs font-semibold transition",
                    onlyNewOrComp
                      ? "border-violet-500 bg-violet-500/12 text-violet-700 dark:text-violet-300"
                      : "border-line bg-surface-card text-slate-600 hover:border-brand-200",
                  )}
                >
                  신약 · 대조약만
                </button>
              </>
            )}

            {activeTab === "changes" && (
              <>
                {(
                  [
                    { key: "all", label: "전체 항목" },
                    { key: "efficacy", label: "효능·효과" },
                    { key: "dosage", label: "용법·용량" },
                    { key: "precaution", label: "주의사항·부작용" },
                    { key: "other", label: "성상·저장·기타" },
                  ] as const
                ).map((opt) => (
                  <button
                    key={opt.key}
                    type="button"
                    onClick={() => {
                      setChangeCategory(opt.key);
                      setPage(1);
                    }}
                    className={cn(
                      "rounded-xl border px-2.5 py-1.5 text-xs font-bold transition",
                      changeCategory === opt.key
                        ? "border-brand-600 bg-brand-600 text-white"
                        : "border-line bg-slate-50/90 text-slate-600 hover:text-slate-900",
                    )}
                  >
                    {opt.label}
                  </button>
                ))}

                <select
                  aria-label="허가변경 조회 기간"
                  value={changeDays}
                  onChange={(e) => {
                    setChangeDays(Number(e.target.value));
                    setPage(1);
                  }}
                  className="h-8 rounded-xl border border-line bg-surface-card px-2.5 text-xs font-semibold text-slate-700 focus:border-brand-500 focus:outline-none"
                >
                  <option value={14}>최근 14일</option>
                  <option value={30}>최근 30일</option>
                  <option value={90}>최근 90일</option>
                  <option value={0}>전체 기간</option>
                </select>
              </>
            )}

            {activeTab === "pricing" && (
              <>
                <select
                  aria-label="심평원 고시 적용일 선택"
                  value={selectedApplyDate}
                  onChange={(e) => {
                    setSelectedApplyDate(e.target.value);
                    setPage(1);
                  }}
                  className="h-8 rounded-xl border border-line bg-surface-card px-2.5 font-mono text-xs font-semibold text-slate-700 focus:border-brand-500 focus:outline-none"
                >
                  <option value="">최근 120일 고시 전체</option>
                  {(pricingQuery.data?.recent_apply_dates ?? []).map((b) => (
                    <option key={b.apply_start_date} value={b.apply_start_date}>
                      {formatDate(b.apply_start_date)} 고시 (
                      {formatNumber(b.drug_count)}품목)
                    </option>
                  ))}
                </select>

                <select
                  aria-label="급여구분 필터"
                  value={pricingPayType}
                  onChange={(e) => {
                    setPricingPayType(e.target.value);
                    setPage(1);
                  }}
                  className="h-8 rounded-xl border border-line bg-surface-card px-2.5 text-xs font-semibold text-slate-700 focus:border-brand-500 focus:outline-none"
                >
                  <option value="">급여구분 전체</option>
                  <option value="급여">급여</option>
                  <option value="임의불가">임의불가</option>
                  <option value="보훈급여">보훈급여</option>
                </select>
              </>
            )}

            {activeTab === "exclusivity" && (
              <>
                {(
                  [
                    { months: 12, label: "1년 내" },
                    { months: 36, label: "3년 내" },
                    { months: 60, label: "5년 내" },
                    { months: 0, label: "존속 전체" },
                  ] as const
                ).map((opt) => (
                  <button
                    key={opt.months}
                    type="button"
                    onClick={() => {
                      setHorizonMonths(opt.months);
                      setPage(1);
                    }}
                    className={cn(
                      "rounded-xl border px-2.5 py-1.5 text-xs font-bold transition",
                      horizonMonths === opt.months
                        ? "border-brand-600 bg-brand-600 text-white"
                        : "border-line bg-slate-50/90 text-slate-600 hover:text-slate-900",
                    )}
                  >
                    {opt.label}
                  </button>
                ))}

                <select
                  aria-label="독점권 장벽 종류"
                  value={barrierType}
                  onChange={(e) => {
                    setBarrierType(e.target.value as ExclusivityBarrier);
                    setPage(1);
                  }}
                  className="h-8 rounded-xl border border-line bg-surface-card px-2.5 text-xs font-semibold text-slate-700 focus:border-brand-500 focus:outline-none"
                >
                  <option value="all">특허 · 자료보호 전체</option>
                  <option value="patent">식약처 등재특허</option>
                  <option value="data_protection">의약품 자료보호</option>
                </select>

                <button
                  type="button"
                  aria-pressed={unenteredOnly}
                  onClick={() => {
                    setUnenteredOnly((prev) => !prev);
                    setPage(1);
                  }}
                  className={cn(
                    "rounded-xl border px-2.5 py-1.5 text-xs font-bold transition",
                    unenteredOnly
                      ? "border-emerald-600 bg-emerald-600 text-white"
                      : "border-emerald-300 bg-surface-card text-emerald-700 hover:bg-emerald-500/10 dark:text-emerald-400",
                  )}
                >
                  미진입 단독 품목만
                </button>
              </>
            )}
          </div>

          <div className="flex items-center gap-2">
            <div className="relative flex-1 lg:w-64">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-400" />
              <ImeInput
                type="search"
                value={q}
                onValueChange={(val) => {
                  setQ(val);
                  setPage(1);
                }}
                placeholder="제품명 · 성분명 · 제약사 필터"
                className="h-8.5 w-full rounded-xl border border-line bg-surface-card pl-8.5 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none"
              />
            </div>

            {hasCustomFilter && (
              <button
                type="button"
                onClick={resetCurrentFilters}
                title="필터 초기화"
                className="inline-flex h-8.5 shrink-0 items-center gap-1 rounded-xl border border-line bg-slate-50/90 px-2.5 text-xs font-semibold text-slate-600 transition hover:text-slate-900"
              >
                <RotateCcw className="h-3 w-3" />
                <span className="hidden sm:inline">초기화</span>
              </button>
            )}
          </div>
        </div>
      </Card>

      {/* 탭별 목록 결과 */}
      {activeTab === "permits" &&
        (permitsQuery.isError ? (
          <ErrorBanner
            error={permitsQuery.error}
            onRetry={() => void permitsQuery.refetch()}
          />
        ) : permitsQuery.isPending ? (
          <div className="space-y-2.5">
            {Array.from({ length: 6 }).map((_, i) => (
              <Skeleton key={i} className="h-20 w-full rounded-2xl" />
            ))}
          </div>
        ) : permitList.length === 0 ? (
          <EmptyState
            title="조건에 해당하는 인허가 변동 품목이 없습니다"
            description="조회 기간을 넓히거나 검색어를 지우고 다시 확인해 보세요."
          />
        ) : (
          <div className="space-y-2.5">
            {permitList.map((item) => {
              const isPermit = item.event_type === "permit";
              const etcShort =
                item.etc_otc_name === "전문의약품"
                  ? "전문"
                  : item.etc_otc_name === "일반의약품"
                    ? "일반"
                    : item.etc_otc_name;
              return (
                <article
                  key={`${item.event_type}-${item.item_seq}`}
                  className="group flex flex-col gap-3 rounded-2xl border border-line bg-surface-card p-3.5 transition hover:border-brand-200 hover:shadow-[var(--shadow-card)] sm:flex-row sm:items-center sm:px-4"
                >
                  <Link
                    to={`/drugs/${item.item_seq}`}
                    className="flex min-w-0 flex-1 items-center gap-3"
                  >
                    <DrugThumb
                      src={item.item_image}
                      alt={item.item_name}
                      size="sm"
                      formName={item.form_name}
                      route={item.route}
                    />
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <Badge
                          variant={isPermit ? "emerald" : "rose"}
                          emphasis={isPermit ? "soft" : "solid"}
                        >
                          {isPermit
                            ? "신규 허가"
                            : (item.cancel_status ?? "취하·취소")}
                        </Badge>
                        {etcShort && (
                          <Badge
                            variant={etcShort === "전문" ? "blue" : "sky"}
                          >
                            {etcShort}
                          </Badge>
                        )}
                        {item.is_new_drug && (
                          <Badge variant="violet">신약</Badge>
                        )}
                        {item.is_comp_drug && (
                          <Badge variant="violet">대조약</Badge>
                        )}
                        {item.is_bioeq && <Badge variant="emerald">생동</Badge>}
                        <span className="truncate text-sm font-bold text-slate-900 group-hover:text-brand-700">
                          {item.item_name}
                        </span>
                      </div>

                      <p className="mt-1 truncate text-xs text-slate-500">
                        <strong className="font-semibold text-slate-700">
                          {item.entp_name ?? "-"}
                        </strong>
                        {item.main_ingr_summary
                          ? ` · ${item.main_ingr_summary}`
                          : ""}
                        {item.class_name ? ` · ${item.class_name}` : ""}
                      </p>
                    </div>
                  </Link>

                  <div className="flex items-center justify-between gap-3 border-t border-slate-100 pt-2.5 text-xs sm:flex-col sm:items-end sm:border-t-0 sm:pt-0 dark:border-slate-800">
                    <span className="font-mono font-bold text-slate-700">
                      {isPermit ? "허가" : "취하"} {formatDate(item.event_date)}
                    </span>
                    <div className="flex items-center gap-1.5">
                      <Badge
                        variant={
                          item.pay_type_label === "급여" ? "emerald" : "slate"
                        }
                      >
                        {item.pay_type_label}
                      </Badge>
                      {item.max_price && item.max_price > 0 ? (
                        <span className="font-mono font-bold text-slate-900">
                          {formatPrice(item.max_price)}
                        </span>
                      ) : null}
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        ))}

      {activeTab === "changes" &&
        (changesQuery.isError ? (
          <ErrorBanner
            error={changesQuery.error}
            onRetry={() => void changesQuery.refetch()}
          />
        ) : changesQuery.isPending ? (
          <div className="space-y-2.5">
            {Array.from({ length: 6 }).map((_, i) => (
              <Skeleton key={i} className="h-24 w-full rounded-2xl" />
            ))}
          </div>
        ) : changeList.length === 0 ? (
          <EmptyState
            title="해당 조건의 허가사항 변경 내역이 없습니다"
            description="변경 항목 필터를 '전체 항목'으로 바꾸거나 조회 기간을 넓혀 보세요."
          />
        ) : (
          <div className="space-y-2.5">
            {changeList.map((item) => (
              <article
                key={item.item_seq}
                className="group rounded-2xl border border-line bg-surface-card p-3.5 transition hover:border-brand-200 hover:shadow-[var(--shadow-card)] sm:px-4"
              >
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <Link
                    to={`/drugs/${item.item_seq}`}
                    className="flex min-w-0 flex-1 items-center gap-3"
                  >
                    <DrugThumb
                      src={item.item_image}
                      alt={item.item_name}
                      size="sm"
                      formName={item.form_name}
                      route={item.route}
                    />
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        {item.latest_categories.map((cat) => (
                          <Badge key={cat} variant={changeBadgeTone(cat)}>
                            {cat}
                          </Badge>
                        ))}
                        <span className="truncate text-sm font-bold text-slate-900 group-hover:text-brand-700">
                          {item.item_name}
                        </span>
                      </div>
                      <p className="mt-1 truncate text-xs text-slate-500">
                        <strong className="font-semibold text-slate-700">
                          {item.entp_name ?? "-"}
                        </strong>
                        {item.main_ingr_summary
                          ? ` · ${item.main_ingr_summary}`
                          : ""}
                      </p>
                    </div>
                  </Link>

                  <span className="shrink-0 font-mono text-xs font-bold text-brand-700">
                    변경일 {formatDate(item.change_date)}
                  </span>
                </div>

                {item.timeline.length > 0 && (
                  <div className="mt-2.5 flex flex-wrap items-center gap-1.5 border-t border-slate-100 pt-2.5 text-[11px] dark:border-slate-800">
                    <Clock className="h-3 w-3 shrink-0 text-slate-400" />
                    {item.timeline.slice(0, 5).map((ev, idx) => (
                      <span
                        key={`${ev.change_date ?? "nd"}-${ev.raw_label}-${idx}`}
                        className="inline-flex items-center gap-1 rounded-lg bg-slate-50/90 px-2 py-0.5 text-slate-600"
                      >
                        {ev.change_date && (
                          <span className="font-mono text-slate-400">
                            {formatDate(ev.change_date)}
                          </span>
                        )}
                        <span className="font-medium text-slate-700">
                          {ev.category_label}
                        </span>
                      </span>
                    ))}
                  </div>
                )}
              </article>
            ))}
          </div>
        ))}

      {activeTab === "pricing" &&
        (pricingQuery.isError ? (
          <ErrorBanner
            error={pricingQuery.error}
            onRetry={() => void pricingQuery.refetch()}
          />
        ) : pricingQuery.isPending ? (
          <div className="space-y-2.5">
            {Array.from({ length: 6 }).map((_, i) => (
              <Skeleton key={i} className="h-20 w-full rounded-2xl" />
            ))}
          </div>
        ) : pricingList.length === 0 ? (
          <EmptyState
            title="해당 고시 조건의 약가 등재·개정 품목이 없습니다"
            description="다른 고시 적용일을 선택하거나 검색어를 초기화해 보세요."
          />
        ) : (
          <div className="space-y-2.5">
            {pricingList.map((item) => {
              const priceDelta = item.price_change;
              const hasDelta =
                priceDelta !== null &&
                priceDelta !== undefined &&
                priceDelta !== 0;
              const isDown = (priceDelta ?? 0) < 0;

              return (
                <article
                  key={`${item.item_seq}-${item.edi_code ?? ""}`}
                  className="group flex flex-col gap-3 rounded-2xl border border-line bg-surface-card p-3.5 transition hover:border-brand-200 hover:shadow-[var(--shadow-card)] sm:flex-row sm:items-center sm:px-4"
                >
                  <Link
                    to={`/drugs/${item.item_seq}`}
                    className="flex min-w-0 flex-1 items-center gap-3"
                  >
                    <DrugThumb
                      src={item.item_image}
                      alt={item.item_name}
                      size="sm"
                      formName={item.form_name}
                      route={item.route}
                    />
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <Badge
                          variant={
                            item.pay_type_label === "급여"
                              ? "emerald"
                              : item.pay_type_label === "임의불가"
                                ? "rose"
                                : "slate"
                          }
                        >
                          {item.pay_type_label}
                        </Badge>
                        {item.subst_possible_label && (
                          <Badge variant="blue">
                            대체 {item.subst_possible_label}
                          </Badge>
                        )}
                        <span className="truncate text-sm font-bold text-slate-900 group-hover:text-brand-700">
                          {item.item_name}
                        </span>
                      </div>
                      <p className="mt-1 truncate text-xs text-slate-500">
                        <strong className="font-semibold text-slate-700">
                          {item.entp_name ?? "-"}
                        </strong>
                        {item.edi_code ? ` · EDI ${item.edi_code}` : ""}
                        {item.main_ingr_summary
                          ? ` · ${item.main_ingr_summary}`
                          : ""}
                      </p>
                    </div>
                  </Link>

                  <div className="flex items-center justify-between gap-3 border-t border-slate-100 pt-2.5 sm:flex-col sm:items-end sm:border-t-0 sm:pt-0 dark:border-slate-800">
                    <div className="flex items-baseline gap-1.5">
                      <span className="text-sm font-extrabold text-slate-900">
                        {formatPrice(item.max_price)}
                      </span>
                      {item.hira_unit && (
                        <span className="text-[11px] text-slate-400">
                          / {item.hira_spec ?? "1"}
                          {item.hira_unit}
                        </span>
                      )}
                    </div>

                    <div className="flex items-center gap-2 text-xs">
                      {hasDelta && priceDelta !== null && priceDelta !== undefined && (
                        <span
                          className={cn(
                            "inline-flex items-center gap-0.5 font-mono font-bold",
                            isDown
                              ? "text-emerald-700 dark:text-emerald-400"
                              : "text-rose-600",
                          )}
                        >
                          {isDown ? (
                            <TrendingDown className="h-3.5 w-3.5" />
                          ) : (
                            <TrendingUp className="h-3.5 w-3.5" />
                          )}
                          {formatSignedPrice(priceDelta)}
                          {item.price_change_pct !== null &&
                          item.price_change_pct !== undefined
                            ? ` (${item.price_change_pct > 0 ? "+" : ""}${item.price_change_pct}%)`
                            : ""}
                        </span>
                      )}
                      <span className="font-mono text-[11px] text-slate-400">
                        고시 {formatDate(item.apply_start_date)}
                      </span>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        ))}

      {activeTab === "exclusivity" &&
        (exclusivityQuery.isError ? (
          <ErrorBanner
            error={exclusivityQuery.error}
            onRetry={() => void exclusivityQuery.refetch()}
          />
        ) : exclusivityQuery.isPending ? (
          <div className="space-y-2.5">
            {Array.from({ length: 6 }).map((_, i) => (
              <Skeleton key={i} className="h-22 w-full rounded-2xl" />
            ))}
          </div>
        ) : exclusivityList.length === 0 ? (
          <EmptyState
            title="선택한 기간 내 만료 예정인 특허·독점 품목이 없습니다"
            description="탐색 범위를 '5년 내' 또는 '존속 전체'로 넓혀 확인해 보세요."
          />
        ) : (
          <div className="space-y-2.5">
            {exclusivityList.map((item) => {
              const hasTwoStage =
                item.final_expiry_date !== item.next_expiry_date;
              return (
                <article
                  key={item.item_seq}
                  className="group flex flex-col gap-3 rounded-2xl border border-line bg-surface-card p-3.5 transition hover:border-brand-200 hover:shadow-[var(--shadow-card)] sm:flex-row sm:items-center sm:px-4"
                >
                  <Link
                    to={`/drugs/${item.item_seq}`}
                    className="flex min-w-0 flex-1 items-center gap-3"
                  >
                    <DrugThumb
                      src={item.item_image}
                      alt={item.item_name}
                      size="sm"
                      formName={item.form_name}
                      route={item.route}
                    />
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <Badge
                          variant={
                            item.days_to_next_expiry <= 365 ? "amber" : "violet"
                          }
                          emphasis={
                            item.days_to_next_expiry <= 365 ? "solid" : "soft"
                          }
                        >
                          {item.d_day_label}
                        </Badge>
                        {item.barrier_labels.map((lbl) => (
                          <Badge key={lbl} variant="blue">
                            <Award className="h-3 w-3" />
                            {lbl}
                          </Badge>
                        ))}
                        {item.is_new_drug && (
                          <Badge variant="violet">신약</Badge>
                        )}
                        {item.is_comp_drug && (
                          <Badge variant="sky">대조약</Badge>
                        )}
                        <span className="truncate text-sm font-bold text-slate-900 group-hover:text-brand-700">
                          {item.item_name}
                        </span>
                      </div>

                      <p className="mt-1 truncate text-xs text-slate-500">
                        <strong className="font-semibold text-slate-700">
                          {item.entp_name ?? "-"}
                        </strong>
                        {item.main_ingr_summary
                          ? ` · ${item.main_ingr_summary}`
                          : ""}
                      </p>
                    </div>
                  </Link>

                  <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2.5 text-xs sm:flex-col sm:items-end sm:border-t-0 sm:pt-0 dark:border-slate-800">
                    <span className="font-mono font-bold text-slate-800">
                      {hasTwoStage
                        ? `1차 ${formatDate(item.next_expiry_date)} → 최종 ${formatDate(item.final_expiry_date)}`
                        : `만료일 ${formatDate(item.next_expiry_date)}`}
                    </span>
                    <div className="flex items-center gap-1.5">
                      <Badge
                        variant={
                          item.same_ingr_peer_count === 0 ? "emerald" : "slate"
                        }
                      >
                        {item.same_ingr_peer_count === 0
                          ? "미진입 단독"
                          : `동일성분 경쟁 ${formatNumber(item.same_ingr_peer_count)}`}
                      </Badge>
                      {item.max_price && item.max_price > 0 ? (
                        <span className="font-mono font-semibold text-slate-700">
                          {formatPrice(item.max_price)}
                        </span>
                      ) : null}
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        ))}

      {activePagination && activePagination.total_pages > 1 && (
        <div className="pt-2">
          <Pagination
            page={activePagination.page}
            totalPages={activePagination.total_pages}
            onChange={setPage}
          />
        </div>
      )}
    </div>
  );
}
