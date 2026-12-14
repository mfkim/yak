import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertOctagon,
  ArrowLeft,
  ExternalLink,
  FileText,
  GitCompareArrows,
  Layers,
  Maximize2,
  ShieldAlert,
} from "lucide-react";
import type { DrugDetail } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { DrugThumb } from "@/components/ui/DrugThumb";
import { AtcHierarchyDialog } from "@/features/drug-detail/AtcHierarchyDialog";
import { DrugImageDialog } from "@/features/drug-detail/DrugImageDialog";
import { cn } from "@/lib/cn";
import { formatDate, formatPrice, formatProductionAmount } from "@/lib/format";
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
  | "production"
  | "special";

interface DrugDetailHeroProps {
  detail: DrugDetail;
  onNavigateToSection: (section: DetailSectionKey) => void;
}

export function DrugDetailHero({
  detail,
  onNavigateToSection,
}: DrugDetailHeroProps) {
  const navigate = useNavigate();
  const [notice, setNotice] = useState<string | null>(null);
  const [imageDialogOpen, setImageDialogOpen] = useState(false);
  const [atcDialogOpen, setAtcDialogOpen] = useState(false);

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

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-3">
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
          품목기준코드 {detail.item_seq}
        </span>
      </div>

      {/* 활성 회수·판매중지 최상단 긴급 경고 */}
      {detail.safety_brief.has_active_recall && (
        <div
          role="alert"
          className="flex flex-col gap-3 rounded-2xl border border-rose-300 bg-rose-50 px-5 py-4 sm:flex-row sm:items-center sm:justify-between"
        >
          <div className="flex items-start gap-3">
            <AlertOctagon className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
            <div>
              <p className="text-sm font-bold text-rose-900">
                현재 활성 회수·판매중지 명령이 등록된 의약품입니다
              </p>
              <p className="mt-0.5 text-xs text-rose-700">
                회수 이력 {detail.safety_brief.recall_count}건
                {detail.safety_brief.latest_recall_date
                  ? ` · 최근 명령일 ${formatDate(detail.safety_brief.latest_recall_date)}`
                  : ""}
                . 제조번호와 사용기한을 반드시 확인하세요.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => onNavigateToSection("special")}
            className="shrink-0 rounded-xl bg-rose-600 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-rose-700"
          >
            회수 이력 확인
          </button>
        </div>
      )}

      {/* 히어로 상단 카드 */}
      <Card>
        <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
          <div className="flex items-start gap-3 sm:gap-4">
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
                  <span className="absolute inset-0 flex items-end justify-end rounded-2xl bg-gradient-to-t from-slate-950/40 to-transparent p-1.5 opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100">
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
                {detail.etc_otc_name && (
                  <Badge
                    variant={
                      detail.etc_otc_name === "전문의약품" ? "blue" : "sky"
                    }
                  >
                    {detail.etc_otc_name}
                  </Badge>
                )}
                <Badge
                  variant={
                    detail.pay_type_label === "급여" ? "emerald" : "slate"
                  }
                >
                  {detail.pay_type_label}
                  {detail.max_price && detail.max_price > 0
                    ? ` · ${formatPrice(detail.max_price)}`
                    : ""}
                </Badge>
                <Badge variant={detail.is_active_permit ? "emerald" : "rose"}>
                  {detail.is_active_permit
                    ? "유통 중(정상)"
                    : (detail.cancel_status ?? "유통 중지")}
                </Badge>
                {detail.special_flags.is_comp_drug && (
                  <Badge variant="violet">대조약</Badge>
                )}
                {detail.special_flags.is_bioeq && (
                  <Badge variant="emerald">생동성 인정</Badge>
                )}
                {detail.special_flags.is_rare_drug && (
                  <Badge variant="amber">희귀의약품</Badge>
                )}
                {detail.special_flags.is_narcotic && (
                  <Badge variant="rose">
                    {detail.special_flags.narcotic_kind ?? "마약류"}
                  </Badge>
                )}
                {detail.special_flags.is_rmp_target && (
                  <Badge variant="amber">RMP 대상</Badge>
                )}
                {detail.latest_prod_year !== null &&
                  detail.latest_prod_year !== undefined &&
                  detail.latest_prod_amount !== null &&
                  detail.latest_prod_amount !== undefined && (
                    <Badge variant="slate">
                      {detail.latest_prod_year} 생산실적{" "}
                      {formatProductionAmount(detail.latest_prod_amount)}
                    </Badge>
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
                <span className="font-semibold text-slate-800">
                  {detail.entp_name ?? "업체 정보 없음"}
                </span>
                {detail.entp_eng_name ? ` (${detail.entp_eng_name})` : ""}
                {detail.consign_manufacturer
                  ? ` · 위탁제조: ${detail.consign_manufacturer}`
                  : ""}
              </p>
            </div>
          </div>

          {/* 우측 액션 버튼 (리뉴얼 드러그인포 우측 유틸 영역 대응) */}
          <div className="flex shrink-0 flex-wrap gap-2 lg:w-44 lg:flex-col">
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
          <p className="mt-3 rounded-xl bg-amber-50 px-3.5 py-2 text-xs font-medium text-amber-800">
            {notice}
          </p>
        )}

        {/* 6칸 핵심 메타 그리드 */}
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
            <dt className="font-medium text-slate-400">WHO ATC 분류</dt>
            <dd className="mt-1 break-words font-semibold text-slate-800">
              {detail.atc_code ? (
                <button
                  type="button"
                  onClick={() => setAtcDialogOpen(true)}
                  className="group -mx-1.5 -my-1 inline-flex flex-wrap items-center gap-x-1.5 gap-y-1 rounded-lg px-1.5 py-1 text-left transition hover:bg-brand-50/80"
                >
                  <span className="font-mono text-brand-700 underline decoration-brand-300 underline-offset-4 group-hover:text-brand-800">
                    {detail.atc_code}
                  </span>
                  {detail.atc_name && (
                    <span className="text-slate-800">· {detail.atc_name}</span>
                  )}
                  <span className="inline-flex items-center gap-1 rounded-md border border-brand-200 bg-brand-50 px-1.5 py-0.5 text-[11px] font-medium text-brand-700 group-hover:border-brand-300 group-hover:bg-brand-100">
                    <Layers className="h-3 w-3" />
                    계층 보기
                  </span>
                </button>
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
      </Card>
      {imageDialogOpen && fullImageUrl && (
        <DrugImageDialog
          detail={detail}
          imageUrl={fullImageUrl}
          onClose={() => setImageDialogOpen(false)}
        />
      )}
      {atcDialogOpen && detail.atc_code && (
        <AtcHierarchyDialog
          atcCode={detail.atc_code}
          atcName={detail.atc_name}
          ingredientSummary={
            detail.hira_ingr_summary ??
            detail.main_ingr_kor ??
            detail.main_ingr_eng
          }
          onClose={() => setAtcDialogOpen(false)}
        />
      )}
    </div>
  );
}
