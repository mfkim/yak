import { useLocation, useNavigate } from "react-router-dom";
import { ShieldCheck, Trash2, X } from "lucide-react";
import { useBasketStore } from "../store/useBasketStore";

export function SafetyFloatingBar() {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const { basket, removeBasket, clearBasket } = useBasketStore();

  if (basket.length === 0 || pathname === "/safety") return null;

  return (
    <div className="fixed inset-x-0 bottom-4 z-40 mx-auto max-w-5xl px-4">
      <div className="flex flex-col gap-3 rounded-2xl border border-blue-200 bg-white/95 p-3.5 shadow-2xl shadow-blue-950/15 backdrop-blur md:flex-row md:items-center md:justify-between">
        <div className="flex min-w-0 flex-1 items-center gap-2 overflow-x-auto pb-1 md:pb-0">
          <span className="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-blue-600 px-3 py-1.5 text-xs font-semibold text-white">
            <ShieldCheck className="h-4 w-4" />
            점검함 {basket.length}
          </span>
          {basket.map((d) => (
            <span
              key={d.item_seq}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-medium text-slate-700"
            >
              <span className="max-w-36 truncate">{d.item_name}</span>
              <button
                type="button"
                onClick={() => removeBasket(d.item_seq)}
                className="text-slate-400 hover:text-red-500"
                aria-label="제거"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </span>
          ))}
        </div>

        <div className="flex shrink-0 items-center justify-end gap-2">
          <button
            type="button"
            onClick={clearBasket}
            className="inline-flex items-center gap-1 rounded-xl border border-slate-200 px-3 py-2 text-xs font-medium text-slate-600 hover:bg-slate-100"
          >
            <Trash2 className="h-3.5 w-3.5" />
            비우기
          </button>
          <button
            type="button"
            onClick={() => navigate("/safety")}
            disabled={basket.length < 2}
            className="rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300"
          >
            {basket.length < 2 ? "2개 이상 담아 점검" : `다제 안전성 점검 (${basket.length}개)`}
          </button>
        </div>
      </div>
    </div>
  );
}
