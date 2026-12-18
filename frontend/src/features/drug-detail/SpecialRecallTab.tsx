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
import { formatDate, formatPrice } from "@/lib/format";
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

  const rows: ReadonlyArray<{
    label: string;
    active: boolean;
    value: string;
    tone: "emerald" | "amber" | "rose" | "violet" | "blue" | "sky";
  }> = [
    {
      label: "생물학적동등성(생동성)",
      active: f.is_bioeq,
      value: f.is_bioeq
        ? `인정${f.bioeq_notice_date ? ` (${formatDate(f.bioeq_notice_date)})` : ""}`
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
      label: "생산·수입·공급중단 보고대상",
      active: Boolean(f.is_supply_report_target),
      value: f.is_supply_report_target
        ? `의무보고 지정${f.supply_report_year ? ` (${f.supply_report_year}년 공고)` : ""}`
        : "해당 없음",
      tone: "sky",
    },
    {
      label: "대체조제 가능 구분",
      active: Boolean(f.subst_possible_type),
      value: parseSubstPossibleType(f.subst_possible_type)?.label ?? "해당 없음",
      tone: "blue",
    },
    {
      label: "안전상비의약품",
      active: f.is_safety_otc,
      value: f.is_safety_otc ? "편의점 판매 지정" : "해당 없음",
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
        ? `${f.low_price_ess_type}${f.low_price_ess_add_price ? ` (+${formatPrice(f.low_price_ess_add_price)})` : ""}`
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
      label: "재심사 · 자료보호기간",
      active: Boolean(
        f.reexam_target || f.data_protect_start_date || f.data_protect_end_date,
      ),
      value: f.reexam_target
        ? `${f.reexam_target}${f.reexam_period ? ` (${f.reexam_period})` : ""}`
        : f.data_protect_start_date || f.data_protect_end_date
          ? `${formatDate(f.data_protect_start_date)} ~ ${formatDate(f.data_protect_end_date)}`
          : "해당 없음",
      tone: "amber",
    },
  ];

  return (
    <div className="space-y-5">
      {/* 1. 특수의약품 · 수급관리 지정 현황 */}
      <Card>
        <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
          <CheckCircle2 className="h-4 w-4 text-brand-600" />
          특수의약품 · 수급관리 지정 현황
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
                  <Badge
                    variant={r.tone}
                    emphasis={r.tone === "rose" ? "solid" : "soft"}
                  >
                    {r.value}
                  </Badge>
                ) : (
                  <span className="text-xs font-medium text-slate-400">
                    {r.value}
                  </span>
                )}
              </div>
            </div>
          ))}
        </div>
      </Card>

      {/* 2. 식약처 의약품 공급부족 보고 이력 */}
      <Card>
        <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
          <AlertTriangle className="h-4 w-4 text-amber-600" />
          식약처 의약품 공급부족 보고 이력
          {shortageItems.length > 0 && (
            <Badge
              variant={
                shortagesQuery.data?.has_recent_shortage ? "amber" : "slate"
              }
              emphasis={
                shortagesQuery.data?.has_recent_shortage ? "solid" : "soft"
              }
            >
              {shortageItems.length}건
            </Badge>
          )}
        </h3>
        <div className="mt-4">
          {shortagesQuery.isError ? (
            <ErrorBanner
              error={shortagesQuery.error}
              onRetry={() => void shortagesQuery.refetch()}
            />
          ) : shortagesQuery.isPending ? (
            <Skeleton className="h-20 w-full rounded-xl" />
          ) : shortageItems.length === 0 ? (
            <div className="flex items-center gap-2.5 rounded-xl bg-slate-50 px-4 py-3.5 text-sm font-medium text-slate-600">
              <ShieldCheck className="h-5 w-5 text-emerald-600" />
              등록된 식약처 공급부족 보고 이력이 없습니다.
            </div>
          ) : (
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
          )}
        </div>
      </Card>

      {/* 3. 위해의약품 회수·판매중지 이력 */}
      <Card>
        <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
          <AlertOctagon className="h-4 w-4 text-rose-600" />
          위해의약품 회수 · 판매중지 이력
          {recallItems.length > 0 && (
            <Badge
              variant={recallsQuery.data?.has_active_recall ? "rose" : "slate"}
              emphasis={recallsQuery.data?.has_active_recall ? "solid" : "soft"}
            >
              {recallItems.length}건
            </Badge>
          )}
        </h3>

        <div className="mt-4">
          {recallsQuery.isError ? (
            <ErrorBanner
              error={recallsQuery.error}
              onRetry={() => void recallsQuery.refetch()}
            />
          ) : recallsQuery.isPending ? (
            <Skeleton className="h-28 w-full rounded-xl" />
          ) : recallItems.length === 0 ? (
            <div className="flex items-center gap-2.5 rounded-xl bg-emerald-50/70 px-4 py-3.5 text-sm font-medium text-emerald-800">
              <ShieldCheck className="h-5 w-5 text-emerald-600" />
              등록된 회수·판매중지 이력이 없습니다.
            </div>
          ) : (
            <div className="space-y-3">
              {recallItems.map((rec) => (
                <div
                  key={rec.recall_key}
                  className="rounded-xl border border-rose-200 bg-rose-50/40 p-4 text-xs"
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
                    <p className="mt-2 text-slate-600">비고: {rec.remark}</p>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </Card>

      {/* 4. 식약처 의약품 행정처분 이력 */}
      <Card>
        <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
          <Gavel className="h-4 w-4 text-rose-600" />
          식약처 의약품 행정처분 이력
          {adminDispItems.length > 0 && (
            <Badge
              variant={
                adminDispQuery.data?.has_active_disposition ? "rose" : "slate"
              }
              emphasis={
                adminDispQuery.data?.has_active_disposition ? "solid" : "soft"
              }
            >
              {adminDispItems.length}건
            </Badge>
          )}
        </h3>
        <div className="mt-4">
          {adminDispQuery.isError ? (
            <ErrorBanner
              error={adminDispQuery.error}
              onRetry={() => void adminDispQuery.refetch()}
            />
          ) : adminDispQuery.isPending ? (
            <Skeleton className="h-20 w-full rounded-xl" />
          ) : adminDispItems.length === 0 ? (
            <div className="flex items-center gap-2.5 rounded-xl bg-slate-50 px-4 py-3.5 text-sm font-medium text-slate-600">
              <ShieldCheck className="h-5 w-5 text-emerald-600" />
              연관된 식약처 행정처분 이력이 없습니다.
            </div>
          ) : (
            <div className="space-y-3">
              {adminDispItems.map((ad) => (
                <article
                  key={ad.adm_disps_seq}
                  className="rounded-xl border border-rose-200/80 bg-rose-50/30 p-4 text-xs"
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
          )}
        </div>
      </Card>

      {/* 5. 식약처 의약품 안전성 서한·속보 */}
      <Card>
        <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
          <Megaphone className="h-4 w-4 text-amber-600" />
          식약처 의약품 안전성 서한 · 속보
          {safetyLetterItems.length > 0 && (
            <Badge variant="amber">{safetyLetterItems.length}건</Badge>
          )}
        </h3>
        <div className="mt-4">
          {safetyLettersQuery.isError ? (
            <ErrorBanner
              error={safetyLettersQuery.error}
              onRetry={() => void safetyLettersQuery.refetch()}
            />
          ) : safetyLettersQuery.isPending ? (
            <Skeleton className="h-24 w-full rounded-xl" />
          ) : safetyLetterItems.length === 0 ? (
            <div className="flex items-center gap-2.5 rounded-xl bg-slate-50 px-4 py-3.5 text-sm font-medium text-slate-600">
              <ShieldCheck className="h-5 w-5 text-emerald-600" />
              연관된 식약처 안전성 서한·속보가 없습니다.
            </div>
          ) : (
            <div className="space-y-3">
              {safetyLetterItems.map((sl) => (
                <article
                  key={sl.letter_no}
                  className="rounded-xl border border-amber-200 bg-amber-50/40 p-4 text-xs"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Badge variant="amber" emphasis="solid">
                        {sl.div_name ?? "안전성서한"}
                      </Badge>
                      <Badge variant="slate">
                        {sl.match_type === "ITEM_NAME" ? "제품명" : "주성분"}:{" "}
                        {sl.matched_term}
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
                    <p className="mt-2.5 whitespace-pre-line leading-relaxed text-slate-700">
                      {sl.summary ?? sl.content}
                    </p>
                  )}
                  {sl.attach_file_url && (
                    <div className="mt-3">
                      <a
                        href={sl.attach_file_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1.5 rounded-lg border border-amber-300 bg-white px-3 py-1.5 font-semibold text-amber-900 transition hover:bg-amber-50"
                      >
                        <FileDown className="h-3.5 w-3.5" />
                        식약처 서한 원문 다운로드
                      </a>
                    </div>
                  )}
                </article>
              ))}
            </div>
          )}
        </div>
      </Card>

      {/* 6. 식약처 등재특허 · 존속기간 현황 */}
      <Card>
        <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
          <Award className="h-4 w-4 text-brand-600" />
          식약처 등재특허 · 존속기간 현황
          {patentItems.length > 0 && (
            <>
              <Badge variant="blue">{patentItems.length}건</Badge>
              {activePatentCount > 0 && (
                <Badge variant="emerald" dot>
                  존속 {activePatentCount}건
                </Badge>
              )}
            </>
          )}
        </h3>
        <div className="mt-4">
          {patentsQuery.isError ? (
            <ErrorBanner
              error={patentsQuery.error}
              onRetry={() => void patentsQuery.refetch()}
            />
          ) : patentsQuery.isPending ? (
            <Skeleton className="h-24 w-full rounded-xl" />
          ) : patentItems.length === 0 ? (
            <p className="rounded-xl bg-slate-50 px-4 py-3.5 text-xs text-slate-500">
              등재된 의약품 특허 정보가 없습니다.
            </p>
          ) : (
            <div className="space-y-2.5">
              {visiblePatents.map((pt) => (
                <article
                  key={pt.record_key}
                  className="rounded-xl border border-line bg-surface-card p-3.5 text-xs"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Badge
                        variant={pt.is_active_patent ? "emerald" : "slate"}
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
                    <span className="font-mono text-slate-500">
                      {pt.patent_reg_date
                        ? `등록 ${formatDate(pt.patent_reg_date)}`
                        : ""}
                      {pt.patent_reg_date && pt.patent_end_date ? " ~ " : ""}
                      {pt.patent_end_date
                        ? `만료 ${formatDate(pt.patent_end_date)}`
                        : ""}
                    </span>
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
                  className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50/70 py-2.5 text-xs font-bold text-slate-700 transition hover:bg-slate-100"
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
          )}
        </div>
      </Card>

      {/* 7. 의약품 재평가 결과 이력 */}
      <Card>
        <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
          <ClipboardCheck className="h-4 w-4 text-brand-600" />
          식약처 의약품 재평가 이력
          {revalItems.length > 0 && (
            <Badge variant="slate">{revalItems.length}건</Badge>
          )}
        </h3>
        <div className="mt-4">
          {revalsQuery.isError ? (
            <ErrorBanner
              error={revalsQuery.error}
              onRetry={() => void revalsQuery.refetch()}
            />
          ) : revalsQuery.isPending ? (
            <Skeleton className="h-20 w-full rounded-xl" />
          ) : revalItems.length === 0 ? (
            <p className="rounded-xl bg-slate-50 px-4 py-3.5 text-xs text-slate-500">
              등록된 의약품 재평가 이력이 없습니다.
            </p>
          ) : (
            <div className="divide-y divide-slate-100 rounded-xl border border-line">
              {revalItems.map((rv) => (
                <div
                  key={rv.reval_key}
                  className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 text-xs"
                >
                  <div className="flex flex-wrap items-center gap-2">
                    {rv.reeval_year && (
                      <Badge variant="blue">{rv.reeval_year}년</Badge>
                    )}
                    <span className="font-semibold text-slate-800">
                      {rv.reeval_type ?? "의약품 재평가"}
                    </span>
                    {rv.class_name && (
                      <span className="text-slate-500">· {rv.class_name}</span>
                    )}
                  </div>
                  <span className="font-mono text-slate-500">
                    결과일 {formatDate(rv.result_date)}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </Card>
    </div>
  );
}
