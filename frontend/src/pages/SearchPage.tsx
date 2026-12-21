import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import { Info, Network, RotateCcw, SlidersHorizontal } from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import type { DrugSearchQuery } from "@/api/types";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { ImeInput } from "@/components/ui/ImeInput";
import { Pagination } from "@/components/ui/Pagination";
import { Skeleton } from "@/components/ui/Skeleton";
import { CodeLookupBanner } from "@/features/search/CodeLookupBanner";
import { DrugResultCard } from "@/features/search/DrugResultCard";
import {
  SEARCH_FLAG_FILTERS,
  type SearchFlagKey,
} from "@/features/search/searchOptions";
import { usePageMeta } from "@/hooks/usePageMeta";
import { cn } from "@/lib/cn";
import { formatNumber } from "@/lib/format";

type SortKey = NonNullable<DrugSearchQuery["sort"]>;
type StatusTab = "active" | "inactive" | "all";

const SORT_OPTIONS: ReadonlyArray<{ value: SortKey; label: string }> = [
  { value: "relevance", label: "정확도순" },
  { value: "name_asc", label: "제품명 오름차순" },
  { value: "name_desc", label: "제품명 내림차순" },
  { value: "price_asc", label: "약가 낮은순" },
  { value: "price_desc", label: "약가 높은순" },
  { value: "permit_date_desc", label: "최신 허가순" },
];

function parseStatusTab(raw: string | null): StatusTab {
  if (raw === "inactive" || raw === "all") {
    return raw;
  }
  return "active";
}

function parseSort(raw: string | null): SortKey {
  if (SORT_OPTIONS.some((o) => o.value === raw)) {
    return raw as SortKey;
  }
  return "relevance";
}

function parsePositiveInt(raw: string | null, fallback: number): number {
  const n = Number(raw);
  return Number.isInteger(n) && n >= 1 ? n : fallback;
}

export function SearchPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [trayNotice, setTrayNotice] = useState<string | null>(null);

  const q = searchParams.get("q") ?? "";
  const mode: "standard" | "smart" =
    searchParams.get("mode") === "smart" ? "smart" : "standard";

  usePageMeta({
    title: q.trim() ? `'${q.trim()}' 의약품 검색 결과 | YAK` : "의약품 통합 검색 | YAK",
    description: q.trim()
      ? `'${q.trim()}'에 대한 국내 허가 의약품 검색 결과, 급여·약가·DUR·대체조제 정보.`
      : "약품명·성분명·보험코드(EDI)·표준바코드(KD)로 국내 허가 의약품을 빠르게 검색합니다.",
    canonicalPath: "/drugs",
  });
  const statusTab = parseStatusTab(searchParams.get("status"));
  const sort = parseSort(searchParams.get("sort"));
  const etcOtc = searchParams.get("etc_otc") ?? "";
  const payType = searchParams.get("pay_type") ?? "";
  const atcLvl4 = searchParams.get("atc_lvl4") ?? "";
  const ingrCode = searchParams.get("ingr_code") ?? "";
  const page = parsePositiveInt(searchParams.get("page"), 1);
  const size = [10, 20, 50].includes(Number(searchParams.get("size")))
    ? Number(searchParams.get("size"))
    : 20;

  const isBioeq = searchParams.get("bioeq") === "1";
  const isSafetyOtc = searchParams.get("safety_otc") === "1";
  const hasBundle = searchParams.get("bundle") === "1";
  const hasPatent = searchParams.get("patent") === "1";
  const hasMonograph = searchParams.get("monograph") === "1";
  const hasPregnancy = searchParams.get("pregnancy") === "1";
  const hasSafetyLetter = searchParams.get("safety_letter") === "1";
  const hasRecall = searchParams.get("recall") === "1";
  const isRare = searchParams.get("rare") === "1";
  const isNarcotic = searchParams.get("narcotic") === "1";

  const flagValues: Record<SearchFlagKey, boolean> = {
    bioeq: isBioeq,
    safety_otc: isSafetyOtc,
    bundle: hasBundle,
    patent: hasPatent,
    monograph: hasMonograph,
    pregnancy: hasPregnancy,
    safety_letter: hasSafetyLetter,
    recall: hasRecall,
    rare: isRare,
    narcotic: isNarcotic,
  };

  const apiParams: DrugSearchQuery = {
    q: q.trim() || undefined,
    mode,
    etc_otc: etcOtc || undefined,
    pay_type: payType || undefined,
    atc_lvl4: atcLvl4.trim() || undefined,
    ingr_code: ingrCode.trim() || undefined,
    is_active_permit:
      statusTab === "active" ? true : statusTab === "inactive" ? false : undefined,
    is_bioeq: isBioeq ? true : undefined,
    is_safety_otc: isSafetyOtc ? true : undefined,
    has_bundle: hasBundle ? true : undefined,
    has_patent: hasPatent ? true : undefined,
    has_monograph: hasMonograph ? true : undefined,
    has_dur_pregnancy: hasPregnancy ? true : undefined,
    has_safety_letter: hasSafetyLetter ? true : undefined,
    has_active_recall: hasRecall ? true : undefined,
    is_rare_drug: isRare ? true : undefined,
    is_narcotic: isNarcotic ? true : undefined,
    sort,
    page,
    size,
  };

  const metaQuery = useQuery({
    queryKey: queryKeys.metaFilters(),
    staleTime: 10 * 60_000,
    queryFn: async () =>
      unwrapApi(await apiClient.GET("/api/v1/meta/filters")).data,
  });

  const searchQuery = useQuery({
    queryKey: queryKeys.drugs.search(apiParams),
    placeholderData: (prev) => prev,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs", {
          params: { query: apiParams },
        }),
      ),
  });

  function updateParams(
    updates: Record<string, string | null>,
    { resetPage = true } = {},
  ) {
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
    setSearchParams(next);
  }

  function resetFilters() {
    const next = new URLSearchParams();
    if (q.trim()) {
      next.set("q", q.trim());
    }
    if (mode === "smart") {
      next.set("mode", "smart");
    }
    setSearchParams(next);
  }

  const etcOptions = metaQuery.data?.options.etc_otc_names ?? [
    "전문의약품",
    "일반의약품",
  ];
  const payOptions = metaQuery.data?.options.pay_types ?? ["급여", "비급여"];

  const facets = searchQuery.data?.facets;
  const pagination = searchQuery.data?.pagination;
  const items = searchQuery.data?.data ?? [];

  const hasActiveFilter =
    Boolean(etcOtc || payType) ||
    Boolean(atcLvl4 || ingrCode) ||
    statusTab !== "active" ||
    sort !== "relevance" ||
    Object.values(flagValues).some(Boolean);

  return (
    <div className="mx-auto max-w-6xl px-3 py-4 sm:px-6 sm:py-6">
      <section className="rounded-2xl border border-line bg-white p-3.5 shadow-2xs sm:p-4">
        <div className="flex flex-wrap items-center gap-x-5 gap-y-2.5">
          <label className="flex items-center gap-2 text-xs font-medium text-slate-500">
            <span>정렬기준</span>
            <select
              value={sort}
              onChange={(e) =>
                updateParams({
                  sort: e.target.value === "relevance" ? null : e.target.value,
                })
              }
              className="h-9 rounded-xl border border-slate-200 bg-white px-2.5 text-xs font-semibold text-slate-800 focus:border-brand-500 focus:outline-none"
            >
              {SORT_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </label>

          <label className="flex items-center gap-2 text-xs font-medium text-slate-500">
            <span>전문/일반</span>
            <select
              value={etcOtc}
              onChange={(e) => updateParams({ etc_otc: e.target.value || null })}
              className="h-9 rounded-xl border border-slate-200 bg-white px-2.5 text-xs font-semibold text-slate-800 focus:border-brand-500 focus:outline-none"
            >
              <option value="">전체</option>
              {etcOptions.map((opt) => (
                <option key={opt} value={opt}>
                  {opt}
                </option>
              ))}
            </select>
          </label>

          <label className="flex items-center gap-2 text-xs font-medium text-slate-500">
            <span>보험구분</span>
            <select
              value={payType}
              onChange={(e) => updateParams({ pay_type: e.target.value || null })}
              className="h-9 rounded-xl border border-slate-200 bg-white px-2.5 text-xs font-semibold text-slate-800 focus:border-brand-500 focus:outline-none"
            >
              <option value="">전체</option>
              {payOptions.map((opt) => (
                <option key={opt} value={opt}>
                  {opt}
                </option>
              ))}
            </select>
          </label>

          <label className="flex items-center gap-2 text-xs font-medium text-slate-500">
            <span>ATC 코드</span>
            <ImeInput
              type="text"
              value={atcLvl4}
              onValueChange={(value) =>
                updateParams({ atc_lvl4: value || null })
              }
              placeholder="C10AA · R05X"
              aria-label="ATC 분류 코드"
              className="h-9 w-28 rounded-xl border border-slate-200 bg-white px-2.5 text-xs font-semibold text-slate-800 placeholder:font-normal placeholder:text-slate-400 focus:border-brand-500 focus:outline-none"
            />
          </label>

          <div className="ml-auto flex items-center gap-1">
            <Link
              to={`/drugs/advanced${searchParams.size ? `?${searchParams.toString()}` : ""}`}
              className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-semibold text-brand-700 transition hover:bg-brand-50"
            >
              <SlidersHorizontal className="h-3.5 w-3.5" />
              상세 조건 검색
            </Link>
            <button
              type="button"
              onClick={resetFilters}
              disabled={!hasActiveFilter}
              className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-medium text-slate-500 transition hover:bg-slate-100 hover:text-slate-800 disabled:cursor-not-allowed disabled:opacity-40"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              초기화
            </button>
          </div>
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-1.5 border-t border-slate-100 pt-3">
          <span className="mr-1 inline-flex items-center gap-1 text-[11px] font-semibold text-slate-400">
            <SlidersHorizontal className="h-3 w-3" />
            임상 필터
          </span>
          {ingrCode.trim() && (
            <button
              type="button"
              onClick={() => updateParams({ ingr_code: null })}
              className="rounded-full border border-brand-500 bg-brand-600 px-2.5 py-1 text-xs font-medium text-white"
            >
              주성분코드: {ingrCode.trim().toUpperCase()} ×
            </button>
          )}
          {SEARCH_FLAG_FILTERS.map((f) => {
            const active = flagValues[f.key];
            return (
              <button
                key={f.key}
                type="button"
                aria-pressed={active}
                onClick={() => updateParams({ [f.key]: active ? null : "1" })}
                className={cn(
                  "rounded-full border px-2.5 py-1 text-xs font-medium transition",
                  active
                    ? "border-brand-500 bg-brand-600 text-white"
                    : "border-slate-200 bg-slate-50 text-slate-600 hover:border-brand-200 hover:bg-brand-50/60 hover:text-brand-700",
                )}
              >
                {f.label}
              </button>
            );
          })}
        </div>
      </section>

      {mode === "smart" && q.trim() && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-brand-200/80 bg-brand-50/70 px-4 py-2.5 text-xs text-brand-800">
          <span className="inline-flex items-center gap-1.5 font-medium">
            <Network className="h-3.5 w-3.5 text-brand-600" />
            <strong>&ldquo;{q.trim()}&rdquo;</strong> 연관 검색 적용 중 — 효능군·ATC 분류·연관 상병까지 확장 조회했습니다.
          </span>
          <button
            type="button"
            onClick={() => updateParams({ mode: null })}
            className="font-semibold underline underline-offset-2 hover:text-brand-950"
          >
            기본 검색으로 전환
          </button>
        </div>
      )}

      <div className="mt-5">
        <CodeLookupBanner code={q} />
      </div>

      <div className="flex flex-wrap items-end justify-between gap-3 border-b border-line">
        <div role="tablist" aria-label="유통 상태 분류" className="flex items-center gap-5">
          {(
            [
              {
                key: "active" as const,
                label: "유통 중",
                count: facets?.active_permit,
              },
              {
                key: "inactive" as const,
                label: "유통 중지",
                count: facets?.inactive_permit,
              },
              {
                key: "all" as const,
                label: "전체",
                count: facets?.total,
              },
            ] as const
          ).map((tab) => {
            const selected = statusTab === tab.key;
            return (
              <button
                key={tab.key}
                type="button"
                role="tab"
                aria-selected={selected}
                onClick={() =>
                  updateParams({ status: tab.key === "active" ? null : tab.key })
                }
                className={cn(
                  "relative -mb-px inline-flex items-center gap-2 border-b-2 pb-3 text-sm font-semibold transition",
                  selected
                    ? "border-brand-600 text-brand-700"
                    : "border-transparent text-slate-500 hover:text-slate-800",
                )}
              >
                <span>{tab.label}</span>
                <span
                  className={cn(
                    "rounded-full px-2 py-0.5 text-xs font-bold",
                    selected
                      ? "bg-brand-50 text-brand-700"
                      : "bg-slate-100 text-slate-500",
                  )}
                >
                  {tab.count !== undefined ? formatNumber(tab.count) : "…"}
                </span>
              </button>
            );
          })}
        </div>

        <p className="hidden pb-2.5 text-xs text-slate-400 sm:block">
          좌측 체크박스로 다제 DUR 점검함에 담을 수 있습니다
        </p>
      </div>

      {trayNotice && (
        <div className="mt-3 flex items-center justify-between rounded-xl border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs font-medium text-amber-900">
          <span>{trayNotice}</span>
          <button
            type="button"
            onClick={() => setTrayNotice(null)}
            className="font-semibold underline"
          >
            닫기
          </button>
        </div>
      )}

      <div className="mt-4">
        {searchQuery.isError ? (
          <ErrorBanner
            error={searchQuery.error}
            onRetry={() => void searchQuery.refetch()}
          />
        ) : searchQuery.isPending ? (
          <div className="space-y-3">
            {Array.from({ length: 6 }).map((_, i) => (
              <div
                key={i}
                className="flex items-center gap-4 rounded-2xl border border-line bg-white p-4"
              >
                <Skeleton className="h-5 w-5 rounded-md" />
                <Skeleton className="h-16 w-24 rounded-xl" />
                <div className="flex-1 space-y-2">
                  <Skeleton className="h-5 w-1/2" />
                  <Skeleton className="h-4 w-2/3" />
                  <Skeleton className="h-4 w-1/3" />
                </div>
              </div>
            ))}
          </div>
        ) : items.length === 0 ? (
          <EmptyState
            title={
              q.trim()
                ? `"${q.trim()}"에 일치하는 의약품이 없습니다`
                : "조건에 맞는 의약품이 없습니다"
            }
            description={
              statusTab === "active" && (facets?.inactive_permit ?? 0) > 0
                ? `현재 유통 중인 품목은 없지만, 유통 중지 품목 ${formatNumber(facets?.inactive_permit)}건이 존재합니다.`
                : "검색어를 확인하거나 연관 검색(질환명·효능군 확장)을 켜서 다시 시도해 보세요."
            }
            action={
              <div className="flex flex-wrap justify-center gap-2">
                {statusTab === "active" && (facets?.inactive_permit ?? 0) > 0 && (
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={() => updateParams({ status: "inactive" })}
                  >
                    유통 중지 {formatNumber(facets?.inactive_permit)}건 보기
                  </Button>
                )}
                {mode === "standard" && q.trim() && (
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => updateParams({ mode: "smart" })}
                  >
                    <Network className="h-3.5 w-3.5 text-brand-600" />
                    연관 검색으로 확장
                  </Button>
                )}
                {hasActiveFilter && (
                  <Button variant="secondary" size="sm" onClick={resetFilters}>
                    필터 초기화
                  </Button>
                )}
              </div>
            }
          />
        ) : (
          <div
            className={cn(
              "space-y-3 transition-opacity",
              searchQuery.isFetching && "opacity-70",
            )}
          >
            {items.map((drug) => (
              <DrugResultCard
                key={drug.item_seq}
                drug={drug}
                onTrayNotice={setTrayNotice}
              />
            ))}
          </div>
        )}
      </div>

      {pagination && pagination.total > 0 && (
        <div className="mt-6 flex flex-col items-center justify-between gap-3 sm:flex-row">
          <p className="text-xs text-slate-500">
            총 <strong className="text-slate-800">{formatNumber(pagination.total)}</strong>건
            중{" "}
            <strong>
              {pagination.page} / {pagination.total_pages}
            </strong>
            페이지
          </p>

          <Pagination
            page={pagination.page}
            totalPages={pagination.total_pages}
            onChange={(nextPage) =>
              updateParams({ page: String(nextPage) }, { resetPage: false })
            }
          />

          <select
            aria-label="페이지당 표시 건수"
            value={size}
            onChange={(e) => updateParams({ size: e.target.value })}
            className="h-9 rounded-xl border border-slate-200 bg-white px-3 text-xs font-semibold text-slate-700 focus:border-brand-500 focus:outline-none"
          >
            <option value={10}>10개씩</option>
            <option value={20}>20개씩</option>
            <option value={50}>50개씩</option>
          </select>
        </div>
      )}

      <aside className="mt-8 rounded-2xl border border-line bg-slate-50/90 p-5 text-xs leading-relaxed text-slate-500">
        <p className="flex items-center gap-1.5 font-semibold text-slate-700">
          <Info className="h-4 w-4 text-slate-400" />
          검색 안내
        </p>
        <ul className="mt-2 list-disc space-y-1 pl-5">
          <li>
            약품명, 영문명, 주성분, 업체명뿐만 아니라 9자리 보험코드(EDI)와 13자리
            표준바코드(KD)로도 바로 검색할 수 있습니다.
          </li>
          <li>
            <strong>연관 검색</strong>을 켜면 &ldquo;고지혈증&rdquo;, &ldquo;고혈압&rdquo;,
            &ldquo;당뇨&rdquo; 등 질환명과 효능군·ATC 분류까지 함께 조회됩니다.
          </li>
          <li>
            유통 여부와 급여·약가 정보는 식약처·심평원·KPIS 최신 공공데이터를 기반으로
            제공됩니다.
          </li>
        </ul>
      </aside>
    </div>
  );
}
