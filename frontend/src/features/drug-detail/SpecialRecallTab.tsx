import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  AlertOctagon,
  AlertTriangle,
  Award,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  ClipboardCheck,
  FileDown,
  Gavel,
  Megaphone,
  ShieldCheck,
} from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import type { DrugDetail } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Skeleton } from "@/components/ui/Skeleton";
import { cn } from "@/lib/cn";
import { formatDate, formatPrice } from "@/lib/format";
import { ExclusivityTimelineBox } from "@/features/drug-detail/ExclusivityTimelineBox";
import { parseSubstPossibleType } from "@/lib/hira";

interface SpecialRecallTabProps {
  detail: DrugDetail;
}

export function SpecialRecallTab({ detail }: SpecialRecallTabProps) {
  const f = detail.special_flags;
  const [showAllPatents, setShowAllPatents] = useState(false);
  const itemSeq = detail.item_seq;

  const shortagesQuery = useQuery({
    queryKey: queryKeys.drugs.supplyShortages(itemSeq),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/supply-shortages", {
          params: { path: { item_seq: itemSeq } },
        }),
      ).data,
  });

  const recallsQuery = useQuery({
    queryKey: queryKeys.drugs.recalls(itemSeq),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/recalls", {
          params: { path: { item_seq: itemSeq } },
        }),
      ).data,
  });

  const adminDispQuery = useQuery({
    queryKey: queryKeys.drugs.adminDispositions(itemSeq),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/admin-dispositions", {
          params: { path: { item_seq: itemSeq } },
        }),
      ).data,
  });

  const safetyLettersQuery = useQuery({
    queryKey: queryKeys.drugs.safetyLetters(itemSeq),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/safety-letters", {
          params: { path: { item_seq: itemSeq } },
        }),
      ).data,
  });

  const patentsQuery = useQuery({
    queryKey: queryKeys.drugs.patents(itemSeq),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/patents", {
          params: { path: { item_seq: itemSeq } },
        }),
      ).data,
  });

  const hasExclusivitySignal =
    detail.tab_counts.patent_count > 0 ||
    Boolean(
      f.reexam_target ||
        f.reexam_period ||
        f.data_protect_start_date ||
        f.data_protect_end_date,
    );

  const exclusivityQuery = useQuery({
    queryKey: queryKeys.drugs.exclusivity?.(itemSeq) ?? (["drugs", "detail", itemSeq, "exclusivity"] as const),
    enabled: hasExclusivitySignal,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/exclusivity", {
          params: { path: { item_seq: itemSeq } },
        }),
      ).data,
  });

  const revalsQuery = useQuery({
    queryKey: queryKeys.drugs.revaluations(itemSeq),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/revaluations", {
          params: { path: { item_seq: itemSeq } },
        }),
      ).data,
  });

  const shortageItems = shortagesQuery.data?.items ?? [];
  const recallItems = recallsQuery.data?.items ?? [];
  const adminDispItems = adminDispQuery.data?.items ?? [];
  const safetyLetterItems = safetyLettersQuery.data?.items ?? [];
  const patentItems = patentsQuery.data?.items ?? [];
  const activePatentCount = patentsQuery.data?.active_count ?? 0;
  const visiblePatents = showAllPatents ? patentItems : patentItems.slice(0, 6);
  const revalItems = revalsQuery.data?.items ?? [];

  const totalRiskCount =
    shortageItems.length +
    recallItems.length +
    adminDispItems.length +
    safetyLetterItems.length;

  const riskSummary = [
    {
      key: "shortages",
      label: "공급부족 보고",
      icon: AlertTriangle,
      count: shortageItems.length,
      pending: shortagesQuery.isPending,
      error: shortagesQuery.isError,
      urgent: Boolean(shortagesQuery.data?.has_recent_shortage),
      tone: "amber" as const,
      subLabel: shortagesQuery.data?.has_recent_shortage
        ? "최근 1년 내"
        : shortageItems.length > 0
          ? "과거 이력"
          : "이력 없음",
    },
    {
      key: "recalls",
      label: "회수 · 판매중지",
      icon: AlertOctagon,
      count: recallItems.length,
      pending: recallsQuery.isPending,
      error: recallsQuery.isError,
      urgent: Boolean(recallsQuery.data?.has_active_recall),
      tone: "rose" as const,
      subLabel: recallsQuery.data?.has_active_recall
        ? "진행 중"
        : recallItems.length > 0
          ? "종료 이력"
          : "이력 없음",
    },
    {
      key: "admin",
      label: "행정처분",
      icon: Gavel,
      count: adminDispItems.length,
      pending: adminDispQuery.isPending,
      error: adminDispQuery.isError,
      urgent: Boolean(adminDispQuery.data?.has_active_disposition),
      tone: "rose" as const,
      subLabel: adminDispQuery.data?.has_active_disposition
        ? "공개 중"
        : adminDispItems.length > 0
          ? "공개 종료"
          : "이력 없음",
    },
    {
      key: "letters",
      label: "안전성 서한",
      icon: Megaphone,
      count: safetyLetterItems.length,
      pending: safetyLettersQuery.isPending,
      error: safetyLettersQuery.isError,
      urgent: safetyLetterItems.length > 0,
      tone: "amber" as const,
      subLabel: safetyLetterItems.length > 0 ? "연관 서한" : "이력 없음",
    },
  ];

  const designationItems: ReadonlyArray<{
    label: string;
    shortLabel: string;
    active: boolean;
    value: string;
    tone: "emerald" | "amber" | "rose" | "violet" | "blue" | "sky";
  }> = [
    {
      label: "생물학적동등성",
      shortLabel: "생동성",
      active: f.is_bioeq,
      value: `인정${f.bioeq_notice_date ? ` (${formatDate(f.bioeq_notice_date)})` : ""}`,
      tone: "emerald",
    },
    {
      label: "대조약 지정",
      shortLabel: "대조약",
      active: f.is_comp_drug,
      value: `${f.comp_drug_type ?? "대조약"}${f.comp_notice_date ? ` (${formatDate(f.comp_notice_date)})` : ""}`,
      tone: "violet",
    },
    {
      label: "공급중단 보고대상",
      shortLabel: "공급중단 보고대상",
      active: Boolean(f.is_supply_report_target),
      value: `의무보고 지정${f.supply_report_year ? ` (${f.supply_report_year}년 공고)` : ""}`,
      tone: "sky",
    },
    {
      label: "대체조제 가능 구분",
      shortLabel: "대체조제",
      active: Boolean(f.subst_possible_type),
      value: parseSubstPossibleType(f.subst_possible_type)?.label ?? "",
      tone: "blue",
    },
    {
      label: "마약류 · 향정신성",
      shortLabel: "마약류·향정",
      active: f.is_narcotic,
      value: f.narcotic_kind ?? "마약류 지정",
      tone: "rose",
    },
    {
      label: "희귀의약품",
      shortLabel: "희귀",
      active: f.is_rare_drug,
      value: "희귀의약품 지정",
      tone: "amber",
    },
    {
      label: "안전상비의약품",
      shortLabel: "안전상비",
      active: f.is_safety_otc,
      value: "편의점 판매 지정",
      tone: "emerald",
    },
    {
      label: "특수의약품 지정",
      shortLabel: "특수의약품",
      active: f.is_special_drug,
      value: "지정 품목",
      tone: "blue",
    },
    {
      label: "신약 지정",
      shortLabel: "신약",
      active: f.is_new_drug,
      value: f.new_drug_class ?? "신약",
      tone: "violet",
    },
    {
      label: "퇴장방지의약품",
      shortLabel: "퇴장방지",
      active: Boolean(f.low_price_ess_type),
      value: f.low_price_ess_type
        ? `${f.low_price_ess_type}${f.low_price_ess_add_price ? ` (+${formatPrice(f.low_price_ess_add_price)})` : ""}`
        : "",
      tone: "blue",
    },
    {
      label: "재심사 · 자료보호",
      shortLabel: "재심사·자료보호",
      active: Boolean(
        f.reexam_target || f.data_protect_start_date || f.data_protect_end_date,
      ),
      value: f.reexam_target
        ? `${f.reexam_target}${f.reexam_period ? ` (${f.reexam_period})` : ""}`
        : `${formatDate(f.data_protect_start_date)} ~ ${formatDate(f.data_protect_end_date)}`,
      tone: "amber",
    },
  ];

  const activeDesignations = designationItems.filter((item) => item.active);
  const inactiveDesignations = designationItems.filter((item) => !item.active);

  const bothIpEmpty =
    !patentsQuery.isPending &&
    !patentsQuery.isError &&
    !revalsQuery.isPending &&
    !revalsQuery.isError &&
    patentItems.length === 0 &&
    revalItems.length === 0 &&
    !hasExclusivitySignal;

  return (
    <div className="space-y-5">
      {/* 1. 안전 · 수급 이력 통합 카드 (4칸 통일 상태 스트립 + 1건 이상 항목만 상세 펼침) */}
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <ShieldCheck className="h-4 w-4 text-brand-600" />
            안전 · 수급 이력
            {totalRiskCount > 0 ? (
              <Badge variant="amber">{totalRiskCount}건</Badge>
            ) : (
              <span className="text-xs font-medium text-slate-400">
                특이 이력 없음
              </span>
            )}
          </h3>
        </div>

        <div className="mt-4 grid grid-cols-2 gap-2.5 lg:grid-cols-4">
          {riskSummary.map((item) => {
            const Icon = item.icon;
            const hasItems = item.count > 0;
            return (
              <div
                key={item.key}
                className={cn(
                  "rounded-xl border px-3.5 py-3 transition",
                  hasItems && item.urgent
                    ? item.tone === "rose"
                      ? "border-rose-300/70 bg-rose-500/8"
                      : "border-amber-300/70 bg-amber-500/8"
                    : hasItems
                      ? "border-line bg-slate-50/90"
                      : "border-transparent bg-slate-50/90",
                )}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1.5 text-[11px] font-medium text-slate-500">
                    <Icon
                      className={cn(
                        "h-3.5 w-3.5",
                        hasItems && item.urgent
                          ? item.tone === "rose"
                            ? "text-rose-500"
                            : "text-amber-500"
                          : "text-slate-400",
                      )}
                    />
                    {item.label}
                  </span>
                </div>
                <div className="mt-1.5 flex items-baseline justify-between gap-2">
                  {item.pending ? (
                    <span className="text-xs text-slate-400">조회 중…</span>
                  ) : item.error ? (
                    <span className="text-xs font-medium text-rose-500">
                      조회 실패
                    </span>
                  ) : hasItems ? (
                    <>
                      <Badge
                        variant={item.urgent ? item.tone : "slate"}
                        emphasis={item.urgent ? "solid" : "soft"}
                      >
                        {item.count}건
                      </Badge>
                      <span className="text-[11px] text-slate-500">
                        {item.subLabel}
                      </span>
                    </>
                  ) : (
                    <span className="text-xs font-medium text-slate-400">
                      없음
                    </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        {/* 조회 실패가 있는 쿼리만 재시도 배너 표시 */}
        {(shortagesQuery.isError ||
          recallsQuery.isError ||
          adminDispQuery.isError ||
          safetyLettersQuery.isError) && (
          <div className="mt-4 space-y-2">
            {shortagesQuery.isError && (
              <ErrorBanner
                error={shortagesQuery.error}
                onRetry={() => void shortagesQuery.refetch()}
              />
            )}
            {recallsQuery.isError && (
              <ErrorBanner
                error={recallsQuery.error}
                onRetry={() => void recallsQuery.refetch()}
              />
            )}
            {adminDispQuery.isError && (
              <ErrorBanner
                error={adminDispQuery.error}
                onRetry={() => void adminDispQuery.refetch()}
              />
            )}
            {safetyLettersQuery.isError && (
              <ErrorBanner
                error={safetyLettersQuery.error}
                onRetry={() => void safetyLettersQuery.refetch()}
              />
            )}
          </div>
        )}

        {/* 1건 이상 존재하는 이력만 상세 섹션 자동 펼침 */}
        {totalRiskCount > 0 && (
          <div className="mt-5 divide-y divide-slate-100 border-t border-slate-100">
            {recallItems.length > 0 && (
              <section className="py-4 first:pt-4 last:pb-0">
                <h4 className="mb-3 flex items-center gap-1.5 text-xs font-bold text-slate-800">
                  <AlertOctagon className="h-3.5 w-3.5 text-rose-600" />
                  위해의약품 회수 · 판매중지 ({recallItems.length}건)
                </h4>
                <div className="space-y-2.5">
                  {recallItems.map((rec) => (
                    <div
                      key={rec.recall_key}
                      className="rounded-xl border border-rose-200 bg-rose-50/40 p-3.5 text-xs"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <Badge
                            variant={rec.is_active ? "rose" : "slate"}
                            emphasis={rec.is_active ? "solid" : "soft"}
                          >
                            {rec.is_active ? "진행 중" : "종료"}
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
                        <p className="mt-2 text-slate-600">
                          비고: {rec.remark}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              </section>
            )}

            {shortageItems.length > 0 && (
              <section className="py-4 first:pt-4 last:pb-0">
                <h4 className="mb-3 flex items-center gap-1.5 text-xs font-bold text-slate-800">
                  <AlertTriangle className="h-3.5 w-3.5 text-amber-600" />
                  식약처 공급부족 보고 ({shortageItems.length}건)
                </h4>
                <div className="space-y-2.5">
                  {shortageItems.map((sh) => (
                    <div
                      key={sh.shortage_key}
                      className="rounded-xl border border-amber-200/80 bg-amber-50/35 p-3.5 text-xs"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <Badge
                            variant={sh.is_recent ? "amber" : "slate"}
                            emphasis={sh.is_recent ? "solid" : "soft"}
                          >
                            {sh.is_recent ? "최근 1년 내 보고" : "과거 보고 이력"}
                          </Badge>
                          <span className="font-bold text-slate-900">
                            {sh.item_name ?? detail.item_name}
                          </span>
                        </div>
                        <span className="font-mono text-slate-500">
                          보고일 {formatDate(sh.report_date)}
                        </span>
                      </div>
                      {sh.std_codes_raw && (
                        <p className="mt-2 break-all font-mono text-[11px] text-slate-500">
                          표준코드: {sh.std_codes_raw}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              </section>
            )}

            {adminDispItems.length > 0 && (
              <section className="py-4 first:pt-4 last:pb-0">
                <h4 className="mb-3 flex items-center gap-1.5 text-xs font-bold text-slate-800">
                  <Gavel className="h-3.5 w-3.5 text-rose-600" />
                  식약처 행정처분 ({adminDispItems.length}건)
                </h4>
                <div className="space-y-2.5">
                  {adminDispItems.map((ad) => (
                    <article
                      key={ad.adm_disps_seq}
                      className="rounded-xl border border-rose-200/80 bg-rose-50/30 p-3.5 text-xs"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <Badge
                            variant={ad.is_active ? "rose" : "slate"}
                            emphasis={ad.is_active ? "solid" : "soft"}
                          >
                            {ad.is_active ? "공개 중" : "공개 종료"}
                          </Badge>
                          <span className="font-mono text-slate-500">
                            #{ad.adm_disps_seq}
                          </span>
                        </div>
                        <span className="font-mono text-slate-500">
                          처분일 {formatDate(ad.settle_date)}
                          {ad.open_end_date
                            ? ` ~ ${formatDate(ad.open_end_date)}`
                            : ""}
                        </span>
                      </div>
                      {ad.disposition_detail && (
                        <p className="mt-2 whitespace-pre-line font-semibold leading-relaxed text-slate-900">
                          {ad.disposition_detail}
                        </p>
                      )}
                      {ad.violated_law && (
                        <p className="mt-1.5 whitespace-pre-line leading-relaxed text-slate-600">
                          {ad.violated_law}
                        </p>
                      )}
                    </article>
                  ))}
                </div>
              </section>
            )}

            {safetyLetterItems.length > 0 && (
              <section className="py-4 first:pt-4 last:pb-0">
                <h4 className="mb-3 flex items-center gap-1.5 text-xs font-bold text-slate-800">
                  <Megaphone className="h-3.5 w-3.5 text-amber-600" />
                  식약처 안전성 서한 · 속보 ({safetyLetterItems.length}건)
                </h4>
                <div className="space-y-2.5">
                  {safetyLetterItems.map((sl) => (
                    <article
                      key={sl.letter_no}
                      className="rounded-xl border border-amber-200 bg-amber-50/40 p-3.5 text-xs"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <Badge variant="amber" emphasis="solid">
                            {sl.div_name ?? "안전성서한"}
                          </Badge>
                          <Badge variant="slate">
                            {sl.match_type === "ITEM_NAME"
                              ? "제품명"
                              : "주성분"}
                            : {sl.matched_term}
                          </Badge>
                          <span className="font-bold text-slate-900">
                            {sl.title}
                          </span>
                        </div>
                        <span className="font-mono text-slate-500">
                          {formatDate(sl.notice_date)}
                          {sl.dept_name ? ` · ${sl.dept_name}` : ""}
                        </span>
                      </div>
                      {(sl.summary || sl.content) && (
                        <p className="mt-2 whitespace-pre-line leading-relaxed text-slate-700">
                          {sl.summary ?? sl.content}
                        </p>
                      )}
                      {sl.attach_file_url && (
                        <div className="mt-2.5">
                          <a
                            href={sl.attach_file_url}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1.5 rounded-lg border border-amber-300 bg-white px-2.5 py-1 font-semibold text-amber-900 transition hover:bg-amber-50"
                          >
                            <FileDown className="h-3.5 w-3.5" />
                            식약처 서한 원문
                          </a>
                        </div>
                      )}
                    </article>
                  ))}
                </div>
              </section>
            )}
          </div>
        )}
      </Card>

      {/* 2. 지정 · 규제 현황 (유효 항목만 요약 스트립 강조 + 해당 없음은 하단 1줄 압축) */}
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <CheckCircle2 className="h-4 w-4 text-brand-600" />
            지정 · 규제 현황
          </h3>
          <Badge variant={f.is_imported ? "blue" : "slate"}>
            {f.is_imported ? "수입 품목" : "국내 제조"}
          </Badge>
        </div>

        <div className="mt-4 space-y-3">
          {activeDesignations.length > 0 ? (
            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
              {activeDesignations.map((item) => (
                <div
                  key={item.label}
                  className="rounded-xl bg-slate-50/90 px-4 py-3"
                >
                  <p className="text-[11px] font-medium text-slate-400">
                    {item.label}
                  </p>
                  <div className="mt-1.5">
                    <Badge
                      variant={item.tone}
                      emphasis={item.tone === "rose" ? "solid" : "soft"}
                    >
                      {item.value}
                    </Badge>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="rounded-xl bg-slate-50/80 px-4 py-3 text-xs text-slate-500">
              별도 지정된 특수·수급 규제 항목이 없습니다.
            </p>
          )}

          {inactiveDesignations.length > 0 && (
            <p className="text-[11px] leading-relaxed text-slate-400">
              해당 없음:{" "}
              {inactiveDesignations.map((item) => item.shortLabel).join(" · ")}
            </p>
          )}
        </div>
      </Card>

      {/* 3. 특허 · 재평가 통합 카드 */}
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Award className="h-4 w-4 text-brand-600" />
            등재특허 · 재평가
          </h3>
          <div className="flex flex-wrap items-center gap-1.5">
            {patentItems.length > 0 && (
              <Badge variant="blue">특허 {patentItems.length}건</Badge>
            )}
            {activePatentCount > 0 && (
              <Badge variant="emerald" dot>
                존속 {activePatentCount}건
              </Badge>
            )}
            {revalItems.length > 0 && (
              <Badge variant="slate">재평가 {revalItems.length}건</Badge>
            )}
          </div>
        </div>

        <div className="mt-4">
          {exclusivityQuery.data?.has_any_exclusivity && (
            <ExclusivityTimelineBox exclusivity={exclusivityQuery.data} />
          )}
          {bothIpEmpty ? (
            <p className="rounded-xl bg-slate-50/80 px-4 py-3 text-xs text-slate-500">
              등록된 의약품 등재특허 및 재평가 이력이 없습니다.
            </p>
          ) : (
            <div className="divide-y divide-slate-100">
              {/* 등재특허 섹션 */}
              <section className="pb-4 first:pt-0">
                <div className="flex items-center justify-between gap-2">
                  <h4 className="flex items-center gap-1.5 text-xs font-bold text-slate-700">
                    <Award className="h-3.5 w-3.5 text-slate-400" />
                    식약처 등재특허
                  </h4>
                  {!patentsQuery.isPending &&
                    !patentsQuery.isError &&
                    patentItems.length === 0 && (
                      <span className="text-xs text-slate-400">없음</span>
                    )}
                </div>

                {patentsQuery.isError ? (
                  <div className="mt-2.5">
                    <ErrorBanner
                      error={patentsQuery.error}
                      onRetry={() => void patentsQuery.refetch()}
                    />
                  </div>
                ) : patentsQuery.isPending ? (
                  <Skeleton className="mt-2.5 h-16 w-full rounded-xl" />
                ) : patentItems.length > 0 ? (
                  <div className="mt-3 space-y-2.5">
                    {visiblePatents.map((pt) => (
                      <article
                        key={pt.record_key}
                        className="rounded-xl border border-line bg-surface-card p-3.5 text-xs"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <Badge
                              variant={
                                pt.is_active_patent ? "emerald" : "slate"
                              }
                              dot={pt.is_active_patent}
                            >
                              {pt.is_active_patent
                                ? "존속 중"
                                : (pt.patent_status ?? "만료")}
                            </Badge>
                            {pt.page_category && (
                              <Badge variant="blue">{pt.page_category}</Badge>
                            )}
                            {pt.patent_type && (
                              <Badge variant="violet">{pt.patent_type}</Badge>
                            )}
                            <span className="font-mono font-bold text-slate-900">
                              {pt.patent_no ?? "-"}
                            </span>
                          </div>
                          {(pt.patent_reg_date || pt.patent_end_date) && (
                            <span className="font-mono text-slate-500">
                              {pt.patent_reg_date
                                ? `등록 ${formatDate(pt.patent_reg_date)}`
                                : ""}
                              {pt.patent_reg_date && pt.patent_end_date
                                ? " ~ "
                                : ""}
                              {pt.patent_end_date
                                ? `만료 ${formatDate(pt.patent_end_date)}`
                                : ""}
                            </span>
                          )}
                        </div>
                        {pt.invention_title && (
                          <p className="mt-2 font-semibold leading-relaxed text-slate-800">
                            {pt.invention_title}
                          </p>
                        )}
                        {pt.patentee && (
                          <p className="mt-1 text-slate-500">
                            특허권자: {pt.patentee}
                          </p>
                        )}
                      </article>
                    ))}
                    {patentItems.length > 6 && (
                      <button
                        type="button"
                        onClick={() => setShowAllPatents((prev) => !prev)}
                        className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50/70 py-2 text-xs font-bold text-slate-700 transition hover:bg-slate-100"
                      >
                        {showAllPatents ? (
                          <>
                            특허 목록 접기
                            <ChevronUp className="h-3.5 w-3.5" />
                          </>
                        ) : (
                          <>
                            특허 {patentItems.length - 6}건 더보기 (전체{" "}
                            {patentItems.length}건)
                            <ChevronDown className="h-3.5 w-3.5" />
                          </>
                        )}
                      </button>
                    )}
                  </div>
                ) : null}
              </section>

              {/* 의약품 재평가 섹션 */}
              <section className="pt-4">
                <div className="flex items-center justify-between gap-2">
                  <h4 className="flex items-center gap-1.5 text-xs font-bold text-slate-700">
                    <ClipboardCheck className="h-3.5 w-3.5 text-slate-400" />
                    의약품 재평가 이력
                  </h4>
                  {!revalsQuery.isPending &&
                    !revalsQuery.isError &&
                    revalItems.length === 0 && (
                      <span className="text-xs text-slate-400">없음</span>
                    )}
                </div>

                {revalsQuery.isError ? (
                  <div className="mt-2.5">
                    <ErrorBanner
                      error={revalsQuery.error}
                      onRetry={() => void revalsQuery.refetch()}
                    />
                  </div>
                ) : revalsQuery.isPending ? (
                  <Skeleton className="mt-2.5 h-12 w-full rounded-xl" />
                ) : revalItems.length > 0 ? (
                  <div className="mt-3 divide-y divide-slate-100 rounded-xl bg-slate-50/70">
                    {revalItems.map((rv) => (
                      <div
                        key={rv.reval_key}
                        className="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2.5 text-xs"
                      >
                        <div className="flex flex-wrap items-center gap-2">
                          {rv.reeval_year && (
                            <Badge variant="blue">{rv.reeval_year}년</Badge>
                          )}
                          <span className="font-semibold text-slate-800">
                            {rv.reeval_type ?? "의약품 재평가"}
                          </span>
                          {rv.class_name && (
                            <span className="text-slate-500">
                              · {rv.class_name}
                            </span>
                          )}
                        </div>
                        {rv.result_date && (
                          <span className="font-mono text-slate-500">
                            결과일 {formatDate(rv.result_date)}
                          </span>
                        )}
                      </div>
                    ))}
                  </div>
                ) : null}
              </section>
            </div>
          )}
        </div>
      </Card>
    </div>
  );
}
