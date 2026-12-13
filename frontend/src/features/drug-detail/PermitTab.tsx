import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ChevronUp,
  ExternalLink,
  FileDown,
  History,
  Table2,
} from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import type { DrugDetail } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Skeleton } from "@/components/ui/Skeleton";
import { cn } from "@/lib/cn";
import { formatDate } from "@/lib/format";
import { getMfdsItemDetailUrl } from "@/lib/mfds";

type DocFilter = "ALL" | "EE" | "UD" | "NB" | "PN";
type ChangeScopeFilter = "ANY" | "ALL" | "EE" | "UD" | "NB";

const DOC_LABELS: Record<DocFilter, string> = {
  ALL: "전체",
  EE: "효능·효과",
  UD: "용법·용량",
  NB: "사용상의 주의사항",
  PN: "전문가 정보",
};

const CHANGE_SCOPE_LABELS: Record<ChangeScopeFilter, string> = {
  ANY: "전체",
  ALL: "품목일반",
  EE: "효능·효과",
  UD: "용법·용량",
  NB: "주의사항",
};

interface PermitTabProps {
  detail: DrugDetail;
}

export function PermitTab({ detail }: PermitTabProps) {
  const itemSeq = detail.item_seq;
  const [viewMode, setViewMode] = useState<"structured" | "html">(
    detail.has_nedrug_html_table ? "html" : "structured",
  );
  const [docType, setDocType] = useState<DocFilter>("ALL");
  const [organOnly, setOrganOnly] = useState(false);
  const [bulkMode, setBulkMode] = useState<"default" | "open" | "closed">(
    "default",
  );
  const [toggled, setToggled] = useState<Record<string, boolean>>({});

  // 변경이력 필터 & 페이지 상태
  const [changeScope, setChangeScope] = useState<ChangeScopeFilter>("ANY");
  const [changePage, setChangePage] = useState(1);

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

  const nedrugDocsQuery = useQuery({
    queryKey: queryKeys.drugs.nedrugDocs(itemSeq),
    enabled: detail.has_nedrug_enrichment && viewMode === "html",
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/nedrug-docs", {
          params: { path: { item_seq: itemSeq } },
        }),
      ).data,
  });

  const changeHistoryQueryParams = {
    doc_scope: changeScope === "ANY" ? undefined : changeScope,
    page: changePage,
    size: 10,
  } as const;

  const changeHistoryQuery = useQuery({
    queryKey: queryKeys.drugs.changeHistory(itemSeq, changeHistoryQueryParams),
    enabled: detail.tab_counts.nedrug_change_count > 0,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/change-history", {
          params: {
            path: { item_seq: itemSeq },
            query: changeHistoryQueryParams,
          },
        }),
      ),
  });

  function isOpen(key: string, idx: number, defaultOpen = idx < 2): boolean {
    if (key in toggled) {
      return toggled[key];
    }
    if (bulkMode === "open") {
      return true;
    }
    if (bulkMode === "closed") {
      return false;
    }
    return defaultOpen;
  }

  const counts = sectionsQuery.data?.counts_by_doc_type ?? {};
  const items = sectionsQuery.data?.items ?? [];
  const fdaPopulations = organQuery.data?.fda_specific_populations ?? [];
  const mfdsDetailUrl = getMfdsItemDetailUrl(itemSeq);

  const groupedSections = Array.from(
    items.reduce((groups, section) => {
      const title =
        section.section_title?.trim() ||
        DOC_LABELS[section.doc_type as DocFilter] ||
        section.doc_type;
      const group = groups.get(title);
      if (group) {
        group.push(section);
      } else {
        groups.set(title, [section]);
      }
      return groups;
    }, new Map<string, typeof items>()),
    ([title, sections]) => ({
      title,
      sections,
      populations: fdaPopulations.slice(0, 0),
    }),
  );
  if (fdaPopulations.length > 0) {
    const specialGroup = groupedSections.find(
      (group) => group.title === "특수 대상 투여 정보",
    );
    if (specialGroup) {
      specialGroup.populations = fdaPopulations;
    } else {
      groupedSections.push({
        title: "특수 대상 투여 정보",
        sections: [],
        populations: fdaPopulations,
      });
    }
  }

  const nedrugDocs = nedrugDocsQuery.data;
  const htmlBlocks: ReadonlyArray<{
    key: "EE" | "UD" | "NB";
    title: string;
    html: string;
  }> = nedrugDocs
    ? (
        [
          { key: "EE", title: "효능·효과", html: nedrugDocs.ee_html },
          { key: "UD", title: "용법·용량", html: nedrugDocs.ud_html },
          {
            key: "NB",
            title: "사용상의 주의사항",
            html: nedrugDocs.nb_html,
          },
        ] satisfies Array<{
          key: "EE" | "UD" | "NB";
          title: string;
          html: string | null | undefined;
        }>
      ).flatMap((b) =>
        b.html && b.html.trim() && (docType === "ALL" || docType === b.key)
          ? [{ key: b.key, title: b.title, html: b.html }]
          : [],
      )
    : [];

  const scopeCounts = changeHistoryQuery.data?.counts_by_scope ?? {};
  const totalChanges = Object.values(scopeCounts).reduce((a, b) => a + b, 0);

  return (
    <div className="space-y-5">
      <header className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <h2 className="text-lg font-bold tracking-tight text-slate-900 sm:text-xl">
          식약처 허가사항
        </h2>
        <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
          <span>출처: 식약처 의약품통합정보시스템</span>
          {detail.insert_pdf_url && (
            <a
              href={detail.insert_pdf_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex min-h-10 items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 font-semibold text-slate-700 transition hover:border-brand-200 hover:bg-brand-50/50 hover:text-brand-700"
            >
              <FileDown className="h-3.5 w-3.5" />
              첨부문서 PDF
            </a>
          )}
          <a
            href={mfdsDetailUrl}
            target="_blank"
            rel="noreferrer"
            className="inline-flex min-h-10 items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 font-semibold text-slate-700 transition hover:border-brand-200 hover:bg-brand-50/50 hover:text-brand-700"
          >
            식약처 상세정보
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        </div>
      </header>

      {/* 허가 문단 필터 + 원문 표 보기 전환 + 전체 펼치기/접기 */}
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
                    if (key === "PN" && viewMode === "html") {
                      setViewMode("structured");
                    }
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

          <div className="flex flex-wrap items-center gap-2">
            {detail.has_nedrug_enrichment && (
              <div
                role="group"
                aria-label="허가사항 보기 모드"
                className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-xs"
              >
                <button
                  type="button"
                  onClick={() => {
                    setViewMode("html");
                    setOrganOnly(false);
                    if (docType === "PN") {
                      setDocType("ALL");
                    }
                    setToggled({});
                    setBulkMode("default");
                  }}
                  className={cn(
                    "inline-flex items-center gap-1 rounded-md px-2.5 py-1 font-semibold transition",
                    viewMode === "html"
                      ? "bg-white text-brand-700 shadow-2xs"
                      : "text-slate-500 hover:text-slate-800",
                  )}
                >
                  <Table2 className="h-3.5 w-3.5" />
                  원문(표 보존)
                  {detail.has_nedrug_html_table && (
                    <span className="rounded bg-brand-50 px-1 py-0.5 text-[10px] font-bold text-brand-700">
                      표
                    </span>
                  )}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setViewMode("structured");
                    setToggled({});
                    setBulkMode("default");
                  }}
                  className={cn(
                    "rounded-md px-2.5 py-1 font-semibold transition",
                    viewMode === "structured"
                      ? "bg-white text-brand-700 shadow-2xs"
                      : "text-slate-500 hover:text-slate-800",
                  )}
                >
                  구조화 문단
                </button>
              </div>
            )}

            <button
              type="button"
              aria-pressed={organOnly}
              onClick={() => {
                setOrganOnly((prev) => {
                  const next = !prev;
                  if (next && viewMode === "html") {
                    setViewMode("structured");
                  }
                  return next;
                });
              }}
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
          {viewMode === "html" && detail.has_nedrug_enrichment ? (
            nedrugDocsQuery.isError ? (
              <ErrorBanner
                error={nedrugDocsQuery.error}
                onRetry={() => void nedrugDocsQuery.refetch()}
              />
            ) : nedrugDocsQuery.isPending ? (
              <div className="space-y-3">
                {Array.from({ length: 3 }).map((_, i) => (
                  <Skeleton key={i} className="h-20 w-full rounded-xl" />
                ))}
              </div>
            ) : htmlBlocks.length === 0 ? (
              <EmptyState
                title="원문 HTML 데이터가 없는 문서 유형입니다"
                description="구조화 문단 보기로 전환하면 전체 허가사항을 확인할 수 있습니다."
                action={
                  <button
                    type="button"
                    onClick={() => setViewMode("structured")}
                    className="rounded-xl border border-brand-200 bg-brand-50 px-3.5 py-2 text-xs font-semibold text-brand-700 transition hover:bg-brand-100"
                  >
                    구조화 문단으로 보기
                  </button>
                }
              />
            ) : (
              <div className="space-y-3">
                {htmlBlocks.map((block, idx) => {
                  const blockKey = `html-${block.key}`;
                  const opened = isOpen(blockKey, idx, true);
                  return (
                    <section
                      key={block.key}
                      className="overflow-hidden rounded-2xl border border-line bg-white shadow-2xs"
                    >
                      <button
                        type="button"
                        aria-expanded={opened}
                        onClick={() =>
                          setToggled((prev) => ({
                            ...prev,
                            [blockKey]: !opened,
                          }))
                        }
                        className="flex min-h-14 w-full items-center justify-between gap-3 px-4 py-3 text-left transition hover:bg-slate-50/70 sm:px-5"
                      >
                        <div className="flex items-center gap-2">
                          <span className="text-sm font-bold text-slate-900 sm:text-base">
                            {block.title}
                          </span>
                          <Badge variant="blue">안전나라 원문</Badge>
                        </div>
                        {opened ? (
                          <ChevronUp className="h-4 w-4 shrink-0 text-slate-400" />
                        ) : (
                          <ChevronDown className="h-4 w-4 shrink-0 text-slate-400" />
                        )}
                      </button>

                      {opened && (
                        <div className="border-t border-slate-100 px-4 py-4 sm:px-6 sm:py-5">
                          <div
                            className="nedrug-doc-html overflow-x-auto"
                            dangerouslySetInnerHTML={{ __html: block.html }}
                          />
                        </div>
                      )}
                    </section>
                  );
                })}
              </div>
            )
          ) : sectionsQuery.isError ? (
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
            <div className="space-y-3">
              {groupedSections.map((group, groupIdx) => {
                const groupKey = `group-${group.title}`;
                const groupOpened = isOpen(groupKey, groupIdx, groupIdx === 0);
                return (
                  <section
                    key={group.title}
                    className="overflow-hidden rounded-2xl border border-line bg-white shadow-2xs"
                  >
                    <button
                      type="button"
                      aria-expanded={groupOpened}
                      onClick={() =>
                        setToggled((prev) => ({
                          ...prev,
                          [groupKey]: !groupOpened,
                        }))
                      }
                      className="flex min-h-16 w-full items-center justify-between gap-3 px-4 py-3 text-left transition hover:bg-slate-50/70 sm:px-5"
                    >
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-sm font-bold text-slate-900 sm:text-base">
                            {group.title}
                          </span>
                          <span className="text-xs text-slate-400">
                            {group.sections.length + group.populations.length}개
                            항목
                          </span>
                        </div>
                      </div>
                      {groupOpened ? (
                        <ChevronUp className="h-4 w-4 shrink-0 text-slate-400" />
                      ) : (
                        <ChevronDown className="h-4 w-4 shrink-0 text-slate-400" />
                      )}
                    </button>

                    {groupOpened && (
                      <div className="divide-y divide-slate-100 border-t border-slate-100">
                        {group.sections.map((sec, sectionIdx) => (
                          <article
                            key={`${sec.doc_type}-${sec.section_seq ?? sectionIdx}`}
                            className="px-4 py-4 sm:px-6 sm:py-5"
                          >
                            <div className="flex flex-wrap items-center gap-1.5">
                              <Badge variant="slate">
                                {DOC_LABELS[sec.doc_type as DocFilter] ??
                                  sec.doc_type}
                              </Badge>
                              {sec.has_renal_info && (
                                <Badge variant="amber">신장애</Badge>
                              )}
                              {sec.has_hepatic_info && (
                                <Badge variant="amber">간장애</Badge>
                              )}
                            </div>
                            <p className="mt-3 whitespace-pre-line break-words text-sm leading-7 text-slate-700">
                              {sec.content ?? "본문 없음"}
                            </p>
                          </article>
                        ))}
                        {group.populations.map((population) => (
                          <article
                            key={population.monograph_key}
                            className="px-4 py-4 sm:px-6 sm:py-5"
                          >
                            <h4 className="flex flex-wrap items-center gap-2 text-sm font-bold text-brand-700">
                              <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-brand-600" />
                              {population.canonical_name ??
                                population.monograph_key}
                            </h4>
                            <p className="mt-2 whitespace-pre-line break-words text-sm leading-7 text-slate-700">
                              {population.use_in_specific_populations}
                            </p>
                          </article>
                        ))}
                      </div>
                    )}
                  </section>
                );
              })}
            </div>
          )}
        </div>

        {/* 성상·저장방법·유효기간·포장단위·단위총중량 메타 */}
        <dl className="mt-5 grid grid-cols-1 gap-4 rounded-xl bg-slate-50 p-4 text-xs sm:grid-cols-2">
          <div>
            <dt className="font-semibold text-slate-500">성상</dt>
            <dd className="mt-1 leading-relaxed text-slate-800">
              {detail.appearance ?? "-"}
            </dd>
          </div>
          <div>
            <dt className="font-semibold text-slate-500">
              저장방법 · 유효기간
            </dt>
            <dd className="mt-1 leading-relaxed text-slate-800">
              {[detail.storage_method, detail.validity_period]
                .filter(Boolean)
                .join(" / ") || "-"}
            </dd>
          </div>
          <div>
            <dt className="font-semibold text-slate-500">포장단위</dt>
            <dd className="mt-1 leading-relaxed text-slate-800">
              {detail.pack_detail_text ?? detail.package_unit ?? "-"}
            </dd>
          </div>
          <div>
            <dt className="font-semibold text-slate-500">총량 · 품목구분</dt>
            <dd className="mt-1 leading-relaxed text-slate-800">
              {[
                detail.unit_weight_text ?? detail.total_content,
                detail.product_category,
                detail.permit_kind_name,
              ]
                .filter(Boolean)
                .join(" · ") || "-"}
            </dd>
          </div>
        </dl>
      </Card>

      {/* 의약품안전나라 허가 변경이력 타임라인 */}
      {detail.tab_counts.nedrug_change_count > 0 && (
        <Card>
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-4">
            <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <History className="h-4 w-4 text-brand-600" />
              허가 변경이력
              <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-600">
                {totalChanges || detail.tab_counts.nedrug_change_count}건
              </span>
            </h3>
            {detail.latest_nedrug_change_date && (
              <span className="text-xs text-slate-400">
                최근 변경일 {formatDate(detail.latest_nedrug_change_date)}
              </span>
            )}
          </div>

          <div className="mt-3 flex flex-wrap items-center gap-1.5">
            {(["ANY", "ALL", "EE", "UD", "NB"] as const).map((scope) => {
              const cnt =
                scope === "ANY" ? totalChanges : (scopeCounts[scope] ?? 0);
              if (scope !== "ANY" && cnt === 0) {
                return null;
              }
              const active = changeScope === scope;
              return (
                <button
                  key={scope}
                  type="button"
                  onClick={() => {
                    setChangeScope(scope);
                    setChangePage(1);
                  }}
                  className={cn(
                    "rounded-full border px-3 py-1 text-xs font-semibold transition",
                    active
                      ? "border-brand-600 bg-brand-600 text-white"
                      : "border-slate-200 bg-slate-50 text-slate-600 hover:border-brand-200 hover:bg-brand-50/50",
                  )}
                >
                  {CHANGE_SCOPE_LABELS[scope]} ({cnt})
                </button>
              );
            })}
          </div>

          <div className="mt-4">
            {changeHistoryQuery.isError ? (
              <ErrorBanner
                error={changeHistoryQuery.error}
                onRetry={() => void changeHistoryQuery.refetch()}
              />
            ) : changeHistoryQuery.isPending ? (
              <div className="space-y-2.5">
                {Array.from({ length: 3 }).map((_, i) => (
                  <Skeleton key={i} className="h-14 w-full rounded-xl" />
                ))}
              </div>
            ) : changeHistoryQuery.data.data.length === 0 ? (
              <EmptyState
                title="선택한 문서 구분의 변경이력이 없습니다"
                description="전체 필터로 전환해 확인해 보세요."
              />
            ) : (
              <>
                <ol className="divide-y divide-slate-100 rounded-xl border border-line">
                  {changeHistoryQuery.data.data.map((chg) => (
                    <li
                      key={chg.change_key}
                      className="flex flex-col gap-2 px-4 py-3 text-xs sm:flex-row sm:items-start sm:justify-between"
                    >
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="font-mono font-bold text-slate-700">
                            {chg.change_date
                              ? formatDate(chg.change_date)
                              : (chg.change_date_raw ?? "-")}
                          </span>
                          <Badge
                            variant={
                              chg.doc_scope === "NB"
                                ? "amber"
                                : chg.doc_scope === "EE"
                                  ? "blue"
                                  : chg.doc_scope === "UD"
                                    ? "emerald"
                                    : "slate"
                            }
                          >
                            {CHANGE_SCOPE_LABELS[
                              chg.doc_scope as ChangeScopeFilter
                            ] ?? chg.doc_scope}
                          </Badge>
                          {chg.change_type && (
                            <span className="font-semibold text-slate-800">
                              {chg.change_type}
                            </span>
                          )}
                        </div>
                        {chg.change_summary && (
                          <p className="mt-1 leading-relaxed text-slate-600">
                            {chg.change_summary}
                          </p>
                        )}
                      </div>
                      {chg.detail_url && (
                        <a
                          href={chg.detail_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex shrink-0 items-center gap-1 self-start rounded-lg border border-slate-200 px-2.5 py-1 font-medium text-slate-600 transition hover:border-brand-200 hover:text-brand-700"
                        >
                          원문
                          <ExternalLink className="h-3 w-3" />
                        </a>
                      )}
                    </li>
                  ))}
                </ol>

                {changeHistoryQuery.data.pagination.total_pages > 1 && (
                  <div className="mt-3 flex items-center justify-between text-xs text-slate-500">
                    <span>
                      총 {changeHistoryQuery.data.pagination.total}건 중{" "}
                      {changeHistoryQuery.data.pagination.page} /{" "}
                      {changeHistoryQuery.data.pagination.total_pages} 페이지
                    </span>
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        disabled={!changeHistoryQuery.data.pagination.has_prev}
                        onClick={() =>
                          setChangePage((p) => Math.max(1, p - 1))
                        }
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 font-medium text-slate-700 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
                      >
                        <ChevronLeft className="h-3.5 w-3.5" />
                        이전
                      </button>
                      <button
                        type="button"
                        disabled={!changeHistoryQuery.data.pagination.has_next}
                        onClick={() => setChangePage((p) => p + 1)}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 font-medium text-slate-700 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
                      >
                        다음
                        <ChevronRight className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                )}
              </>
            )}
          </div>
        </Card>
      )}
    </div>
  );
}
