import { useEffect, useRef, type KeyboardEvent } from "react";
import { createPortal } from "react-dom";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Layers, RotateCcw, Search, X } from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import type { AtcLevelNode } from "@/api/types";
import { cn } from "@/lib/cn";

interface AtcHierarchyDialogProps {
  atcCode: string;
  atcName?: string | null;
  ingredientSummary?: string | null;
  onClose: () => void;
}

const LEVEL_INDENT_CLASS: Record<number, string> = {
  1: "pl-0",
  2: "pl-3 sm:pl-6",
  3: "pl-6 sm:pl-12",
  4: "pl-9 sm:pl-16",
  5: "pl-12 sm:pl-20",
};

function getMissingLevel5Fallback(code: string): string {
  const suffix = Number.parseInt(code.slice(5, 7), 10);
  if (!Number.isNaN(suffix) && suffix >= 50) {
    return "세부 복합제 분류명 미등록 (상위 계열 참조)";
  }
  return "세부 화학물질명 미등록 (상위 계열 참조)";
}

export function AtcHierarchyDialog({
  atcCode,
  atcName,
  ingredientSummary,
  onClose,
}: AtcHierarchyDialogProps) {
  const navigate = useNavigate();
  const dialogRef = useRef<HTMLDivElement>(null);
  const closeButtonRef = useRef<HTMLButtonElement>(null);

  const normalizedCode = atcCode.trim().toUpperCase();
  const hierarchyQuery = useQuery({
    queryKey: queryKeys.atc.hierarchy(normalizedCode),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/atc/{atc_code}/hierarchy", {
          params: { path: { atc_code: normalizedCode } },
        }),
      ).data,
    staleTime: 1000 * 60 * 30,
  });

  useEffect(() => {
    const previousFocus =
      document.activeElement instanceof HTMLElement
        ? document.activeElement
        : null;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    closeButtonRef.current?.focus();

    return () => {
      document.body.style.overflow = previousOverflow;
      previousFocus?.focus();
    };
  }, []);

  function handleKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.preventDefault();
      onClose();
      return;
    }

    if (event.key !== "Tab") return;
    const focusable = dialogRef.current?.querySelectorAll<HTMLElement>(
      'button:not([disabled]), a[href], input:not([disabled]), [tabindex]:not([tabindex="-1"])',
    );
    if (!focusable?.length) return;

    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  }

  const payload = hierarchyQuery.data;
  const subtitleName = atcName ?? payload?.atc_name_en ?? null;
  const searchLvl4 =
    payload?.atc_lvl4 ??
    (normalizedCode.length >= 5 ? normalizedCode.slice(0, 5) : null);

  const displayLevels: AtcLevelNode[] = (() => {
    if (!payload) return [];
    const baseLevels = payload.levels ?? [];
    if (payload.exact_match || normalizedCode.length !== 7) {
      return baseLevels;
    }
    return [
      ...baseLevels,
      {
        level: 5,
        level_label: "화학물질명",
        atc_code: normalizedCode,
        parent_code: normalizedCode.slice(0, 5),
        atc_name_en: subtitleName,
        atc_name_ko: null,
        source_system: "HIRA_ATC",
        is_current: true,
      },
    ];
  })();

  function handleSearchSameClass() {
    if (!searchLvl4) return;
    onClose();
    navigate(`/drugs/advanced?atc_lvl4=${encodeURIComponent(searchLvl4)}`);
  }

  return createPortal(
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-[2px]"
      role="presentation"
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="atc-hierarchy-dialog-title"
        onKeyDown={handleKeyDown}
        className="w-full max-w-xl overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl"
      >
        <div className="flex items-start justify-between gap-4 border-b border-slate-200 px-6 py-5">
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <Layers className="h-5 w-5 shrink-0 text-brand-600" />
              <h2
                id="atc-hierarchy-dialog-title"
                className="text-lg font-bold tracking-tight text-slate-900"
              >
                ATC 코드 계층
              </h2>
            </div>
            <p className="mt-1.5 break-words text-sm text-slate-600">
              <span className="font-mono font-semibold text-brand-700">
                {normalizedCode}
              </span>
              {subtitleName ? ` · ${subtitleName}` : ""}
            </p>
          </div>

          <button
            ref={closeButtonRef}
            type="button"
            onClick={onClose}
            aria-label="ATC 코드 계층 모달 닫기"
            className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-slate-200 bg-slate-50 text-slate-500 transition hover:bg-slate-100 hover:text-slate-800"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="max-h-[65vh] overflow-y-auto px-6 py-5">
          {hierarchyQuery.isPending && (
            <div className="space-y-3" aria-label="ATC 계층 정보를 불러오는 중">
              {[1, 2, 3, 4, 5].map((lvl) => (
                <div
                  key={lvl}
                  className={cn("py-2", LEVEL_INDENT_CLASS[lvl])}
                >
                  <div className="h-6 w-full animate-pulse rounded-lg bg-slate-100" />
                </div>
              ))}
            </div>
          )}

          {hierarchyQuery.isError && (
            <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
              <p className="font-semibold">
                ATC 코드 계층 정보를 불러오지 못했습니다.
              </p>
              <p className="mt-1 text-xs text-rose-700">
                {hierarchyQuery.error instanceof Error
                  ? hierarchyQuery.error.message
                  : "잠시 후 다시 시도해 주세요."}
              </p>
              <button
                type="button"
                onClick={() => hierarchyQuery.refetch()}
                className="mt-3 inline-flex items-center gap-1.5 rounded-lg border border-rose-300 bg-white px-3 py-1.5 text-xs font-semibold text-rose-700 transition hover:bg-rose-50"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                다시 시도
              </button>
            </div>
          )}

          {!hierarchyQuery.isPending && !hierarchyQuery.isError && (
            <ol className="divide-y divide-slate-100">
              {displayLevels.map((node) => {
                const isMissingName = !node.atc_name_en;
                return (
                  <li
                    key={`${node.level}-${node.atc_code}`}
                    className={cn(
                      "py-3 first:pt-1 last:pb-1",
                      node.is_current && "border-t-0 pt-2",
                    )}
                  >
                    <div
                      className={cn(
                        "flex items-start gap-3 sm:gap-4",
                        node.is_current
                          ? "rounded-xl border border-brand-200/80 bg-brand-50/70 px-4 py-3.5"
                          : LEVEL_INDENT_CLASS[node.level] ?? "pl-0",
                      )}
                    >
                      <span
                        className={cn(
                          "w-20 shrink-0 font-mono text-sm leading-6",
                          node.is_current
                            ? "font-bold text-brand-800"
                            : "font-medium text-slate-500",
                        )}
                      >
                        {node.atc_code}
                      </span>
                      <div className="min-w-0 flex-1">
                        <p
                          className={cn(
                            "break-words text-sm leading-6",
                            isMissingName
                              ? "font-medium text-slate-500"
                              : node.is_current
                                ? "font-bold text-slate-900"
                                : "font-medium text-slate-800",
                          )}
                        >
                          {node.atc_name_en ??
                            getMissingLevel5Fallback(node.atc_code)}
                        </p>
                        {node.is_current &&
                          isMissingName &&
                          ingredientSummary && (
                            <p className="mt-1 break-words text-xs text-slate-600">
                              <span className="font-semibold text-slate-500">
                                품목 주성분:
                              </span>{" "}
                              {ingredientSummary}
                            </p>
                          )}
                        <p className="mt-0.5 text-xs text-slate-400">
                          Level {node.level} · {node.level_label}
                        </p>
                      </div>
                    </div>
                  </li>
                );
              })}
            </ol>
          )}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 bg-slate-50/80 px-6 py-3.5">
          <span className="text-xs text-slate-500">
            WHO ATC 분류 체계 (1~5단계)
          </span>
          {searchLvl4 && (
            <button
              type="button"
              onClick={handleSearchSameClass}
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-brand-700"
            >
              <Search className="h-3.5 w-3.5" />
              동일 계열({searchLvl4}) 의약품 검색
            </button>
          )}
        </div>
      </div>
    </div>,
    document.body,
  );
}
