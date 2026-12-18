import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronDown, ChevronUp, FileDown, History } from "lucide-react";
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
import { normalizeMfdsDocUrl } from "@/lib/mfds";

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

  const rawDocLinks: Array<{ label: string; url: string | null }> = [
    { label: "첨부문서", url: normalizeMfdsDocUrl(detail.insert_file_url) },
    { label: "효능·효과 PDF", url: normalizeMfdsDocUrl(detail.ee_doc_url) },
    { label: "용법·용량 PDF", url: normalizeMfdsDocUrl(detail.ud_doc_url) },
    { label: "주의사항 PDF", url: normalizeMfdsDocUrl(detail.nb_doc_url) },
  ];
  const docLinks = rawDocLinks.filter(
    (item): item is { label: string; url: string } => item.url !== null,
  );

  const changeEntries = (detail.change_history ?? "")
    .split("/")
    .map((s) => s.trim())
    .filter(Boolean);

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

  return (
    <div className="space-y-5">
      <header className="flex flex-col gap-2.5 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap items-baseline gap-2">
          <h2 className="text-lg font-bold tracking-tight text-slate-900">
            식약처 허가사항
          </h2>
          <span className="text-xs text-slate-400">
            식약처 의약품 제품 허가정보 원문
          </span>
        </div>

        {docLinks.length > 0 && (
          <div className="flex flex-wrap items-center gap-1.5 text-xs">
            {docLinks.map((doc) => (
              <a
                key={doc.label}
                href={doc.url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-line bg-white px-2.5 font-semibold text-slate-700 transition hover:border-brand-200 hover:bg-brand-50/50 hover:text-brand-700"
              >
                <FileDown className="h-3.5 w-3.5 text-slate-400" />
                {doc.label}
              </a>
            ))}
          </div>
        )}
      </header>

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
                    "rounded-lg border px-2.5 py-1 text-xs font-semibold transition",
                    active
                      ? "border-brand-600 bg-brand-600 text-white"
                      : "border-line bg-slate-50 text-slate-600 hover:border-brand-200 hover:bg-brand-50/50",
                  )}
                >
                  {DOC_LABELS[key]} ({count})
                </button>
              );
            })}
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            <button
              type="button"
              aria-pressed={organOnly}
              onClick={() => setOrganOnly((prev) => !prev)}
              className={cn(
                "rounded-lg border px-2.5 py-1 text-xs font-medium transition",
                organOnly
                  ? "border-amber-400 bg-amber-50 text-amber-800"
                  : "border-line text-slate-600 hover:bg-slate-50",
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
              className="rounded-lg border border-line px-2.5 py-1 text-xs font-medium text-slate-600 transition hover:bg-slate-50"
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
            <div className="space-y-2.5">
              {groupedSections.map((group, groupIdx) => {
                const groupKey = `group-${group.title}`;
                const groupOpened = isOpen(groupKey, groupIdx, groupIdx < 2);
                const itemCount =
                  group.sections.length + group.populations.length;
                const groupHasTable = group.sections.some((s) =>
                  Boolean(s.content_html?.includes("<table")),
                );
                const groupHasRenal = group.sections.some(
                  (s) => s.has_renal_info,
                );
                const groupHasHepatic = group.sections.some(
                  (s) => s.has_hepatic_info,
                );
                const showBadgesInHeader =
                  group.sections.length <= 1 || !groupOpened;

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
                      className="flex min-h-13 w-full items-center justify-between gap-3 px-4 py-3 text-left transition hover:bg-slate-50/70 sm:px-5"
                    >
                      <div className="flex min-w-0 flex-1 flex-wrap items-center gap-2">
                        <span className="text-sm font-bold text-slate-900 sm:text-base">
                          {group.title}
                        </span>
                        {itemCount > 1 && (
                          <span className="text-xs font-medium text-slate-400">
                            {itemCount}개 문단
                          </span>
                        )}
                        {showBadgesInHeader && groupHasTable && (
                          <Badge variant="blue">표 포함</Badge>
                        )}
                        {showBadgesInHeader && groupHasRenal && (
                          <Badge variant="amber">신장애</Badge>
                        )}
                        {showBadgesInHeader && groupHasHepatic && (
                          <Badge variant="amber">간장애</Badge>
                        )}
                      </div>
                      {groupOpened ? (
                        <ChevronUp className="h-4 w-4 shrink-0 text-slate-400" />
                      ) : (
                        <ChevronDown className="h-4 w-4 shrink-0 text-slate-400" />
                      )}
                    </button>

                    {groupOpened && (
                      <div className="divide-y divide-slate-100 border-t border-slate-100">
                        {group.sections.map((sec, sectionIdx) => {
                          const secHasTable = Boolean(
                            sec.content_html?.includes("<table"),
                          );
                          const showInlineBadges =
                            group.sections.length > 1 &&
                            (secHasTable ||
                              sec.has_renal_info ||
                              sec.has_hepatic_info);

                          return (
                            <article
                              key={`${sec.doc_type}-${sec.section_seq ?? sectionIdx}`}
                              className="px-4 py-4 sm:px-5 sm:py-4"
                            >
                              {showInlineBadges && (
                                <div className="mb-2.5 flex flex-wrap items-center gap-1.5">
                                  {secHasTable && (
                                    <Badge variant="blue">표 포함</Badge>
                                  )}
                                  {sec.has_renal_info && (
                                    <Badge variant="amber">신장애</Badge>
                                  )}
                                  {sec.has_hepatic_info && (
                                    <Badge variant="amber">간장애</Badge>
                                  )}
                                </div>
                              )}
                              {sec.content_html ? (
                                <div
                                  className="mfds-doc-html overflow-x-auto"
                                  dangerouslySetInnerHTML={{
                                    __html: sec.content_html,
                                  }}
                                />
                              ) : (
                                <p className="whitespace-pre-line break-words text-sm leading-7 text-slate-700">
                                  {sec.content ?? "본문 없음"}
                                </p>
                              )}
                            </article>
                          );
                        })}
                        {group.populations.map((population) => (
                          <article
                            key={population.monograph_key}
                            className="px-4 py-4 sm:px-5 sm:py-4"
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

        {/* 상단 히어로에서 생략된 허가 전용 제원(포장단위·유효기간·품목구분·허가번호) 요약 */}
        <dl className="mt-5 grid grid-cols-1 gap-3.5 rounded-xl bg-slate-50 p-4 text-xs sm:grid-cols-2">
          <div>
            <dt className="font-semibold text-slate-400">포장단위</dt>
            <dd className="mt-1 leading-relaxed text-slate-800">
              {detail.package_unit ?? "-"}
            </dd>
          </div>
          <div>
            <dt className="font-semibold text-slate-400">
              유효기간 · 저장방법
            </dt>
            <dd className="mt-1 leading-relaxed text-slate-800">
              {[detail.validity_period, detail.storage_method]
                .filter(Boolean)
                .join(" · ") || "-"}
            </dd>
          </div>
          <div>
            <dt className="font-semibold text-slate-400">총량 · 품목구분</dt>
            <dd className="mt-1 leading-relaxed text-slate-800">
              {[
                detail.total_content,
                detail.product_category,
                detail.permit_kind_name,
              ]
                .filter(Boolean)
                .join(" · ") || "-"}
            </dd>
          </div>
          <div>
            <dt className="font-semibold text-slate-400">허가번호 · 업종</dt>
            <dd className="mt-1 leading-relaxed text-slate-800">
              {[detail.permit_no, detail.industry_type]
                .filter(Boolean)
                .join(" · ") || "-"}
            </dd>
          </div>
        </dl>
      </Card>

      {changeEntries.length > 0 && (
        <Card>
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-4">
            <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <History className="h-4 w-4 text-brand-600" />
              식약처 허가 변경 요약
              <Badge variant="slate">{changeEntries.length}건</Badge>
            </h3>
            {detail.change_date && (
              <span className="font-mono text-xs text-slate-400">
                최근 변경 {formatDate(detail.change_date)}
              </span>
            )}
          </div>
          <ol className="mt-4 divide-y divide-slate-100 rounded-xl border border-line">
            {changeEntries.slice(0, 20).map((entry, idx) => (
              <li
                key={`${idx}-${entry}`}
                className="px-4 py-2.5 text-xs leading-relaxed text-slate-700"
              >
                {entry}
              </li>
            ))}
          </ol>
        </Card>
      )}
    </div>
  );
}
