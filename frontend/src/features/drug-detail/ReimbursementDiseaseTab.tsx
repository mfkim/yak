import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Barcode, Package, Search, Stethoscope } from "lucide-react";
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

export function ReimbursementDiseaseTab({
  itemSeq,
}: ReimbursementDiseaseTabProps) {
  const [selectedEdi, setSelectedEdi] = useState("");
  const [diseaseQ, setDiseaseQ] = useState("");
  const [diseasePage, setDiseasePage] = useState(1);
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

      {/* 3. KCD-8 연관 상병코드 (결과 내 재검색 + 페이징) */}
      <Card>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Stethoscope className="h-4 w-4 text-brand-600" />
            KCD-8 연관 상병코드
            {diseasesQuery.data && (
              <Badge variant="blue">
                {formatNumber(diseasesQuery.data.pagination.total)}건
              </Badge>
            )}
          </h3>

          <div className="relative w-full sm:w-64">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <ImeInput
              type="search"
              value={diseaseQ}
              onValueChange={(value) => {
                setDiseaseQ(value);
                setDiseasePage(1);
              }}
              placeholder="상병코드(E11)·상병명 재검색"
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
                {diseasesQuery.data?.data.map((d) => (
                  <article
                    key={`mobile-${d.disease_code}`}
                    className="rounded-xl border border-line bg-surface-card p-3.5"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <Link
                        to={`/diseases?code=${encodeURIComponent(d.disease_code)}`}
                        className="font-mono text-sm font-bold text-brand-700 hover:underline"
                      >
                        {d.disease_code}
                      </Link>
                      {d.match_score !== null &&
                        d.match_score !== undefined && (
                          <Badge variant="sky">{d.match_score}점</Badge>
                        )}
                    </div>
                    <p className="mt-2 break-words text-sm font-semibold leading-relaxed text-slate-900">
                      {d.disease_kor_name ?? "-"}
                    </p>
                    <p className="mt-1 break-words text-xs leading-relaxed text-slate-500">
                      {d.disease_eng_name ?? "-"}
                    </p>
                    {d.matched_term && (
                      <p className="mt-2 border-t border-line pt-2 text-xs leading-relaxed text-slate-600">
                        <span className="font-medium text-slate-500">
                          매칭어
                        </span>
                        {" · "}
                        {d.matched_term}
                      </p>
                    )}
                  </article>
                ))}
              </div>
              <div className="hidden overflow-x-auto rounded-xl border border-line md:block">
              <table className="min-w-[720px] w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-500">
                  <tr>
                    <th className="px-3.5 py-2.5 font-semibold">상병코드</th>
                    <th className="px-3.5 py-2.5 font-semibold">한글 상병명</th>
                    <th className="px-3.5 py-2.5 font-semibold">영문 상병명</th>
                    <th className="px-3.5 py-2.5 font-semibold">매칭어</th>
                    <th className="px-3.5 py-2.5 font-semibold text-right">연관도</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {diseasesQuery.data?.data.map((d) => (
                    <tr key={d.disease_code} className="hover:bg-slate-50/70">
                      <td className="px-3.5 py-2.5">
                        <Link
                          to={`/diseases?code=${encodeURIComponent(d.disease_code)}`}
                          className="font-mono font-bold text-brand-700 hover:underline"
                        >
                          {d.disease_code}
                        </Link>
                      </td>
                      <td className="px-3.5 py-2.5 font-semibold text-slate-900">
                        {d.disease_kor_name ?? "-"}
                      </td>
                      <td className="px-3.5 py-2.5 text-slate-500">
                        {d.disease_eng_name ?? "-"}
                      </td>
                      <td className="px-3.5 py-2.5 text-slate-600">
                        {d.matched_term ?? "-"}
                      </td>
                      <td className="px-3.5 py-2.5 text-right">
                        {d.match_score !== null && d.match_score !== undefined ? (
                          <Badge variant="sky">{d.match_score}점</Badge>
                        ) : (
                          "-"
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              </div>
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
