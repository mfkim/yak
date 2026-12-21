import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import {
  AlertOctagon,
  AlertTriangle,
  Check,
  ClipboardList,
  Copy,
  GitCompareArrows,
  History,
  Layers,
  Pill,
  RotateCcw,
  ShieldAlert,
  ShieldCheck,
  Trash2,
  X,
} from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Skeleton } from "@/components/ui/Skeleton";
import { DispenseSignalBadges } from "@/features/common/DispenseSignalBadges";
import { UnifiedDrugSearchBar } from "@/features/common/UnifiedDrugSearchBar";
import { WatchlistQuickPicker } from "@/features/common/WatchlistQuickPicker";
import { formatDate } from "@/lib/format";
import { useDurHistoryStore } from "@/stores/useDurHistoryStore";
import {
  MAX_COMPARE_ITEMS,
  MAX_DUR_ITEMS,
  useTrayStore,
  type BatchAddResult,
  type TrayDrugItem,
} from "@/stores/useTrayStore";

function parseItemsParam(raw: string | null): string[] {
  if (!raw) return [];
  const seen = new Set<string>();
  const out: string[] = [];
  for (const token of raw.split(",")) {
    const clean = token.trim();
    if (clean && !seen.has(clean)) {
      seen.add(clean);
      out.push(clean);
    }
  }
  return out.slice(0, MAX_DUR_ITEMS);
}

function formatHistoryTime(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  const now = new Date();
  const sameDay =
    d.getFullYear() === now.getFullYear() &&
    d.getMonth() === now.getMonth() &&
    d.getDate() === now.getDate();
  const hh = String(d.getHours()).padStart(2, "0");
  const mm = String(d.getMinutes()).padStart(2, "0");
  if (sameDay) return `오늘 ${hh}:${mm}`;
  return `${d.getMonth() + 1}.${d.getDate()} ${hh}:${mm}`;
}

export function DurCheckPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [copied, setCopied] = useState(false);
  const [scannerResetKey, setScannerResetKey] = useState(0);
  const [undoSnapshot, setUndoSnapshot] = useState<TrayDrugItem[] | null>(null);
  const [historyOpen, setHistoryOpen] = useState(false);

  const durItems = useTrayStore((s) => s.durItems);
  const toggleDur = useTrayStore((s) => s.toggleDur);
  const addManyDur = useTrayStore((s) => s.addManyDur);
  const replaceDur = useTrayStore((s) => s.replaceDur);
  const removeDur = useTrayStore((s) => s.removeDur);
  const clearDur = useTrayStore((s) => s.clearDur);

  const historyEntries = useDurHistoryStore((s) => s.entries);
  const recordHistoryCheck = useDurHistoryStore((s) => s.recordCheck);
  const startNewHistorySession = useDurHistoryStore((s) => s.startNewSession);
  const removeHistoryEntry = useDurHistoryStore((s) => s.removeEntry);
  const clearAllHistory = useDurHistoryStore((s) => s.clearHistory);

  function resetScanner() {
    setScannerResetKey((k) => k + 1);
  }

  const urlSeqs = parseItemsParam(searchParams.get("items"));
  const usingUrlSnapshot = urlSeqs.length > 0;
  const activeSeqs = usingUrlSnapshot
    ? urlSeqs
    : durItems.map((item) => item.item_seq);

  const selectedSet = new Set(activeSeqs);
  const activeSignature = [...activeSeqs].sort().join(",");

  const checkQuery = useQuery({
    queryKey: queryKeys.dur.check(activeSeqs),
    enabled: activeSeqs.length >= 2,
    queryFn: async () =>
      unwrapApi(
        await apiClient.POST("/api/v1/dur/check", {
          body: { item_seqs: activeSeqs },
        }),
      ).data,
  });

  const singleUrlSeq =
    usingUrlSnapshot && activeSeqs.length === 1 ? activeSeqs[0] : "";
  const singleUrlDrugQuery = useQuery({
    queryKey: queryKeys.drugs.detail(singleUrlSeq),
    enabled: Boolean(singleUrlSeq),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}", {
          params: { path: { item_seq: singleUrlSeq } },
        }),
      ).data,
  });

  const data = checkQuery.data;

  // 점검 완료 시 최근 DUR 점검 내역 리스트에 자동 기록 (연속 스캔 중에는 상위 세트로 자동 병합)
  useEffect(() => {
    if (!data || data.drugs.length < 2) return;
    recordHistoryCheck(
      data.drugs.map((d) => ({
        item_seq: d.item_seq,
        item_name: d.item_name,
        entp_name: d.entp_name,
        etc_otc_name: d.etc_otc_name,
        item_image: d.item_image,
      })),
      {
        checkedCount: data.summary.checked_count,
        comboCount: data.summary.combo_alert_count,
        dupCount:
          data.summary.efficacy_dup_count + data.summary.same_ingr_count,
        individualCount: data.summary.individual_alert_count,
        crushProhibitCount: data.summary.crush_prohibit_count,
        hasCritical: data.summary.has_critical_alert,
      },
    );
  }, [data, recordHistoryCheck]);

  const urlResolvedDrugs: TrayDrugItem[] = usingUrlSnapshot
    ? data?.drugs
      ? data.drugs.map((d) => ({
          item_seq: d.item_seq,
          item_name: d.item_name,
          entp_name: d.entp_name,
          etc_otc_name: d.etc_otc_name,
          item_image: d.item_image,
        }))
      : activeSeqs.length === 1 && singleUrlDrugQuery.data
        ? [
            {
              item_seq: singleUrlDrugQuery.data.item_seq,
              item_name: singleUrlDrugQuery.data.item_name,
              entp_name: singleUrlDrugQuery.data.entp_name,
              etc_otc_name: singleUrlDrugQuery.data.etc_otc_name,
              item_image: singleUrlDrugQuery.data.item_image,
            },
          ]
        : activeSeqs.map((seq) => ({ item_seq: seq, item_name: seq }))
    : [];

  const visibleTrayItems = usingUrlSnapshot ? urlResolvedDrugs : durItems;

  function handleAddSingle(drug: TrayDrugItem) {
    setUndoSnapshot(null);
    if (usingUrlSnapshot) {
      if (selectedSet.has(drug.item_seq)) {
        const remain = activeSeqs.filter((s) => s !== drug.item_seq);
        setSearchParams(remain.length > 0 ? { items: remain.join(",") } : {});
      } else if (activeSeqs.length < MAX_DUR_ITEMS) {
        setSearchParams({ items: [...activeSeqs, drug.item_seq].join(",") });
      }
      return;
    }
    toggleDur(drug);
  }

  function handleAddBatch(incoming: TrayDrugItem[]): BatchAddResult {
    setUndoSnapshot(null);
    if (usingUrlSnapshot) {
      const seen = new Set(activeSeqs);
      const nextSeqs = [...activeSeqs];
      let added = 0;
      let skippedDuplicate = 0;
      let skippedLimit = 0;
      for (const d of incoming) {
        if (seen.has(d.item_seq)) {
          skippedDuplicate += 1;
          continue;
        }
        if (nextSeqs.length >= MAX_DUR_ITEMS) {
          skippedLimit += 1;
          continue;
        }
        seen.add(d.item_seq);
        nextSeqs.push(d.item_seq);
        added += 1;
      }
      if (added > 0) {
        setSearchParams({ items: nextSeqs.join(",") });
      }
      return { added, skippedDuplicate, skippedLimit };
    }
    return addManyDur(incoming);
  }

  function handleClearAllIcon() {
    resetScanner();
    startNewHistorySession();
    if (usingUrlSnapshot && durItems.length > 0) {
      setSearchParams({});
      return;
    }
    if (visibleTrayItems.length > 0) {
      setUndoSnapshot(visibleTrayItems);
    }
    clearDur();
    if (searchParams.has("items")) {
      setSearchParams({});
    }
  }

  function copyShareLink() {
    if (activeSeqs.length < 2) return;
    const url = `${window.location.origin}/dur?items=${encodeURIComponent(activeSeqs.join(","))}`;
    void navigator.clipboard.writeText(url).then(() => {
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    });
  }

  const comboAlerts = data?.combo_alerts ?? [];
  const efficacyDupAlerts = data?.efficacy_dup_alerts ?? [];
  const sameIngrAlerts = data?.same_ingr_alerts ?? [];
  const individualAlerts = data?.individual_alerts ?? [];
  const missingSeqs = data?.missing_item_seqs ?? [];

  // 품목별 DUR·중복 감지 태그 집계 (종합 점검 리스트용)
  const perDrugFlags = new Map<
    string,
    {
      combo: number;
      effDup: boolean;
      sameIngr: boolean;
      indivTypes: string[];
    }
  >();
  if (data) {
    for (const d of data.drugs) {
      perDrugFlags.set(d.item_seq, {
        combo: 0,
        effDup: false,
        sameIngr: false,
        indivTypes: [],
      });
    }
    for (const c of comboAlerts) {
      const fa = perDrugFlags.get(c.item_seq_a);
      if (fa) fa.combo += 1;
      const fb = perDrugFlags.get(c.item_seq_b);
      if (fb) fb.combo += 1;
    }
    for (const e of efficacyDupAlerts) {
      for (const s of e.item_seqs) {
        const f = perDrugFlags.get(s);
        if (f) f.effDup = true;
      }
    }
    for (const si of sameIngrAlerts) {
      for (const s of si.item_seqs) {
        const f = perDrugFlags.get(s);
        if (f) f.sameIngr = true;
      }
    }
    for (const ind of individualAlerts) {
      const f = perDrugFlags.get(ind.item_seq);
      const label = ind.type_name ?? ind.dur_type;
      if (f && !f.indivTypes.includes(label)) {
        f.indivTypes.push(label);
      }
    }
  }

  const crushCautionCount = data
    ? data.drugs.filter((d) => d.dispense_signal.crush_status === "caution")
        .length
    : 0;

  const nonCriticalCount = data
    ? data.summary.efficacy_dup_count +
      data.summary.same_ingr_count +
      data.summary.individual_alert_count +
      data.summary.crush_prohibit_count +
      crushCautionCount
    : 0;

  const showHistorySection =
    historyEntries.length > 0 && (activeSeqs.length < 2 || historyOpen);

  return (
    <div className="mx-auto max-w-6xl space-y-5 px-4 py-6 sm:px-6">
      {/* 페이지 헤더 */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <span className="inline-flex items-center gap-1.5 text-xs font-bold text-amber-700">
            <ShieldAlert className="h-4 w-4" />
            다제 처방 안전성 · 조제 검수
          </span>
          <h1 className="mt-1 text-2xl font-extrabold tracking-tight text-slate-900">
            다제 DUR 통합 점검
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            제품명 검색, 바코드 스캔, 처방 코드 붙여넣기를 한 창에서 입력해 2~
            {MAX_DUR_ITEMS}개 의약품의 DUR 금기·중복 및 산제·분할 적합성을 일괄
            판정합니다.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {activeSeqs.length >= 2 && historyEntries.length > 0 && (
            <Button
              variant="secondary"
              size="sm"
              onClick={() => setHistoryOpen((prev) => !prev)}
            >
              <History className="h-3.5 w-3.5 text-brand-600" />
              최근 점검 ({historyEntries.length})
            </Button>
          )}
          {activeSeqs.length >= 2 && activeSeqs.length <= MAX_COMPARE_ITEMS && (
            <Link
              to={`/compare?items=${encodeURIComponent(activeSeqs.join(","))}`}
            >
              <Button variant="secondary" size="sm">
                <GitCompareArrows className="h-3.5 w-3.5" />
                비교
              </Button>
            </Link>
          )}
          {activeSeqs.length >= 2 && (
            <Button variant="secondary" size="sm" onClick={copyShareLink}>
              {copied ? (
                <>
                  <Check className="h-3.5 w-3.5 text-emerald-600" />
                  링크 복사됨
                </>
              ) : (
                <>
                  <Copy className="h-3.5 w-3.5" />
                  점검 링크 공유
                </>
              )}
            </Button>
          )}
        </div>
      </div>

      {/* 단일 통합 입력창 & 선택 칩 카드 */}
      <Card>
        {usingUrlSnapshot && (
          <div className="mb-3.5 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-brand-200/80 bg-brand-50/65 px-3.5 py-2.5 text-xs text-brand-900">
            <span>
              전달된 <strong>{activeSeqs.length}개 품목</strong>을 점검 중입니다.
              {durItems.length > 0
                ? ` (기존 내 점검함 ${durItems.length}개 별도 보관 중)`
                : ""}
            </span>
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={() => {
                  replaceDur(urlResolvedDrugs);
                  setSearchParams({});
                  resetScanner();
                }}
                className="rounded-lg bg-brand-600 px-2.5 py-1 font-bold text-white transition hover:bg-brand-700"
              >
                내 점검함에 반영
              </button>
              {durItems.length > 0 && (
                <button
                  type="button"
                  onClick={() => {
                    setSearchParams({});
                    resetScanner();
                  }}
                  className="font-semibold text-brand-700 hover:underline"
                >
                  기존 점검함 보기
                </button>
              )}
            </div>
          </div>
        )}

        <UnifiedDrugSearchBar
          key={scannerResetKey}
          selectedSeqs={selectedSet}
          maxItems={MAX_DUR_ITEMS}
          context="dur"
          onAddSingle={handleAddSingle}
          onAddBatch={handleAddBatch}
        />

        <WatchlistQuickPicker
          selectedSeqs={selectedSet}
          maxItems={MAX_DUR_ITEMS}
          context="dur"
          onToggleDrug={handleAddSingle}
          onAddBatch={handleAddBatch}
        />

        {/* 선택된 의약품 칩 + 바로 옆 컴팩트 비우기 아이콘 */}
        {visibleTrayItems.length > 0 && (
          <div className="mt-4 border-t border-slate-100 pt-3.5">
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-bold text-slate-600">
                점검 대상 의약품{" "}
                <span className="text-brand-600">
                  ({visibleTrayItems.length}/{MAX_DUR_ITEMS})
                </span>
              </span>
              <button
                type="button"
                onClick={handleClearAllIcon}
                title={
                  usingUrlSnapshot && durItems.length > 0
                    ? "전달 목록 닫기"
                    : "선택 품목 전체 비우기"
                }
                aria-label="선택 품목 전체 비우기"
                className="inline-flex h-7 w-7 items-center justify-center rounded-lg text-slate-400 transition hover:bg-rose-50 hover:text-rose-600"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>

            <div className="mt-2 flex flex-wrap gap-2">
              {visibleTrayItems.map((item) => (
                <span
                  key={item.item_seq}
                  className="inline-flex items-center gap-1.5 rounded-full border border-brand-200 bg-brand-50/70 px-3 py-1.5 text-xs font-semibold text-brand-900"
                >
                  <Link
                    to={`/drugs/${item.item_seq}`}
                    className="hover:underline"
                  >
                    {item.item_name}
                  </Link>
                  <button
                    type="button"
                    aria-label={`${item.item_name} 제거`}
                    onClick={() => {
                      if (usingUrlSnapshot) {
                        const remain = activeSeqs.filter(
                          (s) => s !== item.item_seq,
                        );
                        if (remain.length === 0) {
                          resetScanner();
                          startNewHistorySession();
                        }
                        setSearchParams(
                          remain.length > 0 ? { items: remain.join(",") } : {},
                        );
                      } else {
                        if (durItems.length <= 1) {
                          resetScanner();
                          startNewHistorySession();
                        }
                        removeDur(item.item_seq);
                      }
                    }}
                    className="rounded-full p-0.5 text-brand-600 hover:bg-brand-100"
                  >
                    <X className="h-3 w-3" />
                  </button>
                </span>
              ))}
            </div>
          </div>
        )}

        {/* 아이콘 비우기 실수 방지용 1줄 되돌리기 바 */}
        {visibleTrayItems.length === 0 &&
          undoSnapshot &&
          undoSnapshot.length > 0 && (
            <div className="mt-3.5 flex items-center justify-between gap-2 rounded-xl bg-slate-50 px-3.5 py-2 text-xs text-slate-600">
              <span>
                선택했던 <strong>{undoSnapshot.length}개 품목</strong>을
                비웠습니다.
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => {
                    replaceDur(undoSnapshot);
                    setUndoSnapshot(null);
                  }}
                  className="inline-flex items-center gap-1 font-bold text-brand-600 hover:underline"
                >
                  <RotateCcw className="h-3 w-3" />
                  되돌리기
                </button>
                <button
                  type="button"
                  onClick={() => setUndoSnapshot(null)}
                  aria-label="되돌리기 안내 닫기"
                  className="rounded p-0.5 text-slate-400 hover:text-slate-600"
                >
                  <X className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          )}
      </Card>

      {/* 최근 DUR 점검 내역 리스트 (비어 있을 때 기본 노출 / 점검 중에는 상단 버튼으로 토글) */}
      {showHistorySection && (
        <Card>
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <History className="h-4 w-4 text-brand-600" />
              <h2 className="text-sm font-bold text-slate-900">
                최근 DUR 점검 내역
              </h2>
              <Badge variant="slate">{historyEntries.length}</Badge>
            </div>
            <button
              type="button"
              onClick={clearAllHistory}
              title="최근 점검 내역 전체 비우기"
              aria-label="최근 점검 내역 전체 비우기"
              className="inline-flex h-7 w-7 items-center justify-center rounded-lg text-slate-400 transition hover:bg-rose-50 hover:text-rose-600"
            >
              <Trash2 className="h-3.5 w-3.5" />
            </button>
          </div>

          <div className="mt-3 divide-y divide-slate-100 rounded-xl border border-line">
            {historyEntries.map((entry) => {
              const isCurrent =
                activeSeqs.length >= 2 && entry.signature === activeSignature;
              const leadNames = entry.drugs
                .slice(0, 2)
                .map((d) => d.item_name.split("(")[0].trim())
                .join(" · ");
              const extraCnt = Math.max(0, entry.drugs.length - 2);
              const totalAlerts =
                entry.summary.comboCount +
                entry.summary.dupCount +
                entry.summary.individualCount +
                entry.summary.crushProhibitCount;

              return (
                <div
                  key={entry.id}
                  className="flex flex-col gap-2.5 px-3.5 py-3 text-xs sm:flex-row sm:items-center sm:justify-between"
                >
                  <div className="min-w-0 flex-1 space-y-1">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="font-bold text-slate-900">
                        {leadNames}
                        {extraCnt > 0 ? ` 외 ${extraCnt}종` : ""}
                      </span>
                      <span className="text-[11px] font-semibold text-brand-600">
                        ({entry.drugs.length}품목)
                      </span>
                      <span className="font-mono text-[11px] text-slate-400">
                        {formatHistoryTime(entry.checkedAt)}
                      </span>
                    </div>

                    <div className="flex flex-wrap items-center gap-1">
                      {entry.summary.comboCount > 0 && (
                        <Badge variant="rose" emphasis="solid">
                          병용금기 {entry.summary.comboCount}
                        </Badge>
                      )}
                      {entry.summary.dupCount > 0 && (
                        <Badge variant="amber">
                          중복 {entry.summary.dupCount}
                        </Badge>
                      )}
                      {entry.summary.crushProhibitCount > 0 && (
                        <Badge variant="rose">
                          분쇄불가 {entry.summary.crushProhibitCount}
                        </Badge>
                      )}
                      {entry.summary.individualCount > 0 && (
                        <Badge variant="slate">
                          개별주의 {entry.summary.individualCount}
                        </Badge>
                      )}
                      {totalAlerts === 0 && (
                        <Badge variant="emerald">특이 경고 없음</Badge>
                      )}
                    </div>
                  </div>

                  <div className="flex shrink-0 items-center gap-1.5 self-end sm:self-center">
                    {isCurrent ? (
                      <Badge variant="blue">현재 점검 중</Badge>
                    ) : (
                      <button
                        type="button"
                        onClick={() => {
                          startNewHistorySession();
                          replaceDur(entry.drugs);
                          if (searchParams.has("items")) {
                            setSearchParams({});
                          }
                          setUndoSnapshot(null);
                          setHistoryOpen(false);
                        }}
                        className="rounded-lg border border-brand-200 bg-brand-50/80 px-2.5 py-1 font-bold text-brand-700 transition hover:bg-brand-100"
                      >
                        불러오기
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => removeHistoryEntry(entry.id)}
                      title="이 내역 삭제"
                      aria-label="이 점검 내역 삭제"
                      className="flex h-6 w-6 items-center justify-center rounded-md text-slate-400 transition hover:bg-slate-100 hover:text-slate-600"
                    >
                      <X className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </Card>
      )}

      {/* 분석 결과 본문 */}
      {activeSeqs.length < 2 ? (
        <EmptyState
          icon={<ShieldAlert className="h-6 w-6 text-amber-500" />}
          title="최소 2개 이상의 의약품을 담거나 스캔해 주세요"
          description="위 통합 입력창에 처방전 보험코드 여러 줄을 바로 붙여넣거나(Ctrl+V), 약통 바코드 스캔·제품명 검색으로 2개 이상 담으면 즉시 분석합니다."
          action={
            <Link to="/drugs">
              <Button variant="primary" size="sm">
                통합 검색에서 의약품 담기
              </Button>
            </Link>
          }
        />
      ) : checkQuery.isError ? (
        <ErrorBanner
          error={checkQuery.error}
          onRetry={() => void checkQuery.refetch()}
        />
      ) : checkQuery.isPending || !data ? (
        <div className="space-y-4">
          <Skeleton className="h-28 w-full rounded-2xl" />
          <Skeleton className="h-44 w-full rounded-2xl" />
        </div>
      ) : (
        <div className="space-y-5">
          {/* 최상단 종합 판정 배너 */}
          <div
            role="status"
            className={
              data.summary.has_critical_alert
                ? "rounded-2xl border-2 border-rose-300 bg-rose-50 p-5"
                : nonCriticalCount > 0
                  ? "rounded-2xl border border-amber-300 bg-amber-50/80 p-5"
                  : "rounded-2xl border border-emerald-200 bg-emerald-50/70 p-5"
            }
          >
            <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
              <div className="flex items-start gap-3">
                {data.summary.has_critical_alert ? (
                  <AlertOctagon className="mt-0.5 h-6 w-6 shrink-0 text-rose-600" />
                ) : nonCriticalCount > 0 ? (
                  <AlertTriangle className="mt-0.5 h-6 w-6 shrink-0 text-amber-600" />
                ) : (
                  <ShieldCheck className="mt-0.5 h-6 w-6 shrink-0 text-emerald-600" />
                )}
                <div>
                  <h2 className="text-base font-extrabold text-slate-900">
                    {data.summary.has_critical_alert
                      ? "중대 DUR 경고(병용금기 또는 임부·연령금기)가 감지되었습니다"
                      : nonCriticalCount > 0
                        ? "중복 투여 · 산제(분쇄) 주의 또는 개별 DUR 주의사항 확인이 필요합니다"
                        : "선택한 품목 간 등록된 DUR 금기·중복 및 분쇄불가 경고가 없습니다"}
                  </h2>
                  <p className="mt-1 text-xs text-slate-600">
                    총 {data.summary.checked_count}개 품목 점검 완료
                    {missingSeqs.length > 0
                      ? ` · 미조회 코드 ${missingSeqs.length}건(${missingSeqs.join(", ")})`
                      : ""}
                  </p>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
                <div className="rounded-xl bg-white/90 px-3 py-2 text-center shadow-2xs">
                  <p className="text-[11px] font-medium text-slate-500">
                    병용금기
                  </p>
                  <p className="text-lg font-extrabold text-rose-600">
                    {data.summary.combo_alert_count}
                  </p>
                </div>
                <div className="rounded-xl bg-white/90 px-3 py-2 text-center shadow-2xs">
                  <p className="text-[11px] font-medium text-slate-500">
                    효능군 중복
                  </p>
                  <p className="text-lg font-extrabold text-amber-600">
                    {data.summary.efficacy_dup_count}
                  </p>
                </div>
                <div className="rounded-xl bg-white/90 px-3 py-2 text-center shadow-2xs">
                  <p className="text-[11px] font-medium text-slate-500">
                    동일성분
                  </p>
                  <p className="text-lg font-extrabold text-amber-600">
                    {data.summary.same_ingr_count}
                  </p>
                </div>
                <div className="rounded-xl bg-white/90 px-3 py-2 text-center shadow-2xs">
                  <p className="text-[11px] font-medium text-slate-500">
                    개별 DUR
                  </p>
                  <p className="text-lg font-extrabold text-brand-700">
                    {data.summary.individual_alert_count}
                  </p>
                </div>
                <div className="col-span-2 rounded-xl bg-white/90 px-3 py-2 text-center shadow-2xs sm:col-span-1">
                  <p className="text-[11px] font-medium text-slate-500">
                    분쇄 불가
                  </p>
                  <p className="text-lg font-extrabold text-rose-600">
                    {data.summary.crush_prohibit_count}
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* 1. 병용금기 상세 */}
          {comboAlerts.length > 0 && (
            <Card className="border-rose-200">
              <h3 className="flex items-center gap-2 text-base font-bold text-rose-800">
                <AlertOctagon className="h-4 w-4" />
                병용금기 경고 ({comboAlerts.length}건)
              </h3>
              <div className="mt-3 space-y-2.5">
                {comboAlerts.map((a, idx) => (
                  <div
                    key={`${a.item_seq_a}-${a.item_seq_b}-${a.base_ingr_code}-${idx}`}
                    className="rounded-xl border border-rose-200/80 bg-rose-50/40 p-4 text-xs"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-1.5 font-bold text-slate-900">
                        <Link
                          to={`/drugs/${a.item_seq_a}`}
                          className="text-brand-700 hover:underline"
                        >
                          {a.item_name_a}
                        </Link>
                        <span className="text-rose-500">✕</span>
                        <Link
                          to={`/drugs/${a.item_seq_b}`}
                          className="text-brand-700 hover:underline"
                        >
                          {a.item_name_b}
                        </Link>
                      </div>
                      {a.notice_date && (
                        <span className="font-mono text-[11px] text-slate-400">
                          고시 {formatDate(a.notice_date)}
                        </span>
                      )}
                    </div>
                    <p className="mt-1.5 font-semibold text-rose-700">
                      금기 성분 조합:{" "}
                      {a.base_ingr_kor_name ?? a.base_ingr_code} +{" "}
                      {a.target_ingr_kor_name ?? a.target_ingr_code}
                    </p>
                    {a.prohibit_content && (
                      <p className="mt-1.5 leading-relaxed text-slate-700">
                        {a.prohibit_content}
                      </p>
                    )}
                    {a.remark && (
                      <p className="mt-1.5 inline-flex flex-wrap items-center gap-1.5 rounded-md bg-amber-500/10 px-2 py-1 text-[11px] font-semibold text-amber-900">
                        <span>적용 조건 · 비고:</span>
                        <span>{a.remark}</span>
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </Card>
          )}

          {/* 2. 효능군 중복 & 동일성분 중복 */}
          {(efficacyDupAlerts.length > 0 || sameIngrAlerts.length > 0) && (
            <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
              {efficacyDupAlerts.length > 0 && (
                <Card className="border-amber-200">
                  <h3 className="flex items-center gap-2 text-base font-bold text-amber-900">
                    <Layers className="h-4 w-4 text-amber-600" />
                    효능군 중복 ({efficacyDupAlerts.length}건)
                  </h3>
                  <div className="mt-3 space-y-2.5">
                    {efficacyDupAlerts.map((e, i) => (
                      <div
                        key={`${e.effect_group_name}-${i}`}
                        className="rounded-xl border border-amber-200/70 bg-amber-50/40 p-3.5 text-xs"
                      >
                        <div className="flex flex-wrap items-center gap-1.5">
                          <Badge variant="amber">{e.effect_group_name}</Badge>
                          {e.series_name && (
                            <Badge variant="slate">{e.series_name}</Badge>
                          )}
                        </div>
                        <div className="mt-2 flex flex-wrap gap-1.5">
                          {e.item_seqs.map((seq, j) => (
                            <Link
                              key={seq}
                              to={`/drugs/${seq}`}
                              className="rounded-lg border border-white bg-white px-2.5 py-1 font-semibold text-slate-800 hover:text-brand-700"
                            >
                              {e.item_names[j] ?? seq}
                            </Link>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                </Card>
              )}

              {sameIngrAlerts.length > 0 && (
                <Card className="border-amber-200">
                  <h3 className="flex items-center gap-2 text-base font-bold text-amber-900">
                    <Pill className="h-4 w-4 text-amber-600" />
                    동일 주성분 중복 ({sameIngrAlerts.length}건)
                  </h3>
                  <div className="mt-3 space-y-2.5">
                    {sameIngrAlerts.map((s) => (
                      <div
                        key={s.ingr_base_code}
                        className="rounded-xl border border-amber-200/70 bg-amber-50/40 p-3.5 text-xs"
                      >
                        <Badge variant="amber" className="font-mono">
                          성분코드 {s.ingr_base_code}
                        </Badge>
                        <div className="mt-2 flex flex-wrap gap-1.5">
                          {s.item_seqs.map((seq, j) => (
                            <Link
                              key={seq}
                              to={`/drugs/${seq}`}
                              className="rounded-lg border border-white bg-white px-2.5 py-1 font-semibold text-slate-800 hover:text-brand-700"
                            >
                              {s.item_names[j] ?? seq}
                            </Link>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                </Card>
              )}
            </div>
          )}

          {/* 3. 처방 품목별 종합 점검 리스트 (DUR · 중복 · 산제/분할 적합성 통합) */}
          <Card>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <ClipboardList className="h-4 w-4 text-brand-600" />
                <h3 className="text-base font-bold text-slate-900">
                  처방 품목별 종합 점검 내역 ({data.drugs.length}품목)
                </h3>
                {data.summary.crush_prohibit_count > 0 && (
                  <Badge variant="rose" emphasis="solid">
                    분쇄 불가 {data.summary.crush_prohibit_count}품목
                  </Badge>
                )}
                {crushCautionCount > 0 && (
                  <Badge variant="amber">
                    산제 조제 주의 {crushCautionCount}품목
                  </Badge>
                )}
              </div>
              <span className="text-[11px] text-slate-400">
                품목별 DUR 감지 현황 및 산제(가루약)·반알 분할 판정
              </span>
            </div>

            <div className="mt-3 divide-y divide-slate-100 rounded-xl border border-line">
              {data.drugs.map((d) => {
                const flags = perDrugFlags.get(d.item_seq);
                const hasAnyDurFlag = Boolean(
                  flags &&
                    (flags.combo > 0 ||
                      flags.effDup ||
                      flags.sameIngr ||
                      flags.indivTypes.length > 0),
                );

                return (
                  <div
                    key={d.item_seq}
                    className="flex flex-col gap-2.5 px-4 py-3 text-xs lg:flex-row lg:items-center lg:justify-between"
                  >
                    <div className="min-w-0 flex-1 space-y-1.5">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <Link
                          to={`/drugs/${d.item_seq}`}
                          className="font-bold text-slate-900 hover:text-brand-700 hover:underline"
                        >
                          {d.item_name}
                        </Link>
                        {!d.is_active_permit && (
                          <Badge variant="rose" emphasis="solid">
                            유통중지
                          </Badge>
                        )}
                        {d.form_name && (
                          <span className="text-[11px] text-slate-400">
                            {d.form_name}
                          </span>
                        )}
                        {d.edi_code && (
                          <span className="font-mono text-[11px] text-slate-400">
                            EDI {d.edi_code}
                          </span>
                        )}
                      </div>

                      <div className="flex flex-wrap items-center gap-1">
                        {flags && flags.combo > 0 && (
                          <Badge variant="rose" emphasis="solid">
                            병용금기 {flags.combo}
                          </Badge>
                        )}
                        {flags?.effDup && (
                          <Badge variant="amber">효능군 중복</Badge>
                        )}
                        {flags?.sameIngr && (
                          <Badge variant="amber">동일성분 중복</Badge>
                        )}
                        {flags?.indivTypes.map((t) => (
                          <Badge
                            key={t}
                            variant={
                              t.includes("임부") || t.includes("연령")
                                ? "rose"
                                : "slate"
                            }
                          >
                            {t}
                          </Badge>
                        ))}
                        {!hasAnyDurFlag && (
                          <span className="text-[11px] text-emerald-700">
                            DUR 금기·중복 없음
                          </span>
                        )}
                      </div>
                    </div>

                    <div className="shrink-0">
                      <DispenseSignalBadges
                        signal={d.dispense_signal}
                        mode="matrix"
                      />
                    </div>
                  </div>
                );
              })}
            </div>

            <p className="mt-2.5 text-[11px] leading-relaxed text-slate-400">
              ※ 경관투여(L-tube) 또는 산제 조제 시 장용·서방 여부 외에도 세포독성·최기형성 약물 취급 주의 및 튜브 폐색 여부를 허가사항 원문에서 함께 확인하세요.
            </p>
          </Card>

          {/* 4. 개별 품목 DUR 주의사항 상세 */}
          {individualAlerts.length > 0 && (
            <Card>
              <h3 className="text-base font-bold text-slate-900">
                개별 품목 DUR 주의사항 상세 ({individualAlerts.length}건)
              </h3>
              <div className="mt-3 divide-y divide-slate-100 rounded-xl border border-line">
                {individualAlerts.map((ind, idx) => (
                  <div
                    key={`${ind.item_seq}-${ind.dur_type}-${idx}`}
                    className="p-3.5 text-xs"
                  >
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Badge
                        variant={
                          ind.dur_type === "pregnancy" || ind.dur_type === "age"
                            ? "rose"
                            : "amber"
                        }
                        emphasis={
                          ind.dur_type === "pregnancy" || ind.dur_type === "age"
                            ? "solid"
                            : "soft"
                        }
                      >
                        {ind.type_name ?? ind.dur_type}
                      </Badge>
                      {ind.preg_grade && (
                        <Badge
                          variant="rose"
                          emphasis={
                            ind.preg_grade.startsWith("1") ? "solid" : "soft"
                          }
                        >
                          임부 {ind.preg_grade}
                        </Badge>
                      )}
                      {ind.age_base && (
                        <Badge variant="rose">{ind.age_base}</Badge>
                      )}
                      {ind.max_qty && (
                        <Badge variant="amber">1일 최대 {ind.max_qty}</Badge>
                      )}
                      {ind.max_dosage_term && (
                        <Badge variant="amber">
                          최대 {ind.max_dosage_term}
                        </Badge>
                      )}
                      <Link
                        to={`/drugs/${ind.item_seq}`}
                        className="font-bold text-slate-900 hover:text-brand-700 hover:underline"
                      >
                        {ind.item_name}
                      </Link>
                      {ind.ingr_name && (
                        <span className="text-slate-500">({ind.ingr_name})</span>
                      )}
                    </div>
                    {ind.prohibit_content && (
                      <p className="mt-1.5 leading-relaxed text-slate-700">
                        {ind.prohibit_content}
                      </p>
                    )}
                    {ind.remark && (
                      <p className="mt-1 text-slate-500">비고: {ind.remark}</p>
                    )}
                  </div>
                ))}
              </div>
            </Card>
          )}
        </div>
      )}
    </div>
  );
}
