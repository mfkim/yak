import { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  AlertOctagon,
  AlertTriangle,
  CheckCircle2,
  Info,
  Plus,
  Search,
  ShieldCheck,
  Trash2,
  X,
} from "lucide-react";
import { api } from "../api/client";
import { useBasketStore } from "../store/useBasketStore";
import type { RiskLevel } from "../types/api";

const RISK_STYLE: Record<
  RiskLevel,
  { bg: string; border: string; text: string; title: string; icon: typeof AlertOctagon }
> = {
  HIGH: {
    bg: "bg-red-50",
    border: "border-red-300",
    text: "text-red-900",
    title: "고위험 (HIGH) — 병용금기 또는 활성 회수 의약품이 포함되었습니다",
    icon: AlertOctagon,
  },
  MEDIUM: {
    bg: "bg-amber-50",
    border: "border-amber-300",
    text: "text-amber-900",
    title: "중위험 (MEDIUM) — 동일 주성분 또는 동일 효능군 중복이 감지되었습니다",
    icon: AlertTriangle,
  },
  CAUTION: {
    bg: "bg-blue-50",
    border: "border-blue-200",
    text: "text-blue-900",
    title: "복용 주의 (CAUTION) — 다제 충돌은 없으나 개별 약품 DUR 주의사항이 있습니다",
    icon: Info,
  },
  LOW: {
    bg: "bg-emerald-50",
    border: "border-emerald-200",
    text: "text-emerald-900",
    title: "안전 (LOW) — 특이 병용금기·중복·DUR 경고가 발견되지 않았습니다",
    icon: CheckCircle2,
  },
};

export function SafetyCheckPage() {
  const { basket, toggleBasket, removeBasket, clearBasket, hasInBasket } = useBasketStore();
  const [addQuery, setAddQuery] = useState("");
  const seqs = basket.map((d) => d.item_seq);

  const { data: suggestions = [] } = useQuery({
    queryKey: ["safety-add-suggest", addQuery.trim()],
    queryFn: () => api.suggestDrugs(addQuery.trim(), 6),
    enabled: addQuery.trim().length >= 1,
  });

  const { data: report, isLoading } = useQuery({
    queryKey: ["safety-check", ...seqs],
    queryFn: () => api.checkSafety(seqs),
    enabled: seqs.length >= 2,
  });

  const riskMeta = report ? RISK_STYLE[report.summary.risk_level] : null;
  const RiskIcon = riskMeta?.icon ?? ShieldCheck;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-extrabold text-slate-900">
          <ShieldCheck className="h-6 w-6 text-blue-600" />
          다제 복용 안전성 일괄 점검
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          함께 복용하는 의약품을 2개 이상 담으면 DUR 병용금기·성분중복·효능군중복·회수 여부를 실시간 진단합니다.
        </p>
      </div>

      {/* 약품 추가 & 점검 목록 */}
      <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5">
        <div className="relative">
          <div className="flex items-center rounded-xl border border-slate-200 bg-slate-50 px-3.5 focus-within:border-blue-500 focus-within:bg-white">
            <Search className="h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={addQuery}
              onChange={(e) => setAddQuery(e.target.value)}
              placeholder="점검할 약품명 또는 성분명을 입력해 바로 추가하세요 (예: 엘리퀴스, 타이레놀)"
              className="w-full bg-transparent px-3 py-2.5 text-sm outline-none"
            />
          </div>
          {addQuery.trim().length >= 1 && suggestions.length > 0 && (
            <ul className="absolute z-30 mt-1.5 w-full overflow-hidden rounded-xl border border-slate-200 bg-white py-1 shadow-xl">
              {suggestions.map((s) => {
                const added = hasInBasket(s.item_seq);
                return (
                  <li key={s.item_seq}>
                    <button
                      type="button"
                      onClick={() => {
                        if (!added) toggleBasket(s);
                        setAddQuery("");
                      }}
                      className="flex w-full items-center justify-between px-4 py-2 text-left text-sm hover:bg-blue-50"
                    >
                      <span className="truncate font-medium text-slate-800">
                        {s.item_name}{" "}
                        <span className="text-xs text-slate-400">({s.entp_name})</span>
                      </span>
                      <span className="ml-2 inline-flex shrink-0 items-center gap-1 rounded-lg bg-blue-50 px-2 py-0.5 text-xs font-semibold text-blue-700">
                        <Plus className="h-3.5 w-3.5" />
                        {added ? "담김" : "추가"}
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs font-bold text-slate-600">선택된 의약품 ({basket.length}/30)</span>
          {basket.length > 0 && (
            <button
              type="button"
              onClick={clearBasket}
              className="inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-red-600"
            >
              <Trash2 className="h-3.5 w-3.5" />
              전체 비우기
            </button>
          )}
        </div>

        {basket.length === 0 ? (
          <p className="rounded-xl bg-slate-50 py-6 text-center text-xs text-slate-500">
            위 검색창에서 약품을 추가하거나, 통합검색 목록에서 체크박스로 약품을 담아보세요.
          </p>
        ) : (
          <div className="flex flex-wrap gap-2">
            {basket.map((d) => (
              <div
                key={d.item_seq}
                className="inline-flex items-center gap-2 rounded-xl border border-blue-200 bg-blue-50/60 px-3 py-1.5 text-xs font-semibold text-slate-800"
              >
                <Link to={`/drugs/${d.item_seq}`} className="hover:text-blue-700 hover:underline">
                  {d.item_name}
                </Link>
                <button
                  type="button"
                  onClick={() => removeBasket(d.item_seq)}
                  className="text-slate-400 hover:text-red-600"
                >
                  <X className="h-3.5 w-3.5" />
                </button>
              </div>
            ))}
          </div>
        )}
      </section>

      {seqs.length === 1 && (
        <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
          의약품을 <strong>1개 더 추가</strong>하면 즉시 다제 안전성 진단을 실행합니다.
        </div>
      )}

      {isLoading && seqs.length >= 2 && (
        <div className="h-48 animate-pulse rounded-2xl bg-white" />
      )}

      {report && riskMeta && (
        <div className="space-y-5">
          {/* 위험도 배너 */}
          <div className={`rounded-2xl border p-5 ${riskMeta.bg} ${riskMeta.border} ${riskMeta.text}`}>
            <div className="flex items-center gap-2.5 text-base font-extrabold">
              <RiskIcon className="h-5 w-5 shrink-0" />
              {riskMeta.title}
            </div>
            <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-5">
              {[
                { label: "병용금기", val: report.summary.combo_count },
                { label: "성분중복", val: report.summary.dup_ingr_count },
                { label: "효능군중복", val: report.summary.dup_atc4_count },
                { label: "개별 DUR 주의", val: report.summary.dur_warning_count },
                { label: "활성 회수", val: report.summary.active_recall_count },
              ].map((kpi) => (
                <div key={kpi.label} className="rounded-xl bg-white/80 p-3 text-center">
                  <div className="text-[11px] font-medium text-slate-500">{kpi.label}</div>
                  <div className="mt-0.5 text-xl font-extrabold text-slate-900">{kpi.val}</div>
                </div>
              ))}
            </div>
          </div>

          {/* 1. 병용금기 */}
          {report.combo_contraindications.length > 0 && (
            <section className="rounded-2xl border border-red-200 bg-white p-5">
              <h2 className="mb-3 text-base font-bold text-red-700">
                병용금기 조합 ({report.combo_contraindications.length}건)
              </h2>
              <div className="space-y-2.5">
                {report.combo_contraindications.map((c, idx) => (
                  <div key={idx} className="rounded-xl border border-red-100 bg-red-50/60 p-4 text-sm">
                    <div className="font-bold text-slate-900">
                      {c.source_item_name} <span className="text-red-600">✕</span> {c.target_item_name}
                    </div>
                    <p className="mt-1 text-xs text-slate-600">
                      금기 성분쌍: {c.base_ingr_kor_name} + {c.target_ingr_kor_name}
                    </p>
                    <p className="mt-1 text-xs font-semibold text-red-800">
                      사유: {c.prohbt_content ?? "-"}
                    </p>
                  </div>
                ))}
              </div>
            </section>
          )}

          {/* 2. 동일 주성분 중복 */}
          {report.duplicate_ingredients.length > 0 && (
            <section className="rounded-2xl border border-amber-200 bg-white p-5">
              <h2 className="mb-3 text-base font-bold text-amber-800">
                동일 주성분 중복 ({report.duplicate_ingredients.length}건)
              </h2>
              <div className="space-y-2.5">
                {report.duplicate_ingredients.map((g) => (
                  <div key={g.ingr_key} className="rounded-xl bg-amber-50/70 p-4 text-sm">
                    <p className="font-bold text-amber-950">중복 성분: {g.ingr_name}</p>
                    <div className="mt-1.5 flex flex-wrap gap-2">
                      {g.drugs.map((d) => (
                        <Link
                          key={d.item_seq}
                          to={`/drugs/${d.item_seq}`}
                          className="rounded-lg bg-white px-2.5 py-1 text-xs font-medium text-slate-800 shadow-2xs hover:text-blue-700"
                        >
                          {d.item_name}
                        </Link>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </section>
          )}

          {/* 3. 동일 효능군 중복 */}
          {report.duplicate_efficacy_groups.length > 0 && (
            <section className="rounded-2xl border border-amber-200 bg-white p-5">
              <h2 className="mb-3 text-base font-bold text-amber-800">
                동일 효능군 중복 ({report.duplicate_efficacy_groups.length}건)
              </h2>
              <div className="space-y-2.5">
                {report.duplicate_efficacy_groups.map((g, idx) => (
                  <div key={`${g.source}-${g.group_key}-${idx}`} className="rounded-xl bg-slate-50 p-4">
                    <p className="text-xs font-bold text-slate-700">
                      [{g.source}] {g.group_key}
                    </p>
                    <div className="mt-1.5 flex flex-wrap gap-2">
                      {g.drugs.map((d) => (
                        <Link
                          key={d.item_seq}
                          to={`/drugs/${d.item_seq}`}
                          className="rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs font-medium text-slate-800 hover:border-blue-300"
                        >
                          {d.item_name}
                        </Link>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </section>
          )}

          {/* 4. 개별 약품 DUR 주의 */}
          {report.dur_warnings.length > 0 && (
            <section className="rounded-2xl border border-slate-200 bg-white p-5">
              <h2 className="mb-3 text-base font-bold text-slate-900">
                개별 약품 DUR 복용 주의 ({report.dur_warnings.length}건)
              </h2>
              <div className="divide-y divide-slate-100 text-xs">
                {report.dur_warnings.map((w, idx) => (
                  <div key={idx} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                    <div>
                      <span className="font-bold text-slate-900">{w.item_name}</span>
                      <span className="ml-2 rounded bg-amber-100 px-2 py-0.5 font-semibold text-amber-800">
                        {w.type_name ?? w.dur_type}
                      </span>
                      <p className="mt-1 text-slate-600">
                        {w.prohbt_content ?? "-"} {w.remark ? `(${w.remark})` : ""}
                      </p>
                    </div>
                    <span className="font-mono text-slate-400">{w.notification_date ?? ""}</span>
                  </div>
                ))}
              </div>
            </section>
          )}
        </div>
      )}
    </div>
  );
}
