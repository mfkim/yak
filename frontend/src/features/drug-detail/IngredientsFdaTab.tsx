import { useState, type ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  AlertOctagon,
  ChevronDown,
  ChevronUp,
  FlaskConical,
  Globe,
  Info,
  Sparkles,
} from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Skeleton } from "@/components/ui/Skeleton";
import { formatDate } from "@/lib/format";

interface IngredientsFdaTabProps {
  itemSeq: string;
}

interface StructuredSummaryKor {
  ingrNameKor: string | null;
  drugClassKor: string | null;
  oneLineSummary: string | null;
  boxedWarningKor: string | null;
  indicationsKor: string[];
  dosageHighlightsKor: string | null;
  mechanismKor: string | null;
  contraindicationsWarningsKor: string[];
  adverseReactionsKor: string | null;
  interactionsPopulationsKor: string | null;
}

function readStr(obj: Record<string, unknown>, key: string): string | null {
  const val = obj[key];
  if (typeof val === "string") {
    const trimmed = val.trim();
    return trimmed.length > 0 ? trimmed : null;
  }
  return null;
}

function readStrList(obj: Record<string, unknown>, key: string): string[] {
  const val = obj[key];
  if (Array.isArray(val)) {
    const cleaned = val
      .filter((x): x is string => typeof x === "string")
      .map((x) => x.trim())
      .filter(Boolean);
    return Array.from(new Set(cleaned));
  }
  if (typeof val === "string" && val.trim()) {
    return [val.trim()];
  }
  return [];
}

function parseSummaryKor(raw: unknown): {
  structured: StructuredSummaryKor | null;
  plainText: string | null;
} {
  if (!raw) {
    return { structured: null, plainText: null };
  }
  if (typeof raw === "string") {
    const trimmed = raw.trim();
    return { structured: null, plainText: trimmed || null };
  }
  if (typeof raw === "object" && !Array.isArray(raw)) {
    const rec = raw as Record<string, unknown>;
    const structured: StructuredSummaryKor = {
      ingrNameKor: readStr(rec, "ingr_name_kor"),
      drugClassKor: readStr(rec, "drug_class_kor"),
      oneLineSummary: readStr(rec, "one_line_summary"),
      boxedWarningKor: readStr(rec, "boxed_warning_kor"),
      indicationsKor: readStrList(rec, "indications_kor"),
      dosageHighlightsKor: readStr(rec, "dosage_highlights_kor"),
      mechanismKor: readStr(rec, "mechanism_kor"),
      contraindicationsWarningsKor: readStrList(
        rec,
        "contraindications_warnings_kor",
      ),
      adverseReactionsKor: readStr(rec, "adverse_reactions_kor"),
      interactionsPopulationsKor: readStr(rec, "interactions_populations_kor"),
    };
    const hasContent = Boolean(
      structured.oneLineSummary ||
        structured.indicationsKor.length > 0 ||
        structured.dosageHighlightsKor ||
        structured.mechanismKor,
    );
    if (hasContent) {
      return { structured, plainText: null };
    }
    const fallbackText =
      readStr(rec, "summary") ?? readStr(rec, "text") ?? readStr(rec, "content");
    return { structured: null, plainText: fallbackText };
  }
  return { structured: null, plainText: null };
}

function renderSummaryKorCard(
  rawSummary: unknown,
  modelName?: string | null,
): ReactNode {
  const { structured, plainText } = parseSummaryKor(rawSummary);
  if (!structured && !plainText) {
    return null;
  }

  if (plainText && !structured) {
    return (
      <div className="rounded-xl border border-brand-200 bg-brand-50/50 p-4 text-xs leading-relaxed text-slate-800">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="inline-flex items-center gap-1.5 font-bold text-brand-800">
            <Sparkles className="h-3.5 w-3.5 text-brand-600" />
            FDA 라벨 국문 임상 요약
          </p>
          {modelName && <Badge variant="blue">{modelName}</Badge>}
        </div>
        <p className="mt-1.5 whitespace-pre-line">{plainText}</p>
      </div>
    );
  }

  if (!structured) {
    return null;
  }

  return (
    <div className="space-y-3.5 rounded-xl border border-brand-200 bg-brand-50/40 p-4 text-xs leading-relaxed text-slate-800">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1.5 text-sm font-extrabold text-brand-800">
            <Sparkles className="h-4 w-4 text-brand-600" />
            FDA 라벨 국문 핵심 요약
            {structured.ingrNameKor ? ` · ${structured.ingrNameKor}` : ""}
          </span>
          {structured.drugClassKor && (
            <Badge variant="blue">{structured.drugClassKor}</Badge>
          )}
        </div>
        {modelName && (
          <Badge variant="slate" className="font-mono text-[11px]">
            AI 요약 ({modelName})
          </Badge>
        )}
      </div>

      {structured.boxedWarningKor && (
        <div className="rounded-lg border border-rose-300 bg-rose-50/90 px-3.5 py-2.5 text-rose-950">
          <p className="flex items-center gap-1.5 font-bold text-rose-700">
            <AlertOctagon className="h-3.5 w-3.5 shrink-0" />
            블랙박스 핵심 경고 (국문 요약)
          </p>
          <p className="mt-1 whitespace-pre-line">{structured.boxedWarningKor}</p>
        </div>
      )}

      {structured.oneLineSummary && (
        <p className="rounded-lg bg-white/85 px-3.5 py-2.5 font-semibold text-slate-900">
          {structured.oneLineSummary}
        </p>
      )}

      <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
        {structured.indicationsKor.length > 0 && (
          <div className="rounded-lg border border-brand-100 bg-white/90 p-3">
            <p className="font-bold text-brand-800">주요 승인 적응증</p>
            <ul className="mt-1.5 list-disc space-y-1 pl-4 text-slate-700">
              {structured.indicationsKor.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
        )}

        {structured.contraindicationsWarningsKor.length > 0 && (
          <div className="rounded-lg border border-amber-200/80 bg-white/90 p-3">
            <p className="font-bold text-amber-800">금기 및 핵심 주의사항</p>
            <ul className="mt-1.5 list-disc space-y-1 pl-4 text-slate-700">
              {structured.contraindicationsWarningsKor.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
        )}

        {structured.dosageHighlightsKor && (
          <div className="rounded-lg border border-slate-200/80 bg-white/90 p-3">
            <p className="font-bold text-slate-800">용법 · 용량 핵심</p>
            <p className="mt-1 text-slate-700">{structured.dosageHighlightsKor}</p>
          </div>
        )}

        {structured.mechanismKor && (
          <div className="rounded-lg border border-slate-200/80 bg-white/90 p-3">
            <p className="font-bold text-slate-800">작용기전 · 약동학</p>
            <p className="mt-1 text-slate-700">{structured.mechanismKor}</p>
          </div>
        )}

        {structured.adverseReactionsKor && (
          <div className="rounded-lg border border-slate-200/80 bg-white/90 p-3">
            <p className="font-bold text-slate-800">주요 이상반응</p>
            <p className="mt-1 text-slate-700">{structured.adverseReactionsKor}</p>
          </div>
        )}

        {structured.interactionsPopulationsKor && (
          <div className="rounded-lg border border-slate-200/80 bg-white/90 p-3">
            <p className="font-bold text-slate-800">상호작용 · 특수환자군</p>
            <p className="mt-1 text-slate-700">
              {structured.interactionsPopulationsKor}
            </p>
          </div>
        )}
      </div>

      <p className="text-[11px] text-slate-500">
        ※ 본 국문 요약은 미국 FDA 영문 라벨 원문을 바탕으로 AI가 구조화한 참고 자료이며, 실제 처방·복약 지도 시 국내 식약처 허가사항과 하단 FDA 영문 원문을 반드시 확인하시기 바랍니다.
      </p>
    </div>
  );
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
      {/* 1. 국내 주성분 · 첨가제 · 원료약품 분량표 */}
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
                                {[m.quantity, m.unit_name].filter(Boolean).join(" ") ||
                                  "-"}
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

                {/* 첨가제 칩 목록 */}
                {ingrQuery.data.additives.length > 0 && (
                  <div>
                    <p className="mb-2 text-xs font-bold text-slate-600">
                      첨가제 ({ingrQuery.data.additives.length}종)
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {ingrQuery.data.additives.map((add, i) => (
                        <Badge
                          key={`${add.raw_code ?? add.ingr_name}-${i}`}
                          variant="slate"
                        >
                          {add.ingr_name ?? add.raw_code}
                        </Badge>
                      ))}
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
                                {[mat.amount, mat.unit].filter(Boolean).join(" ") || "-"}
                              </td>
                              <td className="px-3 py-2 text-slate-500">
                                {mat.standard ?? "-"}
                              </td>
                              <td className="px-3 py-2 text-slate-500">
                                {mat.total_qty ?? "-"}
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
                const summaryNode = renderSummaryKorCard(
                  mono.summary_kor,
                  mono.summary_model_name,
                );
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
                    {summaryNode}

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
                              <div className="border-t border-slate-100 bg-slate-50/40 px-4 py-3.5 text-xs leading-6 text-slate-700 whitespace-pre-line">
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
