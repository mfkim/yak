import { AlertTriangle, RotateCcw } from "lucide-react";
import { ApiError } from "@/api/client";
import { Button } from "./Button";

interface ErrorBannerProps {
  error: unknown;
  onRetry?: () => void;
}

export function ErrorBanner({ error, onRetry }: ErrorBannerProps) {
  const isApi = error instanceof ApiError;
  const title = isApi ? error.title : "데이터를 불러오지 못했습니다";
  const detail = isApi
    ? error.detail
    : error instanceof Error
      ? error.message
      : "네트워크 상태를 확인한 뒤 다시 시도해 주세요.";

  return (
    <div
      role="alert"
      className="flex flex-col gap-3 rounded-2xl border border-rose-200 bg-rose-50/70 p-5 sm:flex-row sm:items-center sm:justify-between"
    >
      <div className="flex items-start gap-3">
        <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
        <div>
          <p className="text-sm font-semibold text-rose-900">{title}</p>
          <p className="mt-0.5 text-sm text-rose-700">{detail}</p>
          {isApi && error.requestId && (
            <p className="mt-1 font-mono text-[11px] text-rose-500">
              request_id: {error.requestId}
            </p>
          )}
        </div>
      </div>
      {onRetry && (
        <Button variant="secondary" size="sm" onClick={onRetry} className="shrink-0">
          <RotateCcw className="h-3.5 w-3.5" />
          다시 시도
        </Button>
      )}
    </div>
  );
}
