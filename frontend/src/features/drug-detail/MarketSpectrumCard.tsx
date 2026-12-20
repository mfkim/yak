import { Link } from "react-router-dom";
import { BarChart3, Factory, X } from "lucide-react";
import type { DrugMarketSpectrumPayload } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { cn } from "@/lib/cn";
import { formatNumber, formatPrice } from "@/lib/format";

interface MarketSpectrumCardProps {
  spectrum: DrugMarketSpectrumPayload;
  selectedCmoKey: string | null;
  onSelectCmoKey: (cmoKey: string | null) => void;
}

export function MarketSpectrumCard({
  spectrum,
  selectedCmoKey,
  onSelectCmoKey,
}: MarketSpectrumCardProps) {
  if (!spectrum.has_peer_market) {
    return null;
  }

  const hasPriceRange =
    spectrum.reimbursed_priced_count >= 2 &&
    spectrum.min_price !== null &&
    spectrum.min_price !== undefined &&
    spectrum.max_price !== null &&
    spectrum.max_price !== undefined;

  const medianPct =
    hasPriceRange &&
    spectrum.median_price !== null &&
    spectrum.median_price !== undefined &&
    spectrum.max_price! > spectrum.min_price!
      ? Math.min(
          100,
          Math.max(
            0,
            ((spectrum.median_price - spectrum.min_price!) /
              (spectrum.max_price! - spectrum.min_price!)) *
              100,
          ),
        )
      : 50;

  return (
    <div className="mt-3.5 rounded-2xl border border-line bg-surface-card p-4">
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        {/* 좌측: 동일성분·함량 약가 스펙트럼 바 */}
        <div className="space-y-2.5 lg:col-span-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-1.5 text-xs font-bold text-slate-800">
              <BarChart3 className="h-3.5 w-3.5 text-brand-600" />
              <span>
                동일성분·함량 약가 분포 ({formatNumber(spectrum.active_drug_count)}
                품목)
              </span>
            </div>
            {spectrum.source_position_label ? (
              <Badge
                variant={
                  spectrum.source_position_label === "최저가"
                    ? "emerald"
                    : spectrum.source_position_label === "최고가"
                      ? "amber"
                      : "blue"
                }
              >
                현재 {formatPrice(spectrum.source_max_price)} ·{" "}
                {spectrum.source_position_label}
              </Badge>
            ) : (
              <Badge variant="slate">{spectrum.source_pay_type_label}</Badge>
            )}
          </div>

          {hasPriceRange ? (
            <div className="rounded-xl bg-slate-50/90 px-3.5 py-2.5">
              <div className="relative h-2 w-full rounded-full bg-slate-200/90 dark:bg-slate-700">
                {/* 중앙값 눈금 */}
                <span
                  title={`중앙값 ${formatPrice(spectrum.median_price)}`}
                  style={{ left: `${medianPct}%` }}
                  className="absolute top-1/2 h-3.5 w-0.5 -translate-x-1/2 -translate-y-1/2 rounded-full bg-slate-400"
                />
                {/* 현재 품목 마커 */}
                {spectrum.source_marker_pct !== null &&
                  spectrum.source_marker_pct !== undefined && (
                    <span
                      title={`현재 품목 ${formatPrice(spectrum.source_max_price)}`}
                      style={{ left: `${spectrum.source_marker_pct}%` }}
                      className="absolute top-1/2 h-3.5 w-3.5 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white bg-brand-600 shadow-xs"
                    />
                  )}
              </div>

              <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500">
                <span>
                  최저{" "}
                  <strong className="font-mono text-emerald-700 dark:text-emerald-400">
                    {formatPrice(spectrum.min_price)}
                  </strong>
                </span>
                <span>
                  중앙{" "}
                  <strong className="font-mono text-slate-700">
                    {formatPrice(spectrum.median_price)}
                  </strong>
                </span>
                <span>
                  최고{" "}
                  <strong className="font-mono text-slate-800">
                    {formatPrice(spectrum.max_price)}
                  </strong>
                </span>
              </div>

              {spectrum.cheapest_item_seq &&
                spectrum.cheapest_item_seq !== spectrum.item_seq &&
                spectrum.cheapest_item_name && (
                  <p className="mt-1.5 truncate border-t border-slate-200/60 pt-1.5 text-[11px] text-slate-500 dark:border-slate-700/60">
                    최저가 품목:{" "}
                    <Link
                      to={`/drugs/${spectrum.cheapest_item_seq}`}
                      className="font-semibold text-brand-600 hover:underline"
                    >
                      {spectrum.cheapest_item_name}
                    </Link>
                    {spectrum.reference_spec_label
                      ? ` (${spectrum.reference_spec_label} 기준)`
                      : ""}
                  </p>
                )}
            </div>
          ) : (
            <p className="rounded-xl bg-slate-50/90 px-3.5 py-2.5 text-xs text-slate-500">
              비교 가능한 복수 급여 상한가 품목이 없습니다.
            </p>
          )}
        </div>

        {/* 우측: 실제 생산 제조원(CMO) 클러스터 맵 (클릭 시 아래 대체약 즉시 필터) */}
        <div className="space-y-2.5 lg:col-span-7 lg:border-l lg:border-slate-100 lg:pl-4 dark:lg:border-slate-800">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-1.5 text-xs font-bold text-slate-800">
              <Factory className="h-3.5 w-3.5 text-brand-600" />
              <span>실제 제조소(CMO) 점유 현황</span>
              {spectrum.source_cmo_label && (
                <span className="text-[11px] font-medium text-slate-400">
                  · 현재 제조원:{" "}
                  <strong className="text-slate-700">
                    {spectrum.source_cmo_label}
                  </strong>
                </span>
              )}
            </div>

            {selectedCmoKey && (
              <button
                type="button"
                onClick={() => onSelectCmoKey(null)}
                className="no-print inline-flex items-center gap-1 text-[11px] font-bold text-brand-600 hover:underline"
              >
                <X className="h-3 w-3" />
                제조소 필터 해제
              </button>
            )}
          </div>

          {spectrum.cmo_clusters.length > 0 ? (
            <div className="flex flex-wrap items-center gap-1.5">
              {spectrum.cmo_clusters.map((c) => {
                const active = selectedCmoKey === c.cmo_key;
                return (
                  <button
                    key={c.cmo_key}
                    type="button"
                    aria-pressed={active}
                    title={
                      [
                        `${c.cmo_label}${c.plant_note ? ` (${c.plant_note})` : ""}`,
                        `생산 ${c.drug_count}품목 (${c.share_pct}%)`,
                        c.min_price
                          ? `약가 ${formatPrice(c.min_price)}${c.max_price && c.max_price !== c.min_price ? `~${formatPrice(c.max_price)}` : ""}`
                          : null,
                        "클릭하여 이 제조원 품목만 보기",
                      ]
                        .filter(Boolean)
                        .join(" · ")
                    }
                    onClick={() =>
                      onSelectCmoKey(active ? null : c.cmo_key)
                    }
                    className={cn(
                      "inline-flex items-center gap-1.5 rounded-xl border px-2.5 py-1.5 text-xs font-semibold transition",
                      active
                        ? "border-brand-600 bg-brand-600 text-white shadow-2xs"
                        : c.includes_source_drug
                          ? "border-brand-300 bg-brand-500/8 text-brand-700 hover:bg-brand-500/15 dark:text-brand-300"
                          : "border-line bg-slate-50/90 text-slate-700 hover:border-brand-200 hover:text-brand-700",
                    )}
                  >
                    {c.includes_source_drug && (
                      <span
                        aria-hidden="true"
                        className={cn(
                          "h-1.5 w-1.5 rounded-full",
                          active ? "bg-white" : "bg-brand-600",
                        )}
                      />
                    )}
                    <span>{c.cmo_label}</span>
                    <span
                      className={cn(
                        "rounded-full px-1.5 py-0.2 font-mono text-[11px] font-bold",
                        active
                          ? "bg-white/20 text-white"
                          : "bg-slate-200/80 text-slate-600 dark:bg-slate-700 dark:text-slate-300",
                      )}
                    >
                      {c.drug_count}
                    </span>
                  </button>
                );
              })}

              {spectrum.singleton_self_or_import_count > 0 && (
                <span className="px-1.5 text-[11px] text-slate-400">
                  + 단독 자체·수입{" "}
                  {formatNumber(spectrum.singleton_self_or_import_count)}품목
                </span>
              )}
            </div>
          ) : (
            <p className="rounded-xl bg-slate-50/90 px-3.5 py-2.5 text-xs text-slate-500">
              공동 위수탁 묶음 없이 각 제약사 단독 자체제조·수입({formatNumber(spectrum.active_drug_count)}품목)으로 구성된 성분입니다.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
