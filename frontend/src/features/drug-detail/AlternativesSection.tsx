import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  Check,
  ClipboardCopy,
  Factory,
  GitCompareArrows,
  RotateCcw,
  Search,
  ShieldCheck,
  TrendingDown,
  TrendingUp,
} from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import type { DrugAlternativesQuery } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { DrugThumb } from "@/components/ui/DrugThumb";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { ImeInput } from "@/components/ui/ImeInput";
import { Pagination } from "@/components/ui/Pagination";
import { CsvExportButton } from "@/features/common/CsvExportButton";
import { MarketSpectrumCard } from "@/features/drug-detail/MarketSpectrumCard";
import { Skeleton } from "@/components/ui/Skeleton";
import { useDebounce } from "@/hooks/useDebounce";
import { cn } from "@/lib/cn";
import { CSV_EXPLORE_MAX_ROWS, downloadCsv } from "@/lib/csv";
import {
  formatDate,
  formatNumber,
  formatPrice,
  formatSignedPrice,
} from "@/lib/format";
import { buildSubstNoticeText } from "@/lib/substNotice";

type ViewTab = "same_ingredient" | "same_efficacy" | "bundle";
type AltSort = NonNullable<DrugAlternativesQuery["sort"]>;

const ALT_TYPE_LABEL: Record<string, string> = {
  SAME_INGR_EXACT: "동일성분·함량",
  SAME_INGR_BASE: "동일성분 (함량·제형 상이)",
  SAME_INGR_ATC7: "동일성분 (ATC5)",
  SAME_EFFICACY_ATC4: "동일 약효군",
};

const ADDITIVE_FILTER_OPTIONS = [
  { code: "lactose", label: "유당" },
  { code: "tar_color", label: "타르색소" },
  { code: "aspartame", label: "아스파탐" },
  { code: "benzoate_paraben", label: "벤조산·파라벤" },
  { code: "sulfite", label: "아황산류" },
  { code: "benzalkonium", label: "벤잘코늄" },
  { code: "benzyl_alcohol", label: "벤질알코올" },
  { code: "sorbitol_fructose", label: "소르비톨·과당" },
] as const;

interface AlternativesSectionProps {
  itemSeq: string;
  sourceItemName?: string;
  sourceEntpName?: string | null;
  sourceEdiCode?: string | null;
  ingrCode?: string | null;
  bundleCount?: number;
  sourcePayTypeLabel?: string;
  sourceMaxPrice?: number | null;
  sourceSpec?: string | null;
  sourceUnit?: string | null;
}

export function AlternativesSection({
  itemSeq,
  sourceItemName,
  sourceEntpName,
  sourceEdiCode,
  ingrCode,
  bundleCount = 0,
  sourcePayTypeLabel,
  sourceMaxPrice,
  sourceSpec,
  sourceUnit,
}: AlternativesSectionProps) {
  const [tab, setTab] = useState<ViewTab>("same_ingredient");
  const [sort, setSort] = useState<AltSort>("default");
  const [filterQ, setFilterQ] = useState("");
  const [safeSubstOnly, setSafeSubstOnly] = useState(false);
  const [excludedAdditives, setExcludedAdditives] = useState<string[]>([]);
  const [selectedCmoKey, setSelectedCmoKey] = useState<string | null>(null);
  const [page, setPage] = useState(1);
  const [copiedAltSeq, setCopiedAltSeq] = useState<string | null>(null);
  const [csvNotice, setCsvNotice] = useState<{
    text: string;
    tone: "info" | "warn";
  } | null>(null);

  useEffect(() => {
    function handleOpenTab(event: Event) {
      const next = (event as CustomEvent<ViewTab>).detail;
      if (
        next === "same_ingredient" ||
        next === "same_efficacy" ||
        next === "bundle"
      ) {
        setTab(next);
        if (next !== "same_ingredient") {
          setSafeSubstOnly(false);
        }
        setPage(1);
      }
    }

    function handleExternalFilter(event: Event) {
      const payload = (
        event as CustomEvent<{
          excludeAdditive?: string;
          safeSubstOnly?: boolean;
        }>
      ).detail;
      if (!payload) return;
      setTab("same_ingredient");
      setPage(1);
      if (payload.safeSubstOnly !== undefined) {
        setSafeSubstOnly(payload.safeSubstOnly);
      }
      if (payload.excludeAdditive) {
        const code = payload.excludeAdditive;
        setExcludedAdditives((prev) =>
          prev.includes(code) ? prev : [...prev, code],
        );
      }
    }

    window.addEventListener("yak:open-alt-tab", handleOpenTab);
    window.addEventListener("yak:filter-alternatives", handleExternalFilter);
    return () => {
      window.removeEventListener("yak:open-alt-tab", handleOpenTab);
      window.removeEventListener(
        "yak:filter-alternatives",
        handleExternalFilter,
      );
    };
  }, []);

  const debouncedQ = useDebounce(filterQ.trim(), 220);

  const altGroup =
    tab === "same_efficacy" ? "same_efficacy" : "same_ingredient";
  const excludeCsv =
    excludedAdditives.length > 0 ? excludedAdditives.join(",") : undefined;

  const params: DrugAlternativesQuery = {
    group: altGroup,
    sort,
    q: debouncedQ || undefined,
    safe_subst_only: safeSubstOnly || undefined,
    exclude_additives: excludeCsv,
    cmo_key: selectedCmoKey ?? undefined,
    page,
    size: 10,
  };

  const altQuery = useQuery({
    queryKey: queryKeys.drugs.alternatives(itemSeq, params),
    enabled: tab !== "bundle",
    placeholderData: (prev) => prev,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/alternatives", {
          params: { path: { item_seq: itemSeq }, query: params },
        }),
      ),
  });

  const spectrumQuery = useQuery({
    queryKey: queryKeys.drugs.marketSpectrum?.(itemSeq) ?? (["drugs", "detail", itemSeq, "market-spectrum"] as const),
    enabled: Boolean(ingrCode),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/market-spectrum", {
          params: { path: { item_seq: itemSeq } },
        }),
      ).data,
  });

  const bundleQuery = useQuery({
    queryKey: queryKeys.drugs.bundles(itemSeq),
    enabled: tab === "bundle",
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/bundles", {
          params: { path: { item_seq: itemSeq } },
        }),
      ).data,
  });

  const counts = altQuery.data?.counts;
  const twinBrief = altQuery.data?.twin_brief;
  const items = altQuery.data?.data ?? [];
  const pagination = altQuery.data?.pagination;

  const rawBundleItems = bundleQuery.data?.items ?? [];
  const bundleItems = debouncedQ
    ? rawBundleItems.filter((b) => {
        const needle = debouncedQ.toLowerCase();
        return (
          (b.member_item_name ?? "").toLowerCase().includes(needle) ||
          (b.member_entp_name ?? "").toLowerCase().includes(needle) ||
          (b.member_edi_code ?? "").toLowerCase().includes(needle)
        );
      })
    : rawBundleItems;

  function toggleExcludedAdditive(code: string) {
    setExcludedAdditives((prev) =>
      prev.includes(code) ? prev.filter((c) => c !== code) : [...prev, code],
    );
    setPage(1);
  }

  const spectrum = spectrumQuery.data;
  const showSpectrum = Boolean(spectrum?.has_peer_market);
  const selectedCmoLabel =
    spectrum?.cmo_clusters.find((c) => c.cmo_key === selectedCmoKey)
      ?.cmo_label ?? null;
  const hasSmartFilter =
    safeSubstOnly || excludedAdditives.length > 0 || Boolean(selectedCmoKey);

  function showCsvToast(text: string, tone: "info" | "warn" = "info") {
    setCsvNotice({ text, tone });
    window.setTimeout(() => {
      setCsvNotice((cur) => (cur?.text === text ? null : cur));
    }, 4500);
  }

  async function handleExportAlternativesCsv(): Promise<number> {
    if (tab === "bundle") {
      const target = bundleItems.slice(0, CSV_EXPLORE_MAX_ROWS);
      downloadCsv(
        `yak_bundle_${itemSeq}`,
        [
          { header: "품목기준코드", value: (b) => b.member_item_seq, asCode: true },
          { header: "제품명", value: (b) => b.member_item_name },
          { header: "업체명", value: (b) => b.member_entp_name },
          { header: "구분", value: (b) => (b.member_role === "TRUST" ? "대표" : "위탁") },
          { header: "실제제조소", value: (b) => b.manuf_name },
          { header: "보험코드(EDI)", value: (b) => b.member_edi_code, asCode: true },
          { header: "급여구분", value: (b) => b.member_pay_type_label },
          { header: "상한가(원)", value: (b) => b.member_max_price },
        ],
        target,
      );
      return target.length;
    }

    const baseQuery: DrugAlternativesQuery = {
      group: altGroup,
      sort,
      q: debouncedQ || undefined,
      safe_subst_only: safeSubstOnly || undefined,
      exclude_additives: excludeCsv,
      cmo_key: selectedCmoKey ?? undefined,
      page: 1,
      size: 50,
    };
    const p1 = unwrapApi(
      await apiClient.GET("/api/v1/drugs/{item_seq}/alternatives", {
        params: { path: { item_seq: itemSeq }, query: baseQuery },
      }),
    );
    let collected = [...p1.data];
    if (p1.pagination.total > 50 && collected.length < CSV_EXPLORE_MAX_ROWS) {
      const p2 = unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/alternatives", {
          params: {
            path: { item_seq: itemSeq },
            query: { ...baseQuery, page: 2 },
          },
        }),
      );
      collected = [...collected, ...p2.data].slice(0, CSV_EXPLORE_MAX_ROWS);
    }

    downloadCsv(
      `yak_alternatives_${itemSeq}`,
      [
        { header: "품목기준코드", value: (a) => a.alt_item_seq, asCode: true },
        { header: "제품명", value: (a) => a.alt_item_name },
        { header: "업체명", value: (a) => a.alt_entp_name },
        { header: "대체유형", value: (a) => ALT_TYPE_LABEL[a.alt_type] ?? a.alt_type },
        { header: "주성분", value: (a) => a.alt_hira_ingr_summary ?? a.alt_atc_code },
        { header: "보험코드(EDI)", value: (a) => a.alt_edi_code, asCode: true },
        { header: "급여구분", value: (a) => a.alt_pay_type_label },
        { header: "상한가(원)", value: (a) => a.alt_max_price },
        { header: "기준대비차액(원)", value: (a) => a.price_diff },
        { header: "실제제조소", value: (a) => a.alt_cmo_label },
        { header: "동일제조", value: (a) => a.alt_is_same_bundle },
        { header: "생동성", value: (a) => a.alt_is_bioeq },
        { header: "대조약", value: (a) => a.alt_is_comp_drug },
        { header: "주의첨가제", value: (a) => (a.alt_caution_additive_labels ?? []).join(" · ") },
      ],
      collected,
    );
    return collected.length;
  }

  const exportableTotal =
    tab === "bundle" ? bundleItems.length : (pagination?.total ?? items.length);

  return (
    <section id="drug-alternatives-section" className="mt-10 scroll-mt-32">
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="text-lg font-extrabold tracking-tight text-slate-900">
            대체 · 동일제조 의약품
          </h2>
          {sourcePayTypeLabel && (
            <Badge variant="slate">
              기준:{" "}
              {sourceMaxPrice && sourceMaxPrice > 0
                ? `${sourcePayTypeLabel} ${formatPrice(sourceMaxPrice)} / ${sourceSpec ?? "1"}${sourceUnit ?? ""}`
                : sourcePayTypeLabel}
            </Badge>
          )}
        </div>

        <div className="no-print flex flex-col gap-2 sm:flex-row sm:items-center">
          <div className="relative w-full sm:w-56">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <ImeInput
              type="search"
              value={filterQ}
              onValueChange={(val) => {
                setFilterQ(val);
                setPage(1);
              }}
              placeholder="품목명 · 제약사 · EDI 필터"
              className="h-9 w-full rounded-xl border border-slate-200 bg-white pl-9 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none"
            />
          </div>

          {tab !== "bundle" && (
            <select
              aria-label="대체약 정렬 기준"
              value={sort}
              onChange={(e) => {
                setSort(e.target.value as AltSort);
                setPage(1);
              }}
              className="h-9 rounded-xl border border-slate-200 bg-white px-3 text-xs font-semibold text-slate-700 focus:border-brand-500 focus:outline-none"
            >
              <option value="default">
                추천순 (동일제조·대조약·생동 우선)
              </option>
              <option value="price_asc">약가 낮은순</option>
              <option value="price_desc">약가 높은순</option>
              <option value="bioeq_first">대조약·생동성 우선</option>
              <option value="name_asc">제품명 가나다순</option>
            </select>
          )}

          <CsvExportButton
            totalCount={exportableTotal}
            maxRows={CSV_EXPLORE_MAX_ROWS}
            onExport={handleExportAlternativesCsv}
            onNotice={showCsvToast}
            className="h-9 shrink-0 rounded-xl"
          />
        </div>
      </div>

      {csvNotice && (
        <p
          className={cn(
            "no-print mt-3 rounded-xl px-3.5 py-2 text-xs font-medium",
            csvNotice.tone === "warn"
              ? "bg-amber-50 text-amber-800"
              : "bg-emerald-50 text-emerald-800",
          )}
        >
          {csvNotice.text}
        </p>
      )}

      {/* ⑤ 동일성분·함량 약가 스펙트럼 & CMO 클러스터 맵 (경쟁 시장이 있을 때만 노출, 중복 배너 방지) */}
      {showSpectrum && spectrum ? (
        <MarketSpectrumCard
          spectrum={spectrum}
          selectedCmoKey={selectedCmoKey}
          onSelectCmoKey={(nextKey) => {
            if (nextKey && tab === "bundle") {
              setTab("same_ingredient");
            }
            setSelectedCmoKey(nextKey);
            setPage(1);
          }}
        />
      ) : (
        twinBrief &&
        twinBrief.peer_total_count > 0 && (
        <div className="mt-3 flex flex-col gap-2 rounded-2xl border border-brand-200/80 bg-brand-50/55 px-4 py-3 text-xs text-slate-800 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex min-w-0 items-start gap-2">
            <Factory className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" />
            <p className="leading-relaxed">
              <strong className="font-bold text-brand-900">
                동일제조 {formatNumber(twinBrief.peer_total_count)}품목
              </strong>
              {twinBrief.manuf_name ? ` (${twinBrief.manuf_name} 생산)` : ""}
              {twinBrief.safe_peer_count > 0
                ? ` · 공급부족 미보고 급여 ${formatNumber(twinBrief.safe_peer_count)}종`
                : ""}
              {twinBrief.cheapest_item_name && twinBrief.cheapest_max_price ? (
                <span className="text-slate-600">
                  {" "}
                  · 최저가{" "}
                  <Link
                    to={`/drugs/${twinBrief.cheapest_item_seq}`}
                    className="font-semibold text-brand-700 hover:underline"
                  >
                    {twinBrief.cheapest_item_name}
                  </Link>{" "}
                  ({formatPrice(twinBrief.cheapest_max_price)}
                  {twinBrief.cheapest_price_diff !== null &&
                  twinBrief.cheapest_price_diff !== undefined &&
                  twinBrief.cheapest_price_diff !== 0
                    ? `, ${formatSignedPrice(twinBrief.cheapest_price_diff)}`
                    : ""}
                  )
                </span>
              ) : null}
            </p>
          </div>

          <button
            type="button"
            onClick={() => {
              setTab("bundle");
              setSafeSubstOnly(false);
              setPage(1);
            }}
            className="no-print shrink-0 self-start font-bold text-brand-700 hover:underline sm:self-center"
          >
            위수탁 묶음 보기 →
          </button>
        </div>
        )
      )}

      {/* 탭 바 */}
      <div className="no-scrollbar mt-4 flex items-center gap-5 overflow-x-auto overflow-y-hidden border-b border-line">
        {(
          [
            {
              key: "same_ingredient" as const,
              label: "동일성분 의약품",
              count: counts?.same_ingredient,
            },
            {
              key: "same_efficacy" as const,
              label: "동일약효 의약품",
              count: counts?.same_efficacy,
            },
            {
              key: "bundle" as const,
              label: "위수탁 묶음(동일제조)",
              count: bundleQuery.data
                ? Math.max(0, bundleQuery.data.total - 1)
                : bundleCount,
            },
          ] as const
        ).map((t) => {
          const active = tab === t.key;
          return (
            <button
              key={t.key}
              type="button"
              onClick={() => {
                setTab(t.key);
                if (t.key !== "same_ingredient") {
                  setSafeSubstOnly(false);
                }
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
              <span
                className={cn(
                  "rounded-full px-2 py-0.5 text-xs font-bold",
                  active
                    ? "bg-brand-600 text-white"
                    : "bg-slate-200/80 text-slate-600",
                )}
              >
                {t.count !== undefined ? formatNumber(t.count) : "…"}
              </span>
            </button>
          );
        })}
      </div>

      {/* 원클릭 안심 대체조제 필터 & 주의 첨가제 제외 필터 바 */}
      {tab !== "bundle" && (
        <div className="no-print mt-3.5 rounded-2xl border border-slate-200/80 bg-slate-50/70 p-3">
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              aria-pressed={safeSubstOnly}
              onClick={() => {
                const next = !safeSubstOnly;
                if (next && tab !== "same_ingredient") {
                  setTab("same_ingredient");
                }
                setSafeSubstOnly(next);
                setPage(1);
              }}
              className={cn(
                "inline-flex h-8 items-center gap-1.5 rounded-xl border px-3 text-xs font-bold transition",
                safeSubstOnly
                  ? "border-emerald-600 bg-emerald-600 text-white shadow-2xs"
                  : "border-emerald-300 bg-white text-emerald-800 hover:bg-emerald-50",
              )}
            >
              <ShieldCheck className="h-3.5 w-3.5" />
              <span>안심 대체조제 후보</span>
              {counts !== undefined && (
                <span
                  className={cn(
                    "rounded-full px-1.5 py-0.2 text-[11px]",
                    safeSubstOnly
                      ? "bg-white/20 text-white"
                      : "bg-emerald-100 text-emerald-800",
                  )}
                >
                  {formatNumber(counts.safe_subst_total)}
                </span>
              )}
            </button>

            <span className="hidden h-4 w-px bg-slate-200 sm:inline-block" />

            <span className="text-[11px] font-semibold text-slate-500">
              첨가제 미기재만:
            </span>

            {ADDITIVE_FILTER_OPTIONS.map((opt) => {
              const selected = excludedAdditives.includes(opt.code);
              return (
                <button
                  key={opt.code}
                  type="button"
                  aria-pressed={selected}
                  onClick={() => toggleExcludedAdditive(opt.code)}
                  className={cn(
                    "rounded-full border px-2.5 py-1 text-[11px] font-semibold transition",
                    selected
                      ? "border-brand-600 bg-brand-600 text-white"
                      : "border-slate-200 bg-white text-slate-600 hover:border-brand-200 hover:text-brand-700",
                  )}
                >
                  {opt.label} 제외
                </button>
              );
            })}

            {hasSmartFilter && (
              <button
                type="button"
                onClick={() => {
                  setSafeSubstOnly(false);
                  setExcludedAdditives([]);
                  setSelectedCmoKey(null);
                  setPage(1);
                }}
                className="ml-auto inline-flex items-center gap-1 text-[11px] font-semibold text-slate-500 hover:text-slate-800"
              >
                <RotateCcw className="h-3 w-3" />
                필터 초기화
              </button>
            )}
          </div>

          {hasSmartFilter && (
            <p className="mt-2 border-t border-slate-200/70 pt-2 text-[11px] leading-relaxed text-slate-500">
              {selectedCmoLabel && `실제 제조소 '${selectedCmoLabel}' 생산 품목만 필터링 중입니다. `}
              {safeSubstOnly &&
                "동일성분·함량 정상 급여 품목 중 생동·대조·위수탁 기준을 충족하고 활성 회수 및 최근 1년 식약처 공급부족 보고가 없는 품목만 표시합니다 (동일제조 품목 우선 정렬). "}
              {excludedAdditives.length > 0 &&
                `식약처 허가원문 첨가제 기재 범위 기준이며, 원문 첨가제 미등재 품목${
                  counts && counts.unlisted_additive_excluded > 0
                    ? `(${formatNumber(counts.unlisted_additive_excluded)}건)`
                    : ""
                }은 무첨가 오인 방지를 위해 제외되었습니다.`}
            </p>
          )}
        </div>
      )}

      <div className="mt-4">
        {tab === "bundle" ? (
          bundleQuery.isError ? (
            <ErrorBanner
              error={bundleQuery.error}
              onRetry={() => void bundleQuery.refetch()}
            />
          ) : bundleQuery.isPending ? (
            <div className="space-y-2.5">
              {Array.from({ length: 4 }).map((_, i) => (
                <Skeleton key={i} className="h-20 w-full rounded-2xl" />
              ))}
            </div>
          ) : bundleItems.length === 0 ? (
            <EmptyState
              title={
                debouncedQ
                  ? "검색어와 일치하는 위수탁 묶음 품목이 없습니다"
                  : "등록된 위수탁 묶음(동일 제조소) 정보가 없습니다"
              }
              description="식약처 묶음의약품정보서비스에 등재된 공동생동·위수탁 품목이 있을 때 표시됩니다."
            />
          ) : (
            <div className="space-y-3">
              {bundleQuery.data?.manuf_name && (
                <div className="flex flex-wrap items-center gap-2 rounded-xl border border-brand-200/80 bg-brand-50/60 px-4 py-2.5 text-xs text-brand-900">
                  <Factory className="h-4 w-4 shrink-0 text-brand-600" />
                  <span>
                    실제 제조소: <strong>{bundleQuery.data.manuf_name}</strong>{" "}
                    (총 {rawBundleItems.length}개 묶음 품목)
                  </span>
                </div>
              )}
              <div className="space-y-2.5">
                {bundleItems.map((b) => (
                  <article
                    key={`${b.member_role}-${b.member_item_seq}`}
                    className={cn(
                      "group flex flex-col gap-3 rounded-2xl border bg-white p-3.5 transition hover:border-brand-200 hover:shadow-[var(--shadow-card)] sm:flex-row sm:items-center sm:px-4",
                      b.is_self
                        ? "border-brand-300 bg-brand-50/25"
                        : "border-line",
                    )}
                  >
                    <Link
                      to={`/drugs/${b.member_item_seq}`}
                      className="flex min-w-0 flex-1 items-center gap-3"
                    >
                      <DrugThumb
                        src={b.member_item_image}
                        alt={b.member_item_name ?? b.member_item_seq}
                        size="sm"
                      />
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <Badge
                            variant={
                              b.member_role === "TRUST" ? "violet" : "slate"
                            }
                          >
                            {b.member_role === "TRUST"
                              ? "수탁(제조원 대표)"
                              : "위탁 품목"}
                          </Badge>
                          {b.is_self && (
                            <Badge variant="blue" emphasis="solid">
                              현재 품목
                            </Badge>
                          )}
                          {b.member_has_active_recall && (
                            <Badge variant="rose" emphasis="solid">
                              회수중
                            </Badge>
                          )}
                          {b.member_has_recent_supply_shortage && (
                            <Badge variant="amber">공급부족 보고</Badge>
                          )}
                          <span className="truncate text-sm font-bold text-slate-900 group-hover:text-brand-700">
                            {b.member_item_name ?? b.member_item_seq}
                          </span>
                          <span className="text-xs text-slate-500">
                            {b.member_entp_name ?? "-"}
                          </span>
                        </div>
                        <p className="mt-1 truncate text-xs text-slate-500">
                          {b.manuf_name ? `제조소: ${b.manuf_name}` : ""}
                          {b.member_edi_code
                            ? ` · EDI ${b.member_edi_code}`
                            : ""}
                          {b.member_subst_possible_label
                            ? ` · 대체조제 ${b.member_subst_possible_label}`
                            : ""}
                          {b.member_permit_date
                            ? ` · 허가일 ${formatDate(b.member_permit_date)}`
                            : ""}
                        </p>
                      </div>
                    </Link>

                    <div className="flex items-center justify-between gap-2 border-t border-slate-100 pt-2.5 sm:flex-col sm:items-end sm:border-t-0 sm:pt-0">
                      <p className="text-sm font-extrabold text-slate-900">
                        {formatPrice(b.member_max_price)}
                      </p>
                      <div className="flex flex-wrap items-center gap-1.5">
                        <Badge
                          variant={
                            b.member_pay_type_label === "급여"
                              ? "emerald"
                              : "slate"
                          }
                        >
                          {b.member_pay_type_label}
                        </Badge>
                        <Badge
                          variant={
                            b.member_is_active_permit ? "emerald" : "rose"
                          }
                        >
                          {b.member_is_active_permit
                            ? "정상"
                            : (b.member_cancel_status ?? "중지")}
                        </Badge>
                        {!b.is_self && (
                          <Link
                            to={`/compare?items=${encodeURIComponent(`${itemSeq},${b.member_item_seq}`)}`}
                            className="no-print inline-flex items-center gap-1 rounded-md border border-line bg-slate-50 px-2.5 py-0.5 text-[11px] font-semibold text-slate-700 transition hover:border-brand-300 hover:bg-brand-50 hover:text-brand-700"
                          >
                            <GitCompareArrows className="h-3 w-3" />
                            1:1 비교
                          </Link>
                        )}
                      </div>
                    </div>
                  </article>
                ))}
              </div>
            </div>
          )
        ) : altQuery.isError ? (
          <ErrorBanner
            error={altQuery.error}
            onRetry={() => void altQuery.refetch()}
          />
        ) : altQuery.isPending ? (
          <div className="space-y-2.5">
            {Array.from({ length: 5 }).map((_, i) => (
              <Skeleton key={i} className="h-20 w-full rounded-2xl" />
            ))}
          </div>
        ) : items.length === 0 ? (
          <EmptyState
            title={
              hasSmartFilter
                ? "선택한 안심 대체·첨가제 제외 조건을 충족하는 품목이 없습니다"
                : debouncedQ
                  ? "검색 필터와 일치하는 대체 의약품이 없습니다"
                  : tab === "same_ingredient" && !ingrCode
                    ? "심평원 급여 주성분코드 미등재 품목입니다"
                    : tab === "same_ingredient"
                      ? "동일성분 대체 의약품이 없습니다"
                      : "동일약효군(ATC) 대체 의약품이 없습니다"
            }
            description={
              hasSmartFilter
                ? "필터 초기화를 누르거나 동일약효 의약품 탭에서 다른 성분의 대체 후보를 확인해 보세요."
                : tab === "same_ingredient" && !ingrCode && !debouncedQ
                  ? "일반의약품·비급여·한약제제 등 심평원 주성분코드가 부여되지 않은 품목은 동일성분 약가 비교·대체조제 매칭 대상에서 제외됩니다. 성분·FDA 탭이나 묶음의약품 탭을 확인해 주세요."
                  : "다른 탭을 선택하거나 필터 검색어를 지우고 다시 확인해 보세요."
            }
          />
        ) : (
          <div
            className={cn(
              "space-y-2.5 transition-opacity",
              altQuery.isFetching && "opacity-70",
            )}
          >
            {items.map((alt) => {
              const isComparableStrength = alt.alt_type === "SAME_INGR_EXACT";
              const isCheaper =
                isComparableStrength &&
                alt.price_diff !== null &&
                alt.price_diff !== undefined &&
                alt.price_diff < 0;
              const isPricier =
                isComparableStrength &&
                alt.price_diff !== null &&
                alt.price_diff !== undefined &&
                alt.price_diff > 0;
              const cautionLabels = alt.alt_caution_additive_labels ?? [];

              return (
                <article
                  key={`${alt.alt_type}-${alt.alt_item_seq}`}
                  className={cn(
                    "group flex flex-col gap-3 rounded-2xl border bg-white p-3.5 transition hover:border-brand-200 hover:shadow-[var(--shadow-card)] sm:flex-row sm:items-center sm:px-4",
                    alt.alt_is_same_bundle
                      ? "border-brand-200/90 bg-brand-50/15"
                      : "border-line",
                  )}
                >
                  <Link
                    to={`/drugs/${alt.alt_item_seq}`}
                    className="flex min-w-0 flex-1 items-center gap-3"
                  >
                    <DrugThumb
                      src={alt.alt_item_image}
                      alt={alt.alt_item_name}
                      size="sm"
                    />
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="truncate text-sm font-bold text-slate-900 group-hover:text-brand-700">
                          {alt.alt_item_name}
                        </span>
                        <span className="text-xs text-slate-500">
                          {alt.alt_entp_name ?? "-"}
                        </span>
                      </div>
                      <p className="mt-0.5 truncate text-xs text-slate-500">
                        {alt.alt_hira_ingr_summary ?? alt.alt_atc_code ?? "-"}
                        {alt.alt_edi_code ? ` · EDI ${alt.alt_edi_code}` : ""}
                        {alt.alt_cmo_label
                          ? ` · 제조원 ${alt.alt_cmo_label}`
                          : ""}
                        {alt.alt_subst_possible_label
                          ? ` · 대체 ${alt.alt_subst_possible_label}`
                          : ""}
                      </p>

                      <div className="mt-1.5 flex flex-wrap items-center gap-1">
                        <Badge variant="slate">
                          {ALT_TYPE_LABEL[alt.alt_type] ?? alt.alt_type}
                        </Badge>
                        {alt.alt_is_same_bundle && (
                          <Badge variant="blue" emphasis="solid">
                            동일제조
                          </Badge>
                        )}
                        {alt.alt_has_active_recall && (
                          <Badge variant="rose" emphasis="solid">
                            회수중
                          </Badge>
                        )}
                        {alt.alt_has_recent_supply_shortage && (
                          <Badge variant="amber" emphasis="solid">
                            공급부족 보고
                          </Badge>
                        )}
                        {alt.alt_etc_otc_name && (
                          <Badge
                            variant={
                              alt.alt_etc_otc_name === "전문의약품"
                                ? "blue"
                                : "sky"
                            }
                          >
                            {alt.alt_etc_otc_name === "전문의약품"
                              ? "전문"
                              : "일반"}
                          </Badge>
                        )}
                        <Badge
                          variant={
                            alt.alt_pay_type_label === "급여"
                              ? "emerald"
                              : alt.alt_pay_type_label === "임의불가"
                                ? "rose"
                                : "slate"
                          }
                        >
                          {alt.alt_pay_type_label}
                        </Badge>
                        {alt.alt_is_comp_drug && (
                          <Badge variant="violet">대조약</Badge>
                        )}
                        {alt.alt_is_bioeq && (
                          <Badge variant="emerald">생동</Badge>
                        )}
                      </div>

                      {/* 배지 과밀 없이 차분한 보조 텍스트로 주의 첨가제 정보 제공 */}
                      {cautionLabels.length > 0 ? (
                        <p className="mt-1 text-[11px] text-slate-500">
                          주의 첨가제:{" "}
                          <span className="font-medium text-amber-800">
                            {cautionLabels.join(" · ")}
                          </span>
                        </p>
                      ) : excludedAdditives.length > 0 &&
                        alt.alt_has_additive_data ? (
                        <p className="mt-1 text-[11px] font-medium text-emerald-700">
                          선택한 제외 첨가제 미기재 확인 (원문 첨가제 등재 품목)
                        </p>
                      ) : null}
                    </div>
                  </Link>

                  <div className="flex items-center justify-between gap-3 border-t border-slate-100 pt-2.5 sm:flex-col sm:items-end sm:border-t-0 sm:pt-0">
                    <div className="text-left sm:text-right">
                      <p className="text-sm font-extrabold text-slate-900">
                        {formatPrice(alt.alt_max_price)}
                      </p>
                      {isComparableStrength &&
                      alt.price_diff !== null &&
                      alt.price_diff !== undefined ? (
                        <p
                          className={cn(
                            "mt-0.5 inline-flex items-center gap-1 text-xs font-semibold",
                            isCheaper
                              ? "text-emerald-700"
                              : isPricier
                                ? "text-rose-600"
                                : "text-slate-400",
                          )}
                        >
                          {isCheaper && (
                            <TrendingDown className="h-3.5 w-3.5" />
                          )}
                          {isPricier && (
                            <TrendingUp className="h-3.5 w-3.5" />
                          )}
                          {formatSignedPrice(alt.price_diff)}
                          {alt.price_diff_pct !== null &&
                          alt.price_diff_pct !== undefined
                            ? ` (${alt.price_diff_pct > 0 ? "+" : ""}${alt.price_diff_pct}%)`
                            : ""}
                        </p>
                      ) : !isComparableStrength &&
                        alt.alt_max_price &&
                        alt.alt_max_price > 0 ? (
                        <p className="mt-0.5 text-[11px] text-slate-400">
                          {alt.alt_type === "SAME_EFFICACY_ATC4"
                            ? "타 성분 단가"
                            : "함량·제형 상이"}
                        </p>
                      ) : null}
                    </div>

                    <div className="no-print flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => {
                          const txt = buildSubstNoticeText(
                            {
                              itemName: sourceItemName ?? itemSeq,
                              entpName: sourceEntpName,
                              ediCode: sourceEdiCode,
                              maxPrice: sourceMaxPrice,
                            },
                            {
                              itemName: alt.alt_item_name,
                              entpName: alt.alt_entp_name,
                              ediCode: alt.alt_edi_code,
                              maxPrice: alt.alt_max_price,
                              priceDiff: isComparableStrength
                                ? alt.price_diff
                                : null,
                              altTypeLabel:
                                ALT_TYPE_LABEL[alt.alt_type] ?? alt.alt_type,
                              isBioeq: alt.alt_is_bioeq,
                              isCompDrug: alt.alt_is_comp_drug,
                              isSameBundle: alt.alt_is_same_bundle,
                              substPossibleType: alt.alt_subst_possible_label,
                            },
                          );
                          void navigator.clipboard.writeText(txt).then(() => {
                            setCopiedAltSeq(alt.alt_item_seq);
                            window.setTimeout(() => {
                              setCopiedAltSeq((cur) =>
                                cur === alt.alt_item_seq ? null : cur,
                              );
                            }, 1800);
                          });
                        }}
                        title="병·의원 대체조제 사후통보 표준 문구 복사"
                        className="inline-flex items-center gap-1 rounded-md border border-line bg-white px-2 py-1 text-[11px] font-semibold text-slate-600 transition hover:border-brand-300 hover:bg-brand-50 hover:text-brand-700"
                      >
                        {copiedAltSeq === alt.alt_item_seq ? (
                          <>
                            <Check className="h-3 w-3 text-emerald-600" />
                            <span className="text-emerald-700">복사됨</span>
                          </>
                        ) : (
                          <>
                            <ClipboardCopy className="h-3 w-3" />
                            <span>통보 문구</span>
                          </>
                        )}
                      </button>

                      <Link
                        to={`/compare?items=${encodeURIComponent(`${itemSeq},${alt.alt_item_seq}`)}`}
                        className="inline-flex items-center gap-1 rounded-md border border-line bg-slate-50 px-2.5 py-1 text-[11px] font-semibold text-slate-700 transition hover:border-brand-300 hover:bg-brand-50 hover:text-brand-700"
                      >
                        <GitCompareArrows className="h-3 w-3" />
                        1:1 비교
                      </Link>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </div>

      {tab !== "bundle" && pagination && pagination.total_pages > 1 && (
        <div className="mt-5">
          <Pagination
            page={pagination.page}
            totalPages={pagination.total_pages}
            onChange={setPage}
          />
        </div>
      )}
    </section>
  );
}
