import { Link } from "react-router-dom";
import { Check, GitCompareArrows, ShieldAlert } from "lucide-react";
import type { DrugSearchItem } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { DrugThumb } from "@/components/ui/DrugThumb";
import { cn } from "@/lib/cn";
import { formatPrice } from "@/lib/format";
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
      onTrayNotice?.(
        `DUR 점검함은 최대 ${MAX_DUR_ITEMS}개까지 담을 수 있습니다.`,
      );
    }
  }

  function handleCompareToggle() {
    const res = toggleCompare(trayPayload);
    if (res === "limit") {
      onTrayNotice?.(
        `의약품 비교함은 최대 ${MAX_COMPARE_ITEMS}개까지 담을 수 있습니다.`,
      );
    }
  }

  const etcShort =
    drug.etc_otc_name === "전문의약품"
      ? "전문"
      : drug.etc_otc_name === "일반의약품"
        ? "일반"
        : drug.etc_otc_name;
  const durTotal = drug.dur_rule_count + drug.dur_combo_count;

  return (
    <article
      className={cn(
        "group flex items-start gap-2.5 rounded-2xl border bg-white p-3 transition sm:items-center sm:gap-4 sm:p-4",
        inDur || inCompare
          ? "border-brand-300 bg-brand-50/20 shadow-xs"
          : "border-line hover:border-brand-200 hover:shadow-[var(--shadow-card)]",
      )}
    >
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

      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
          {etcShort && (
            <Badge
              variant={etcShort === "전문" ? "blue" : "sky"}
              emphasis="solid"
            >
              {etcShort}
            </Badge>
          )}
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
          {!drug.is_active_permit && (
            <Badge variant="rose" emphasis="solid">
              {drug.cancel_status ?? "중지"}
            </Badge>
          )}
        </div>

        <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-600">
          {drug.main_ingr_summary && (
            <span className="max-w-md truncate font-semibold text-slate-800">
              {drug.main_ingr_summary}
            </span>
          )}
          {drug.edi_code && (
            <span className="font-mono text-slate-500">EDI {drug.edi_code}</span>
          )}
          <span
            className={cn(
              "font-bold",
              drug.pay_type_label === "급여"
                ? "text-emerald-700"
                : "text-slate-500",
            )}
          >
            {drug.pay_type_label}
            {drug.max_price && drug.max_price > 0
              ? ` ${formatPrice(drug.max_price)}`
              : ""}
          </span>
        </div>

        <div className="mt-2 flex flex-wrap items-center gap-1">
          {drug.has_active_recall && (
            <Badge variant="rose" emphasis="solid">
              회수중
            </Badge>
          )}
          {drug.has_recent_supply_shortage && (
            <Badge variant="amber" emphasis="solid">
              공급부족
            </Badge>
          )}
          {drug.has_active_admin_disposition && (
            <Badge variant="rose" emphasis="solid">
              행정처분
            </Badge>
          )}
          {drug.is_narcotic && (
            <Badge variant="rose" emphasis="solid">
              마약류
            </Badge>
          )}

          {drug.has_dur_pregnancy && <Badge variant="rose">임부금기</Badge>}
          {(drug.safety_letter_count ?? 0) > 0 && (
            <Badge variant="amber">서한 {drug.safety_letter_count}</Badge>
          )}
          {drug.is_comp_drug && <Badge variant="violet">대조약</Badge>}
          {drug.is_bioeq && <Badge variant="emerald">생동</Badge>}
          {drug.is_safety_otc && <Badge variant="emerald">안전상비</Badge>}
          {drug.is_rare_drug && <Badge variant="amber">희귀</Badge>}
          {drug.is_supply_report_target && (
            <Badge variant="sky">수급관리</Badge>
          )}
          {(drug.bundle_count ?? 0) > 0 && (
            <Badge variant="blue">묶음 {drug.bundle_count}</Badge>
          )}
          {durTotal > 0 && <Badge variant="slate">DUR {durTotal}</Badge>}
          {(drug.patent_count ?? 0) > 0 && (
            <Badge variant="slate">특허 {drug.patent_count}</Badge>
          )}
          {drug.has_monograph && <Badge variant="sky">FDA</Badge>}
          {drug.has_easy_guide && <Badge variant="slate">e약은요</Badge>}
        </div>
      </div>

      <div className="flex shrink-0 flex-col items-center gap-1 self-center sm:items-stretch">
        <button
          type="button"
          onClick={handleCompareToggle}
          aria-pressed={inCompare}
          aria-label={inCompare ? "비교함에서 제거" : "비교함에 담기"}
          className={cn(
            "inline-flex h-8 w-8 items-center justify-center gap-1 rounded-lg border text-xs font-semibold transition sm:h-auto sm:w-auto sm:justify-start sm:px-2.5 sm:py-1.5",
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
            "inline-flex h-8 w-8 items-center justify-center gap-1 rounded-lg border text-xs font-semibold transition sm:h-auto sm:w-auto sm:justify-start sm:px-2.5 sm:py-1.5",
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
