import { Fragment, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  Barcode,
  ChevronDown,
  ChevronUp,
  Package,
  Search,
  Stethoscope,
} from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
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

interface ReimbursementDiseaseTabProps {
  itemSeq: string;
}

interface SubcodeRowsProps {
  itemSeq: string;
  parentCode: string;
  mode: "table" | "mobile";
}

function DiseaseSubcodeList({ itemSeq, parentCode, mode }: SubcodeRowsProps) {
  const subQuery = useQuery({
    queryKey: queryKeys.drugs.diseases(itemSeq, undefined, 1, 100, parentCode),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/diseases", {
          params: {
            path: { item_seq: itemSeq },
            query: { parent_code: parentCode, page: 1, size: 100 },
          },
        }),
      ),
  });

  if (subQuery.isError) {
    return mode === "table" ? (
      <tr className="bg-slate-50/70">
        <td colSpan={5} className="px-4 py-2.5 text-xs text-rose-600">
          하위 세부코드를 불러오지 못했습니다.
        </td>
      </tr>
    ) : (
      <p className="mt-2 text-xs text-rose-600">
        하위 세부코드를 불러오지 못했습니다.
      </p>
    );
  }

  if (subQuery.isPending) {
    return mode === "table" ? (
      <tr className="bg-slate-50/70">
        <td colSpan={5} className="px-4 py-2.5">
          <Skeleton className="h-6 w-full rounded-lg" />
        </td>
      </tr>
    ) : (
      <Skeleton className="mt-2 h-12 w-full rounded-lg" />
    );
  }

  const subs = subQuery.data?.data ?? [];
  if (mode === "mobile") {
    return (
      <div className="mt-2.5 space-y-1.5 rounded-lg border border-slate-200/80 bg-slate-50/80 p-2.5">
        {subs.map((sub) => (
          <div
            key={`mob-sub-${sub.disease_code}`}
            className="flex items-start justify-between gap-2 border-b border-slate-200/60 pb-1.5 text-xs last:border-b-0 last:pb-0"
          >
            <div className="min-w-0">
              <Link
                to={`/diseases?code=${encodeURIComponent(sub.disease_code)}`}
                className="font-mono font-bold text-brand-700 hover:underline"
              >
                ↳ {sub.disease_code}
              </Link>
              <span className="ml-1.5 text-slate-800">
                {sub.disease_kor_name ?? "-"}
              </span>
            </div>
            <Badge
              variant={sub.is_complete_code !== false ? "emerald" : "slate"}
              className="shrink-0"
            >
              {sub.is_complete_code !== false ? "완전코드" : "상위분류"}
            </Badge>
          </div>
        ))}
      </div>
    );
  }

  return (
    <>
      {subs.map((sub) => (
        <tr
          key={`sub-${parentCode}-${sub.disease_code}`}
          className="bg-slate-50/75 text-xs"
        >
          <td className="py-2 pl-7 pr-3.5">
            <Link
              to={`/diseases?code=${encodeURIComponent(sub.disease_code)}`}
              className="font-mono font-semibold text-brand-700 hover:underline"
            >
              ↳ {sub.disease_code}
            </Link>
          </td>
          <td className="px-3.5 py-2">
            <div className="flex flex-wrap items-center gap-1">
              <Badge
                variant={sub.is_complete_code !== false ? "emerald" : "slate"}
              >
                {sub.is_complete_code !== false ? "완전코드" : "상위분류"}
              </Badge>
              {sub.is_main_disease === false && (
                <Badge variant="amber">부상병</Badge>
              )}
            </div>
          </td>
          <td className="px-3.5 py-2">
            <p className="font-medium text-slate-800">
              {sub.disease_kor_name ?? "-"}
            </p>
            {sub.disease_eng_name && (
              <p className="text-[11px] text-slate-400">
                {sub.disease_eng_name}
              </p>
            )}
          </td>
          <td className="px-3.5 py-2 text-slate-500">
            {sub.matched_term ?? "-"}
          </td>
          <td className="px-3.5 py-2 text-right font-mono text-[11px] text-slate-400">
            상위 {parentCode}
          </td>
        </tr>
      ))}
    </>
  );
}

export function ReimbursementDiseaseTab({
  itemSeq,
}: ReimbursementDiseaseTabProps) {
  const [selectedEdi, setSelectedEdi] = useState("");
  const [diseaseQ, setDiseaseQ] = useState("");
  const [diseasePage, setDiseasePage] = useState(1);
  const [expandedCodes, setExpandedCodes] = useState<Record<string, boolean>>({});
  const debouncedDiseaseQ = useDebounce(diseaseQ.trim(), 250);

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

  const diseasesQuery = useQuery({
    queryKey: queryKeys.drugs.diseases(
      itemSeq,
      debouncedDiseaseQ || undefined,
      diseasePage,
      15,
    ),
    placeholderData: (prev) => prev,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/diseases", {
          params: {
            path: { item_seq: itemSeq },
            query: {
              q: debouncedDiseaseQ || undefined,
              page: diseasePage,
              size: 15,
            },
          },
        }),
      ),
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
                          (p.hira_spec ? `${p.hira_spec}${p.hira_unit ?? ""}` : null),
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
                          {p.hira_max_price && p.hira_max_price > 0 && (
                            <span className="font-bold text-slate-900">
                              {formatPrice(p.hira_max_price)}
                            </span>
                          )}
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
                    <th className="px-3.5 py-2.5 font-semibold">표준바코드</th>
                    <th className="px-3.5 py-2.5 font-semibold">보험코드</th>
                    <th className="px-3.5 py-2.5 font-semibold">포장명 · 규격</th>
                    <th className="px-3.5 py-2.5 font-semibold">급여 · 상한가</th>
                    <th className="px-3.5 py-2.5 font-semibold">적용일</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {packagesQuery.data.items.map((p, idx) => (
                    <tr key={`${p.kd_barcode ?? ""}-${p.edi_code ?? ""}-${idx}`}>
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
                            p.pack_total_qty ? `총량 ${p.pack_total_qty}` : null,
                            p.drug_spec ??
                              (p.hira_spec ? `${p.hira_spec}${p.hira_unit ?? ""}` : null),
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
                        {p.hira_max_price && p.hira_max_price > 0 && (
                          <span className="ml-1.5 font-bold text-slate-900">
                            {formatPrice(p.hira_max_price)}
                          </span>
                        )}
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

      {/* 2. 약가 · 급여 SCD Type 2 변동 이력 */}
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h3 className="text-base font-bold text-slate-900">
            약가 · 급여 변동 이력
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
                {priceQuery.data.items.map((row, idx) => (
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
                          row.pay_type_label === "급여" ? "emerald" : "slate"
                        }
                      >
                        {row.pay_type_label}
                      </Badge>
                    </div>
                    <p className="mt-2 break-all font-mono text-sm font-bold text-brand-700">
                      {row.edi_code ?? "-"}
                    </p>
                    <dl className="mt-3 grid grid-cols-2 gap-x-3 gap-y-3 border-t border-line pt-3 text-xs">
                      <div>
                        <dt className="text-slate-500">상한가</dt>
                        <dd className="mt-1 font-bold text-slate-900">
                          {formatPrice(row.max_price)}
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
                      <div className="col-span-2">
                        <dt className="text-slate-500">
                          대체조제 · 변경코드
                        </dt>
                        <dd className="mt-1 break-words leading-relaxed text-slate-700">
                          {row.subst_possible_type ?? "-"}
                          {row.prev_edi_code
                            ? ` · 전:${row.prev_edi_code}`
                            : ""}
                          {row.next_edi_code
                            ? ` · 후:${row.next_edi_code}`
                            : ""}
                        </dd>
                      </div>
                    </dl>
                  </article>
                ))}
              </div>
              <div className="hidden overflow-x-auto rounded-xl border border-line md:block">
              <table className="min-w-[760px] w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-500">
                  <tr>
                    <th className="px-3.5 py-2.5 font-semibold">적용일자</th>
                    <th className="px-3.5 py-2.5 font-semibold">보험코드</th>
                    <th className="px-3.5 py-2.5 font-semibold">급여구분</th>
                    <th className="px-3.5 py-2.5 font-semibold">상한가</th>
                    <th className="px-3.5 py-2.5 font-semibold">직전 대비</th>
                    <th className="px-3.5 py-2.5 font-semibold">대체조제 · 변경코드</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {priceQuery.data.items.map((row, idx) => (
                    <tr key={`${row.edi_code ?? ""}-${row.apply_start_date ?? ""}-${idx}`}>
                      <td className="px-3.5 py-2.5 font-mono font-semibold text-slate-800">
                        {formatDate(row.apply_start_date)}
                      </td>
                      <td className="px-3.5 py-2.5 font-mono text-brand-700">
                        {row.edi_code ?? "-"}
                      </td>
                      <td className="px-3.5 py-2.5">
                        <Badge
                          variant={
                            row.pay_type_label === "급여" ? "emerald" : "slate"
                          }
                        >
                          {row.pay_type_label}
                        </Badge>
                      </td>
                      <td className="px-3.5 py-2.5 font-bold text-slate-900">
                        {formatPrice(row.max_price)}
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
                      <td className="px-3.5 py-2.5 text-slate-500">
                        {row.subst_possible_type ?? "-"}
                        {row.prev_edi_code ? ` · 전:${row.prev_edi_code}` : ""}
                        {row.next_edi_code ? ` · 후:${row.next_edi_code}` : ""}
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

      {/* 3. 연관 상병코드 (대표 상병 + 하위 세부코드 계층 펼침 · 재검색) */}
      <Card>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <Stethoscope className="h-4 w-4 text-brand-600" />
              연관 상병코드
            </h3>
            {diseasesQuery.data && (
              <>
                <Badge variant="blue">
                  {debouncedDiseaseQ
                    ? `검색 ${formatNumber(diseasesQuery.data.pagination.total)}건`
                    : `대표 ${formatNumber(diseasesQuery.data.pagination.total)}건`}
                </Badge>
                {!debouncedDiseaseQ &&
                  (diseasesQuery.data.total_with_subcodes ?? 0) >
                    diseasesQuery.data.pagination.total && (
                    <Badge variant="slate">
                      하위 세부포함{" "}
                      {formatNumber(diseasesQuery.data.total_with_subcodes)}건
                    </Badge>
                  )}
              </>
            )}
          </div>

          <div className="relative w-full sm:w-72">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <ImeInput
              type="search"
              value={diseaseQ}
              onValueChange={(value) => {
                setDiseaseQ(value);
                setDiseasePage(1);
              }}
              placeholder="상병코드(G431)·질환·부위명(경추부) 재검색"
              className="h-9 w-full rounded-xl border border-slate-200 bg-surface-card pl-9 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none"
            />
          </div>
        </div>

        <div className="mt-4">
          {diseasesQuery.isError ? (
            <ErrorBanner
              error={diseasesQuery.error}
              onRetry={() => void diseasesQuery.refetch()}
            />
          ) : diseasesQuery.isPending ? (
            <Skeleton className="h-36 w-full rounded-xl" />
          ) : (diseasesQuery.data?.data.length ?? 0) === 0 ? (
            <EmptyState title="매핑된 연관 상병코드가 없습니다" />
          ) : (
            <>
              <div className="space-y-3 md:hidden">
                {diseasesQuery.data?.data.map((d) => {
                  const subCnt = d.subcode_count ?? 0;
                  const isOpen = Boolean(expandedCodes[d.disease_code]);
                  return (
                    <article
                      key={`mobile-${d.disease_code}`}
                      className="rounded-xl border border-line bg-surface-card p-3.5"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-1.5">
                          <Link
                            to={`/diseases?code=${encodeURIComponent(d.disease_code)}`}
                            className="font-mono text-sm font-bold text-brand-700 hover:underline"
                          >
                            {d.disease_code}
                          </Link>
                          {d.is_subcode && d.parent_code && (
                            <Badge variant="slate">상위 {d.parent_code}</Badge>
                          )}
                        </div>
                        <div className="flex items-center gap-1">
                          <Badge
                            variant={
                              d.is_complete_code !== false ? "emerald" : "slate"
                            }
                          >
                            {d.is_complete_code !== false
                              ? "완전코드"
                              : "상위분류"}
                          </Badge>
                          {d.is_main_disease === false && (
                            <Badge variant="amber">부상병</Badge>
                          )}
                        </div>
                      </div>

                      <p className="mt-2 break-words text-sm font-semibold leading-relaxed text-slate-900">
                        {d.disease_kor_name ?? "-"}
                      </p>
                      {d.disease_eng_name && (
                        <p className="mt-0.5 break-words text-xs leading-relaxed text-slate-500">
                          {d.disease_eng_name}
                        </p>
                      )}

                      <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 border-t border-line pt-2 text-xs">
                        <span className="text-slate-600">
                          <span className="font-medium text-slate-400">
                            허가효능
                          </span>
                          {" · "}
                          {d.matched_term ?? "-"}
                        </span>
                        {!d.is_subcode && subCnt > 0 && (
                          <button
                            type="button"
                            onClick={() =>
                              setExpandedCodes((prev) => ({
                                ...prev,
                                [d.disease_code]: !isOpen,
                              }))
                            }
                            className="inline-flex items-center gap-1 rounded-lg border border-brand-200 bg-brand-50/70 px-2.5 py-1 text-xs font-semibold text-brand-700"
                          >
                            세부 {formatNumber(subCnt)}건
                            {isOpen ? (
                              <ChevronUp className="h-3.5 w-3.5" />
                            ) : (
                              <ChevronDown className="h-3.5 w-3.5" />
                            )}
                          </button>
                        )}
                      </div>

                      {!d.is_subcode && isOpen && (
                        <DiseaseSubcodeList
                          itemSeq={itemSeq}
                          parentCode={d.disease_code}
                          mode="mobile"
                        />
                      )}
                    </article>
                  );
                })}
              </div>

              <div className="hidden overflow-x-auto rounded-xl border border-line md:block">
                <table className="min-w-[740px] w-full text-left text-xs">
                  <thead className="bg-slate-50 text-slate-500">
                    <tr>
                      <th className="w-28 px-3.5 py-2.5 font-semibold">
                        상병코드
                      </th>
                      <th className="w-28 px-3.5 py-2.5 font-semibold">
                        청구 구분
                      </th>
                      <th className="px-3.5 py-2.5 font-semibold">
                        한글 · 영문 상병명
                      </th>
                      <th className="w-40 px-3.5 py-2.5 font-semibold">
                        허가 효능 키워드
                      </th>
                      <th className="w-32 px-3.5 py-2.5 text-right font-semibold">
                        하위 세부코드
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 bg-white">
                    {diseasesQuery.data?.data.map((d) => {
                      const subCnt = d.subcode_count ?? 0;
                      const isOpen = Boolean(expandedCodes[d.disease_code]);
                      return (
                        <Fragment key={d.disease_code}>
                          <tr className="hover:bg-slate-50/70">
                            <td className="px-3.5 py-2.5">
                              <Link
                                to={`/diseases?code=${encodeURIComponent(d.disease_code)}`}
                                className="font-mono font-bold text-brand-700 hover:underline"
                              >
                                {d.disease_code}
                              </Link>
                            </td>
                            <td className="px-3.5 py-2.5">
                              <div className="flex flex-wrap items-center gap-1">
                                <Badge
                                  variant={
                                    d.is_complete_code !== false
                                      ? "emerald"
                                      : "slate"
                                  }
                                >
                                  {d.is_complete_code !== false
                                    ? "완전코드"
                                    : "상위분류"}
                                </Badge>
                                {d.is_main_disease === false && (
                                  <Badge variant="amber">부상병</Badge>
                                )}
                              </div>
                            </td>
                            <td className="px-3.5 py-2.5">
                              <p className="font-semibold text-slate-900">
                                {d.disease_kor_name ?? "-"}
                              </p>
                              {d.disease_eng_name && (
                                <p className="mt-0.5 text-[11px] text-slate-400">
                                  {d.disease_eng_name}
                                </p>
                              )}
                            </td>
                            <td className="px-3.5 py-2.5 text-slate-600">
                              {d.matched_term ?? "-"}
                            </td>
                            <td className="px-3.5 py-2.5 text-right">
                              {d.is_subcode && d.parent_code ? (
                                <span className="font-mono text-[11px] text-slate-400">
                                  상위 {d.parent_code}
                                </span>
                              ) : subCnt > 0 ? (
                                <button
                                  type="button"
                                  onClick={() =>
                                    setExpandedCodes((prev) => ({
                                      ...prev,
                                      [d.disease_code]: !isOpen,
                                    }))
                                  }
                                  className="inline-flex items-center gap-1 rounded-lg border border-brand-200 bg-brand-50/70 px-2.5 py-1 text-xs font-semibold text-brand-700 transition hover:bg-brand-100"
                                >
                                  세부 {formatNumber(subCnt)}건
                                  {isOpen ? (
                                    <ChevronUp className="h-3.5 w-3.5" />
                                  ) : (
                                    <ChevronDown className="h-3.5 w-3.5" />
                                  )}
                                </button>
                              ) : (
                                <span className="text-[11px] text-slate-400">
                                  단일 코드
                                </span>
                              )}
                            </td>
                          </tr>

                          {!d.is_subcode && isOpen && (
                            <DiseaseSubcodeList
                              itemSeq={itemSeq}
                              parentCode={d.disease_code}
                              mode="table"
                            />
                          )}
                        </Fragment>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              <p className="mt-3 text-[11px] leading-relaxed text-slate-400">
                ※ 식약처 허가 효능·효과 원문을 기반으로 자동 매핑된 참고 상병코드이며, 상위분류 코드는 세부코드를 펼쳐 청구 가능한 완전코드를 확인할 수 있습니다. 실제 요양급여 인정 기준은 건강보험심사평가원 고시를 따릅니다.
              </p>
            </>
          )}
        </div>

        {diseasesQuery.data && diseasesQuery.data.pagination.total_pages > 1 && (
          <div className="mt-4">
            <Pagination
              page={diseasesQuery.data.pagination.page}
              totalPages={diseasesQuery.data.pagination.total_pages}
              onChange={setDiseasePage}
            />
          </div>
        )}
      </Card>
    </div>
  );
}
