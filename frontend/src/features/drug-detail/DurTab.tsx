import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Check, ChevronDown, ChevronUp, FileText, Search, ShieldAlert, ShieldCheck, X } from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { DrugThumb } from "@/components/ui/DrugThumb";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { ImeInput } from "@/components/ui/ImeInput";
import { Pagination } from "@/components/ui/Pagination";
import { Skeleton } from "@/components/ui/Skeleton";
import { useDebounce } from "@/hooks/useDebounce";
import { cn } from "@/lib/cn";
import { formatDate, formatNumber, formatPrice } from "@/lib/format";

const DUR_DOMAIN_SPECS = [
  { key: "combo", label: "병용금기", critical: true },
  { key: "pregnancy", label: "임부금기", critical: true },
  { key: "age", label: "연령금기", critical: true },
  { key: "elderly", label: "노인주의", critical: false },
  { key: "dosage", label: "용량주의", critical: false },
  { key: "duration", label: "투여기간", critical: false },
  { key: "efficacy_dup", label: "효능군중복", critical: false },
  { key: "split", label: "분할주의", critical: false },
] as const;

interface DurTabProps {
  itemSeq: string;
}

export function DurTab({ itemSeq }: DurTabProps) {
  const [selectedRuleType, setSelectedRuleType] = useState<string | null>(null);
  const [selectedTargetIngr, setSelectedTargetIngr] = useState<string | null>(
    null,
  );
  const [comboSearch, setComboSearch] = useState("");
  const [permitRefOpen, setPermitRefOpen] = useState(false);
  const [comboPage, setComboPage] = useState(1);
  const debouncedQ = useDebounce(comboSearch.trim(), 250);

  const durQuery = useQuery({
    queryKey: queryKeys.drugs.dur(itemSeq),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/dur", {
          params: { path: { item_seq: itemSeq } },
        }),
      ).data,
  });

  const hasCombos = (durQuery.data?.total_combos ?? 0) > 0;
  const comboQueryParams = {
    target_ingr_code: selectedTargetIngr ?? undefined,
    q: debouncedQ || undefined,
    page: comboPage,
    size: 10,
  };

  const comboDrugsQuery = useQuery({
    queryKey: queryKeys.drugs.durComboDrugs(itemSeq, comboQueryParams),
    enabled: hasCombos,
    placeholderData: (prev) => prev,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/dur/combo-drugs", {
          params: { path: { item_seq: itemSeq }, query: comboQueryParams },
        }),
      ),
  });

  const nbSectionsQuery = useQuery({
    queryKey: queryKeys.drugs.sections(itemSeq, "NB", false),
    enabled: permitRefOpen,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/sections", {
          params: {
            path: { item_seq: itemSeq },
            query: { doc_type: "NB", organ_only: false },
          },
        }),
      ).data,
  });

  if (durQuery.isError) {
    return (
      <ErrorBanner
        error={durQuery.error}
        onRetry={() => void durQuery.refetch()}
      />
    );
  }

  if (durQuery.isPending || !durQuery.data) {
    return (
      <Card>
        <Skeleton className="h-44 w-full rounded-xl" />
      </Card>
    );
  }

  const dur = durQuery.data;
  const countsByType = dur.rule_counts_by_type ?? {};
  const visibleRules = selectedRuleType
    ? dur.rules.filter((r) => r.dur_type === selectedRuleType)
    : dur.rules;

  const selectedComboMeta = selectedTargetIngr
    ? dur.combos.find((c) => c.target_ingr_code === selectedTargetIngr)
    : undefined;
  const selectedTargetLabel =
    selectedComboMeta?.target_ingr_kor_name ?? selectedTargetIngr;

  return (
    <div className="space-y-5">
      {/* 0. 8대 DUR 항목 한눈에 보기 (금기·주의 vs 해당 없음 즉시 판별) */}
      <Card className="p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="text-xs font-bold text-slate-500">
            8대 DUR 항목 점검 요약
          </p>
          <Link
            to="/dur"
            className="text-xs font-bold text-brand-600 hover:underline"
          >
            다제 처방 통합 점검 도구 →
          </Link>
        </div>

        <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4 lg:grid-cols-8">
          {DUR_DOMAIN_SPECS.map((spec) => {
            const count =
              spec.key === "combo"
                ? dur.total_combos
                : (countsByType[spec.key] ?? 0);
            const active = count > 0;
            const isSelectedFilter =
              spec.key !== "combo" && selectedRuleType === spec.key;

            return (
              <button
                key={spec.key}
                type="button"
                disabled={!active}
                onClick={() => {
                  if (!active) return;
                  if (spec.key === "combo") {
                    document
                      .getElementById("dur-combo-section")
                      ?.scrollIntoView({ behavior: "smooth", block: "start" });
                  } else {
                    setSelectedRuleType((prev) =>
                      prev === spec.key ? null : spec.key,
                    );
                  }
                }}
                className={cn(
                  "flex flex-col justify-between rounded-xl border px-3 py-2.5 text-left transition",
                  !active &&
                    "cursor-default border-slate-200/70 bg-slate-50/50 opacity-75",
                  active &&
                    spec.critical &&
                    "border-rose-300 bg-rose-50/50 hover:bg-rose-50",
                  active &&
                    !spec.critical &&
                    "border-amber-300 bg-amber-50/50 hover:bg-amber-50",
                  isSelectedFilter && "ring-2 ring-brand-500",
                )}
              >
                <span className="text-[11px] font-bold text-slate-700">
                  {spec.label}
                </span>
                <div className="mt-1.5">
                  {active ? (
                    <Badge
                      variant={spec.critical ? "rose" : "amber"}
                      emphasis={spec.critical ? "solid" : "soft"}
                    >
                      {spec.critical ? "금기" : "주의"} {count}
                    </Badge>
                  ) : (
                    <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-slate-400">
                      <Check className="h-3 w-3 text-emerald-500" />
                      해당 없음
                    </span>
                  )}
                </div>
              </button>
            );
          })}
        </div>
      </Card>

      {/* 1. 품목 + 성분 정량 기준 DUR 7종 상세 규칙 */}
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3.5">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
              <ShieldAlert className="h-4 w-4 text-amber-600" />
              DUR 안전성 규칙
              <Badge variant={dur.total_rules > 0 ? "amber" : "slate"}>
                {dur.total_rules}건
              </Badge>
            </h3>
            {selectedRuleType && (
              <button
                type="button"
                onClick={() => setSelectedRuleType(null)}
                className="inline-flex items-center gap-1 rounded-full border border-brand-200 bg-brand-50 px-2.5 py-0.5 text-[11px] font-bold text-brand-700"
              >
                필터:{" "}
                {
                  DUR_DOMAIN_SPECS.find((s) => s.key === selectedRuleType)
                    ?.label
                }
                <X className="h-3 w-3" />
              </button>
            )}
          </div>
        </div>

        <div className="mt-4">
          {visibleRules.length === 0 ? (
            <div className="flex items-center gap-2.5 rounded-xl bg-emerald-50/70 px-4 py-3.5 text-sm font-medium text-emerald-800">
              <ShieldCheck className="h-5 w-5 text-emerald-600" />
              등록된 개별 DUR 주의·금기 규칙(임부·연령·노인·용량·투여기간·분할·효능중복)이
              없습니다.
            </div>
          ) : (
            <div className="space-y-2.5">
              {visibleRules.map((r) => {
                const isCritical =
                  r.dur_type === "pregnancy" || r.dur_type === "age";
                return (
                  <div
                    key={r.rule_key}
                    className="rounded-xl border border-line bg-slate-50/50 p-4 text-xs"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <Badge
                          variant={isCritical ? "rose" : "amber"}
                          emphasis={isCritical ? "solid" : "soft"}
                        >
                          {r.type_name ?? r.dur_type}
                        </Badge>
                        {r.preg_grade && (
                          <Badge
                            variant="rose"
                            emphasis={
                              r.preg_grade.startsWith("1") ? "solid" : "soft"
                            }
                          >
                            임부 {r.preg_grade}
                          </Badge>
                        )}
                        {r.age_base && (
                          <Badge variant="rose">{r.age_base}</Badge>
                        )}
                        {r.max_qty && (
                          <Badge variant="amber">1일 최대 {r.max_qty}</Badge>
                        )}
                        {r.max_dosage_term && (
                          <Badge variant="amber">
                            최대 {r.max_dosage_term}
                          </Badge>
                        )}
                        {r.dur_type === "split" && r.form_name && (
                          <Badge variant="sky">{r.form_name}</Badge>
                        )}
                        {r.ingr_name &&
                          !(r.dur_type === "split" && r.form_name === r.ingr_name) && (
                            <span className="font-bold text-slate-900">
                              {r.ingr_name}
                            </span>
                          )}
                        {r.effect_group_name && (
                          <Badge variant="violet">{r.effect_group_name}</Badge>
                        )}
                        {r.series_name && (
                          <Badge variant="slate">{r.series_name}</Badge>
                        )}
                      </div>
                      {r.notice_date && (
                        <span className="font-mono text-[11px] text-slate-400">
                          고시 {formatDate(r.notice_date)}
                        </span>
                      )}
                    </div>
                    {r.prohibit_content && (
                      <p className="mt-2 leading-relaxed text-slate-700">
                        {r.prohibit_content}
                      </p>
                    )}
                    {r.remark && (
                      <p className="mt-1 text-slate-500">비고: {r.remark}</p>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </Card>

      {/* 2. 병용금기 성분 조합 */}
      <Card id="dur-combo-section" className="scroll-mt-32">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
              병용금기 성분 조합
              <Badge
                variant={dur.total_combos > 0 ? "rose" : "slate"}
                emphasis={dur.total_combos > 0 ? "solid" : "soft"}
              >
                {dur.total_combos}건
              </Badge>
            </h3>
            <p className="mt-1 text-xs text-slate-500">
              성분 조합을 클릭하면 아래 국내 유통 병용금기 의약품 목록이 필터링됩니다.
            </p>
          </div>
          {selectedTargetIngr && (
            <button
              type="button"
              onClick={() => {
                setSelectedTargetIngr(null);
                setComboPage(1);
              }}
              className="text-xs font-bold text-brand-600 hover:underline"
            >
              전체 성분 보기
            </button>
          )}
        </div>

        <div className="mt-4">
          {dur.combos.length === 0 ? (
            <EmptyState
              title="등록된 병용금기 상대 성분이 없습니다"
              icon={<ShieldCheck className="h-6 w-6 text-emerald-500" />}
            />
          ) : (
            <div className="space-y-2">
              {dur.combos.map((c) => {
                const selected = selectedTargetIngr === c.target_ingr_code;
                return (
                  <button
                    key={c.combo_key}
                    type="button"
                    onClick={() => {
                      setSelectedTargetIngr((prev) =>
                        prev === c.target_ingr_code ? null : c.target_ingr_code,
                      );
                      setComboPage(1);
                    }}
                    className={cn(
                      "w-full rounded-xl border p-3.5 text-left text-xs transition",
                      selected
                        ? "border-rose-400 bg-rose-50/70 ring-1 ring-rose-300"
                        : "border-line bg-white hover:border-rose-200 hover:bg-rose-50/20",
                    )}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <Badge variant="rose" emphasis="solid">
                          병용금기
                        </Badge>
                        {c.base_ingr_kor_name && (
                          <>
                            <span className="text-xs font-bold text-slate-600">
                              {c.base_ingr_kor_name}
                            </span>
                            <span className="text-xs font-extrabold text-rose-500">
                              ✕
                            </span>
                          </>
                        )}
                        <span className="text-sm font-bold text-slate-900">
                          {c.target_ingr_kor_name ?? c.target_ingr_code}
                        </span>
                        {c.target_ingr_eng_name && (
                          <span className="text-slate-500">
                            ({c.target_ingr_eng_name})
                          </span>
                        )}
                      </div>
                      <span className="font-mono text-[11px] text-slate-400">
                        {c.target_ingr_code}
                        {c.notice_date ? ` · ${formatDate(c.notice_date)}` : ""}
                      </span>
                    </div>
                    {c.prohibit_content && (
                      <p className="mt-1.5 leading-relaxed text-slate-700">
                        {c.prohibit_content}
                      </p>
                    )}
                    {c.remark && (
                      <p className="mt-1.5 inline-flex flex-wrap items-center gap-1.5 rounded-md bg-amber-500/10 px-2 py-1 text-[11px] font-semibold text-amber-800">
                        <span>적용 조건 · 비고:</span>
                        <span>{c.remark}</span>
                      </p>
                    )}
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </Card>

      {/* 3. 병용금기 실제 국내 의약품 목록 */}
      {hasCombos && (
        <Card>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h3 className="text-base font-bold text-slate-900">
                병용금기 해당 국내 의약품{" "}
                {comboDrugsQuery.data && (
                  <span className="text-brand-600">
                    ({formatNumber(comboDrugsQuery.data.pagination.total)}건)
                  </span>
                )}
              </h3>
              {selectedTargetIngr && (
                <button
                  type="button"
                  onClick={() => {
                    setSelectedTargetIngr(null);
                    setComboPage(1);
                  }}
                  className="mt-1.5 inline-flex items-center gap-1 rounded-full border border-rose-300 bg-rose-50 px-2.5 py-0.5 text-xs font-bold text-rose-700"
                >
                  성분 필터: {selectedTargetLabel}
                  <X className="h-3 w-3" />
                </button>
              )}
            </div>

            <div className="relative w-full sm:w-64">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <ImeInput
                type="search"
                value={comboSearch}
                onValueChange={(value) => {
                  setComboSearch(value);
                  setComboPage(1);
                }}
                placeholder="품목명·업체명 결과내 검색"
                className="h-9 w-full rounded-xl border border-slate-200 bg-surface-card pl-9 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none"
              />
            </div>
          </div>

          <div className="mt-4">
            {comboDrugsQuery.isError ? (
              <ErrorBanner
                error={comboDrugsQuery.error}
                onRetry={() => void comboDrugsQuery.refetch()}
              />
            ) : comboDrugsQuery.isPending ? (
              <Skeleton className="h-36 w-full rounded-xl" />
            ) : (comboDrugsQuery.data?.data.length ?? 0) === 0 ? (
              <EmptyState title="조건에 맞는 병용금기 국내 품목이 없습니다" />
            ) : (
              <div className="divide-y divide-slate-100 rounded-xl border border-line">
                {comboDrugsQuery.data?.data.map((item) => {
                  const isExport = item.target_item_name.includes("수출용");
                  return (
                    <Link
                      key={item.target_item_seq}
                      to={`/drugs/${item.target_item_seq}`}
                      className="flex items-center gap-3 p-3 transition hover:bg-slate-50"
                    >
                      <DrugThumb
                        src={item.target_item_image}
                        alt={item.target_item_name}
                        size="xs"
                        formName={item.target_form_name}
                        route={item.target_route}
                      />
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-1.5">
                          {item.target_route && (
                            <Badge
                              variant={
                                item.target_route === "주사"
                                  ? "violet"
                                  : item.target_route === "외용"
                                    ? "sky"
                                    : "blue"
                              }
                            >
                              {item.target_route}
                            </Badge>
                          )}
                          <p className="truncate text-xs font-bold text-slate-900 sm:text-sm">
                            {item.target_item_name}
                          </p>
                        </div>
                        <p className="mt-0.5 truncate text-[11px] text-slate-500">
                          {item.target_entp_name ?? "-"} · 금기조합{" "}
                          <strong className="text-rose-700">
                            {item.base_ingr_kor_name
                              ? `${item.base_ingr_kor_name} ✕ `
                              : ""}
                            {item.target_ingr_kor_name ?? item.target_ingr_code}
                          </strong>
                        </p>
                      </div>
                      <div className="shrink-0 text-right text-xs">
                        <div className="flex flex-wrap items-center justify-end gap-1">
                          {isExport && <Badge variant="amber">수출용</Badge>}
                          <Badge
                            variant={
                              item.target_pay_type_label === "급여"
                                ? "emerald"
                                : "slate"
                            }
                          >
                            {item.target_pay_type_label}
                          </Badge>
                        </div>
                        {item.target_max_price && item.target_max_price > 0 ? (
                          <p className="mt-0.5 font-bold text-slate-800">
                            {formatPrice(item.target_max_price)}
                          </p>
                        ) : null}
                      </div>
                    </Link>
                  );
                })}
              </div>
            )}
          </div>

          {comboDrugsQuery.data &&
            comboDrugsQuery.data.pagination.total_pages > 1 && (
              <div className="mt-4">
                <Pagination
                  page={comboDrugsQuery.data.pagination.page}
                  totalPages={comboDrugsQuery.data.pagination.total_pages}
                  onChange={setComboPage}
                />
              </div>
            )}
        </Card>
      )}

      {/* 4. 허가사항 원문 내 투여금기 · 상호작용 참고 (공식 DUR 고시 외 일반 병용주의 확인용) */}
      <Card className="p-0 overflow-hidden">
        <button
          type="button"
          aria-expanded={permitRefOpen}
          onClick={() => setPermitRefOpen((prev) => !prev)}
          className="flex w-full items-center justify-between gap-3 px-5 py-4 text-left transition hover:bg-slate-50/70"
        >
          <div className="flex items-center gap-2">
            <FileText className="h-4 w-4 text-brand-600" />
            <div>
              <span className="text-sm font-bold text-slate-900">
                허가사항 원문 내 투여금기 · 상호작용 함께 보기
              </span>
              <p className="mt-0.5 text-xs text-slate-500">
                식약처 DUR 고시 외에 허가사항 주의사항에 기재된 투여금기 및 병용주의 약물·음식 원문을 확인합니다.
              </p>
            </div>
          </div>
          {permitRefOpen ? (
            <ChevronUp className="h-4 w-4 shrink-0 text-slate-400" />
          ) : (
            <ChevronDown className="h-4 w-4 shrink-0 text-slate-400" />
          )}
        </button>

        {permitRefOpen && (
          <div className="border-t border-slate-100 px-5 py-4">
            {nbSectionsQuery.isError ? (
              <ErrorBanner
                error={nbSectionsQuery.error}
                onRetry={() => void nbSectionsQuery.refetch()}
              />
            ) : nbSectionsQuery.isPending ? (
              <Skeleton className="h-28 w-full rounded-xl" />
            ) : (() => {
                const matched = (nbSectionsQuery.data?.items ?? []).filter(
                  (sec) =>
                    /투여하지\s*말|복용하지\s*말|금기|상호작용|병용/.test(
                      sec.section_title ?? "",
                    ),
                );
                if (matched.length === 0) {
                  return (
                    <p className="text-xs text-slate-500">
                      별도 분리된 금기·상호작용 문단이 없습니다. 허가사항 탭에서 전체 사용상의 주의사항을 확인하세요.
                    </p>
                  );
                }
                return (
                  <div className="divide-y divide-slate-100">
                    {matched.map((sec, idx) => (
                      <article
                        key={`${sec.section_seq ?? idx}-${sec.section_title ?? ""}`}
                        className="py-3.5 first:pt-0 last:pb-0"
                      >
                        <h4 className="text-xs font-bold text-slate-900">
                          {sec.section_title}
                        </h4>
                        {sec.content_html ? (
                          <div
                            className="mfds-doc-html mt-2 overflow-x-auto text-xs"
                            dangerouslySetInnerHTML={{
                              __html: sec.content_html,
                            }}
                          />
                        ) : (
                          <p className="mt-2 whitespace-pre-line text-xs leading-relaxed text-slate-700">
                            {sec.content}
                          </p>
                        )}
                      </article>
                    ))}
                  </div>
                );
              })()}
          </div>
        )}
      </Card>
    </div>
  );
}
