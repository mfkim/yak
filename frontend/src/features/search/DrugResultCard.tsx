import { Link } from "react-router-dom";
import {
  AlertOctagon,
  Check,
  GitCompareArrows,
  ShieldAlert,
} from "lucide-react";
import type { DrugSearchItem } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { DrugThumb } from "@/components/ui/DrugThumb";
import { cn } from "@/lib/cn";
import { formatPrice, formatProductionAmount } from "@/lib/format";
import {
  MAX_COMPARE_ITEMS,
  MAX_DUR_ITEMS,
  useTrayStore,
} from "@/stores/useTrayStore";

interface DrugResultCardProps {
  drug: DrugSearchItem;
  onTrayNotice?: (msg: string) => void;
}

export function DrugResultCard({ drug, onTrayNotice }: DrugResultCardProps) {
  const inCompare = useTrayStore((s) =>
    s.compareItems.some((i) => i.item_seq === drug.item_seq),
  );
  const inDur = useTrayStore((s) =>
    s.durItems.some((i) => i.item_seq === drug.item_seq),
  );
  const toggleCompare = useTrayStore((s) => s.toggleCompare);
  const toggleDur = useTrayStore((s) => s.toggleDur);

  const trayPayload = {
    item_seq: drug.item_seq,
    item_name: drug.item_name,
    entp_name: drug.entp_name,
    etc_otc_name: drug.etc_otc_name,
    item_image: drug.item_image,
  };

  function handleDurToggle() {
    const res = toggleDur(trayPayload);
    if (res === "limit") {
      onTrayNotice?.(`DUR 점검함은 최대 ${MAX_DUR_ITEMS}개까지 담을 수 있습니다.`);
    }
  }

  function handleCompareToggle() {
    const res = toggleCompare(trayPayload);
    if (res === "limit") {
      onTrayNotice?.(`의약품 비교함은 최대 ${MAX_COMPARE_ITEMS}개까지 담을 수 있습니다.`);
    }
  }

  return (
    <article
      className={cn(
        "group flex items-start gap-2.5 rounded-2xl border bg-white p-3 transition sm:items-center sm:gap-4 sm:p-4",
        inDur || inCompare
          ? "border-brand-300 bg-brand-50/20 shadow-xs"
          : "border-line hover:border-brand-200 hover:shadow-[var(--shadow-card)]",
      )}
    >
      {/* 좌측 체크박스 (다제 DUR 처방 담기) + 낱알 썸네일 */}
      <div className="flex shrink-0 items-center gap-2 sm:gap-3">
        <button
          type="button"
          role="checkbox"
          aria-checked={inDur}
          aria-label={`${drug.item_name} DUR 점검함에 담기`}
          onClick={handleDurToggle}
          title="다제 DUR 점검함에 담기"
          className={cn(
            "flex h-5 w-5 shrink-0 items-center justify-center rounded-md border transition",
            inDur
              ? "border-brand-600 bg-brand-600 text-white"
              : "border-slate-300 bg-white text-transparent hover:border-brand-400",
          )}
        >
          <Check className="h-3.5 w-3.5 stroke-[2.5]" />
        </button>

        <Link to={`/drugs/${drug.item_seq}`} className="shrink-0">
          <DrugThumb
            src={drug.item_image}
            alt={drug.item_name}
            size="md"
            className="h-14 w-16 sm:h-16 sm:w-24"
          />
        </Link>
      </div>

      {/* 중앙 제품 정보 */}
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
          <Link
            to={`/drugs/${drug.item_seq}`}
            className="break-words text-sm font-bold text-slate-900 transition group-hover:text-brand-700 sm:text-base"
          >
            {drug.item_name}
          </Link>
          {drug.entp_name && (
            <span className="text-xs font-medium text-slate-500">
              {drug.entp_name}
            </span>
          )}
          {drug.etc_otc_name && (
            <Badge
              variant={drug.etc_otc_name === "전문의약품" ? "blue" : "sky"}
            >
              {drug.etc_otc_name}
            </Badge>
          )}
          {!drug.is_active_permit && (
            <Badge variant="slate">{drug.cancel_status ?? "유통 중지"}</Badge>
          )}
        </div>

        {/* 2행: 대표 주성분 요약 · 보험코드 · 보험구분/약가 */}
        <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-600">
          {drug.main_ingr_summary && (
            <span className="max-w-md truncate font-semibold text-slate-800">
              {drug.main_ingr_summary}
            </span>
          )}
          {drug.edi_code && (
            <span>
              <span className="text-slate-400">보험코드 </span>
              <span className="font-mono font-medium text-slate-700">
                {drug.edi_code}
              </span>
            </span>
          )}
          <span>
            <span className="text-slate-400">보험구분 </span>
            <span
              className={cn(
                "font-semibold",
                drug.pay_type_label === "급여"
                  ? "text-emerald-700"
                  : "text-slate-600",
              )}
            >
              {drug.pay_type_label}
              {drug.max_price && drug.max_price > 0
                ? ` (${formatPrice(drug.max_price)})`
                : ""}
            </span>
          </span>
          {drug.latest_prod_year !== null &&
            drug.latest_prod_year !== undefined &&
            drug.latest_prod_amount !== null &&
            drug.latest_prod_amount !== undefined && (
              <span>
                <span className="text-slate-400">
                  {drug.latest_prod_year} 생산{" "}
                </span>
                <span className="font-semibold text-slate-700">
                  {formatProductionAmount(drug.latest_prod_amount)}
                </span>
              </span>
            )}
        </div>

        {/* 3행: 임상/안전 핵심 배지 */}
        <div className="mt-2 flex flex-wrap items-center gap-1.5">
          {drug.has_active_recall && (
            <Badge variant="rose">
              <AlertOctagon className="h-3 w-3" />
              활성 회수·판매중지
            </Badge>
          )}
          {drug.is_comp_drug && <Badge variant="violet">대조약</Badge>}
          {drug.is_bioeq && <Badge variant="emerald">생동성 인정</Badge>}
          {drug.is_rare_drug && <Badge variant="amber">희귀의약품</Badge>}
          {drug.is_narcotic && <Badge variant="rose">마약류</Badge>}
          {drug.is_rmp_target && <Badge variant="amber">RMP 대상</Badge>}
          {drug.has_dur_pregnancy && <Badge variant="amber">임부금기</Badge>}
          {drug.dur_rule_count + drug.dur_combo_count > 0 && (
            <Badge variant="slate">
              DUR {drug.dur_rule_count + drug.dur_combo_count}건
            </Badge>
          )}
          {drug.has_monograph && <Badge variant="sky">FDA 모노그래프</Badge>}
          {drug.has_easy_guide && <Badge variant="slate">e약은요</Badge>}
        </div>
      </div>

      {/* 우측 비교/DUR 액션 */}
      <div className="flex shrink-0 flex-col items-center gap-1 self-center sm:items-stretch">
        <button
          type="button"
          onClick={handleCompareToggle}
          aria-pressed={inCompare}
          aria-label={inCompare ? "비교함에서 제거" : "비교함에 담기"}
          className={cn(
            "inline-flex h-8 w-8 items-center justify-center gap-1 rounded-lg border text-xs font-medium transition sm:h-auto sm:w-auto sm:justify-start sm:px-2.5 sm:py-1.5",
            inCompare
              ? "border-brand-300 bg-brand-50 text-brand-700"
              : "border-slate-200 bg-white text-slate-600 hover:border-slate-300 hover:bg-slate-50",
          )}
        >
          <GitCompareArrows className="h-3.5 w-3.5" />
          <span className="sr-only sm:not-sr-only">
            {inCompare ? "비교 담김" : "비교"}
          </span>
        </button>

        <button
          type="button"
          onClick={handleDurToggle}
          aria-pressed={inDur}
          aria-label={inDur ? "DUR 점검함에서 제거" : "DUR 점검함에 담기"}
          className={cn(
            "inline-flex h-8 w-8 items-center justify-center gap-1 rounded-lg border text-xs font-medium transition sm:h-auto sm:w-auto sm:justify-start sm:px-2.5 sm:py-1.5",
            inDur
              ? "border-amber-300 bg-amber-50 text-amber-800"
              : "border-slate-200 bg-white text-slate-600 hover:border-slate-300 hover:bg-slate-50",
          )}
        >
          <ShieldAlert className="h-3.5 w-3.5" />
          <span className="sr-only sm:not-sr-only">
            {inDur ? "DUR 담김" : "DUR"}
          </span>
        </button>
      </div>
    </article>
  );
}
