import { useQuery } from "@tanstack/react-query";
import {
  AlertOctagon,
  BarChart3,
  CheckCircle2,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import type { DrugDetail } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Skeleton } from "@/components/ui/Skeleton";
import {
  formatDate,
  formatPrice,
  formatProductionAmount,
  formatProductionThousand,
  formatSignedPercent,
} from "@/lib/format";

interface SpecialRecallTabProps {
  detail: DrugDetail;
}

export function SpecialRecallTab({ detail }: SpecialRecallTabProps) {
  const f = detail.special_flags;

  const recallsQuery = useQuery({
    queryKey: queryKeys.drugs.recalls(detail.item_seq),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/recalls", {
          params: { path: { item_seq: detail.item_seq } },
        }),
      ).data,
  });

  const productionQuery = useQuery({
    queryKey: queryKeys.drugs.production(detail.item_seq),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/production", {
          params: { path: { item_seq: detail.item_seq } },
        }),
      ).data,
  });

  const rows: ReadonlyArray<{
    label: string;
    active: boolean;
    value: string;
    tone: "emerald" | "amber" | "rose" | "violet" | "blue";
  }> = [
    {
      label: "생물학적동등성(생동성)",
      active: f.is_bioeq,
      value: f.is_bioeq
        ? `인정${f.bioeq_notice_date ? ` (고시 ${formatDate(f.bioeq_notice_date)})` : ""}`
        : "해당 없음",
      tone: "emerald",
    },
    {
      label: "대조약 지정",
      active: f.is_comp_drug,
      value: f.is_comp_drug
        ? `${f.comp_drug_type ?? "대조약"}${f.comp_notice_date ? ` (${formatDate(f.comp_notice_date)})` : ""}`
        : "해당 없음",
      tone: "violet",
    },
    {
      label: "대체조제 가능 구분",
      active: Boolean(f.subst_possible_type),
      value: f.subst_possible_type ?? "해당 없음",
      tone: "blue",
    },
    {
      label: "RMP(위해성관리계획)",
      active: f.is_rmp_target,
      value: f.is_rmp_target ? "RMP 대상 의약품" : "해당 없음",
      tone: "amber",
    },
    {
      label: "안전상비의약품",
      active: f.is_safety_otc,
      value: f.is_safety_otc ? "편의점 판매 가능 지정" : "해당 없음",
      tone: "emerald",
    },
    {
      label: "특수의약품 지정",
      active: f.is_special_drug,
      value: f.is_special_drug ? "지정 품목" : "해당 없음",
      tone: "blue",
    },
    {
      label: "희귀의약품",
      active: f.is_rare_drug,
      value: f.is_rare_drug ? "희귀의약품 지정" : "해당 없음",
      tone: "amber",
    },
    {
      label: "마약류 · 향정신성",
      active: f.is_narcotic,
      value: f.is_narcotic ? (f.narcotic_kind ?? "마약류 지정") : "해당 없음",
      tone: "rose",
    },
    {
      label: "신약 지정",
      active: f.is_new_drug,
      value: f.is_new_drug ? (f.new_drug_class ?? "신약") : "해당 없음",
      tone: "violet",
    },
    {
      label: "퇴장방지의약품",
      active: Boolean(f.low_price_ess_type),
      value: f.low_price_ess_type
        ? `${f.low_price_ess_type}${f.low_price_ess_add_price ? ` (가산 ${formatPrice(f.low_price_ess_add_price)})` : ""}`
        : "해당 없음",
      tone: "blue",
    },
    {
      label: "수입 의약품 여부",
      active: f.is_imported,
      value: f.is_imported ? "수입 품목" : "국내 제조",
      tone: "blue",
    },
    {
      label: "재심사 대상",
      active: Boolean(f.reexam_target),
      value: f.reexam_target
        ? `${f.reexam_target}${f.reexam_period ? ` (${f.reexam_period})` : ""}`
        : "해당 없음",
      tone: "amber",
    },
    {
      label: "의약품 자료보호기간",
      active: Boolean(f.data_protect_start_date || f.data_protect_end_date),
      value:
        f.data_protect_start_date || f.data_protect_end_date
          ? `${formatDate(f.data_protect_start_date)} ~ ${formatDate(f.data_protect_end_date)}`
          : "해당 없음",
      tone: "amber",
    },
  ];

  const prodData = productionQuery.data;
  const prodItems = prodData?.items ?? [];
  const maxProdAmount = prodItems.reduce(
    (max, item) => Math.max(max, item.prod_amount_thousand),
    0,
  );

  return (
    <div className="space-y-5">
      {/* 1. 특수의약품 지정 현황 + RMP 요약 */}
      <Card>
        <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
          <CheckCircle2 className="h-4 w-4 text-brand-600" />
          특수의약품 · 허가 지정 정보
        </h3>
        <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {rows.map((r) => (
            <div
              key={r.label}
              className="flex flex-col justify-between rounded-xl border border-line bg-slate-50/60 p-3.5"
            >
              <span className="text-xs font-medium text-slate-500">
                {r.label}
              </span>
              <div className="mt-2">
                {r.active ? (
                  <Badge variant={r.tone}>{r.value}</Badge>
                ) : (
                  <span className="text-xs font-medium text-slate-400">
                    {r.value}
                  </span>
                )}
              </div>
            </div>
          ))}
        </div>

        {f.is_rmp_target && f.rmp_summary && (
          <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50/70 p-4 text-xs">
            <p className="flex items-center gap-1.5 font-bold text-amber-900">
              <ShieldAlert className="h-4 w-4 shrink-0 text-amber-600" />
              RMP (위해성관리계획) 요약
            </p>
            <p className="mt-1.5 whitespace-pre-line leading-relaxed text-amber-900/90">
              {f.rmp_summary}
            </p>
          </div>
        )}
      </Card>

      {/* 2. 연도별 완제의약품 생산실적 */}
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <BarChart3 className="h-4 w-4 text-brand-600" />
            연도별 완제의약품 생산실적
          </h3>
          <span className="text-xs text-slate-400">
            출처: 식약처 의약품안전나라 (단위: 천원)
          </span>
        </div>

        <div className="mt-4">
          {productionQuery.isError ? (
            <ErrorBanner
              error={productionQuery.error}
              onRetry={() => void productionQuery.refetch()}
            />
          ) : productionQuery.isPending ? (
            <Skeleton className="h-32 w-full rounded-xl" />
          ) : !prodData || prodItems.length === 0 ? (
            <div className="rounded-xl border border-line bg-slate-50/60 px-4 py-3.5 text-xs text-slate-500">
              의약품안전나라에 공개된 최근 생산실적 데이터가 없습니다. (수입
              의약품·신규 허가 품목 등은 미집계될 수 있습니다.)
            </div>
          ) : (
            <div className="space-y-4">
              <dl className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div className="rounded-xl border border-line bg-slate-50/70 p-3.5">
                  <dt className="text-xs font-medium text-slate-500">
                    최근 생산실적 ({prodData.latest_prod_year}년)
                  </dt>
                  <dd className="mt-1 text-base font-extrabold text-brand-700">
                    {formatProductionAmount(prodData.latest_prod_amount)}
                  </dd>
                  <dd className="mt-0.5 font-mono text-[11px] text-slate-400">
                    {formatProductionThousand(prodData.latest_prod_amount)}
                  </dd>
                </div>
                <div className="rounded-xl border border-line bg-slate-50/70 p-3.5">
                  <dt className="text-xs font-medium text-slate-500">
                    최근 3개년 평균
                  </dt>
                  <dd className="mt-1 text-base font-extrabold text-slate-900">
                    {formatProductionAmount(prodData.avg_3y_prod_amount)}
                  </dd>
                  <dd className="mt-0.5 font-mono text-[11px] text-slate-400">
                    {formatProductionThousand(prodData.avg_3y_prod_amount)}
                  </dd>
                </div>
                <div className="rounded-xl border border-line bg-slate-50/70 p-3.5">
                  <dt className="text-xs font-medium text-slate-500">
                    집계 연도
                  </dt>
                  <dd className="mt-1 text-base font-extrabold text-slate-900">
                    {prodData.total}개년
                  </dd>
                  <dd className="mt-0.5 font-mono text-[11px] text-slate-400">
                    {prodItems[prodItems.length - 1]?.prod_year} ~{" "}
                    {prodItems[0]?.prod_year}
                  </dd>
                </div>
              </dl>

              <div className="overflow-x-auto rounded-xl border border-line">
                <table className="w-full border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-line bg-slate-50 text-left text-slate-500">
                      <th className="px-3.5 py-2.5 font-semibold">연도</th>
                      <th className="px-3.5 py-2.5 font-semibold">
                        생산 규모 추이
                      </th>
                      <th className="px-3.5 py-2.5 text-right font-semibold">
                        생산실적 (천원)
                      </th>
                      <th className="px-3.5 py-2.5 text-right font-semibold">
                        전년 대비
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {prodItems.map((item) => {
                      const ratio =
                        maxProdAmount && maxProdAmount > 0
                          ? Math.max(
                              4,
                              Math.round(
                                (item.prod_amount_thousand / maxProdAmount) *
                                  100,
                              ),
                            )
                          : 0;
                      const yoyTone =
                        item.yoy_change_pct === null ||
                        item.yoy_change_pct === undefined
                          ? "text-slate-400"
                          : item.yoy_change_pct > 0
                            ? "text-emerald-700 font-semibold"
                            : item.yoy_change_pct < 0
                              ? "text-rose-600 font-semibold"
                              : "text-slate-500";
                      return (
                        <tr key={item.prod_year}>
                          <td className="whitespace-nowrap px-3.5 py-2.5 font-mono font-bold text-slate-800">
                            {item.prod_year}년
                          </td>
                          <td className="w-1/2 min-w-40 px-3.5 py-2.5">
                            <div className="flex items-center gap-2.5">
                              <div className="h-2.5 flex-1 overflow-hidden rounded-full bg-slate-100">
                                <div
                                  className="h-full rounded-full bg-brand-500"
                                  style={{ width: `${ratio}%` }}
                                />
                              </div>
                              <span className="w-20 shrink-0 text-right font-semibold text-slate-700">
                                {formatProductionAmount(
                                  item.prod_amount_thousand,
                                )}
                              </span>
                            </div>
                          </td>
                          <td className="whitespace-nowrap px-3.5 py-2.5 text-right font-mono text-slate-600">
                            {formatProductionThousand(
                              item.prod_amount_thousand,
                            )}
                          </td>
                          <td
                            className={`whitespace-nowrap px-3.5 py-2.5 text-right font-mono ${yoyTone}`}
                          >
                            {formatSignedPercent(item.yoy_change_pct)}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      </Card>

      {/* 3. 위해의약품 회수·판매중지 이력 */}
      <Card>
        <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
          <AlertOctagon className="h-4 w-4 text-rose-600" />
          위해의약품 회수 · 판매중지 이력
        </h3>

        <div className="mt-4">
          {recallsQuery.isError ? (
            <ErrorBanner
              error={recallsQuery.error}
              onRetry={() => void recallsQuery.refetch()}
            />
          ) : recallsQuery.isPending ? (
            <Skeleton className="h-28 w-full rounded-xl" />
          ) : !recallsQuery.data || recallsQuery.data.items.length === 0 ? (
            <div className="flex items-center gap-2.5 rounded-xl bg-emerald-50/70 px-4 py-3.5 text-sm font-medium text-emerald-800">
              <ShieldCheck className="h-5 w-5 text-emerald-600" />
              등록된 회수·판매중지 이력이 없습니다.
            </div>
          ) : (
            <div className="space-y-3">
              {recallsQuery.data.items.map((rec) => (
                <div
                  key={rec.recall_key}
                  className="rounded-xl border border-rose-200 bg-rose-50/40 p-4 text-xs"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <Badge variant={rec.is_active ? "rose" : "slate"}>
                        {rec.is_active ? "진행 중(활성)" : "공개 종료"}
                      </Badge>
                      <span className="font-bold text-slate-900">
                        {rec.recall_reason ?? "회수·판매중지"}
                      </span>
                    </div>
                    <span className="font-mono text-slate-500">
                      명령일 {formatDate(rec.command_date)}
                      {rec.open_end_date
                        ? ` ~ ${formatDate(rec.open_end_date)}`
                        : ""}
                    </span>
                  </div>
                  <dl className="mt-2.5 grid grid-cols-1 gap-2 sm:grid-cols-3">
                    <div>
                      <dt className="text-slate-400">제조번호(Lot)</dt>
                      <dd className="mt-0.5 break-all font-mono text-slate-800">
                        {rec.lot_no ?? "-"}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-slate-400">사용기한</dt>
                      <dd className="mt-0.5 text-slate-800">
                        {rec.shelf_life_raw ?? "-"}
                      </dd>
                    </div>
                    <div>
                      <dt className="text-slate-400">포장단위</dt>
                      <dd className="mt-0.5 text-slate-800">
                        {rec.package_unit ?? "-"}
                      </dd>
                    </div>
                  </dl>
                  {rec.remark && (
                    <p className="mt-2 text-slate-600">비고: {rec.remark}</p>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </Card>
    </div>
  );
}
