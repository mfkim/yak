import { useQuery } from "@tanstack/react-query";
import { BarChart3 } from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { Card } from "@/components/ui/Card";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Skeleton } from "@/components/ui/Skeleton";
import {
  formatProductionAmount,
  formatProductionThousand,
  formatSignedPercent,
} from "@/lib/format";

interface ProductionTabProps {
  itemSeq: string;
}

export function ProductionTab({ itemSeq }: ProductionTabProps) {
  const productionQuery = useQuery({
    queryKey: queryKeys.drugs.production(itemSeq),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/production", {
          params: { path: { item_seq: itemSeq } },
        }),
      ).data,
  });

  const prodData = productionQuery.data;
  const prodItems = prodData?.items ?? [];
  const maxProdAmount = prodItems.reduce(
    (max, item) => Math.max(max, item.prod_amount_thousand),
    0,
  );

  return (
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
                      maxProdAmount > 0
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
                              {formatProductionAmount(item.prod_amount_thousand)}
                            </span>
                          </div>
                        </td>
                        <td className="whitespace-nowrap px-3.5 py-2.5 text-right font-mono text-slate-600">
                          {formatProductionThousand(item.prod_amount_thousand)}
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
  );
}
