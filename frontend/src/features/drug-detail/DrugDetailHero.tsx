import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  AlertOctagon,
  AlertTriangle,
  ArrowLeft,
  Check,
  Copy,
  ExternalLink,
  FileText,
  GitCompareArrows,
  Maximize2,
  Printer,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import type { DrugDetail } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { DrugThumb } from "@/components/ui/DrugThumb";
import { DrugImageDialog } from "@/features/drug-detail/DrugImageDialog";
import { cn } from "@/lib/cn";
import { formatDate, formatPrice } from "@/lib/format";
import { getMfdsItemDetailUrl } from "@/lib/mfds";
import {
  MAX_COMPARE_ITEMS,
  MAX_DUR_ITEMS,
  useTrayStore,
} from "@/stores/useTrayStore";

export type DetailSectionKey =
  | "permit"
  | "guide"
  | "ingredients"
  | "dur"
  | "reimbursement"
  | "diseases"
  | "special";

interface DrugDetailHeroProps {
  detail: DrugDetail;
  onNavigateToSection: (section: DetailSectionKey) => void;
  onNavigateToAlternatives?: () => void;
}

export function DrugDetailHero({
  detail,
  onNavigateToSection,
  onNavigateToAlternatives,
}: DrugDetailHeroProps) {
  const navigate = useNavigate();
  const [notice, setNotice] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [imageDialogOpen, setImageDialogOpen] = useState(false);

  const inCompare = useTrayStore((s) =>
    s.compareItems.some((i) => i.item_seq === detail.item_seq),
  );
  const inDur = useTrayStore((s) =>
    s.durItems.some((i) => i.item_seq === detail.item_seq),
  );
  const toggleCompare = useTrayStore((s) => s.toggleCompare);
  const toggleDur = useTrayStore((s) => s.toggleDur);

  const trayItem = {
    item_seq: detail.item_seq,
    item_name: detail.item_name,
    entp_name: detail.entp_name,
    etc_otc_name: detail.etc_otc_name,
    item_image: detail.item_image,
  };

  const mfdsDetailUrl = getMfdsItemDetailUrl(detail.item_seq);
  const fullImageUrl = detail.big_image_url || detail.item_image;
  const etcShort =
    detail.etc_otc_name === "전문의약품"
      ? "전문"
      : detail.etc_otc_name === "일반의약품"
        ? "일반"
        : detail.etc_otc_name;

  function handleCopyLink() {
    void navigator.clipboard.writeText(window.location.href).then(() => {
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    });
  }

  return (
    <div className="space-y-3.5">
      <div className="no-print flex items-center justify-between gap-3">
        <button
          type="button"
          onClick={() => {
            if (window.history.length > 1) {
              navigate(-1);
            } else {
              navigate("/drugs");
            }
          }}
          className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-slate-700 shadow-2xs transition hover:border-slate-300 hover:bg-slate-50"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          검색결과로 돌아가기
        </button>

        <span className="font-mono text-xs text-slate-400">
          품목코드 {detail.item_seq}
        </span>
      </div>

      {detail.safety_brief.has_active_recall && (
        <div
          role="alert"
          className="flex flex-col gap-3 rounded-2xl border border-rose-300 bg-rose-50 px-5 py-3.5 sm:flex-row sm:items-center sm:justify-between"
        >
          <div className="flex items-start gap-3">
            <AlertOctagon className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
            <div>
              <p className="text-sm font-bold text-rose-900">
                활성 회수 · 판매중지 명령이 등록된 품목입니다
              </p>
              <p className="mt-0.5 text-xs text-rose-700">
                회수 이력 {detail.safety_brief.recall_count}건
                {detail.safety_brief.latest_recall_date
                  ? ` · 최근 명령일 ${formatDate(detail.safety_brief.latest_recall_date)}`
                  : ""}{" "}
                — 제조번호(Lot)와 사용기한을 확인하세요.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => onNavigateToSection("special")}
            className="no-print shrink-0 rounded-xl bg-rose-600 px-3.5 py-2 text-xs font-bold text-white transition hover:bg-rose-700"
          >
            회수 내역 보기
          </button>
        </div>
      )}

      {detail.safety_brief.has_recent_supply_shortage && (
        <div
          role="status"
          className="flex flex-col gap-3 rounded-2xl border border-amber-300 bg-amber-50/90 px-5 py-3.5 sm:flex-row sm:items-center sm:justify-between"
        >
          <div className="flex items-start gap-3">
            <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
            <div>
              <p className="text-sm font-bold text-amber-900">
                최근 1년 내 식약처 공급부족 보고가 접수된 품목입니다
              </p>
              <p className="mt-0.5 text-xs text-amber-800">
                최근 보고일{" "}
                {formatDate(detail.safety_brief.latest_supply_shortage_date)} ·
                누적 보고 {detail.safety_brief.supply_shortage_count}건
              </p>
            </div>
          </div>
          <div className="no-print flex shrink-0 flex-wrap items-center gap-2">
            {onNavigateToAlternatives && (
              <button
                type="button"
                onClick={onNavigateToAlternatives}
                className="rounded-xl border border-amber-300 bg-white px-3 py-1.5 text-xs font-bold text-amber-900 transition hover:bg-amber-100/60"
              >
                대체·묶음약 확인
              </button>
            )}
            <button
              type="button"
              onClick={() => onNavigateToSection("special")}
              className="rounded-xl bg-amber-600 px-3 py-1.5 text-xs font-bold text-white transition hover:bg-amber-700"
            >
              보고 이력
            </button>
          </div>
        </div>
      )}

      <Card>
        <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
          <div className="flex min-w-0 items-start gap-3 sm:gap-4">
            <div className="shrink-0">
              {fullImageUrl ? (
                <button
                  type="button"
                  onClick={() => setImageDialogOpen(true)}
                  aria-haspopup="dialog"
                  aria-label={`${detail.item_name} 이미지 크게 보기`}
                  className="group relative block rounded-2xl focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600"
                >
                  <DrugThumb
                    src={detail.item_image ?? fullImageUrl}
                    alt={detail.item_name}
                    size="lg"
                    className="h-20 w-20 transition-shadow group-hover:ring-2 group-hover:ring-brand-300 sm:h-24 sm:w-36"
                  />
                  <span className="no-print absolute inset-0 flex items-end justify-end rounded-2xl bg-gradient-to-t from-slate-950/40 to-transparent p-1.5 opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100">
                    <Maximize2 className="h-4 w-4 text-white" />
                  </span>
                </button>
              ) : (
                <DrugThumb
                  src={detail.item_image}
                  alt={detail.item_name}
                  size="lg"
                  className="h-20 w-20 sm:h-24 sm:w-36"
                />
              )}
            </div>

            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-1.5">
                {etcShort && (
                  <Badge
                    variant={etcShort === "전문" ? "blue" : "sky"}
                    emphasis="solid"
                    size="md"
                  >
                    {etcShort}
                  </Badge>
                )}
                <Badge
                  variant={
                    detail.pay_type_label === "급여" ? "emerald" : "slate"
                  }
                  size="md"
                >
                  {detail.pay_type_label}
                  {detail.max_price && detail.max_price > 0
                    ? ` ${formatPrice(detail.max_price)}`
                    : ""}
                </Badge>
                <Badge
                  variant={detail.is_active_permit ? "emerald" : "rose"}
                  emphasis={detail.is_active_permit ? "soft" : "solid"}
                  dot={detail.is_active_permit}
                  size="md"
                >
                  {detail.is_active_permit
                    ? "정상"
                    : (detail.cancel_status ?? "중지")}
                </Badge>

                {detail.safety_brief.has_active_recall && (
                  <Badge variant="rose" emphasis="solid" size="md">
                    회수중
                  </Badge>
                )}
                {detail.safety_brief.has_recent_supply_shortage && (
                  <Badge variant="amber" emphasis="solid" size="md">
                    공급부족
                  </Badge>
                )}
                {detail.safety_brief.has_active_admin_disposition && (
                  <Badge variant="rose" emphasis="solid" size="md">
                    행정처분
                  </Badge>
                )}
                {detail.special_flags.is_narcotic && (
                  <Badge variant="rose" emphasis="solid" size="md">
                    {detail.special_flags.narcotic_kind ?? "마약류"}
                  </Badge>
                )}

                {detail.special_flags.is_comp_drug && (
                  <Badge variant="violet" size="md">
                    대조약
                  </Badge>
                )}
                {detail.special_flags.is_bioeq && (
                  <Badge variant="emerald" size="md">
                    생동
                  </Badge>
                )}
                {detail.special_flags.is_safety_otc && (
                  <Badge variant="emerald" size="md">
                    안전상비
                  </Badge>
                )}
                {detail.special_flags.is_rare_drug && (
                  <Badge variant="amber" size="md">
                    희귀
                  </Badge>
                )}
                {detail.special_flags.is_supply_report_target && (
                  <Badge variant="sky" size="md">
                    수급관리
                  </Badge>
                )}
                {detail.tab_counts.bundle_count > 0 && (
                  <button
                    type="button"
                    onClick={onNavigateToAlternatives}
                    className="inline-flex"
                  >
                    <Badge variant="blue" size="md">
                      묶음 {detail.tab_counts.bundle_count}
                    </Badge>
                  </button>
                )}
                {detail.tab_counts.safety_letter_count > 0 && (
                  <button
                    type="button"
                    onClick={() => onNavigateToSection("special")}
                    className="inline-flex"
                  >
                    <Badge variant="amber" size="md">
                      서한 {detail.tab_counts.safety_letter_count}
                    </Badge>
                  </button>
                )}
              </div>

              <h1 className="mt-2.5 text-xl font-extrabold tracking-tight text-slate-900 sm:text-2xl">
                {detail.item_name}
              </h1>

              {detail.item_eng_name && (
                <p className="mt-1 text-sm font-medium text-slate-500">
                  {detail.item_eng_name}
                </p>
              )}

              <p className="mt-2 text-xs text-slate-600">
                <span className="font-bold text-slate-800">
                  {detail.entp_name ?? "업체 정보 없음"}
                </span>
                {detail.entp_eng_name ? ` (${detail.entp_eng_name})` : ""}
              </p>
              {detail.consign_manufacturer && (
                <p
                  title={detail.consign_manufacturer}
                  className="mt-0.5 line-clamp-1 text-xs text-slate-400"
                >
                  위탁제조: {detail.consign_manufacturer}
                </p>
              )}
            </div>
          </div>

          <div className="no-print flex shrink-0 flex-wrap gap-2 lg:w-46 lg:flex-col">
            <button
              type="button"
              onClick={() => {
                const res = toggleCompare(trayItem);
                if (res === "limit") {
                  setNotice(
                    `비교함은 최대 ${MAX_COMPARE_ITEMS}개까지 담을 수 있습니다.`,
                  );
                } else {
                  setNotice(null);
                }
              }}
              className={cn(
                "inline-flex items-center justify-center gap-2 rounded-xl border px-3.5 py-2 text-xs font-semibold transition",
                inCompare
                  ? "border-brand-300 bg-brand-50 text-brand-700"
                  : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50",
              )}
            >
              <GitCompareArrows className="h-3.5 w-3.5" />
              {inCompare ? "비교함에 담김" : "비교함에 담기"}
            </button>

            <button
              type="button"
              onClick={() => {
                const res = toggleDur(trayItem);
                if (res === "limit") {
                  setNotice(
                    `DUR 점검함은 최대 ${MAX_DUR_ITEMS}개까지 담을 수 있습니다.`,
                  );
                } else {
                  setNotice(null);
                }
              }}
              className={cn(
                "inline-flex items-center justify-center gap-2 rounded-xl border px-3.5 py-2 text-xs font-semibold transition",
                inDur
                  ? "border-amber-300 bg-amber-50 text-amber-800"
                  : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50",
              )}
            >
              <ShieldAlert className="h-3.5 w-3.5" />
              {inDur ? "DUR 점검 담김" : "DUR 점검 담기"}
            </button>

            <div className="grid grid-cols-2 gap-1.5">
              <button
                type="button"
                onClick={handleCopyLink}
                className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-50"
              >
                {copied ? (
                  <>
                    <Check className="h-3.5 w-3.5 text-emerald-600" />
                    복사됨
                  </>
                ) : (
                  <>
                    <Copy className="h-3.5 w-3.5" />
                    링크 복사
                  </>
                )}
              </button>
              <button
                type="button"
                onClick={() => window.print()}
                className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-50"
              >
                <Printer className="h-3.5 w-3.5" />
                인쇄
              </button>
            </div>

            <a
              href={mfdsDetailUrl}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-slate-50/70 px-3.5 py-2 text-xs font-semibold text-slate-700 transition hover:border-brand-200 hover:bg-brand-50/50 hover:text-brand-700"
            >
              <FileText className="h-3.5 w-3.5" />
              식약처 상세정보
              <ExternalLink className="h-3 w-3 opacity-60" />
            </a>
          </div>
        </div>

        {notice && (
          <p className="no-print mt-3 rounded-xl bg-amber-50 px-3.5 py-2 text-xs font-medium text-amber-800">
            {notice}
          </p>
        )}

        <dl className="mt-5 grid grid-cols-2 gap-x-3 gap-y-3 border-t border-slate-100 pt-4 text-xs sm:mt-6 sm:grid-cols-2 sm:gap-x-6 sm:gap-y-4 sm:pt-5 lg:grid-cols-3">
          <div>
            <dt className="font-medium text-slate-400">대표 주성분</dt>
            <dd className="mt-1 break-words font-semibold text-slate-800">
              {detail.hira_ingr_summary ??
                detail.main_ingr_eng ??
                detail.main_ingr_kor ??
                "-"}
            </dd>
          </div>
          <div>
            <dt className="font-medium text-slate-400">보험코드(EDI) · 상한가</dt>
            <dd className="mt-1 break-words font-semibold text-slate-800">
              <span className="font-mono">{detail.edi_code ?? "-"}</span>
              {detail.max_price && detail.max_price > 0
                ? ` · ${formatPrice(detail.max_price)} / ${detail.hira_spec ?? "1"}${detail.hira_unit ?? ""}`
                : ` · ${detail.pay_type_label}`}
            </dd>
          </div>
          <div>
            <dt className="font-medium text-slate-400">허가일 · 최근 변경일</dt>
            <dd className="mt-1 break-words font-semibold text-slate-800">
              {formatDate(detail.permit_date)}
              <span className="text-slate-400"> / </span>
              {formatDate(detail.change_date)}
            </dd>
          </div>
          <div>
            <dt className="font-medium text-slate-400">식약처 분류 · 효능군</dt>
            <dd className="mt-1 break-words font-semibold text-slate-800">
              {detail.kfdc_class_no ? `[${detail.kfdc_class_no}] ` : ""}
              {detail.class_name ?? "-"}
            </dd>
          </div>
          <div>
            <dt className="font-medium text-slate-400">ATC 분류</dt>
            <dd className="mt-1 break-words font-semibold text-slate-800">
              {detail.atc_code ? (
                <span className="inline-flex flex-wrap items-center gap-x-1.5 gap-y-1">
                  <span className="font-mono text-brand-700">
                    {detail.atc_code}
                  </span>
                  {detail.atc_name && (
                    <span className="text-slate-800">· {detail.atc_name}</span>
                  )}
                  {detail.atc_lvl4 && (
                    <Link
                      to={`/drugs?atc_lvl4=${encodeURIComponent(detail.atc_lvl4)}`}
                      className="no-print inline-flex items-center rounded-full border border-brand-200 bg-brand-50 px-2 py-0.5 text-[11px] font-bold text-brand-700 transition hover:border-brand-300 hover:bg-brand-100"
                    >
                      동일 계열
                    </Link>
                  )}
                </span>
              ) : (
                "-"
              )}
            </dd>
          </div>
          <div>
            <dt className="font-medium text-slate-400">제형 · 투여경로 · 저장</dt>
            <dd className="mt-1 break-words font-semibold text-slate-800">
              {[detail.form_name, detail.route, detail.storage_method]
                .filter(Boolean)
                .join(" · ") || "-"}
            </dd>
          </div>
        </dl>

        {/* 성상 · 포장단위 및 핵심 효능 요약 (어떤 탭을 보더라도 약의 외형과 주 용도를 즉시 파악) */}
        {(detail.appearance ||
          detail.package_unit ||
          detail.efficacy_summary) && (
          <div className="mt-4 space-y-2 border-t border-slate-100 pt-3.5 text-xs">
            {(detail.appearance || detail.package_unit) && (
              <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1 text-slate-600">
                {detail.appearance && (
                  <p>
                    <span className="mr-1.5 font-semibold text-slate-400">
                      성상
                    </span>
                    <span className="font-medium text-slate-800">
                      {detail.appearance}
                    </span>
                  </p>
                )}
                {detail.package_unit && (
                  <p className="line-clamp-1">
                    <span className="mr-1.5 font-semibold text-slate-400">
                      포장단위
                    </span>
                    <span className="text-slate-600">
                      {detail.package_unit}
                    </span>
                  </p>
                )}
              </div>
            )}

            {detail.efficacy_summary && (
              <div className="flex flex-col gap-2 rounded-xl border border-brand-200/60 bg-brand-50/40 px-3.5 py-2.5 sm:flex-row sm:items-center sm:justify-between">
                <p className="min-w-0 leading-relaxed text-slate-700">
                  <span className="mr-2 inline-flex items-center gap-1 font-bold text-brand-700">
                    <Sparkles className="h-3.5 w-3.5" />
                    {detail.efficacy_source === "easy_guide"
                      ? "핵심 효능 (e약은요)"
                      : "허가 효능 요약"}
                  </span>
                  {detail.efficacy_summary}
                </p>
                <button
                  type="button"
                  onClick={() =>
                    onNavigateToSection(
                      detail.efficacy_source === "easy_guide"
                        ? "guide"
                        : "permit",
                    )
                  }
                  className="no-print shrink-0 self-end text-[11px] font-bold text-brand-700 hover:underline sm:self-center"
                >
                  원문 보기 →
                </button>
              </div>
            )}
          </div>
        )}
      </Card>

      {imageDialogOpen && fullImageUrl && (
        <DrugImageDialog
          detail={detail}
          imageUrl={fullImageUrl}
          onClose={() => setImageDialogOpen(false)}
        />
      )}
    </div>
  );
}
