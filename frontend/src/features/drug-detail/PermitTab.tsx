import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, ChevronDown, ChevronUp } from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import type { DrugDetail } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Skeleton } from "@/components/ui/Skeleton";
import { cn } from "@/lib/cn";

type DocFilter = "ALL" | "EE" | "UD" | "NB" | "PN";

const DOC_LABELS: Record<DocFilter, string> = {
  ALL: "전체",
  EE: "효능·효과",
  UD: "용법·용량",
  NB: "사용상의 주의사항",
  PN: "전문가 정보",
};

interface PermitTabProps {
  detail: DrugDetail;
}

export function PermitTab({ detail }: PermitTabProps) {
  const itemSeq = detail.item_seq;
  const [docType, setDocType] = useState<DocFilter>("ALL");
  const [organOnly, setOrganOnly] = useState(false);
  const [bulkMode, setBulkMode] = useState<"default" | "open" | "closed">(
    "default",
  );
  const [toggled, setToggled] = useState<Record<string, boolean>>({});

  const sectionsQuery = useQuery({
    queryKey: queryKeys.drugs.sections(
      itemSeq,
      docType === "ALL" ? undefined : docType,
      organOnly,
    ),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/sections", {
          params: {
            path: { item_seq: itemSeq },
            query: {
              doc_type: docType === "ALL" ? undefined : docType,
              organ_only: organOnly,
            },
          },
        }),
      ).data,
  });

  const organQuery = useQuery({
    queryKey: queryKeys.drugs.organDosing(itemSeq),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/organ-dosing", {
          params: { path: { item_seq: itemSeq } },
        }),
      ).data,
  });

  function isOpen(key: string, idx: number): boolean {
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

  const counts = sectionsQuery.data?.counts_by_doc_type ?? {};
  const items = sectionsQuery.data?.items ?? [];
  const fdaPopulations = organQuery.data?.fda_specific_populations ?? [];

  return (
    <div className="space-y-5">
      {/* 신장애 · 간장애 발췌 요약 */}
      {organQuery.data &&
        (organQuery.data.items.length > 0 || fdaPopulations.length > 0) && (
          <Card className="border-amber-200/80 bg-amber-50/40">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="flex items-center gap-2 text-sm font-bold text-amber-950">
                <AlertTriangle className="h-4 w-4 text-amber-600" />
                신장애 · 간장애 투여 주의 발췌
              </h3>
              <div className="flex items-center gap-1.5">
                {organQuery.data.has_renal_info && (
                  <Badge variant="amber">신장애 언급</Badge>
                )}
                {organQuery.data.has_hepatic_info && (
                  <Badge variant="amber">간장애 언급</Badge>
                )}
              </div>
            </div>

            {organQuery.data.items.length > 0 && (
              <div className="mt-3 space-y-2.5">
                {organQuery.data.items.map((item, idx) => (
                  <div
                    key={`${item.doc_type}-${item.section_seq ?? idx}`}
                    className="rounded-xl border border-amber-200/60 bg-white p-3.5 text-xs leading-relaxed text-slate-700"
                  >
                    <p className="font-bold text-slate-900">
                      [{item.doc_type}] {item.section_title ?? "주의사항"}
                    </p>
                    {item.renal_snippet && (
                      <p className="mt-1.5 whitespace-pre-line">
                        <span className="mr-1.5 font-bold text-amber-800">
                          [신장애]
                        </span>
                        {item.renal_snippet}
                      </p>
                    )}
                    {item.hepatic_snippet && (
                      <p className="mt-1.5 whitespace-pre-line">
                        <span className="mr-1.5 font-bold text-amber-800">
                          [간장애]
                        </span>
                        {item.hepatic_snippet}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}

            {fdaPopulations.length > 0 && (
              <details className="mt-3 rounded-xl border border-slate-200 bg-white p-3 text-xs">
                <summary className="cursor-pointer font-semibold text-brand-700">
                  FDA 특수 환자군 투여 참고 ({fdaPopulations.length}건)
                </summary>
                <div className="mt-2.5 space-y-2 border-t border-slate-100 pt-2.5 text-slate-600">
                  {fdaPopulations.map((ref) => (
                    <div key={ref.monograph_key}>
                      <p className="font-bold text-slate-800">
                        {ref.canonical_name ?? ref.monograph_key}
                      </p>
                      <p className="mt-1 whitespace-pre-line leading-relaxed">
                        {ref.use_in_specific_populations}
                      </p>
                    </div>
                  ))}
                </div>
              </details>
            )}
          </Card>
        )}

      {/* 허가 문단 필터 + 전체 펼치기/접기 */}
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
          <div className="flex flex-wrap items-center gap-1.5">
            {(["ALL", "EE", "UD", "NB", "PN"] as const).map((key) => {
              const count =
                key === "ALL"
                  ? Object.values(counts).reduce((a, b) => a + b, 0)
                  : (counts[key] ?? 0);
              if (key !== "ALL" && count === 0) {
                return null;
              }
              const active = docType === key;
              return (
                <button
                  key={key}
                  type="button"
                  onClick={() => {
                    setDocType(key);
                    setToggled({});
                    setBulkMode("default");
                  }}
                  className={cn(
                    "rounded-full border px-3 py-1 text-xs font-semibold transition",
                    active
                      ? "border-brand-600 bg-brand-600 text-white"
                      : "border-slate-200 bg-slate-50 text-slate-600 hover:border-brand-200 hover:bg-brand-50/50",
                  )}
                >
                  {DOC_LABELS[key]} ({count})
                </button>
              );
            })}
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              aria-pressed={organOnly}
              onClick={() => setOrganOnly((p) => !p)}
              className={cn(
                "rounded-lg border px-2.5 py-1 text-xs font-medium transition",
                organOnly
                  ? "border-amber-400 bg-amber-50 text-amber-800"
                  : "border-slate-200 text-slate-600 hover:bg-slate-50",
              )}
            >
              신·간장애 문단만
            </button>
            <button
              type="button"
              onClick={() => {
                setToggled({});
                setBulkMode((prev) => (prev === "open" ? "closed" : "open"));
              }}
              className="rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-600 transition hover:bg-slate-50"
            >
              {bulkMode === "open" ? "모두 접기" : "모두 펼치기"}
            </button>
          </div>
        </div>

        <div className="mt-4">
          {sectionsQuery.isError ? (
            <ErrorBanner
              error={sectionsQuery.error}
              onRetry={() => void sectionsQuery.refetch()}
            />
          ) : sectionsQuery.isPending ? (
            <div className="space-y-3">
              {Array.from({ length: 4 }).map((_, i) => (
                <Skeleton key={i} className="h-14 w-full rounded-xl" />
              ))}
            </div>
          ) : items.length === 0 ? (
            <EmptyState
              title="해당 조건의 허가 원문 문단이 없습니다"
              description="필터를 해제하고 전체 문단을 확인해 보세요."
            />
          ) : (
            <div className="divide-y divide-slate-100 rounded-xl border border-line">
              {items.map((sec, idx) => {
                const key = `${sec.doc_type}-${sec.section_seq ?? idx}`;
                const opened = isOpen(key, idx);
                return (
                  <div key={key}>
                    <button
                      type="button"
                      aria-expanded={opened}
                      onClick={() =>
                        setToggled((prev) => ({ ...prev, [key]: !opened }))
                      }
                      className="flex w-full items-center justify-between gap-3 px-4 py-3.5 text-left transition hover:bg-slate-50/80"
                    >
                      <div className="flex flex-wrap items-center gap-2 min-w-0">
                        <Badge
                          variant={
                            sec.doc_type === "EE"
                              ? "blue"
                              : sec.doc_type === "UD"
                                ? "emerald"
                                : sec.doc_type === "NB"
                                  ? "amber"
                                  : "violet"
                          }
                        >
                          {DOC_LABELS[sec.doc_type as DocFilter] ?? sec.doc_type}
                        </Badge>
                        <span className="text-sm font-bold text-slate-900">
                          {sec.section_title ?? "상세 내용"}
                        </span>
                        {sec.has_renal_info && (
                          <Badge variant="amber">신장애</Badge>
                        )}
                        {sec.has_hepatic_info && (
                          <Badge variant="amber">간장애</Badge>
                        )}
                      </div>
                      {opened ? (
                        <ChevronUp className="h-4 w-4 shrink-0 text-slate-400" />
                      ) : (
                        <ChevronDown className="h-4 w-4 shrink-0 text-slate-400" />
                      )}
                    </button>

                    {opened && (
                      <div className="border-t border-slate-100 bg-slate-50/40 px-4 py-4 text-sm leading-7 text-slate-700 whitespace-pre-line">
                        {sec.content ?? "본문 없음"}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* 성상·저장방법·유효기간·포장단위 메타 */}
        <dl className="mt-5 grid grid-cols-1 gap-4 rounded-xl bg-slate-50 p-4 text-xs sm:grid-cols-2">
          <div>
            <dt className="font-semibold text-slate-500">성상</dt>
            <dd className="mt-1 leading-relaxed text-slate-800">
              {detail.appearance ?? "-"}
            </dd>
          </div>
          <div>
            <dt className="font-semibold text-slate-500">저장방법 · 유효기간</dt>
            <dd className="mt-1 leading-relaxed text-slate-800">
              {[detail.storage_method, detail.validity_period]
                .filter(Boolean)
                .join(" / ") || "-"}
            </dd>
          </div>
          <div>
            <dt className="font-semibold text-slate-500">포장단위</dt>
            <dd className="mt-1 leading-relaxed text-slate-800">
              {detail.package_unit ?? "-"}
            </dd>
          </div>
          <div>
            <dt className="font-semibold text-slate-500">총량 · 품목구분</dt>
            <dd className="mt-1 leading-relaxed text-slate-800">
              {[detail.total_content, detail.product_category, detail.permit_kind_name]
                .filter(Boolean)
                .join(" · ") || "-"}
            </dd>
          </div>
        </dl>
      </Card>
    </div>
  );
}
