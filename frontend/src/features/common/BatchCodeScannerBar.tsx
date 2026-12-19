import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  Barcode,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Loader2,
  X,
} from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import type { ResolvedCodeDrugItem } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { cn } from "@/lib/cn";
import type { BatchAddResult, TrayDrugItem } from "@/stores/useTrayStore";

interface BatchCodeScannerBarProps {
  maxItems: number;
  currentCount: number;
  context: "dur" | "compare";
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

// 빈 스캔창에 단일 완결 코드(9자리 EDI/품목코드, 13~14자리 바코드, 구 EDI, GS1-128) 붙여넣기 시 즉시 담기
const SINGLE_COMPLETE_CODE_RE =
  /^(?:\(01\)\s*\d{14}\S*|(?:\][A-Za-z0-9]{2})?01\d{14}\S*|\d{9}|\d{13,14}|[A-Za-z]\d{7,9})$/;

function toTrayDrug(item: ResolvedCodeDrugItem): TrayDrugItem {
  return {
    item_seq: item.item_seq,
    item_name: item.item_name,
    entp_name: item.entp_name,
    etc_otc_name: item.etc_otc_name,
    item_image: item.item_image,
  };
}

export function BatchCodeScannerBar({
  maxItems,
  currentCount,
  context,
  onAddBatch,
}: BatchCodeScannerBarProps) {
  const [textValue, setTextValue] = useState("");
  const [multiline, setMultiline] = useState(false);
  const [loading, setLoading] = useState(false);
  const [feedback, setFeedback] = useState<ScanFeedback | null>(null);

  const inputRef = useRef<HTMLInputElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const isFull = currentCount >= maxItems;

  async function submitCodes(rawInput: string, keepScannerFocus: boolean) {
    const trimmed = rawInput.trim();
    if (!trimmed || loading || isFull) {
      return;
    }

    setLoading(true);
    try {
      const payload = unwrapApi(
        await apiClient.POST("/api/v1/drugs/resolve-codes", {
          body: { raw_text: trimmed },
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
        setTextValue("");
      } else {
        setTextValue(payload.unresolved.join(" "));
      }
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
    } finally {
      setLoading(false);
      if (keepScannerFocus) {
        window.requestAnimationFrame(() => {
          if (multiline) {
            textareaRef.current?.focus();
          } else {
            inputRef.current?.focus();
          }
        });
      }
    }
  }

  const hasHangulUnresolved = Boolean(
    feedback?.unresolved.some((u) => /[가-힣]/.test(u)),
  );

  return (
    <div className="rounded-xl border border-slate-200/90 bg-slate-50/75 p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5 text-xs">
          <Barcode className="h-4 w-4 text-brand-600" />
          <span className="font-bold text-slate-800">
            바코드 스캔 · 다중 코드 일괄 입력
          </span>
          <span className="hidden text-slate-400 sm:inline">
            보험코드(EDI) · 13자리 표준바코드 · 약통 GS1-128 연속 스캔 지원
          </span>
        </div>

        <button
          type="button"
          onClick={() => setMultiline((prev) => !prev)}
          className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:underline"
        >
          {multiline ? (
            <>
              한 줄 스캔 모드
              <ChevronUp className="h-3.5 w-3.5" />
            </>
          ) : (
            <>
              여러 줄 붙여넣기
              <ChevronDown className="h-3.5 w-3.5" />
            </>
          )}
        </button>
      </div>

      {multiline ? (
        <div className="mt-2.5 space-y-2">
          <textarea
            ref={textareaRef}
            rows={3}
            value={textValue}
            disabled={loading || isFull}
            onChange={(e) => setTextValue(e.target.value)}
            onKeyDown={(e) => {
              if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
                e.preventDefault();
                void submitCodes(textValue, true);
              }
            }}
            placeholder={
              isFull
                ? `최대 ${maxItems}개 한도에 도달했습니다. 기존 품목을 비운 뒤 입력해 주세요.`
                : "처방전·청구프로그램·EMR의 보험코드(EDI)나 바코드를 여러 줄로 붙여넣으세요.\n예: 641100270  648204690  8806411002705"
            }
            className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 font-mono text-xs leading-relaxed text-slate-900 placeholder:font-sans placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100 disabled:cursor-not-allowed disabled:bg-slate-100/70 disabled:opacity-65"
          />
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-[11px] text-slate-400">
              EMR 표 행 전체를 복사해 붙여넣어도 코드만 자동 추출합니다 (Ctrl+Enter 실행)
            </span>
            <div className="flex items-center gap-1.5">
              {textValue && (
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setTextValue("")}
                >
                  비우기
                </Button>
              )}
              <Button
                variant="primary"
                size="sm"
                disabled={!textValue.trim() || loading || isFull}
                onClick={() => void submitCodes(textValue, false)}
              >
                {loading ? (
                  <>
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    조회 중
                  </>
                ) : (
                  "처방 일괄 담기"
                )}
              </Button>
            </div>
          </div>
        </div>
      ) : (
        <div className="mt-2 flex items-center gap-2">
          <div
            className={cn(
              "flex h-10 min-w-0 flex-1 items-center rounded-xl border bg-white px-3 transition",
              isFull
                ? "border-slate-200 bg-slate-100/70 opacity-65"
                : "border-slate-200 focus-within:border-brand-500 focus-within:ring-2 focus-within:ring-brand-100",
            )}
          >
            <input
              ref={inputRef}
              type="text"
              value={textValue}
              disabled={isFull || loading}
              onChange={(e) => setTextValue(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  void submitCodes(textValue, true);
                }
              }}
              onPaste={(e) => {
                const clip = e.clipboardData.getData("text").trim();
                if (!clip) return;
                const isMultiToken = /[\r\n\t,;]|\s+\S+/.test(clip);
                const isSingleComplete =
                  !textValue.trim() && SINGLE_COMPLETE_CODE_RE.test(clip);
                if (isMultiToken || isSingleComplete) {
                  e.preventDefault();
                  setTextValue(clip.replace(/[\r\n\t]+/g, " ").trim());
                  void submitCodes(clip, true);
                }
              }}
              placeholder={
                isFull
                  ? `최대 ${maxItems}개 한도에 도달했습니다`
                  : "바코드 스캐너 스캔 또는 보험코드 붙여넣기 (단일·다중 붙여넣기 즉시 담김)"
              }
              aria-label="바코드 스캔 또는 보험코드 일괄 입력"
              className="min-w-0 flex-1 bg-transparent font-mono text-xs text-slate-900 placeholder:font-sans placeholder:text-slate-400 focus:outline-none disabled:cursor-not-allowed"
            />
            {textValue && (
              <button
                type="button"
                onClick={() => setTextValue("")}
                aria-label="코드 입력 지우기"
                className="flex h-5 w-5 items-center justify-center rounded-full text-slate-400 hover:bg-slate-100 hover:text-slate-600"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            )}
          </div>
          <Button
            variant="secondary"
            size="sm"
            disabled={!textValue.trim() || loading || isFull}
            onClick={() => void submitCodes(textValue, true)}
            className="h-10 shrink-0"
          >
            {loading ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              "일괄 담기"
            )}
          </Button>
        </div>
      )}

      {feedback && (
        <div
          role="status"
          className="mt-2.5 flex flex-wrap items-start justify-between gap-2 rounded-lg border border-slate-200/80 bg-white px-3 py-2 text-xs"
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
                {hasHangulUnresolved && (
                  <span className="text-[11px] text-slate-500">
                    (제품명·성분명 검색은 위 자동완성 검색창을 이용해 주세요)
                  </span>
                )}
              </div>
            )}
          </div>

          <button
            type="button"
            onClick={() => setFeedback(null)}
            aria-label="알림 닫기"
            className="rounded p-0.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      )}
    </div>
  );
}
