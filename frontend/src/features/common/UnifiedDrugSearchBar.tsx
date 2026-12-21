import { useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  Barcode,
  Camera,
  Check,
  CheckCircle2,
  CornerDownLeft,
  Loader2,
  Plus,
  Search,
  X,
} from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import type { ResolvedCodeDrugItem } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { DrugThumb } from "@/components/ui/DrugThumb";
import { ImeInput } from "@/components/ui/ImeInput";
import { useDebounce } from "@/hooks/useDebounce";
import { cn } from "@/lib/cn";
import {
  CameraBarcodeDialog,
  type CameraScanOutcome,
} from "@/features/common/CameraBarcodeDialog";
import type { BatchAddResult, TrayDrugItem } from "@/stores/useTrayStore";

interface UnifiedDrugSearchBarProps {
  selectedSeqs: ReadonlySet<string>;
  maxItems: number;
  context: "dur" | "compare" | "watchlist";
  onAddSingle: (drug: TrayDrugItem) => void;
  onAddBatch: (drugs: TrayDrugItem[]) => BatchAddResult;
}

interface ScanFeedback {
  added: number;
  skippedDuplicate: number;
  skippedLimit: number;
  unresolved: string[];
  inactiveDrugs: string[];
  legacyTransitions: Array<{ from: string; name: string }>;
  allResolvedSeqs: string[];
  errorMessage?: string;
}

const SINGLE_COMPLETE_CODE_RE =
  /^(?:\(01\)\s*\d{14}\S*|(?:\][A-Za-z0-9]{2})?01\d{14}\S*|\d{9}|\d{13,14}|[A-Za-z]\d{7,9})$/;

function hasCodeToken(raw: string): boolean {
  if (/\(01\)\s*\d{14}|01\d{14}/.test(raw)) return true;
  const parts = raw.split(/[\s,;|\t\r\n]+/).filter(Boolean);
  return parts.some((p) => {
    const clean = p.replace(/^["'`[<]+|["'`\]>]+$/g, "");
    if (!/^[A-Za-z0-9()-]{6,64}$/.test(clean)) return false;
    let digits = 0;
    for (const ch of clean) {
      if (ch >= "0" && ch <= "9") digits += 1;
    }
    return digits >= 5;
  });
}

function isDirectCodeBatchInput(trimmed: string): boolean {
  if (!trimmed) return false;
  if (SINGLE_COMPLETE_CODE_RE.test(trimmed)) return true;
  if (/[가-힣]/.test(trimmed)) return false;
  const parts = trimmed.split(/[\s,;|]+/).filter(Boolean);
  return parts.length >= 2 && hasCodeToken(trimmed);
}

function shouldInterceptClipboardPaste(
  rawClip: string,
  currentInput: string,
): boolean {
  const trimmed = rawClip.trim();
  if (!trimmed) return false;
  const isMultiLineOrDelimited = /[\r\n\t,;|]|\s+\S+/.test(trimmed);
  if (isMultiLineOrDelimited && hasCodeToken(trimmed)) {
    return true;
  }
  if (!currentInput.trim() && SINGLE_COMPLETE_CODE_RE.test(trimmed)) {
    return true;
  }
  return false;
}

function toTrayDrug(item: ResolvedCodeDrugItem): TrayDrugItem {
  return {
    item_seq: item.item_seq,
    item_name: item.item_name,
    entp_name: item.entp_name,
    etc_otc_name: item.etc_otc_name,
    item_image: item.item_image,
  };
}

export function UnifiedDrugSearchBar({
  selectedSeqs,
  maxItems,
  context,
  onAddSingle,
  onAddBatch,
}: UnifiedDrugSearchBarProps) {
  const containerRef = useRef<HTMLDivElement>(null);

  function focusSearchInput() {
    containerRef.current
      ?.querySelector<HTMLInputElement>('input[type="text"]')
      ?.focus();
  }

  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const [highlightIdx, setHighlightIdx] = useState(0);
  const [resolving, setResolving] = useState(false);
  const [feedback, setFeedback] = useState<ScanFeedback | null>(null);
  const [cameraOpen, setCameraOpen] = useState(false);

  const trimmed = query.trim();
  const isFull = selectedSeqs.size >= maxItems;
  const isBatchCodeTyping = isDirectCodeBatchInput(trimmed);
  const multiTokenCodeMode =
    !SINGLE_COMPLETE_CODE_RE.test(trimmed) && isBatchCodeTyping;

  const debounced = useDebounce(trimmed, 180);
  const shouldFetchAc =
    open && !isFull && !multiTokenCodeMode && debounced.length >= 2;

  const acQuery = useQuery({
    queryKey: queryKeys.drugs.autocomplete(debounced, true),
    enabled: shouldFetchAc,
    staleTime: 30_000,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/autocomplete", {
          params: {
            query: {
              q: debounced,
              limit: 8,
              active_only: true,
            },
          },
        }),
      ).data,
  });

  useEffect(() => {
    function handleOutside(event: MouseEvent) {
      if (
        containerRef.current &&
        !containerRef.current.contains(event.target as Node)
      ) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", handleOutside);
    return () => document.removeEventListener("mousedown", handleOutside);
  }, []);

  const suggestions = shouldFetchAc ? (acQuery.data ?? []) : [];
  const showDropdown =
    shouldFetchAc && (suggestions.length > 0 || !acQuery.isFetching);

  async function resolveAndAddCodes(
    rawInput: string,
    keepFocus: boolean,
  ): Promise<CameraScanOutcome> {
    const clean = rawInput.trim();
    if (!clean || resolving || isFull) {
      return { ok: false, message: "추가할 수 없는 상태입니다." };
    }

    setResolving(true);
    setOpen(false);
    try {
      const payload = unwrapApi(
        await apiClient.POST("/api/v1/drugs/resolve-codes", {
          body: { raw_text: clean },
        }),
      ).data;

      const trayItems = payload.resolved.map(toTrayDrug);
      const batchRes = onAddBatch(trayItems);

      setFeedback({
        added: batchRes.added,
        skippedDuplicate:
          batchRes.skippedDuplicate + payload.duplicate_skipped_count,
        skippedLimit: batchRes.skippedLimit,
        unresolved: payload.unresolved,
        inactiveDrugs: payload.resolved
          .filter((r) => !r.is_active_permit)
          .map((r) => r.item_name),
        legacyTransitions: payload.resolved
          .filter((r) => Boolean(r.legacy_from_edi))
          .map((r) => ({
            from: r.legacy_from_edi ?? "",
            name: r.item_name,
          })),
        allResolvedSeqs: payload.resolved.map((r) => r.item_seq),
      });

      if (payload.unresolved.length === 0) {
        setQuery("");
      } else {
        setQuery(payload.unresolved.join(" "));
      }

      if (payload.resolved.length === 0) {
        return {
          ok: false,
          message: `미등록 바코드·코드입니다 (${clean})`,
        };
      }
      const firstDrug = payload.resolved[0];
      if (batchRes.added === 0 && batchRes.skippedDuplicate > 0) {
        return {
          ok: true,
          message: `이미 담긴 품목입니다: ${firstDrug.item_name}`,
        };
      }
      return {
        ok: true,
        message: `${firstDrug.item_name}${payload.resolved.length > 1 ? ` 외 ${payload.resolved.length - 1}건` : ""} 담기 완료`,
      };
    } catch (err) {
      const message =
        err instanceof Error
          ? err.message
          : "코드 조회 중 일시적인 오류가 발생했습니다.";
      setFeedback({
        added: 0,
        skippedDuplicate: 0,
        skippedLimit: 0,
        unresolved: [],
        inactiveDrugs: [],
        legacyTransitions: [],
        allResolvedSeqs: [],
        errorMessage: message,
      });
      return { ok: false, message };
    } finally {
      setResolving(false);
      if (keepFocus) {
        window.requestAnimationFrame(() => {
          focusSearchInput();
        });
      }
    }
  }

  function selectSuggestion(idx: number) {
    const item = suggestions[idx];
    if (!item || selectedSeqs.has(item.item_seq)) return;
    onAddSingle({
      item_seq: item.item_seq,
      item_name: item.item_name,
      entp_name: item.entp_name,
      etc_otc_name: item.etc_otc_name,
      item_image: item.item_image,
    });
    setFeedback(null);
    setQuery("");
    setHighlightIdx(0);
    setOpen(false);
    window.requestAnimationFrame(() => {
      focusSearchInput();
    });
  }

  return (
    <div ref={containerRef} className="relative">
      <div
        className={cn(
          "flex h-12 items-center gap-1.5 rounded-2xl border bg-white pl-3.5 pr-2 transition",
          isFull
            ? "border-slate-200 bg-slate-50 opacity-65"
            : "border-slate-200 shadow-2xs focus-within:border-brand-500 focus-within:ring-3 focus-within:ring-brand-100",
        )}
      >
        {isBatchCodeTyping ? (
          <Barcode className="h-4 w-4 shrink-0 text-brand-600" />
        ) : (
          <Search className="h-4 w-4 shrink-0 text-slate-400" />
        )}

        <ImeInput
          type="text"
          value={query}
          disabled={isFull || resolving}
          onFocus={() => setOpen(true)}
          onValueChange={(val) => {
            setQuery(val);
            setHighlightIdx(0);
            setOpen(true);
          }}
          onPaste={(e) => {
            const clip = e.clipboardData.getData("text");
            if (shouldInterceptClipboardPaste(clip, query)) {
              e.preventDefault();
              void resolveAndAddCodes(clip, true);
            }
          }}
          onKeyDown={(e) => {
            if (e.nativeEvent.isComposing) return;
            if (e.key === "Escape") {
              setOpen(false);
              return;
            }
            if (e.key === "ArrowDown" && showDropdown && suggestions.length > 0) {
              e.preventDefault();
              setHighlightIdx((prev) => (prev + 1) % suggestions.length);
              return;
            }
            if (e.key === "ArrowUp" && showDropdown && suggestions.length > 0) {
              e.preventDefault();
              setHighlightIdx(
                (prev) => (prev - 1 + suggestions.length) % suggestions.length,
              );
              return;
            }
            if (e.key === "Enter" && trimmed) {
              e.preventDefault();
              if (isBatchCodeTyping) {
                void resolveAndAddCodes(trimmed, true);
                return;
              }
              if (suggestions.length > 0) {
                const targetIdx =
                  !selectedSeqs.has(suggestions[highlightIdx]?.item_seq ?? "")
                    ? highlightIdx
                    : suggestions.findIndex(
                        (s) => !selectedSeqs.has(s.item_seq),
                      );
                if (targetIdx >= 0) {
                  selectSuggestion(targetIdx);
                }
              }
            }
          }}
          placeholder={
            isFull
              ? `최대 ${maxItems}개 품목이 모두 선택되었습니다`
              : "약품명·성분명 검색 또는 바코드 스캔 · 처방 코드 여러 줄 붙여넣기(Ctrl+V)"
          }
          aria-label="약품명 검색, 바코드 스캔 또는 처방 코드 여러 줄 붙여넣기"
          className="min-w-0 flex-1 bg-transparent px-1.5 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none disabled:cursor-not-allowed"
        />

        {resolving && (
          <Loader2 className="h-4 w-4 shrink-0 animate-spin text-brand-600" />
        )}

        {query && !resolving && (
          <button
            type="button"
            onClick={() => {
              setQuery("");
              focusSearchInput();
            }}
            aria-label="입력 지우기"
            className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-slate-400 transition hover:bg-slate-100 hover:text-slate-600"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        )}

        {isBatchCodeTyping && !resolving && !isFull && (
          <button
            type="button"
            onClick={() => void resolveAndAddCodes(trimmed, true)}
            className="inline-flex h-8 shrink-0 items-center gap-1 rounded-xl bg-brand-600 px-3 text-xs font-bold text-white transition hover:bg-brand-700"
          >
            <span>코드 담기</span>
            <CornerDownLeft className="h-3 w-3" />
          </button>
        )}

        <button
          type="button"
          disabled={isFull}
          onClick={() => setCameraOpen(true)}
          title="카메라 또는 사진으로 약통 바코드 스캔"
          aria-label="카메라 바코드 스캔"
          className="inline-flex h-8 shrink-0 items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50/90 px-2.5 text-xs font-semibold text-slate-700 transition hover:border-brand-200 hover:bg-brand-50 hover:text-brand-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          <Camera className="h-3.5 w-3.5 text-brand-600" />
          <span className="hidden sm:inline">바코드 스캔</span>
        </button>
      </div>

      <p className="mt-1.5 px-1 text-[11px] text-slate-400">
        청구프로그램·EMR 표 여러 줄을 그대로 붙여넣거나(Ctrl+V), 핸드 스캐너·카메라로 연속 스캔하면 즉시 담깁니다.
      </p>

      {/* 자동완성 드롭다운 */}
      {showDropdown && (
        <div className="absolute inset-x-0 top-12 z-40 mt-1 overflow-hidden rounded-2xl border border-line bg-white shadow-xl">
          {suggestions.length === 0 ? (
            <p className="px-4 py-3.5 text-xs text-slate-500">
              &ldquo;{debounced}&rdquo;에 일치하는 유통 중 의약품이 없습니다.
            </p>
          ) : (
            <div className="max-h-72 divide-y divide-slate-100 overflow-y-auto">
              {suggestions.map((item, idx) => {
                const alreadyAdded = selectedSeqs.has(item.item_seq);
                const isHighlighted = idx === highlightIdx && !alreadyAdded;
                return (
                  <button
                    key={item.item_seq}
                    type="button"
                    disabled={alreadyAdded}
                    onMouseEnter={() => setHighlightIdx(idx)}
                    onClick={() => selectSuggestion(idx)}
                    className={cn(
                      "flex w-full items-center gap-3 px-3.5 py-2.5 text-left transition",
                      alreadyAdded
                        ? "cursor-default bg-slate-50/70 opacity-65"
                        : isHighlighted
                          ? "bg-brand-50/80"
                          : "hover:bg-brand-50/50",
                    )}
                  >
                    <DrugThumb
                      src={item.item_image}
                      alt={item.item_name}
                      size="xs"
                    />
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-xs font-bold text-slate-900 sm:text-sm">
                        {item.item_name}
                      </p>
                      <p className="mt-0.5 truncate text-[11px] text-slate-500">
                        {item.entp_name ?? "-"}
                        {item.edi_code ? ` · EDI ${item.edi_code}` : ""}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-1.5">
                      <Badge
                        variant={
                          item.pay_type_label === "급여" ? "emerald" : "slate"
                        }
                      >
                        {item.pay_type_label}
                      </Badge>
                      {alreadyAdded ? (
                        <span className="inline-flex items-center gap-0.5 rounded-lg bg-slate-200 px-2 py-1 text-[11px] font-semibold text-slate-600">
                          <Check className="h-3 w-3" />
                          담김
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-0.5 rounded-lg bg-brand-600 px-2 py-1 text-[11px] font-semibold text-white">
                          <Plus className="h-3 w-3" />
                          추가
                        </span>
                      )}
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* 일괄 스캔 · 붙여넣기 결과 피드백 */}
      {feedback && (
        <div
          role="status"
          className="mt-2 flex flex-wrap items-start justify-between gap-2 rounded-xl border border-slate-200/80 bg-slate-50/80 px-3 py-2 text-xs"
        >
          <div className="space-y-1">
            {feedback.errorMessage ? (
              <p className="font-semibold text-rose-600">
                {feedback.errorMessage}
              </p>
            ) : (
              <div className="flex flex-wrap items-center gap-1.5">
                {feedback.added > 0 && (
                  <span className="inline-flex items-center gap-1 font-bold text-emerald-700">
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    {feedback.added}개 품목 담기 완료
                  </span>
                )}
                {feedback.skippedDuplicate > 0 && (
                  <Badge variant="slate">
                    중복·기선택 {feedback.skippedDuplicate}건 제외
                  </Badge>
                )}
                {feedback.skippedLimit > 0 && (
                  <Badge variant="amber">
                    최대 {maxItems}개 초과 {feedback.skippedLimit}건 미추가
                  </Badge>
                )}
                {context === "compare" &&
                  feedback.skippedLimit > 0 &&
                  feedback.allResolvedSeqs.length >= 2 && (
                    <Link
                      to={`/dur?items=${encodeURIComponent(feedback.allResolvedSeqs.slice(0, 20).join(","))}`}
                      className="font-bold text-brand-600 hover:underline"
                    >
                      전체 처방 다제 DUR 점검으로 열기 (
                      {Math.min(feedback.allResolvedSeqs.length, 20)}품목) →
                    </Link>
                  )}
              </div>
            )}

            {feedback.legacyTransitions.length > 0 && (
              <p className="text-[11px] text-slate-600">
                구 보험코드 자동 전환:{" "}
                {feedback.legacyTransitions
                  .map((t) => `${t.from} → ${t.name}`)
                  .join(", ")}
              </p>
            )}

            {feedback.inactiveDrugs.length > 0 && (
              <p className="inline-flex items-center gap-1 text-[11px] font-semibold text-amber-800">
                <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-amber-600" />
                취하·유통중지 허가 품목 포함: {feedback.inactiveDrugs.join(", ")}
              </p>
            )}

            {feedback.unresolved.length > 0 && (
              <div className="flex flex-wrap items-center gap-1 pt-0.5">
                <span className="font-bold text-rose-700">
                  미인식 코드 {feedback.unresolved.length}건:
                </span>
                {feedback.unresolved.map((u, idx) => (
                  <Badge key={`${u}-${idx}`} variant="rose">
                    {u}
                  </Badge>
                ))}
              </div>
            )}
          </div>

          <button
            type="button"
            onClick={() => setFeedback(null)}
            aria-label="알림 닫기"
            className="rounded p-0.5 text-slate-400 hover:bg-slate-200/70 hover:text-slate-600"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      {cameraOpen && (
        <CameraBarcodeDialog
          maxItems={maxItems}
          currentCount={selectedSeqs.size}
          onDetectedCode={(code) => resolveAndAddCodes(code, false)}
          onClose={() => setCameraOpen(false)}
        />
      )}
    </div>
  );
}
