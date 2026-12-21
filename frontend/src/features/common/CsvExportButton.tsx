import { useState } from "react";
import { Check, Download, Loader2 } from "lucide-react";
import { cn } from "@/lib/cn";
import {
  CSV_EXPLORE_MAX_ROWS,
  CSV_TRUNCATED_100_NOTICE,
  checkAndRecordCsvRateLimit,
} from "@/lib/csv";

interface CsvExportButtonProps {
  totalCount: number;
  maxRows?: number;
  disabled?: boolean;
  onExport: () => Promise<number> | number;
  onNotice?: (message: string, tone?: "info" | "warn") => void;
  className?: string;
}

export function CsvExportButton({
  totalCount,
  maxRows = CSV_EXPLORE_MAX_ROWS,
  disabled = false,
  onExport,
  onNotice,
  className,
}: CsvExportButtonProps) {
  const [exporting, setExporting] = useState(false);
  const [done, setDone] = useState(false);

  const isCapped = totalCount > maxRows;
  const label = isCapped ? `CSV (상위 ${maxRows}건)` : "CSV";
  const tooltip = isCapped
    ? `현재 필터·정렬 기준 상위 ${maxRows}건 CSV 내보내기 (Excel 호환)`
    : "현재 목록 CSV 내보내기 (Excel 호환)";

  async function handleClick() {
    if (exporting || disabled || totalCount === 0) return;

    const rate = checkAndRecordCsvRateLimit();
    if (!rate.allowed) {
      onNotice?.(rate.reason ?? "잠시 후 다시 시도해 주세요.", "warn");
      return;
    }

    setExporting(true);
    try {
      const exported = await onExport();
      if (exported > 0) {
        setDone(true);
        window.setTimeout(() => setDone(false), 1800);
        if (isCapped && maxRows === CSV_EXPLORE_MAX_ROWS) {
          onNotice?.(CSV_TRUNCATED_100_NOTICE, "info");
        } else {
          onNotice?.(`${exported.toLocaleString("ko-KR")}건 CSV 내보내기 완료`, "info");
        }
      }
    } catch {
      onNotice?.("CSV 생성 중 오류가 발생했습니다. 잠시 후 다시 시도해 주세요.", "warn");
    } finally {
      setExporting(false);
    }
  }

  return (
    <button
      type="button"
      disabled={disabled || exporting || totalCount === 0}
      title={tooltip}
      onClick={() => void handleClick()}
      className={cn(
        "inline-flex h-8 items-center gap-1.5 rounded-lg border border-line bg-white px-2.5 text-xs font-semibold text-slate-600 transition hover:border-brand-300 hover:bg-slate-50 hover:text-brand-700 disabled:cursor-not-allowed disabled:opacity-45",
        className,
      )}
    >
      {exporting ? (
        <Loader2 className="h-3.5 w-3.5 animate-spin text-brand-600" />
      ) : done ? (
        <Check className="h-3.5 w-3.5 text-emerald-600" />
      ) : (
        <Download className="h-3.5 w-3.5" />
      )}
      <span>{done ? "완료" : label}</span>
    </button>
  );
}
