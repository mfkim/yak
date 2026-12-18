import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Barcode,
  Check,
  Copy,
  History,
  Package,
  TrendingDown,
  TrendingUp,
} from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import type { DrugPackages, DrugPriceHistory } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Skeleton } from "@/components/ui/Skeleton";
import { cn } from "@/lib/cn";
import { formatDate, formatNumber, formatPrice } from "@/lib/format";

interface ReimbursementDiseaseTabProps {
  itemSeq: string;
}

type PackageItem = DrugPackages["items"][number];
type PriceHistoryItem = DrugPriceHistory["items"][number];

const COUNTABLE_HIRA_UNITS = new Set([
  "정",
  "캡슐",
  "캅셀",
  "포",
  "패취",
  "매",
  "환",
  "트로키",
  "좌제",
  "개",
]);

function buildPackageSpecLabel(pkg: PackageItem): {
  primary: string;
  secondary: string | null;
  isRepresentative: boolean;
} {
  const isRep =
    Boolean(pkg.kd_barcode && pkg.kd_barcode === pkg.rep_kd_barcode) ||
    !pkg.pack_total_qty;
  const specText =
    pkg.drug_spec ??
    (pkg.hira_spec ? `${pkg.hira_spec}${pkg.hira_unit ?? ""}` : null);

  if (isRep && !pkg.pack_total_qty) {
    return {
      primary: "기본 단위",
      secondary: specText,
      isRepresentative: true,
    };
  }

  const qtyUnit = pkg.hira_unit ?? "단위";
  const qtyLabel = pkg.pack_total_qty
    ? `${formatNumber(pkg.pack_total_qty)}${qtyUnit}`
    : "단위 포장";
  const primary = pkg.pack_form ? `${qtyLabel} · ${pkg.pack_form}` : qtyLabel;

  return {
    primary,
    secondary: specText,
    isRepresentative: isRep,
  };
}

function computePackagePriceInfo(pkg: PackageItem): {
  totalPrice: number;
  unitPrice: number;
  qty: number;
  unit: string;
  isUnitOnly: boolean;
} | null {
  const unitPrice = pkg.hira_max_price;
  if (typeof unitPrice !== "number" || unitPrice <= 0) {
    return null;
  }
  const specNum = Number((pkg.hira_spec ?? "1").trim() || "1");
  const unit = (pkg.hira_unit ?? "").trim();
  const isRep =
    Boolean(pkg.kd_barcode && pkg.kd_barcode === pkg.rep_kd_barcode) ||
    !pkg.pack_total_qty;

  if (!pkg.pack_total_qty || pkg.pack_total_qty <= 0) {
    if (isRep && Number.isFinite(specNum) && specNum > 0) {
      return {
        totalPrice: unitPrice,
        unitPrice,
        qty: 1,
        unit: unit || "단위",
        isUnitOnly: true,
      };
    }
    return null;
  }

  if (specNum !== 1 || !COUNTABLE_HIRA_UNITS.has(unit)) {
    return null;
  }

  return {
    totalPrice: unitPrice * pkg.pack_total_qty,
    unitPrice,
    qty: pkg.pack_total_qty,
    unit,
    isUnitOnly: false,
  };
}

function renderPriceChangeCell(row: PriceHistoryItem) {
  const hasValidPrice =
    typeof row.max_price === "number" && row.max_price > 0;
  if (!hasValidPrice) {
    return <span className="text-slate-400">-</span>;
  }
  if (row.price_change === null || row.price_change === undefined) {
    return <span className="text-slate-400">기준 고시가</span>;
  }
  if (row.price_change === 0) {
    return <span className="text-slate-400">변동 없음 (0%)</span>;
  }

  const isDown = row.price_change < 0;
  const absDelta = formatNumber(Math.abs(row.price_change));
  const absPct =
    row.price_change_pct !== null && row.price_change_pct !== undefined
      ? `${Math.abs(row.price_change_pct)}%`
      : null;

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-md px-2 py-0.5 font-mono text-xs font-bold",
        isDown
          ? "bg-emerald-500/12 text-emerald-700"
          : "bg-rose-500/12 text-rose-600",
      )}
    >
      {isDown ? (
        <TrendingDown className="h-3.5 w-3.5" />
      ) : (
        <TrendingUp className="h-3.5 w-3.5" />
      )}
      <span>
        {absDelta}원{absPct ? ` (${isDown ? "▼" : "▲"}${absPct})` : ""}
      </span>
    </span>
  );
}

export function ReimbursementDiseaseTab({
  itemSeq,
}: ReimbursementDiseaseTabProps) {
  const [selectedEdi, setSelectedEdi] = useState("");
  const [copiedBarcode, setCopiedBarcode] = useState<string | null>(null);

  const priceQuery = useQuery({
    queryKey: queryKeys.drugs.priceHistory(itemSeq, selectedEdi || undefined),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/price-history", {
          params: {
            path: { item_seq: itemSeq },
            query: { edi_code: selectedEdi || undefined },
          },
        }),
      ).data,
  });

  const packagesQuery = useQuery({
    queryKey: queryKeys.drugs.packages(itemSeq),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/packages", {
          params: { path: { item_seq: itemSeq } },
        }),
      ).data,
  });

  const sortedPackages = useMemo(() => {
    const list = [...(packagesQuery.data?.items ?? [])];
    list.sort((a, b) => {
      const aRep =
        (a.kd_barcode && a.kd_barcode === a.rep_kd_barcode) || !a.pack_total_qty
          ? 0
          : 1;
      const bRep =
        (b.kd_barcode && b.kd_barcode === b.rep_kd_barcode) || !b.pack_total_qty
          ? 0
          : 1;
      if (aRep !== bRep) return aRep - bRep;
      const aQty = a.pack_total_qty ?? 0;
      const bQty = b.pack_total_qty ?? 0;
      if (aQty !== bQty) return aQty - bQty;
      return (a.kd_barcode ?? "").localeCompare(b.kd_barcode ?? "");
    });
    return list;
  }, [packagesQuery.data?.items]);

  const packageLayout = useMemo(() => {
    const edis = Array.from(
      new Set(sortedPackages.map((p) => p.edi_code).filter(Boolean)),
    ) as string[];
    const specs = Array.from(
      new Set(
        sortedPackages
          .map((p) => buildPackageSpecLabel(p).secondary)
          .filter(Boolean),
      ),
    ) as string[];
    const dates = Array.from(
      new Set(sortedPackages.map((p) => p.apply_start_date).filter(Boolean)),
    ) as string[];

    const showPackPriceCol = sortedPackages.some((p) => {
      const info = computePackagePriceInfo(p);
      return info !== null && !info.isUnitOnly;
    });

    return {
      commonEdi: edis.length === 1 ? edis[0] : null,
      showEdiCol: edis.length > 1,
      commonSpec: specs.length === 1 ? specs[0] : null,
      showSpecCol: specs.length > 1,
      commonDate: dates.length === 1 ? dates[0] : null,
      showDateCol: dates.length > 1,
      showPackPriceCol,
    };
  }, [sortedPackages]);

  function copyBarcode(barcode: string) {
    void navigator.clipboard.writeText(barcode).then(() => {
      setCopiedBarcode(barcode);
      window.setTimeout(() => {
        setCopiedBarcode((prev) => (prev === barcode ? null : prev));
      }, 1500);
    });
  }

  const ph = priceQuery.data;
  const showHistoryTable = Boolean(selectedEdi) || (ph?.items.length ?? 0) > 1;

  return (
    <div className="space-y-5">
      {/* 1. 급여 · 약가 기준 (변동·다중 코드가 있을 때만 하단 시계열 표 노출) */}
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <History className="h-4 w-4 text-brand-600" />
            <h3 className="text-base font-bold text-slate-900">
              {showHistoryTable
                ? "급여 · 약가 기준 및 변동 이력"
                : "급여 · 약가 기준"}
            </h3>
            {showHistoryTable && ph && ph.total > 0 && (
              <Badge variant="slate">{ph.total}건</Badge>
            )}
          </div>

          {(ph?.edi_codes?.length ?? 0) > 1 && (
            <select
              aria-label="보험코드 필터"
              value={selectedEdi}
              onChange={(e) => setSelectedEdi(e.target.value)}
              className="h-8 rounded-lg border border-line bg-white px-2.5 font-mono text-xs font-semibold text-slate-700 focus:border-brand-500 focus:outline-none"
            >
              <option value="">
                전체 보험코드 ({ph?.edi_codes?.length ?? 0})
              </option>
              {(ph?.edi_codes ?? []).map((code) => (
                <option key={code} value={code}>
                  {code}
                </option>
              ))}
            </select>
          )}
        </div>

        <div className="mt-4">
          {priceQuery.isError ? (
            <ErrorBanner
              error={priceQuery.error}
              onRetry={() => void priceQuery.refetch()}
            />
          ) : priceQuery.isPending ? (
            <Skeleton className="h-28 w-full rounded-xl" />
          ) : !ph || ph.items.length === 0 ? (
            <EmptyState title="심평원 급여 · 약가 등재 이력이 없습니다" />
          ) : (
            <div className="space-y-4">
              {/* 상단 4칸 핵심 급여 요약 (1건 품목은 이 요약 하나로 완결) */}
              <div className="grid grid-cols-2 gap-2.5 lg:grid-cols-4">
                <div className="rounded-xl bg-slate-50/90 px-4 py-3">
                  <p className="text-[11px] font-medium text-slate-400">
                    현행 급여 · 상한금액
                  </p>
                  <div className="mt-1 flex flex-wrap items-baseline gap-1.5">
                    <Badge
                      variant={
                        ph.latest_pay_type_label === "급여"
                          ? "emerald"
                          : "slate"
                      }
                    >
                      {ph.latest_pay_type_label ?? "비급여"}
                    </Badge>
                    <span className="text-base font-extrabold text-slate-900">
                      {ph.latest_max_price && ph.latest_max_price > 0
                        ? formatPrice(ph.latest_max_price)
                        : "-"}
                    </span>
                    {ph.latest_max_price && ph.latest_max_price > 0 ? (
                      <span className="text-xs text-slate-500">
                        / {ph.latest_spec ?? "1"}
                        {ph.latest_unit ?? ""}
                      </span>
                    ) : null}
                  </div>
                </div>

                <div className="rounded-xl bg-slate-50/90 px-4 py-3">
                  <p className="text-[11px] font-medium text-slate-400">
                    고시 적용일
                  </p>
                  <div className="mt-1 flex flex-wrap items-center gap-1.5">
                    <span className="font-mono text-sm font-bold text-slate-800">
                      {formatDate(ph.latest_apply_date)}
                    </span>
                    {!showHistoryTable && (
                      <span className="text-[11px] text-slate-400">
                        · 현행 유지
                      </span>
                    )}
                  </div>
                </div>

                <div className="rounded-xl bg-slate-50/90 px-4 py-3">
                  <p className="text-[11px] font-medium text-slate-400">
                    심평원 대체조제 기준
                  </p>
                  <div className="mt-1.5">
                    {ph.subst_possible_label ? (
                      <Badge
                        variant={
                          ph.subst_possible_label.includes("대조약")
                            ? "violet"
                            : "emerald"
                        }
                      >
                        {ph.subst_possible_label}
                      </Badge>
                    ) : (
                      <span className="text-xs font-medium text-slate-500">
                        해당 없음
                      </span>
                    )}
                  </div>
                </div>

                <div className="rounded-xl bg-slate-50/90 px-4 py-3">
                  <p className="text-[11px] font-medium text-slate-400">
                    보험코드 (EDI)
                  </p>
                  <div className="mt-1 flex items-center">
                    {ph.latest_edi_code ? (
                      <button
                        type="button"
                        onClick={() => copyBarcode(ph.latest_edi_code!)}
                        title="보험코드 복사"
                        className="inline-flex items-center gap-1.5 rounded-md font-mono text-sm font-bold text-brand-700 transition hover:text-brand-800"
                      >
                        <span>{ph.latest_edi_code}</span>
                        {copiedBarcode === ph.latest_edi_code ? (
                          <Check className="h-3.5 w-3.5 text-emerald-600" />
                        ) : (
                          <Copy className="h-3.5 w-3.5 text-slate-400" />
                        )}
                      </button>
                    ) : (
                      <span className="font-mono text-sm font-bold text-slate-400">
                        -
                      </span>
                    )}
                  </div>
                </div>
              </div>

              {showHistoryTable && (
                <>
                  {/* 모바일 약가 변동 카드 */}
                  <div className="space-y-2.5 md:hidden">
                    {ph.items.map((row, idx) => {
                      const hasValidPrice =
                        typeof row.max_price === "number" && row.max_price > 0;
                      return (
                        <article
                          key={`mob-ph-${row.edi_code ?? ""}-${row.apply_start_date ?? ""}-${idx}`}
                          className="flex items-center justify-between gap-3 rounded-xl border border-line bg-surface-card px-3.5 py-3 text-xs"
                        >
                          <div>
                            <p className="font-mono font-bold text-slate-800">
                              {formatDate(row.apply_start_date)}
                            </p>
                            <p className="mt-0.5 font-mono text-[11px] text-slate-400">
                              EDI {row.edi_code ?? "-"}
                            </p>
                          </div>
                          <div className="text-right">
                            <div className="flex items-center justify-end gap-1.5">
                              <Badge
                                variant={
                                  row.pay_type_label === "급여"
                                    ? "emerald"
                                    : "slate"
                                }
                              >
                                {row.pay_type_label}
                              </Badge>
                              <span className="text-sm font-extrabold text-slate-900">
                                {hasValidPrice
                                  ? formatPrice(row.max_price)
                                  : "-"}
                              </span>
                            </div>
                            <div className="mt-1">
                              {renderPriceChangeCell(row)}
                            </div>
                          </div>
                        </article>
                      );
                    })}
                  </div>

                  {/* 데스크톱 4열 슬림 약가 변동 표 */}
                  <div className="hidden overflow-x-auto rounded-xl border border-line md:block">
                    <table className="w-full text-left text-xs">
                      <thead className="bg-slate-50 text-slate-500">
                        <tr>
                          <th className="px-4 py-2.5 font-semibold">
                            고시 적용일
                          </th>
                          <th className="px-4 py-2.5 font-semibold">
                            보험코드
                          </th>
                          <th className="px-4 py-2.5 font-semibold">
                            급여 · 상한가
                          </th>
                          <th className="px-4 py-2.5 font-semibold">
                            직전 약가 대비 변동
                          </th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 bg-white">
                        {ph.items.map((row, idx) => {
                          const hasValidPrice =
                            typeof row.max_price === "number" &&
                            row.max_price > 0;
                          return (
                            <tr
                              key={`${row.edi_code ?? ""}-${row.apply_start_date ?? ""}-${idx}`}
                            >
                              <td className="px-4 py-3 font-mono font-bold text-slate-800">
                                {formatDate(row.apply_start_date)}
                              </td>
                              <td className="px-4 py-3 font-mono font-semibold text-brand-700">
                                {row.edi_code ?? "-"}
                              </td>
                              <td className="px-4 py-3">
                                <div className="inline-flex items-center gap-2">
                                  <Badge
                                    variant={
                                      row.pay_type_label === "급여"
                                        ? "emerald"
                                        : "slate"
                                    }
                                  >
                                    {row.pay_type_label}
                                  </Badge>
                                  <span className="text-sm font-extrabold text-slate-900">
                                    {hasValidPrice
                                      ? formatPrice(row.max_price)
                                      : "-"}
                                  </span>
                                </div>
                              </td>
                              <td className="px-4 py-3">
                                {renderPriceChangeCell(row)}
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </>
              )}
              {ph.code_transitions && ph.code_transitions.length > 0 && (
                <p className="text-[11px] leading-relaxed text-slate-400">
                  이전 보험코드:{" "}
                  {ph.code_transitions.map((t, idx) => (
                    <span key={`${t.from_edi_code}-${t.to_edi_code}`}>
                      {idx > 0 && " · "}
                      <span className="font-mono text-slate-500">
                        {t.from_edi_code}
                      </span>
                      {t.deleted_date
                        ? ` (${formatDate(t.deleted_date)} 변경)`
                        : " (코드 변경)"}
                    </span>
                  ))}
                </p>
              )}
            </div>
          )}
        </div>
      </Card>

      {/* 2. 포장 단위별 표준바코드(KD) — 중복 열 통합 & 포장 환산 약가 */}
      <Card>
        <div className="flex flex-col gap-1.5 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-wrap items-center gap-2">
            <Package className="h-4 w-4 text-brand-600" />
            <h3 className="text-base font-bold text-slate-900">
              포장 단위별 표준바코드(KD)
            </h3>
            {packagesQuery.data && (
              <Badge variant="slate">{packagesQuery.data.total}종</Badge>
            )}
          </div>

          {sortedPackages.length > 0 && (
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-400">
              {packageLayout.commonEdi && (
                <span>
                  EDI{" "}
                  <strong className="font-mono font-semibold text-brand-700">
                    {packageLayout.commonEdi}
                  </strong>
                </span>
              )}
              {packageLayout.commonSpec && (
                <span>단위규격 {packageLayout.commonSpec}</span>
              )}
              {packageLayout.commonDate && (
                <span className="font-mono">
                  적용 {formatDate(packageLayout.commonDate)}
                </span>
              )}
            </div>
          )}
        </div>

        <div className="mt-4">
          {packagesQuery.isError ? (
            <ErrorBanner
              error={packagesQuery.error}
              onRetry={() => void packagesQuery.refetch()}
            />
          ) : packagesQuery.isPending ? (
            <Skeleton className="h-32 w-full rounded-xl" />
          ) : sortedPackages.length === 0 ? (
            <EmptyState title="등록된 포장·표준바코드 정보가 없습니다" />
          ) : (
            <>
              <div className="space-y-2.5 md:hidden">
                {sortedPackages.map((p, idx) => {
                  const specInfo = buildPackageSpecLabel(p);
                  const priceInfo = computePackagePriceInfo(p);
                  const barcode = p.kd_barcode;
                  const isCopied =
                    Boolean(barcode) && copiedBarcode === barcode;

                  return (
                    <article
                      key={`mob-pkg-${barcode ?? ""}-${idx}`}
                      className="rounded-xl border border-line bg-surface-card p-3.5 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="text-sm font-bold text-slate-900">
                            {specInfo.primary}
                          </span>
                          {specInfo.isRepresentative && (
                            <Badge variant="blue">대표코드</Badge>
                          )}
                        </div>

                        {priceInfo && (
                          <span
                            className={cn(
                              "font-mono",
                              priceInfo.isUnitOnly
                                ? "text-slate-500"
                                : "text-sm font-extrabold text-slate-900",
                            )}
                          >
                            {formatPrice(priceInfo.totalPrice)}
                            {priceInfo.isUnitOnly
                              ? ` (1${priceInfo.unit} 단가)`
                              : ""}
                          </span>
                        )}
                      </div>

                      <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 border-t border-line pt-2.5">
                        {barcode ? (
                          <button
                            type="button"
                            onClick={() => copyBarcode(barcode)}
                            className="inline-flex items-center gap-1.5 font-mono font-semibold text-slate-800 hover:text-brand-700"
                          >
                            <Barcode className="h-3.5 w-3.5 text-slate-400" />
                            {barcode}
                            {isCopied ? (
                              <Check className="h-3 w-3 text-emerald-600" />
                            ) : (
                              <Copy className="h-3 w-3 text-slate-400" />
                            )}
                          </button>
                        ) : (
                          <span className="text-slate-400">-</span>
                        )}

                        {packageLayout.showEdiCol && (
                          <span className="font-mono font-semibold text-brand-700">
                            EDI {p.edi_code ?? "-"}
                          </span>
                        )}
                      </div>
                    </article>
                  );
                })}
              </div>

              <div className="hidden overflow-x-auto rounded-xl border border-line md:block">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 text-slate-500">
                    <tr>
                      <th className="px-4 py-2.5 font-semibold">
                        포장 단위 · 형태
                      </th>
                      <th className="px-4 py-2.5 font-semibold">
                        표준바코드 (13자리 · 클릭 복사)
                      </th>
                      {packageLayout.showEdiCol && (
                        <th className="px-4 py-2.5 font-semibold">보험코드</th>
                      )}
                      {packageLayout.showSpecCol && (
                        <th className="px-4 py-2.5 font-semibold">단위 규격</th>
                      )}
                      {packageLayout.showDateCol && (
                        <th className="px-4 py-2.5 font-semibold">적용일</th>
                      )}
                      {packageLayout.showPackPriceCol && (
                        <th className="px-4 py-2.5 text-right font-semibold">
                          포장 환산 약가
                        </th>
                      )}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 bg-white">
                    {sortedPackages.map((p, idx) => {
                      const specInfo = buildPackageSpecLabel(p);
                      const priceInfo = computePackagePriceInfo(p);
                      const barcode = p.kd_barcode;
                      const isCopied =
                        Boolean(barcode) && copiedBarcode === barcode;

                      return (
                        <tr
                          key={`${barcode ?? ""}-${p.edi_code ?? ""}-${idx}`}
                        >
                          <td className="px-4 py-2.5">
                            <div className="flex flex-wrap items-center gap-1.5">
                              <span className="font-bold text-slate-900">
                                {specInfo.primary}
                              </span>
                              {specInfo.isRepresentative && (
                                <Badge variant="blue">대표코드</Badge>
                              )}
                            </div>
                          </td>
                          <td className="px-4 py-2.5">
                            {barcode ? (
                              <button
                                type="button"
                                onClick={() => copyBarcode(barcode)}
                                title="표준바코드 복사"
                                className="inline-flex items-center gap-1.5 rounded-md px-1.5 py-0.5 font-mono font-semibold text-slate-800 transition hover:bg-slate-100 hover:text-brand-700"
                              >
                                <Barcode className="h-3.5 w-3.5 text-slate-400" />
                                <span>{barcode}</span>
                                {isCopied ? (
                                  <Check className="h-3 w-3 text-emerald-600" />
                                ) : (
                                  <Copy className="h-3 w-3 text-slate-400" />
                                )}
                              </button>
                            ) : (
                              <span className="text-slate-400">-</span>
                            )}
                          </td>
                          {packageLayout.showEdiCol && (
                            <td className="px-4 py-2.5 font-mono font-semibold text-brand-700">
                              {p.edi_code ?? "-"}
                            </td>
                          )}
                          {packageLayout.showSpecCol && (
                            <td className="px-4 py-2.5 text-slate-600">
                              {specInfo.secondary ?? "-"}
                            </td>
                          )}
                          {packageLayout.showDateCol && (
                            <td className="px-4 py-2.5 font-mono text-slate-500">
                              {formatDate(p.apply_start_date)}
                            </td>
                          )}
                          {packageLayout.showPackPriceCol && (
                            <td className="px-4 py-2.5 text-right">
                              {priceInfo ? (
                                priceInfo.isUnitOnly ? (
                                  <span className="text-slate-400">
                                    {formatPrice(priceInfo.unitPrice)} / 1
                                    {priceInfo.unit}
                                  </span>
                                ) : (
                                  <div className="inline-flex items-baseline gap-1.5">
                                    <span className="font-bold text-slate-900">
                                      {formatPrice(priceInfo.totalPrice)}
                                    </span>
                                    <span className="font-mono text-[11px] text-slate-400">
                                      ({formatPrice(priceInfo.unitPrice)} ×{" "}
                                      {formatNumber(priceInfo.qty)})
                                    </span>
                                  </div>
                                )
                              ) : (
                                <span className="text-slate-400">-</span>
                              )}
                            </td>
                          )}
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </div>
      </Card>
    </div>
  );
}
