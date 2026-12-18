import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Barcode, History, Package } from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Skeleton } from "@/components/ui/Skeleton";
import { cn } from "@/lib/cn";
import { formatDate, formatPrice, formatSignedPrice } from "@/lib/format";
import { parseSubstPossibleType } from "@/lib/hira";

interface ReimbursementDiseaseTabProps {
  itemSeq: string;
}

export function ReimbursementDiseaseTab({
  itemSeq,
}: ReimbursementDiseaseTabProps) {
  const [selectedEdi, setSelectedEdi] = useState("");

  const packagesQuery = useQuery({
    queryKey: queryKeys.drugs.packages(itemSeq),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/packages", {
          params: { path: { item_seq: itemSeq } },
        }),
      ).data,
  });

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

  return (
    <div className="space-y-5">
      {/* 1. 포장별 표준바코드 · 보험코드 */}
      <Card>
        <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
          <Package className="h-4 w-4 text-brand-600" />
          포장별 표준바코드(KD) · 보험코드(EDI)
          {packagesQuery.data && (
            <Badge variant="slate">{packagesQuery.data.total}건</Badge>
          )}
        </h3>

        <div className="mt-4">
          {packagesQuery.isError ? (
            <ErrorBanner
              error={packagesQuery.error}
              onRetry={() => void packagesQuery.refetch()}
            />
          ) : packagesQuery.isPending ? (
            <Skeleton className="h-32 w-full rounded-xl" />
          ) : !packagesQuery.data || packagesQuery.data.items.length === 0 ? (
            <EmptyState title="등록된 포장·바코드 정보가 없습니다" />
          ) : (
            <>
              <div className="space-y-3 md:hidden">
                {packagesQuery.data.items.map((p, idx) => (
                  <article
                    key={`mobile-${p.kd_barcode ?? ""}-${p.edi_code ?? ""}-${idx}`}
                    className="rounded-xl border border-line bg-surface-card p-3.5"
                  >
                    <p className="break-words text-sm font-semibold leading-relaxed text-slate-900">
                      {p.std_name ?? "-"}
                    </p>
                    <p className="mt-1 text-xs text-slate-500">
                      {[
                        p.pack_form,
                        p.pack_total_qty ? `총량 ${p.pack_total_qty}` : null,
                        p.drug_spec ??
                          (p.hira_spec
                            ? `${p.hira_spec}${p.hira_unit ?? ""}`
                            : null),
                      ]
                        .filter(Boolean)
                        .join(" · ") || "-"}
                    </p>
                    <dl className="mt-3 grid grid-cols-2 gap-x-3 gap-y-3 border-t border-line pt-3 text-xs">
                      <div className="min-w-0">
                        <dt className="text-slate-500">표준바코드</dt>
                        <dd className="mt-1 break-all font-mono font-medium text-slate-800">
                          {p.kd_barcode ?? "-"}
                        </dd>
                      </div>
                      <div className="min-w-0">
                        <dt className="text-slate-500">보험코드</dt>
                        <dd className="mt-1 break-all font-mono font-semibold text-brand-700">
                          {p.edi_code ?? "-"}
                        </dd>
                      </div>
                      <div>
                        <dt className="text-slate-500">급여 · 상한가</dt>
                        <dd className="mt-1 flex flex-wrap items-center gap-1.5">
                          <Badge
                            variant={
                              p.hira_pay_type_label === "급여"
                                ? "emerald"
                                : "slate"
                            }
                          >
                            {p.hira_pay_type_label}
                          </Badge>
                          {p.hira_max_price && p.hira_max_price > 0 ? (
                            <span className="font-bold text-slate-900">
                              {formatPrice(p.hira_max_price)}
                            </span>
                          ) : null}
                        </dd>
                      </div>
                      <div>
                        <dt className="text-slate-500">적용일</dt>
                        <dd className="mt-1 font-mono text-slate-700">
                          {formatDate(p.apply_start_date)}
                        </dd>
                      </div>
                    </dl>
                  </article>
                ))}
              </div>

              <div className="hidden overflow-x-auto rounded-xl border border-line md:block">
                <table className="min-w-[720px] w-full text-left text-xs">
                  <thead className="bg-slate-50 text-slate-500">
                    <tr>
                      <th className="px-3.5 py-2.5 font-semibold">
                        표준바코드
                      </th>
                      <th className="px-3.5 py-2.5 font-semibold">보험코드</th>
                      <th className="px-3.5 py-2.5 font-semibold">
                        포장명 · 규격
                      </th>
                      <th className="px-3.5 py-2.5 font-semibold">
                        급여 · 상한가
                      </th>
                      <th className="px-3.5 py-2.5 font-semibold">적용일</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 bg-white">
                    {packagesQuery.data.items.map((p, idx) => (
                      <tr
                        key={`${p.kd_barcode ?? ""}-${p.edi_code ?? ""}-${idx}`}
                      >
                        <td className="px-3.5 py-2.5 font-mono text-slate-700">
                          <span className="inline-flex items-center gap-1">
                            <Barcode className="h-3.5 w-3.5 text-slate-400" />
                            {p.kd_barcode ?? "-"}
                          </span>
                        </td>
                        <td className="px-3.5 py-2.5 font-mono font-semibold text-brand-700">
                          {p.edi_code ?? "-"}
                        </td>
                        <td className="px-3.5 py-2.5 text-slate-800">
                          <p className="font-medium">{p.std_name ?? "-"}</p>
                          <p className="text-[11px] text-slate-400">
                            {[
                              p.pack_form,
                              p.pack_total_qty
                                ? `총량 ${p.pack_total_qty}`
                                : null,
                              p.drug_spec ??
                                (p.hira_spec
                                  ? `${p.hira_spec}${p.hira_unit ?? ""}`
                                  : null),
                            ]
                              .filter(Boolean)
                              .join(" · ") || "-"}
                          </p>
                        </td>
                        <td className="px-3.5 py-2.5">
                          <Badge
                            variant={
                              p.hira_pay_type_label === "급여"
                                ? "emerald"
                                : "slate"
                            }
                          >
                            {p.hira_pay_type_label}
                          </Badge>
                          {p.hira_max_price && p.hira_max_price > 0 ? (
                            <span className="ml-1.5 font-bold text-slate-900">
                              {formatPrice(p.hira_max_price)}
                            </span>
                          ) : null}
                        </td>
                        <td className="px-3.5 py-2.5 font-mono text-slate-500">
                          {formatDate(p.apply_start_date)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </div>
      </Card>

      {/* 2. 약가 · 급여 · 코드 전환 이력 */}
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <History className="h-4 w-4 text-brand-600" />
            약가 · 급여 변동 이력
            {priceQuery.data && priceQuery.data.total > 0 && (
              <Badge variant="slate">{priceQuery.data.total}건</Badge>
            )}
          </h3>
          {(priceQuery.data?.edi_codes?.length ?? 0) > 1 && (
            <select
              aria-label="보험코드 필터"
              value={selectedEdi}
              onChange={(e) => setSelectedEdi(e.target.value)}
              className="h-9 rounded-xl border border-slate-200 bg-white px-3 font-mono text-xs font-semibold text-slate-700 focus:border-brand-500 focus:outline-none"
            >
              <option value="">
                전체 보험코드 ({priceQuery.data?.edi_codes?.length ?? 0})
              </option>
              {(priceQuery.data?.edi_codes ?? []).map((code) => (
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
            <Skeleton className="h-32 w-full rounded-xl" />
          ) : !priceQuery.data || priceQuery.data.items.length === 0 ? (
            <EmptyState title="심평원 약가 이력 데이터가 없습니다" />
          ) : (
            <>
              <div className="space-y-3 md:hidden">
                {priceQuery.data.items.map((row, idx) => {
                  const subst = parseSubstPossibleType(row.subst_possible_type);
                  const hasValidPrice =
                    typeof row.max_price === "number" && row.max_price > 0;

                  return (
                    <article
                      key={`mobile-${row.edi_code ?? ""}-${row.apply_start_date ?? ""}-${idx}`}
                      className="rounded-xl border border-line bg-surface-card p-3.5"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-mono text-xs font-semibold text-slate-600">
                          {formatDate(row.apply_start_date)}
                        </span>
                        <Badge
                          variant={
                            row.pay_type_label === "급여"
                              ? "emerald"
                              : row.pay_type_label === "삭제"
                                ? "rose"
                                : "slate"
                          }
                        >
                          {row.pay_type_label}
                        </Badge>
                      </div>

                      <div className="mt-2 flex flex-wrap items-center gap-1.5">
                        <span className="break-all font-mono text-sm font-bold text-brand-700">
                          {row.edi_code ?? "-"}
                        </span>
                        {row.is_legacy_code && (
                          <Badge variant="slate">구 코드</Badge>
                        )}
                      </div>

                      <dl className="mt-3 grid grid-cols-2 gap-x-3 gap-y-3 border-t border-line pt-3 text-xs">
                        <div>
                          <dt className="text-slate-500">상한가</dt>
                          <dd className="mt-1 font-bold text-slate-900">
                            {hasValidPrice ? formatPrice(row.max_price) : "-"}
                          </dd>
                        </div>
                        <div>
                          <dt className="text-slate-500">직전 대비</dt>
                          <dd className="mt-1">
                            {row.price_change !== null &&
                            row.price_change !== undefined ? (
                              <span
                                className={cn(
                                  "font-semibold",
                                  row.price_change < 0
                                    ? "text-emerald-700"
                                    : row.price_change > 0
                                      ? "text-rose-600"
                                      : "text-slate-400",
                                )}
                              >
                                {formatSignedPrice(row.price_change)}
                                {row.price_change_pct !== null &&
                                row.price_change_pct !== undefined
                                  ? ` (${row.price_change_pct > 0 ? "+" : ""}${row.price_change_pct}%)`
                                  : ""}
                              </span>
                            ) : (
                              <span className="text-slate-400">-</span>
                            )}
                          </dd>
                        </div>
                        <div>
                          <dt className="text-slate-500">대체조제 기준</dt>
                          <dd className="mt-1">
                            {subst ? (
                              <Badge
                                variant={
                                  subst.isReference ? "violet" : "emerald"
                                }
                              >
                                {row.subst_possible_label ?? subst.label}
                              </Badge>
                            ) : (
                              <span className="text-slate-400">해당 없음</span>
                            )}
                          </dd>
                        </div>
                        <div>
                          <dt className="text-slate-500">코드 전환 이력</dt>
                          <dd className="mt-1 text-slate-700">
                            {row.prev_edi_code || row.next_edi_code ? (
                              <div className="space-y-0.5 font-mono text-[11px]">
                                {row.prev_edi_code && (
                                  <p className="inline-flex items-center gap-1 text-slate-600">
                                    <span>구 {row.prev_edi_code}</span>
                                    <ArrowRight className="h-3 w-3 text-slate-400" />
                                    <span className="font-sans font-semibold text-slate-700">
                                      현행 전환
                                    </span>
                                  </p>
                                )}
                                {row.next_edi_code && (
                                  <p className="inline-flex items-center gap-1 text-slate-600">
                                    <ArrowRight className="h-3 w-3 text-slate-400" />
                                    <span>{row.next_edi_code}</span>
                                    <span className="font-sans text-slate-500">
                                      전환됨
                                    </span>
                                  </p>
                                )}
                              </div>
                            ) : (
                              <span className="text-slate-400">-</span>
                            )}
                          </dd>
                        </div>
                      </dl>
                    </article>
                  );
                })}
              </div>

              <div className="hidden overflow-x-auto rounded-xl border border-line md:block">
                <table className="min-w-[820px] w-full text-left text-xs">
                  <thead className="bg-slate-50 text-slate-500">
                    <tr>
                      <th className="px-3.5 py-2.5 font-semibold">적용일자</th>
                      <th className="px-3.5 py-2.5 font-semibold">보험코드</th>
                      <th className="px-3.5 py-2.5 font-semibold">
                        급여 · 상한가
                      </th>
                      <th className="px-3.5 py-2.5 font-semibold">직전 대비</th>
                      <th className="px-3.5 py-2.5 font-semibold">
                        대체조제 기준
                      </th>
                      <th className="px-3.5 py-2.5 font-semibold">
                        코드 전환 이력
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 bg-white">
                    {priceQuery.data.items.map((row, idx) => {
                      const subst = parseSubstPossibleType(
                        row.subst_possible_type,
                      );
                      const hasValidPrice =
                        typeof row.max_price === "number" && row.max_price > 0;

                      return (
                        <tr
                          key={`${row.edi_code ?? ""}-${row.apply_start_date ?? ""}-${idx}`}
                          className={cn(
                            row.is_legacy_code && "bg-slate-50/40 text-slate-500",
                          )}
                        >
                          <td className="px-3.5 py-2.5 font-mono font-semibold text-slate-800">
                            {formatDate(row.apply_start_date)}
                          </td>
                          <td className="px-3.5 py-2.5">
                            <div className="inline-flex items-center gap-1.5">
                              <span className="font-mono font-semibold text-brand-700">
                                {row.edi_code ?? "-"}
                              </span>
                              {row.is_legacy_code && (
                                <Badge variant="slate">구 코드</Badge>
                              )}
                            </div>
                          </td>
                          <td className="px-3.5 py-2.5">
                            <div className="inline-flex items-center gap-1.5">
                              <Badge
                                variant={
                                  row.pay_type_label === "급여"
                                    ? "emerald"
                                    : row.pay_type_label === "삭제"
                                      ? "rose"
                                      : "slate"
                                }
                              >
                                {row.pay_type_label}
                              </Badge>
                              <span className="font-bold text-slate-900">
                                {hasValidPrice
                                  ? formatPrice(row.max_price)
                                  : "-"}
                              </span>
                            </div>
                          </td>
                          <td className="px-3.5 py-2.5">
                            {row.price_change !== null &&
                            row.price_change !== undefined ? (
                              <span
                                className={cn(
                                  "font-semibold",
                                  row.price_change < 0
                                    ? "text-emerald-700"
                                    : row.price_change > 0
                                      ? "text-rose-600"
                                      : "text-slate-400",
                                )}
                              >
                                {formatSignedPrice(row.price_change)}
                                {row.price_change_pct !== null &&
                                row.price_change_pct !== undefined
                                  ? ` (${row.price_change_pct > 0 ? "+" : ""}${row.price_change_pct}%)`
                                  : ""}
                              </span>
                            ) : (
                              <span className="text-slate-400">-</span>
                            )}
                          </td>
                          <td className="px-3.5 py-2.5">
                            {subst ? (
                              <Badge
                                variant={
                                  subst.isReference ? "violet" : "emerald"
                                }
                              >
                                {row.subst_possible_label ?? subst.label}
                              </Badge>
                            ) : (
                              <span className="text-slate-400">해당 없음</span>
                            )}
                          </td>
                          <td className="px-3.5 py-2.5">
                            {row.prev_edi_code || row.next_edi_code ? (
                              <div className="flex flex-wrap items-center gap-2 text-slate-600">
                                {row.prev_edi_code && (
                                  <span className="inline-flex items-center gap-1">
                                    <span className="text-slate-400">
                                      구 코드
                                    </span>
                                    <code className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] font-semibold text-slate-700">
                                      {row.prev_edi_code}
                                    </code>
                                    <span className="text-slate-400">
                                      에서 전환
                                    </span>
                                  </span>
                                )}
                                {row.next_edi_code && (
                                  <span className="inline-flex items-center gap-1">
                                    <ArrowRight className="h-3 w-3 text-slate-400" />
                                    <code className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] font-semibold text-slate-700">
                                      {row.next_edi_code}
                                    </code>
                                    <span className="text-slate-400">
                                      코드로 전환
                                    </span>
                                  </span>
                                )}
                              </div>
                            ) : (
                              <span className="text-slate-400">-</span>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              <p className="mt-3 text-[11px] leading-relaxed text-slate-400">
                ※ 심평원 약가기준정보에 등재된 보험코드별 적용 고시 및 구 보험코드 전환 이력을 표시합니다.
              </p>
            </>
          )}
        </div>
      </Card>
    </div>
  );
}
