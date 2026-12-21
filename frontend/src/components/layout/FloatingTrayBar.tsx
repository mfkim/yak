import { Link } from "react-router-dom";
import { GitCompareArrows, ShieldAlert, Trash2 } from "lucide-react";
import {
  MAX_COMPARE_ITEMS,
  MAX_DUR_ITEMS,
  useTrayStore,
} from "@/stores/useTrayStore";

export function FloatingTrayBar() {
  const compareItems = useTrayStore((s) => s.compareItems);
  const durItems = useTrayStore((s) => s.durItems);
  const clearAll = useTrayStore((s) => s.clearAll);

  const totalCount = compareItems.length + durItems.length;
  if (totalCount === 0) {
    return null;
  }

  return (
    <div className="no-print pointer-events-none fixed inset-x-0 bottom-5 z-40 flex justify-center px-4">
      <div className="pointer-events-auto flex flex-wrap items-center gap-2 rounded-2xl border border-slate-700/80 bg-slate-900/95 px-4 py-2.5 text-white shadow-[var(--shadow-tray)] backdrop-blur-md">
        {compareItems.length > 0 && (
          <Link
            to="/compare"
            className="inline-flex items-center gap-2 rounded-xl bg-brand-600 px-3.5 py-1.5 text-xs font-semibold text-white transition hover:bg-brand-500"
          >
            <GitCompareArrows className="h-3.5 w-3.5" />
            비교함 {compareItems.length}/{MAX_COMPARE_ITEMS}
          </Link>
        )}

        {durItems.length > 0 && (
          <Link
            to="/dur"
            className="inline-flex items-center gap-2 rounded-xl bg-amber-500 px-3.5 py-1.5 text-xs font-semibold text-slate-950 transition hover:bg-amber-400"
          >
            <ShieldAlert className="h-3.5 w-3.5" />
            DUR 점검 {durItems.length}/{MAX_DUR_ITEMS}
          </Link>
        )}

        <button
          type="button"
          onClick={clearAll}
          aria-label="담은 목록 전체 비우기"
          className="inline-flex items-center gap-1 rounded-xl px-2.5 py-1.5 text-xs text-slate-300 transition hover:bg-slate-800 hover:text-white"
        >
          <Trash2 className="h-3.5 w-3.5" />
          비우기
        </button>
      </div>
    </div>
  );
}
