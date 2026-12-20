import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  AlertOctagon,
  AlertTriangle,
  ArrowDown,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  FlaskConical,
  Globe,
  Info,
} from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Skeleton } from "@/components/ui/Skeleton";
import {
  formatDate,
  formatPharmQuantity,
  normalizePharmUnitText,
} from "@/lib/format";

interface IngredientsFdaTabProps {
  itemSeq: string;
}

function renderSummaryKor(raw: unknown): string | null {
  if (!raw) {
    return null;
  }
  if (typeof raw === "string") {
    return raw.trim() || null;
  }
  return JSON.stringify(raw, null, 2);
}

function jumpToAlternativesWithExcludedAdditive(code: string) {
  window.dispatchEvent(
    new CustomEvent("yak:filter-alternatives", {
      detail: { excludeAdditive: code },
    }),
  );
  document
    .getElementById("drug-alternatives-section")
    ?.scrollIntoView({ behavior: "smooth", block: "start" });
}

export function IngredientsFdaTab({ itemSeq }: IngredientsFdaTabProps) {
  const [toggled, setToggled] = useState<Record<string, boolean>>({});
  const [bulkMode, setBulkMode] = useState<"default" | "open" | "closed">(
    "default",
  );

  const ingrQuery = useQuery({
    queryKey: queryKeys.drugs.ingredients(itemSeq),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/ingredients", {
          params: { path: { item_seq: itemSeq } },
        }),
      ).data,
  });

  const monoQuery = useQuery({
    queryKey: queryKeys.drugs.monographs(itemSeq, false),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/monographs", {
          params: { path: { item_seq: itemSeq }, query: { summary_only: false } },
        }),
      ).data,
  });

  function isSecOpen(key: string, idx: number): boolean {
    if (key in toggled) {
      return toggled[key];
    }
    if (bulkMode === "open") {
      return true;
    }
    if (bulkMode === "closed") {
      return false;
    }
    return idx < 2;
  }

  return (
    <div className="space-y-5">
      {/* 1. 국내 주성분 · 주의 첨가제 레이더 · 원료약품 분량표 */}
      <Card>
        <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
          <FlaskConical className="h-4 w-4 text-brand-600" />
          주성분 · 첨가제 · 원료약품 분량표
        </h3>

        <div className="mt-4">
          {ingrQuery.isError ? (
            <ErrorBanner
              error={ingrQuery.error}
              onRetry={() => void ingrQuery.refetch()}
            />
          ) : ingrQuery.isPending ? (
            <Skeleton className="h-36 w-full rounded-xl" />
          ) : (
            ingrQuery.data && (
              <div className="space-y-5">
                {/* 공식 주성분 */}
                <div>
                  <p className="mb-2 text-xs font-bold text-slate-600">
                    공식 주성분 ({ingrQuery.data.main_ingrs.length}건)
                  </p>
                  {ingrQuery.data.main_ingrs.length > 0 ? (
                    <div className="overflow-x-auto rounded-xl border border-line">
                      <table className="w-full text-left text-xs">
                        <thead className="bg-slate-50 text-slate-500">
                          <tr>
                            <th className="px-3.5 py-2.5 font-semibold">성분명</th>
                            <th className="px-3.5 py-2.5 font-semibold">영문명</th>
                            <th className="px-3.5 py-2.5 font-semibold">원료코드</th>
                            <th className="px-3.5 py-2.5 font-semibold">함량</th>
                            <th className="px-3.5 py-2.5 font-semibold">비고</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {ingrQuery.data.main_ingrs.map((m) => (
                            <tr key={m.ingr_key} className="bg-white">
                              <td className="px-3.5 py-2.5 font-semibold text-slate-900">
                                {m.material_name ?? "-"}
                              </td>
                              <td className="px-3.5 py-2.5 text-slate-600">
                                {m.main_ingr_eng ?? "-"}
                              </td>
                              <td className="px-3.5 py-2.5 font-mono text-slate-500">
                                {m.material_code ?? "-"}
                              </td>
                              <td className="px-3.5 py-2.5 font-semibold text-brand-700">
                                {formatPharmQuantity(m.quantity, m.unit_name)}
                              </td>
                              <td className="px-3.5 py-2.5 text-slate-500">
                                {m.active_content_note ?? "-"}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  ) : (
                    <p className="text-xs text-slate-400">
                      공식 주성분 표 데이터가 없습니다.
                    </p>
                  )}
                </div>

                {/* 식약처 주요 주의 첨가제 레이더 */}
                {ingrQuery.data.caution_additives.length > 0 ? (
                  <div className="rounded-xl border border-amber-200/90 bg-amber-50/45 p-3.5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-1.5 text-xs font-bold text-amber-950 dark:text-amber-800">
                        <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600" />
                        <span>
                          알레르기 · 복약주의 첨가제 감지 (
                          {ingrQuery.data.caution_additives.length}종)
                        </span>
                      </div>
                      <span className="text-[11px] text-amber-800/80">
                        식약처 허가원문 첨가제 기재 범위 기준
                      </span>
                    </div>

                    <div className="mt-2.5 divide-y divide-amber-200/60 rounded-lg border border-amber-200/60 bg-white">
                      {ingrQuery.data.caution_additives.map((alert) => (
                        <div
                          key={alert.code}
                          className="flex flex-col gap-2 px-3 py-2.5 text-xs sm:flex-row sm:items-center sm:justify-between"
                        >
                          <div className="min-w-0 space-y-0.5">
                            <div className="flex flex-wrap items-center gap-1.5">
                              <Badge
                                variant={
                                  alert.severity === "high" ? "rose" : "amber"
                                }
                                emphasis={
                                  alert.severity === "high" ? "solid" : "soft"
                                }
                              >
                                {alert.label}
                              </Badge>
                              <span className="font-semibold text-slate-800">
                                {alert.matched_additives.join(", ")}
                              </span>
                            </div>
                            <p className="text-[11px] leading-relaxed text-slate-600">
                              {alert.clinical_note}
                            </p>
                          </div>

                          <button
                            type="button"
                            onClick={() =>
                              jumpToAlternativesWithExcludedAdditive(alert.code)
                            }
                            className="no-print inline-flex shrink-0 items-center gap-1 self-start rounded-lg border border-brand-200 bg-brand-50/70 px-2.5 py-1 text-[11px] font-bold text-brand-700 transition hover:bg-brand-100 sm:self-center"
                          >
                            <span>{alert.label} 미기재 대체약</span>
                            <ArrowDown className="h-3 w-3" />
                          </button>
                        </div>
                      ))}
                    </div>
                  </div>
                ) : ingrQuery.data.has_additive_data ? (
                  <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-slate-50 px-3.5 py-2.5 text-xs text-slate-600">
                    <span className="inline-flex items-center gap-1.5 font-medium">
                      <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
                      등재된 첨가제 {ingrQuery.data.additives.length}종 중 주요 주의 첨가제(유당·아스파탐·타르색소·보존제·아황산류 등)가 감지되지 않았습니다.
                    </span>
                    <span className="text-[11px] text-slate-400">
                      식약처 허가원문 첨가제 기재 기준
                    </span>
                  </div>
                ) : (
                  <div className="rounded-xl bg-slate-50 px-3.5 py-2.5 text-xs text-slate-500">
                    식약처 허가원문에 분리 등재된 첨가제 목록이 없습니다. (무첨가를 의미하지 않으므로 아래 원료약품 분량표 또는 첨부문서를 확인해 주세요.)
                  </div>
                )}

                {/* 전체 첨가제 칩 목록 (주의 첨가제는 amber 강조) */}
                {ingrQuery.data.additives.length > 0 && (
                  <div>
                    <p className="mb-2 text-xs font-bold text-slate-600">
                      첨가제 전체 ({ingrQuery.data.additives.length}종)
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {ingrQuery.data.additives.map((add, i) => {
                        const isCaution =
                          (add.caution_codes ?? []).length > 0;
                        return (
                          <Badge
                            key={`${add.raw_code ?? add.ingr_name}-${i}`}
                            variant={isCaution ? "amber" : "slate"}
                          >
                            {add.ingr_name ?? add.raw_code}
                          </Badge>
                        );
                      })}
                    </div>
                  </div>
                )}

                {/* 원료약품 분량표 */}
                {ingrQuery.data.materials.length > 0 && (
                  <details className="rounded-xl border border-line bg-slate-50/50 p-3.5">
                    <summary className="cursor-pointer text-xs font-bold text-slate-700">
                      원료약품 분량표 전체 보기 ({ingrQuery.data.materials.length}건)
                    </summary>
                    <div className="mt-3 overflow-x-auto rounded-lg border border-line bg-white">
                      <table className="w-full text-left text-xs">
                        <thead className="bg-slate-50 text-slate-500">
                          <tr>
                            <th className="px-3 py-2 font-semibold">성분명</th>
                            <th className="px-3 py-2 font-semibold">분량</th>
                            <th className="px-3 py-2 font-semibold">규격</th>
                            <th className="px-3 py-2 font-semibold">총량 기준</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {ingrQuery.data.materials.map((mat, i) => (
                            <tr key={`${mat.seq_no ?? i}-${mat.ingr_name ?? ""}`}>
                              <td className="px-3 py-2 font-medium text-slate-900">
                                {mat.ingr_name ?? "-"}
                              </td>
                              <td className="px-3 py-2 font-mono text-slate-700">
                                {formatPharmQuantity(mat.amount, mat.unit)}
                              </td>
                              <td className="px-3 py-2 text-slate-500">
                                {mat.standard ?? "-"}
                              </td>
                              <td className="px-3 py-2 text-slate-500">
                                {normalizePharmUnitText(mat.total_qty) || "-"}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </details>
                )}
              </div>
            )
          )}
        </div>
      </Card>

      {/* 2. 해외 FDA 19섹션 모노그래프 */}
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-4">
          <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Globe className="h-4 w-4 text-sky-600" />
            해외 FDA 임상 모노그래프 (openFDA · NLM)
          </h3>
          {monoQuery.data && monoQuery.data.items.length > 0 && (
            <button
              type="button"
              onClick={() => {
                setToggled({});
                setBulkMode((prev) => (prev === "open" ? "closed" : "open"));
              }}
              className="rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-600 hover:bg-slate-50"
            >
              {bulkMode === "open" ? "섹션 모두 접기" : "섹션 모두 펼치기"}
            </button>
          )}
        </div>

        <div className="mt-4">
          {monoQuery.isError ? (
            <ErrorBanner
              error={monoQuery.error}
              onRetry={() => void monoQuery.refetch()}
            />
          ) : monoQuery.isPending ? (
            <Skeleton className="h-44 w-full rounded-xl" />
          ) : !monoQuery.data || monoQuery.data.items.length === 0 ? (
            <EmptyState
              title="연동된 해외 FDA 모노그래프가 없습니다"
              description="국내 고유 복합제·생약 제제 등은 미국 FDA 단일 성분 라벨과 매핑되지 않을 수 있습니다."
            />
          ) : (
            <div className="space-y-6">
              {monoQuery.data.items.map((mono) => {
                const summaryText = renderSummaryKor(mono.summary_kor);
                return (
                  <div
                    key={mono.monograph_key}
                    className="space-y-4 rounded-2xl border border-line bg-slate-50/40 p-4"
                  >
                    {/* 메타 헤더 */}
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <p className="text-base font-extrabold text-slate-900">
                          {mono.canonical_name ?? mono.monograph_key}
                        </p>
                        <p className="mt-0.5 text-xs text-slate-500">
                          FDA Brand: {mono.fda_brand_name ?? "-"} · Generic:{" "}
                          {mono.fda_generic_name ?? "-"}
                        </p>
                      </div>
                      <div className="flex flex-wrap items-center gap-1.5">
                        {mono.unii && (
                          <Badge variant="sky" className="font-mono">
                            UNII {mono.unii}
                          </Badge>
                        )}
                        {mono.rxcui && (
                          <Badge variant="slate" className="font-mono">
                            RxCUI {mono.rxcui}
                          </Badge>
                        )}
                        {mono.fda_effective_date && (
                          <Badge variant="slate">
                            FDA 시행 {formatDate(mono.fda_effective_date)}
                          </Badge>
                        )}
                      </div>
                    </div>

                    {/* Boxed Warning (최상단 강조) */}
                    {mono.boxed_warning && (
                      <div className="fda-boxed-warning rounded-xl border-2 border-rose-300 bg-rose-50 p-4 text-xs leading-relaxed text-rose-950">
                        <p className="flex items-center gap-1.5 font-extrabold text-rose-700">
                          <AlertOctagon className="h-4 w-4" />
                          FDA BOXED WARNING (블랙박스 경고)
                        </p>
                        <p className="mt-2 whitespace-pre-line">
                          {mono.boxed_warning}
                        </p>
                      </div>
                    )}

                    {/* 국문 요약 (존재 시) */}
                    {summaryText && (
                      <div className="rounded-xl border border-brand-200 bg-brand-50/50 p-4 text-xs leading-relaxed text-slate-800">
                        <p className="font-bold text-brand-800">국문 임상 요약</p>
                        <p className="mt-1.5 whitespace-pre-line">{summaryText}</p>
                      </div>
                    )}

                    {/* 19섹션 아코디언 */}
                    <div className="divide-y divide-slate-100 rounded-xl border border-line bg-white">
                      {(mono.sections ?? []).map((sec, idx) => {
                        const secKey = `${mono.monograph_key}:${sec.key}`;
                        const opened = isSecOpen(secKey, idx);
                        return (
                          <div key={secKey}>
                            <button
                              type="button"
                              aria-expanded={opened}
                              onClick={() =>
                                setToggled((prev) => ({
                                  ...prev,
                                  [secKey]: !opened,
                                }))
                              }
                              className="flex w-full items-center justify-between gap-2 px-4 py-3 text-left transition hover:bg-slate-50"
                            >
                              <span className="text-xs font-bold text-slate-900 sm:text-sm">
                                {sec.label_kor}{" "}
                                <span className="font-normal text-slate-400">
                                  ({sec.label_eng})
                                </span>
                              </span>
                              {opened ? (
                                <ChevronUp className="h-4 w-4 shrink-0 text-slate-400" />
                              ) : (
                                <ChevronDown className="h-4 w-4 shrink-0 text-slate-400" />
                              )}
                            </button>
                            {opened && (
                              <div className="whitespace-pre-line border-t border-slate-100 bg-slate-50/40 px-4 py-3.5 text-xs leading-6 text-slate-700">
                                {sec.content}
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  </div>
                );
              })}

              {/* 필수 NLM / openFDA 법적 출처 고지 */}
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-[11px] leading-relaxed text-slate-500">
                <p className="flex items-center gap-1.5 font-bold text-slate-700">
                  <Info className="h-3.5 w-3.5" />
                  U.S. NLM &amp; openFDA 출처 및 면책 고지
                </p>
                <p className="mt-1.5">{monoQuery.data.attribution.nlm}</p>
                <p className="mt-1">{monoQuery.data.attribution.openfda}</p>
              </div>
            </div>
          )}
        </div>
      </Card>
    </div>
  );
}
