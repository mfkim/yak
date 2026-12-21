import { useState } from "react";
import { Check, ChevronDown, ChevronUp, Plus, Star } from "lucide-react";
import { cn } from "@/lib/cn";
import type { BatchAddResult, TrayDrugItem } from "@/stores/useTrayStore";
import { useWatchlistStore } from "@/stores/useWatchlistStore";

interface WatchlistQuickPickerProps {
  selectedSeqs: ReadonlySet<string>;
  maxItems: number;
  context: "dur" | "compare";
  onToggleDrug: (drug: TrayDrugItem) => void;
  onAddBatch: (drugs: TrayDrugItem[]) => BatchAddResult;
}

const INITIAL_VISIBLE = 10;

export function WatchlistQuickPicker({
  selectedSeqs,
  maxItems,
  context,
  onToggleDrug,
  onAddBatch,
}: WatchlistQuickPickerProps) {
  const watchDrugs = useWatchlistStore((s) => s.drugs);
  const [expanded, setExpanded] = useState(() => selectedSeqs.size < 2);
  const [showAll, setShowAll] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);

  if (watchDrugs.length === 0) {
    return null;
  }

  const remainingSlots = Math.max(0, maxItems - selectedSeqs.size);
  const unselectedDrugs = watchDrugs.filter(
    (d) => !selectedSeqs.has(d.item_seq),
  );
  const visibleDrugs = showAll
    ? watchDrugs
    : watchDrugs.slice(0, INITIAL_VISIBLE);
  const hiddenCount = Math.max(0, watchDrugs.length - visibleDrugs.length);

  function toTrayItem(d: (typeof watchDrugs)[number]): TrayDrugItem {
    return {
      item_seq: d.item_seq,
      item_name: d.item_name,
      entp_name: d.entp_name,
      etc_otc_name: d.etc_otc_name,
    };
  }

  function handleAddAll() {
    if (unselectedDrugs.length === 0 || remainingSlots === 0) return;
    const res = onAddBatch(unselectedDrugs.map(toTrayItem));
    const msg =
      res.skippedLimit > 0
        ? `${res.added}개 추가 (최대 ${maxItems}개 제한으로 ${res.skippedLimit}개 제외)`
        : `${res.added}개 관심 품목을 담았습니다.`;
    setFeedback(msg);
    window.setTimeout(() => {
      setFeedback((cur) => (cur === msg ? null : cur));
    }, 2800);
  }

  const targetLabel = context === "dur" ? "DUR 점검함" : "비교함";

  return (
    <div className="mt-3 rounded-xl border border-line bg-slate-50/70 px-3 py-2">
      <div className="flex items-center justify-between gap-2">
        <button
          type="button"
          onClick={() => setExpanded((v) => !v)}
          aria-expanded={expanded}
          className="inline-flex items-center gap-1.5 text-xs font-bold text-slate-600 transition hover:text-slate-900"
        >
          <Star className="h-3.5 w-3.5 fill-amber-500 text-amber-500" />
          <span>관심 품목에서 담기</span>
          <span className="font-mono text-[11px] font-semibold text-slate-400">
            {watchDrugs.length}
          </span>
          {expanded ? (
            <ChevronUp className="h-3.5 w-3.5 text-slate-400" />
          ) : (
            <ChevronDown className="h-3.5 w-3.5 text-slate-400" />
          )}
        </button>

        {expanded && unselectedDrugs.length > 0 && remainingSlots > 0 && (
          <button
            type="button"
            onClick={handleAddAll}
            className="inline-flex items-center gap-1 rounded-lg px-2 py-0.5 text-[11px] font-semibold text-brand-600 transition hover:bg-brand-50"
          >
            <Plus className="h-3 w-3" />
            {unselectedDrugs.length > remainingSlots
              ? `상위 ${remainingSlots}개 담기`
              : "모두 담기"}
          </button>
        )}
      </div>

      {feedback && (
        <p className="mt-1.5 text-[11px] font-medium text-brand-700">
          {feedback}
        </p>
      )}

      {expanded && (
        <div className="mt-2 flex flex-wrap gap-1.5">
          {visibleDrugs.map((d) => {
            const isSelected = selectedSeqs.has(d.item_seq);
            const disabled = !isSelected && remainingSlots === 0;
            return (
              <button
                key={d.item_seq}
                type="button"
                disabled={disabled}
                onClick={() => onToggleDrug(toTrayItem(d))}
                title={
                  isSelected
                    ? `${targetLabel}에서 제거`
                    : disabled
                      ? `최대 ${maxItems}개까지 선택 가능`
                      : `${targetLabel}에 추가`
                }
                className={cn(
                  "inline-flex max-w-52 items-center gap-1 rounded-full border px-2.5 py-1 text-xs font-semibold transition disabled:cursor-not-allowed disabled:opacity-45",
                  isSelected
                    ? "border-amber-400 bg-amber-50 text-amber-900"
                    : "border-line bg-surface-card text-slate-700 hover:border-brand-300 hover:text-brand-700",
                )}
              >
                {isSelected ? (
                  <Check className="h-3 w-3 shrink-0 text-amber-600" />
                ) : (
                  <Plus className="h-3 w-3 shrink-0 text-slate-400" />
                )}
                <span className="truncate">{d.item_name}</span>
              </button>
            );
          })}

          {hiddenCount > 0 && (
            <button
              type="button"
              onClick={() => setShowAll(true)}
              className="rounded-full border border-dashed border-line px-2.5 py-1 text-[11px] font-semibold text-slate-500 transition hover:border-brand-300 hover:text-brand-700"
            >
              +{hiddenCount}개 더보기
            </button>
          )}
        </div>
      )}
    </div>
  );
}
