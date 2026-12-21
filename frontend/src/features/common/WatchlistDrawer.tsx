import { useEffect, useRef, useState, type ChangeEvent } from "react";
import { createPortal } from "react-dom";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertOctagon,
  Building2,
  Download,
  FlaskConical,
  GitCompareArrows,
  Pill,
  Plus,
  ShieldAlert,
  Star,
  Trash2,
  Upload,
  X,
} from "lucide-react";
import { UnifiedDrugSearchBar } from "@/features/common/UnifiedDrugSearchBar";
import { cn } from "@/lib/cn";
import { toCompanyPath } from "@/lib/company";
import {
  CSV_WATCHLIST_MAX_ROWS,
  checkAndRecordCsvRateLimit,
  downloadCsv,
  formatCsvDateStamp,
} from "@/lib/csv";
import {
  MAX_COMPARE_ITEMS,
  MAX_DUR_ITEMS,
  useTrayStore,
} from "@/stores/useTrayStore";
import {
  MAX_WATCHLIST_COMPANIES,
  MAX_WATCHLIST_DRUGS,
  MAX_WATCHLIST_INGREDIENTS,
  useWatchlistStore,
} from "@/stores/useWatchlistStore";

type DrawerTab = "drugs" | "ingredients" | "companies";

interface WatchlistDrawerProps {
  open: boolean;
  onClose: () => void;
}

export function WatchlistDrawer({ open, onClose }: WatchlistDrawerProps) {
  const [tab, setTab] = useState<DrawerTab>("drugs");
  const [showBatchAdd, setShowBatchAdd] = useState(false);
  const [notice, setNotice] = useState<{
    text: string;
    tone: "info" | "warn";
  } | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const drugs = useWatchlistStore((s) => s.drugs);
  const ingredients = useWatchlistStore((s) => s.ingredients);
  const companies = useWatchlistStore((s) => s.companies);
  const toggleDrug = useWatchlistStore((s) => s.toggleDrug);
  const addManyDrugs = useWatchlistStore((s) => s.addManyDrugs);
  const removeDrug = useWatchlistStore((s) => s.removeDrug);
  const removeIngredient = useWatchlistStore((s) => s.removeIngredient);
  const removeCompany = useWatchlistStore((s) => s.removeCompany);
  const clearAll = useWatchlistStore((s) => s.clearAll);
  const exportSnapshot = useWatchlistStore((s) => s.exportSnapshot);
  const importSnapshot = useWatchlistStore((s) => s.importSnapshot);

  const durItems = useTrayStore((s) => s.durItems);
  const compareItems = useTrayStore((s) => s.compareItems);
  const toggleDur = useTrayStore((s) => s.toggleDur);
  const toggleCompare = useTrayStore((s) => s.toggleCompare);

  const durSeqSet = new Set(durItems.map((i) => i.item_seq));
  const compareSeqSet = new Set(compareItems.map((i) => i.item_seq));

  useEffect(() => {
    if (!open) return;
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.body.style.overflow = prevOverflow;
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open, onClose]);

  if (!open) return null;

  const totalCount = drugs.length + ingredients.length + companies.length;
  const selectedDrugSeqs = new Set(drugs.map((d) => d.item_seq));

  function showToast(text: string, tone: "info" | "warn" = "info") {
    setNotice({ text, tone });
    window.setTimeout(() => {
      setNotice((cur) => (cur?.text === text ? null : cur));
    }, 3500);
  }

  function handleExportWatchlistCsv() {
    if (totalCount === 0) return;
    const rate = checkAndRecordCsvRateLimit();
    if (!rate.allowed) {
      showToast(rate.reason ?? "잠시 후 다시 시도해 주세요.", "warn");
      return;
    }

    if (tab === "drugs" && drugs.length > 0) {
      downloadCsv(
        "yak_watchlist_drugs",
        [
          { header: "품목기준코드", value: (r) => r.item_seq, asCode: true },
          { header: "제품명", value: (r) => r.item_name },
          { header: "업체명", value: (r) => r.entp_name },
          { header: "보험코드(EDI)", value: (r) => r.edi_code, asCode: true },
          { header: "주성분코드", value: (r) => r.ingr_code, asCode: true },
          { header: "전문/일반", value: (r) => r.etc_otc_name },
          { header: "등록일시", value: (r) => r.added_at.slice(0, 10) },
        ],
        drugs.slice(0, CSV_WATCHLIST_MAX_ROWS),
      );
      showToast(`내 관심 품목 전체 ${drugs.length}건 CSV 내보내기 완료`);
      return;
    }

    if (tab === "ingredients" && ingredients.length > 0) {
      downloadCsv(
        "yak_watchlist_ingredients",
        [
          { header: "주성분코드", value: (r) => r.ingr_code, asCode: true },
          { header: "성분명", value: (r) => r.label },
          { header: "등록일시", value: (r) => r.added_at.slice(0, 10) },
        ],
        ingredients,
      );
      showToast(`내 관심 성분 전체 ${ingredients.length}건 CSV 내보내기 완료`);
      return;
    }

    if (tab === "companies" && companies.length > 0) {
      downloadCsv(
        "yak_watchlist_companies",
        [
          {
            header: "사업자등록번호/키",
            value: (r) => r.biz_reg_no ?? r.company_key,
            asCode: true,
          },
          { header: "대표 법인명", value: (r) => r.display_name },
          { header: "포함 업체명", value: (r) => r.entp_names.join(" | ") },
          { header: "등록일시", value: (r) => r.added_at.slice(0, 10) },
        ],
        companies,
      );
      showToast(`내 관심 제약사 전체 ${companies.length}건 CSV 내보내기 완료`);
    }
  }

  function handleJsonBackup() {
    const snap = exportSnapshot();
    const blob = new Blob([JSON.stringify(snap, null, 2)], {
      type: "application/json;charset=utf-8;",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `yak_watchlist_backup_${formatCsvDateStamp()}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    showToast("관심 목록 JSON 백업 파일을 저장했습니다.");
  }

  function handleJsonImport(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const parsed: unknown = JSON.parse(String(reader.result ?? ""));
        const res = importSnapshot(parsed, "merge");
        if (!res.ok) {
          showToast(res.error ?? "가져오기에 실패했습니다.", "warn");
          return;
        }
        const sum = res.addedDrugs + res.addedIngredients + res.addedCompanies;
        showToast(
          sum > 0
            ? `병합 완료: 품목 +${res.addedDrugs}, 성분 +${res.addedIngredients}, 제약사 +${res.addedCompanies}`
            : "이미 모두 등록된 항목입니다.",
        );
      } catch {
        showToast("JSON 파일을 해석할 수 없습니다.", "warn");
      }
    };
    reader.readAsText(file, "utf-8");
  }

  const activeTabCount =
    tab === "drugs"
      ? drugs.length
      : tab === "ingredients"
        ? ingredients.length
        : companies.length;

  return createPortal(
    <div
      className="fixed inset-0 z-50 flex justify-end"
      role="dialog"
      aria-modal="true"
      aria-label="내 관심 목록"
    >
      <div
        className="fixed inset-0 bg-slate-950/45 backdrop-blur-[2px] transition-opacity"
        onClick={onClose}
      />

      <aside className="relative z-10 flex h-dvh w-full max-w-md flex-col border-l border-line bg-surface-card shadow-2xl">
        {/* 헤더 */}
        <div className="flex items-center justify-between border-b border-line px-4 py-3.5">
          <div className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-amber-50 text-amber-500">
              <Star className="h-4 w-4 fill-amber-500" />
            </span>
            <div>
              <h2 className="text-sm font-extrabold text-slate-900">
                내 관심 목록
              </h2>
              <p className="text-[11px] text-slate-500">
                브라우저 자동 저장
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="닫기"
            className="flex h-8 w-8 items-center justify-center rounded-lg text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* 3탭 바 */}
        <div className="grid grid-cols-3 gap-1 border-b border-line bg-slate-50/70 p-1.5">
          {(
            [
              { key: "drugs", label: "품목", count: drugs.length, icon: Pill },
              {
                key: "ingredients",
                label: "성분",
                count: ingredients.length,
                icon: FlaskConical,
              },
              {
                key: "companies",
                label: "제약사",
                count: companies.length,
                icon: Building2,
              },
            ] as const
          ).map((t) => {
            const Icon = t.icon;
            const active = tab === t.key;
            return (
              <button
                key={t.key}
                type="button"
                onClick={() => setTab(t.key)}
                className={cn(
                  "flex items-center justify-center gap-1.5 rounded-lg py-1.5 text-xs font-bold transition",
                  active
                    ? "bg-white text-slate-900 shadow-xs"
                    : "text-slate-500 hover:text-slate-800",
                )}
              >
                <Icon className="h-3.5 w-3.5" />
                <span>{t.label}</span>
                <span
                  className={cn(
                    "rounded-full px-1.5 py-0.5 text-[10px] leading-none",
                    active
                      ? "bg-amber-100 text-amber-800"
                      : "bg-slate-200/70 text-slate-600",
                  )}
                >
                  {t.count}
                </span>
              </button>
            );
          })}
        </div>

        {notice && (
          <div
            className={cn(
              "mx-4 mt-3 rounded-xl px-3 py-2 text-xs font-medium",
              notice.tone === "warn"
                ? "bg-amber-50 text-amber-800"
                : "bg-emerald-50 text-emerald-800",
            )}
          >
            {notice.text}
          </div>
        )}

        {/* 본문 */}
        <div className="min-h-0 flex-1 overflow-y-auto px-4 py-3">
          {tab === "drugs" && (
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-medium text-slate-400">
                  {drugs.length} / {MAX_WATCHLIST_DRUGS}품목
                </span>
                <button
                  type="button"
                  onClick={() => setShowBatchAdd((v) => !v)}
                  className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-semibold text-brand-600 transition hover:bg-brand-50"
                >
                  <Plus className="h-3.5 w-3.5" />
                  {showBatchAdd ? "입력창 접기" : "약품 · EDI 코드 일괄 추가"}
                </button>
              </div>

              {showBatchAdd && (
                <div className="rounded-xl border border-line bg-slate-50/70 p-2.5">
                  <UnifiedDrugSearchBar
                    selectedSeqs={selectedDrugSeqs}
                    maxItems={MAX_WATCHLIST_DRUGS}
                    context="watchlist"
                    onAddSingle={(d) => {
                      const res = toggleDrug({
                        item_seq: d.item_seq,
                        item_name: d.item_name,
                        entp_name: d.entp_name,
                        etc_otc_name: d.etc_otc_name,
                      });
                      if (res === "limit") {
                        showToast(
                          `관심 품목은 최대 ${MAX_WATCHLIST_DRUGS}개까지 등록할 수 있습니다.`,
                          "warn",
                        );
                      }
                    }}
                    onAddBatch={(list) =>
                      addManyDrugs(
                        list.map((d) => ({
                          item_seq: d.item_seq,
                          item_name: d.item_name,
                          entp_name: d.entp_name,
                          etc_otc_name: d.etc_otc_name,
                        })),
                      )
                    }
                  />
                </div>
              )}

              {drugs.length === 0 ? (
                <p className="py-10 text-center text-xs leading-relaxed text-slate-400">
                  등록된 관심 품목이 없습니다.
                  <br />
                  검색 결과·상세 화면에서 <strong className="text-amber-500">★</strong>를
                  누르거나 위에서 EDI 코드를 붙여넣어 등록해 보세요.
                </p>
              ) : (
                <ul className="divide-y divide-slate-100">
                  {drugs.map((d) => {
                    const inDur = durSeqSet.has(d.item_seq);
                    const inCompare = compareSeqSet.has(d.item_seq);
                    return (
                      <li
                        key={d.item_seq}
                        className="flex items-center justify-between gap-1.5 py-2.5"
                      >
                        <Link
                          to={`/drugs/${d.item_seq}`}
                          onClick={onClose}
                          className="min-w-0 flex-1 group"
                        >
                          <p className="truncate text-xs font-bold text-slate-800 group-hover:text-brand-700">
                            {d.item_name}
                          </p>
                          <p className="mt-0.5 truncate text-[11px] text-slate-400">
                            {[
                              d.entp_name,
                              d.edi_code ? `EDI ${d.edi_code}` : null,
                            ]
                              .filter(Boolean)
                              .join(" · ") || d.item_seq}
                          </p>
                        </Link>
                        <div className="flex shrink-0 items-center gap-0.5">
                          <button
                            type="button"
                            onClick={() => {
                              const res = toggleDur({
                                item_seq: d.item_seq,
                                item_name: d.item_name,
                                entp_name: d.entp_name,
                                etc_otc_name: d.etc_otc_name,
                              });
                              if (res === "limit") {
                                showToast(
                                  `DUR 점검함은 최대 ${MAX_DUR_ITEMS}개까지 담을 수 있습니다.`,
                                  "warn",
                                );
                              }
                            }}
                            aria-pressed={inDur}
                            aria-label={
                              inDur
                                ? `${d.item_name} DUR 점검함에서 제거`
                                : `${d.item_name} DUR 점검함에 담기`
                            }
                            title={inDur ? "DUR 점검함에서 빼기" : "DUR 점검함에 담기"}
                            className={cn(
                              "flex h-7 w-7 items-center justify-center rounded-lg transition",
                              inDur
                                ? "bg-amber-50 text-amber-600"
                                : "text-slate-400 hover:bg-slate-100 hover:text-amber-600",
                            )}
                          >
                            <ShieldAlert className="h-3.5 w-3.5" />
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              const res = toggleCompare({
                                item_seq: d.item_seq,
                                item_name: d.item_name,
                                entp_name: d.entp_name,
                                etc_otc_name: d.etc_otc_name,
                              });
                              if (res === "limit") {
                                showToast(
                                  `비교함은 최대 ${MAX_COMPARE_ITEMS}개까지 담을 수 있습니다.`,
                                  "warn",
                                );
                              }
                            }}
                            aria-pressed={inCompare}
                            aria-label={
                              inCompare
                                ? `${d.item_name} 비교함에서 제거`
                                : `${d.item_name} 비교함에 담기`
                            }
                            title={inCompare ? "비교함에서 빼기" : "비교함에 담기"}
                            className={cn(
                              "flex h-7 w-7 items-center justify-center rounded-lg transition",
                              inCompare
                                ? "bg-brand-50 text-brand-600"
                                : "text-slate-400 hover:bg-slate-100 hover:text-brand-600",
                            )}
                          >
                            <GitCompareArrows className="h-3.5 w-3.5" />
                          </button>
                          <button
                            type="button"
                            onClick={() => removeDrug(d.item_seq)}
                            aria-label={`${d.item_name} 관심 해제`}
                            title="관심 해제"
                            className="flex h-7 w-7 items-center justify-center rounded-lg text-slate-400 transition hover:bg-slate-100 hover:text-rose-600"
                          >
                            <X className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </li>
                    );
                  })}
                </ul>
              )}
            </div>
          )}

          {tab === "ingredients" && (
            <div className="space-y-3">
              <div className="text-[11px] font-medium text-slate-400">
                {ingredients.length} / {MAX_WATCHLIST_INGREDIENTS}성분
              </div>
              {ingredients.length === 0 ? (
                <p className="py-10 text-center text-xs leading-relaxed text-slate-400">
                  등록된 관심 성분이 없습니다.
                  <br />
                  의약품 상세 화면 상단의 주성분 옆{" "}
                  <strong className="text-amber-500">★</strong>를 눌러 등록할 수 있습니다.
                </p>
              ) : (
                <ul className="divide-y divide-slate-100">
                  {ingredients.map((ing) => (
                    <li
                      key={ing.ingr_code}
                      className="flex items-center justify-between gap-2 py-2.5"
                    >
                      <Link
                        to={`/drugs?ingr_code=${encodeURIComponent(ing.ingr_code)}`}
                        onClick={onClose}
                        className="min-w-0 flex-1 group"
                      >
                        <p className="truncate text-xs font-bold text-slate-800 group-hover:text-brand-700">
                          {ing.label}
                        </p>
                        <p className="mt-0.5 font-mono text-[11px] text-slate-400">
                          {ing.ingr_code}
                        </p>
                      </Link>
                      <button
                        type="button"
                        onClick={() => removeIngredient(ing.ingr_code)}
                        aria-label={`${ing.label} 관심 해제`}
                        className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg text-slate-400 transition hover:bg-slate-100 hover:text-rose-600"
                      >
                        <X className="h-3.5 w-3.5" />
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}

          {tab === "companies" && (
            <div className="space-y-3">
              <div className="text-[11px] font-medium text-slate-400">
                {companies.length} / {MAX_WATCHLIST_COMPANIES}제약사
              </div>
              {companies.length === 0 ? (
                <p className="py-10 text-center text-xs leading-relaxed text-slate-400">
                  등록된 관심 제약사가 없습니다.
                  <br />
                  제약사 디렉터리나 리포트 화면에서{" "}
                  <strong className="text-amber-500">★</strong>를 눌러 등록해 보세요.
                </p>
              ) : (
                <ul className="divide-y divide-slate-100">
                  {companies.map((c) => (
                    <li
                      key={c.company_key}
                      className="flex items-center justify-between gap-2 py-2.5"
                    >
                      <Link
                        to={toCompanyPath(c.company_key)}
                        onClick={onClose}
                        className="min-w-0 flex-1 group"
                      >
                        <p className="truncate text-xs font-bold text-slate-800 group-hover:text-brand-700">
                          {c.display_name}
                        </p>
                        <p className="mt-0.5 font-mono text-[11px] text-slate-400">
                          {c.biz_reg_no ?? c.company_key}
                        </p>
                      </Link>
                      <button
                        type="button"
                        onClick={() => removeCompany(c.company_key)}
                        aria-label={`${c.display_name} 관심 해제`}
                        className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg text-slate-400 transition hover:bg-slate-100 hover:text-rose-600"
                      >
                        <X className="h-3.5 w-3.5" />
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>

        {/* 하단 액션 바 */}
        <div className="space-y-2 border-t border-line bg-slate-50/70 px-4 py-3">
          {(() => {
            const canDur = durItems.length >= 2 || drugs.length >= 2;
            const canCompare = compareItems.length >= 2 || drugs.length >= 2;
            if (!canDur && !canCompare) return null;
            return (
              <div
                className={cn(
                  "grid gap-2",
                  canDur && canCompare ? "grid-cols-2" : "grid-cols-1",
                )}
              >
                {canDur && (
                  <Link
                    to={
                      durItems.length >= 2
                        ? "/dur"
                        : `/dur?items=${encodeURIComponent(
                            drugs
                              .slice(0, MAX_DUR_ITEMS)
                              .map((d) => d.item_seq)
                              .join(","),
                          )}`
                    }
                    onClick={onClose}
                    className="flex items-center justify-center gap-1.5 rounded-xl border border-line bg-surface-card px-3 py-2 text-xs font-bold text-slate-700 transition hover:border-amber-300 hover:text-amber-700"
                  >
                    <ShieldAlert className="h-3.5 w-3.5 text-amber-600" />
                    {durItems.length >= 2
                      ? `DUR 점검 (${durItems.length})`
                      : "관심 DUR 점검"}
                  </Link>
                )}
                {canCompare && (
                  <Link
                    to={
                      compareItems.length >= 2
                        ? "/compare"
                        : `/compare?items=${encodeURIComponent(
                            drugs
                              .slice(0, MAX_COMPARE_ITEMS)
                              .map((d) => d.item_seq)
                              .join(","),
                          )}`
                    }
                    onClick={onClose}
                    className="flex items-center justify-center gap-1.5 rounded-xl border border-line bg-surface-card px-3 py-2 text-xs font-bold text-slate-700 transition hover:border-brand-300 hover:text-brand-700"
                  >
                    <GitCompareArrows className="h-3.5 w-3.5 text-brand-600" />
                    {compareItems.length >= 2
                      ? `비교 (${compareItems.length})`
                      : "관심 비교"}
                  </Link>
                )}
              </div>
            );
          })()}

          <div className="grid grid-cols-2 gap-2">
            <Link
              to="/updates?watch=1"
              onClick={onClose}
              className="flex items-center justify-center gap-1.5 rounded-xl bg-brand-600 px-3 py-2 text-xs font-bold text-white transition hover:bg-brand-700"
            >
              <Activity className="h-3.5 w-3.5" />
              변동 보기
            </Link>
            <Link
              to="/recalls?watch=1"
              onClick={onClose}
              className="flex items-center justify-center gap-1.5 rounded-xl border border-line bg-surface-card px-3 py-2 text-xs font-bold text-slate-700 transition hover:bg-slate-100"
            >
              <AlertOctagon className="h-3.5 w-3.5 text-rose-600" />
              안전 알림
            </Link>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-1 pt-1 text-[11px] text-slate-500">
            <div className="flex items-center gap-1">
              <button
                type="button"
                disabled={activeTabCount === 0}
                onClick={handleExportWatchlistCsv}
                title="현재 탭 관심 목록 전체 CSV 내보내기 (최대 300건)"
                className="inline-flex items-center gap-1 rounded-lg px-2 py-1 font-semibold transition hover:bg-white hover:text-slate-900 disabled:opacity-40"
              >
                <Download className="h-3 w-3" />
                전체 CSV
              </button>
              <button
                type="button"
                disabled={totalCount === 0}
                onClick={handleJsonBackup}
                title="다른 PC 이전·팀 공유용 JSON 백업"
                className="inline-flex items-center gap-1 rounded-lg px-2 py-1 font-semibold transition hover:bg-white hover:text-slate-900 disabled:opacity-40"
              >
                <Download className="h-3 w-3" />
                JSON 백업
              </button>
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                title="JSON 백업 파일 불러오기 (기존 목록에 병합)"
                className="inline-flex items-center gap-1 rounded-lg px-2 py-1 font-semibold transition hover:bg-white hover:text-slate-900"
              >
                <Upload className="h-3 w-3" />
                불러오기
              </button>
              <input
                ref={fileInputRef}
                type="file"
                accept="application/json,.json"
                className="hidden"
                onChange={handleJsonImport}
              />
            </div>

            {totalCount > 0 && (
              <button
                type="button"
                onClick={() => {
                  clearAll();
                  showToast("관심 목록을 모두 비웠습니다.");
                }}
                className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-slate-400 transition hover:bg-white hover:text-rose-600"
              >
                <Trash2 className="h-3 w-3" />
                비우기
              </button>
            )}
          </div>
        </div>
      </aside>
    </div>,
    document.body,
  );
}
