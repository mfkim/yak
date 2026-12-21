import {
  useEffect,
  useRef,
  useState,
  type FormEvent,
  type KeyboardEvent,
} from "react";
import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { ArrowUpRight, Clock, Network, Pill, Search, X } from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { Badge } from "@/components/ui/Badge";
import { DrugThumb } from "@/components/ui/DrugThumb";
import { ImeInput } from "@/components/ui/ImeInput";
import { useDebounce } from "@/hooks/useDebounce";
import { cn } from "@/lib/cn";
import { isCodeQuery } from "@/lib/format";
import { useRecentStore } from "@/stores/useRecentStore";

interface SearchAutocompleteBoxProps {
  variant: "hero" | "header";
  initialQuery?: string;
  initialSmart?: boolean;
}

export function SearchAutocompleteBox({
  variant,
  initialQuery = "",
  initialSmart = false,
}: SearchAutocompleteBoxProps) {
  const navigate = useNavigate();
  const containerRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const [query, setQuery] = useState(initialQuery);
  const [smartMode, setSmartMode] = useState(initialSmart);
  const [open, setOpen] = useState(false);
  const [activeIdx, setActiveIdx] = useState(-1);

  const recentDrugs = useRecentStore((s) => s.recentDrugs);
  const recentQueries = useRecentStore((s) => s.recentQueries);
  const recordQuery = useRecentStore((s) => s.recordQuery);
  const removeRecentDrug = useRecentStore((s) => s.removeDrug);
  const removeRecentQuery = useRecentStore((s) => s.removeQuery);
  const clearRecentDrugs = useRecentStore((s) => s.clearDrugs);
  const clearRecentQueries = useRecentStore((s) => s.clearQueries);

  const trimmed = query.trim();
  const debounced = useDebounce(trimmed, 200);
  const canAutocomplete = debounced.length >= 2 && !isCodeQuery(debounced);

  const acQuery = useQuery({
    queryKey: queryKeys.drugs.autocomplete(debounced, true),
    enabled: open && canAutocomplete,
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

  const suggestions = canAutocomplete ? (acQuery.data ?? []) : [];

  useEffect(() => {
    function onOutsideClick(event: MouseEvent) {
      if (
        containerRef.current &&
        !containerRef.current.contains(event.target as Node)
      ) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", onOutsideClick);
    return () => document.removeEventListener("mousedown", onOutsideClick);
  }, []);

  // 전역 검색 단축키: '/' 또는 'Ctrl/Cmd + K'
  useEffect(() => {
    function onGlobalKeyDown(event: globalThis.KeyboardEvent) {
      if (event.isComposing) return;
      const isCmdK =
        (event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k";
      const target = event.target as HTMLElement | null;
      const isEditable =
        target !== null &&
        (target.tagName === "INPUT" ||
          target.tagName === "TEXTAREA" ||
          target.tagName === "SELECT" ||
          target.isContentEditable);
      const isSlash =
        event.key === "/" &&
        !event.metaKey &&
        !event.ctrlKey &&
        !event.altKey &&
        !isEditable;

      if (!isCmdK && !isSlash) return;
      if (!inputRef.current) return;
      event.preventDefault();
      inputRef.current.focus();
      inputRef.current.select();
      setOpen(true);
    }
    window.addEventListener("keydown", onGlobalKeyDown);
    return () => window.removeEventListener("keydown", onGlobalKeyDown);
  }, []);

  function goSearch(rawQuery: string, useSmart: boolean) {
    const clean = rawQuery.trim();
    const next = new URLSearchParams();
    if (clean) {
      next.set("q", clean);
      recordQuery(clean, useSmart ? "smart" : "standard");
    }
    if (useSmart) {
      next.set("mode", "smart");
    }
    setOpen(false);
    const qs = next.toString();
    navigate(qs ? `/drugs?${qs}` : "/drugs");
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (open && activeIdx >= 0 && activeIdx < suggestions.length) {
      const picked = suggestions[activeIdx];
      setOpen(false);
      navigate(`/drugs/${picked.item_seq}`);
      return;
    }
    goSearch(query, smartMode);
  }

  function handleKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (!open || suggestions.length === 0) {
      return;
    }
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setActiveIdx((prev) => (prev + 1) % suggestions.length);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setActiveIdx((prev) => (prev <= 0 ? suggestions.length - 1 : prev - 1));
    } else if (event.key === "Escape") {
      setOpen(false);
      setActiveIdx(-1);
    }
  }

  const isHero = variant === "hero";
  const hasRecentHistory = recentDrugs.length > 0 || recentQueries.length > 0;
  const showRecentDropdown = open && trimmed.length === 0 && hasRecentHistory;
  const showDropdown =
    showRecentDropdown ||
    (open &&
      (suggestions.length > 0 ||
        (canAutocomplete && acQuery.isFetching) ||
        isCodeQuery(trimmed)));

  return (
    <div
      ref={containerRef}
      className={cn("relative", isHero ? "w-full" : "w-full max-w-xl flex-1")}
    >
      <form
        onSubmit={handleSubmit}
        className={cn(
          "flex items-center border transition",
          isHero
            ? "h-14 rounded-full border-slate-200 bg-white px-2.5 shadow-xs focus-within:border-brand-500 focus-within:ring-4 focus-within:ring-brand-100/80 sm:h-15 sm:px-3"
            : "h-10 rounded-full border-slate-200 bg-slate-50/80 px-1.5 focus-within:border-brand-500 focus-within:bg-white focus-within:ring-2 focus-within:ring-brand-100 dark:border-line dark:bg-surface-card dark:focus-within:bg-surface-card",
        )}
      >
        <button
          type="button"
          aria-pressed={smartMode}
          aria-label="연관 검색 전환"
          onClick={() => {
            const next = !smartMode;
            setSmartMode(next);
            if (isHero) {
              window.dispatchEvent(
                new CustomEvent("yak:hero-smart-mode", { detail: next }),
              );
            }
          }}
          title={
            smartMode
              ? "연관 검색 켜짐 (질환명·효능군 포함)"
              : "질환명·효능군까지 함께 찾으려면 켜세요"
          }
          className={cn(
            "flex shrink-0 items-center gap-1 rounded-full font-semibold whitespace-nowrap transition",
            isHero ? "px-2.5 py-1.5 text-xs" : "px-2 py-1 text-[11px]",
            smartMode
              ? "bg-brand-600 text-white shadow-xs"
              : "text-slate-500 hover:bg-slate-100 hover:text-slate-800",
          )}
        >
          <Network
            className={cn(
              "shrink-0",
              isHero ? "h-3.5 w-3.5" : "h-3.5 w-3.5",
              smartMode ? "text-white" : "text-slate-400",
            )}
          />
          <span className={cn(isHero ? "inline" : "hidden sm:inline")}>
            연관
          </span>
        </button>

        <span
          aria-hidden="true"
          className={cn(
            "mx-1.5 h-4 w-px shrink-0 bg-slate-200",
            !isHero && "hidden sm:block",
          )}
        />

        <ImeInput
          inputRef={inputRef}
          type="text"
          value={query}
          onFocus={() => setOpen(true)}
          onValueChange={(value) => {
            setQuery(value);
            setActiveIdx(-1);
            setOpen(true);
          }}
          onKeyDown={handleKeyDown}
          autoComplete="off"
          placeholder={
            smartMode
              ? "질환명·효능군·약품명을 입력하세요."
              : "약품명, 성분명, 보험코드(9자리), 표준바코드(13자리)"
          }
          className={cn(
            "min-w-0 flex-1 appearance-none bg-transparent text-slate-900 placeholder:text-slate-400 focus:outline-none dark:bg-transparent dark:text-slate-900 dark:placeholder:text-slate-400",
            isHero ? "px-1 text-sm sm:text-base" : "px-2 text-sm",
          )}
        />

        {!query && !open && (
          <kbd
            aria-hidden="true"
            title="단축키: / 또는 Ctrl+K"
            className="mr-1.5 hidden shrink-0 items-center rounded border border-slate-200 bg-slate-50 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-slate-400 sm:inline-flex"
          >
            /
          </kbd>
        )}

        {query && (
          <button
            type="button"
            onClick={() => {
              setQuery("");
              setActiveIdx(-1);
              inputRef.current?.focus();
            }}
            aria-label="검색어 지우기"
            className="mr-1 flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-slate-400 transition hover:bg-slate-100 hover:text-slate-600"
          >
            <X className="h-4 w-4" />
          </button>
        )}

        <button
          type="submit"
          aria-label="검색 실행"
          className={cn(
            "flex shrink-0 items-center justify-center rounded-full border transition",
            isHero
              ? "h-10 w-10 border-slate-200 bg-white text-slate-600 hover:border-brand-300 hover:bg-brand-50 hover:text-brand-600"
              : "h-8 w-8 border-transparent text-slate-500 hover:bg-brand-50 hover:text-brand-600",
          )}
        >
          <Search className={isHero ? "h-5 w-5" : "h-4 w-4"} />
        </button>
      </form>

      {showDropdown && (
        <div
          role="listbox"
          className="absolute inset-x-0 top-full z-50 mt-2 overflow-hidden rounded-2xl border border-line bg-white shadow-xl"
        >
          {showRecentDropdown ? (
            <div className="divide-y divide-slate-100">
              {recentDrugs.length > 0 && (
                <div className="p-3">
                  <div className="mb-2 flex items-center justify-between">
                    <span className="inline-flex items-center gap-1.5 text-[11px] font-bold text-slate-500">
                      <Pill className="h-3.5 w-3.5 text-brand-600" />
                      최근 본 의약품
                    </span>
                    <button
                      type="button"
                      onClick={() => clearRecentDrugs()}
                      className="text-[11px] font-medium text-slate-400 hover:text-slate-700"
                    >
                      지우기
                    </button>
                  </div>
                  <div className="space-y-0.5">
                    {recentDrugs.slice(0, 5).map((drug) => (
                      <div
                        key={drug.item_seq}
                        className="group flex items-center justify-between gap-2 rounded-lg px-2 py-1.5 hover:bg-slate-50"
                      >
                        <button
                          type="button"
                          onClick={() => {
                            setOpen(false);
                            navigate(`/drugs/${drug.item_seq}`);
                          }}
                          className="flex min-w-0 flex-1 items-center justify-between gap-2 text-left"
                        >
                          <span className="truncate text-xs font-semibold text-slate-800 group-hover:text-brand-700">
                            {drug.item_name}
                          </span>
                          <span className="shrink-0 truncate text-[11px] text-slate-400">
                            {drug.entp_name ?? ""}
                          </span>
                        </button>
                        <button
                          type="button"
                          onClick={() => removeRecentDrug(drug.item_seq)}
                          aria-label={`${drug.item_name} 최근 기록에서 제거`}
                          className="shrink-0 rounded p-0.5 text-slate-300 transition hover:bg-slate-200/70 hover:text-slate-600"
                        >
                          <X className="h-3 w-3" />
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {recentQueries.length > 0 && (
                <div className="p-3">
                  <div className="mb-2 flex items-center justify-between">
                    <span className="inline-flex items-center gap-1.5 text-[11px] font-bold text-slate-500">
                      <Clock className="h-3.5 w-3.5 text-slate-400" />
                      최근 검색어
                    </span>
                    <button
                      type="button"
                      onClick={() => clearRecentQueries()}
                      className="text-[11px] font-medium text-slate-400 hover:text-slate-700"
                    >
                      지우기
                    </button>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {recentQueries.map((entry) => (
                      <span
                        key={entry.query}
                        className="inline-flex items-center gap-1 rounded-full border border-line bg-slate-50 pl-2.5 pr-1 py-1 text-xs text-slate-700"
                      >
                        <button
                          type="button"
                          onClick={() => {
                            setQuery(entry.query);
                            goSearch(entry.query, entry.mode === "smart");
                          }}
                          className="font-medium hover:text-brand-700"
                        >
                          {entry.query}
                          {entry.mode === "smart" && (
                            <span className="ml-1 text-[10px] text-brand-600">
                              연관
                            </span>
                          )}
                        </button>
                        <button
                          type="button"
                          onClick={() => removeRecentQuery(entry.query)}
                          aria-label={`${entry.query} 최근 검색어 삭제`}
                          className="rounded-full p-0.5 text-slate-400 hover:bg-slate-200/80 hover:text-slate-700"
                        >
                          <X className="h-3 w-3" />
                        </button>
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : isCodeQuery(trimmed) ? (
            <button
              type="button"
              onClick={() => goSearch(trimmed, false)}
              className="flex w-full items-center justify-between px-4 py-3.5 text-left transition hover:bg-brand-50/70"
            >
              <div>
                <p className="text-sm font-semibold text-brand-700">
                  코드 역조회로 바로 검색: {trimmed}
                </p>
                <p className="mt-0.5 text-xs text-slate-500">
                  {trimmed.length === 13
                    ? "13자리 표준바코드(KD)로 의약품과 포장 정보를 조회합니다."
                    : "9자리 보험코드(EDI) 또는 품목기준코드로 조회합니다."}
                </p>
              </div>
              <ArrowUpRight className="h-4 w-4 shrink-0 text-brand-600" />
            </button>
          ) : (
            <>
              <div className="max-h-80 divide-y divide-slate-100 overflow-y-auto">
                {suggestions.map((item, idx) => (
                  <button
                    key={item.item_seq}
                    type="button"
                    role="option"
                    aria-selected={idx === activeIdx}
                    onMouseEnter={() => setActiveIdx(idx)}
                    onClick={() => {
                      setOpen(false);
                      navigate(`/drugs/${item.item_seq}`);
                    }}
                    className={cn(
                      "flex w-full items-center gap-3 px-4 py-2.5 text-left transition",
                      idx === activeIdx ? "bg-brand-50/80" : "hover:bg-slate-50",
                    )}
                  >
                    <DrugThumb src={item.item_image} alt={item.item_name} size="xs" />
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-semibold text-slate-900">
                        {item.item_name}
                      </p>
                      <p className="mt-0.5 truncate text-xs text-slate-500">
                        {item.entp_name ?? "업체 정보 없음"}
                        {item.edi_code ? ` · 보험코드 ${item.edi_code}` : ""}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-1">
                      {item.etc_otc_name && (
                        <Badge
                          variant={
                            item.etc_otc_name === "전문의약품" ? "blue" : "sky"
                          }
                        >
                          {item.etc_otc_name === "전문의약품" ? "전문" : "일반"}
                        </Badge>
                      )}
                      <Badge
                        variant={item.pay_type_label === "급여" ? "emerald" : "slate"}
                      >
                        {item.pay_type_label}
                      </Badge>
                    </div>
                  </button>
                ))}
              </div>
              <button
                type="button"
                onClick={() => goSearch(trimmed, smartMode)}
                className="flex w-full items-center justify-between border-t border-line bg-slate-50/80 px-4 py-2.5 text-xs font-semibold text-brand-700 transition hover:bg-brand-50"
              >
                <span>
                  &ldquo;{trimmed}&rdquo; 전체 검색 결과 보기
                  {smartMode ? " (연관 검색)" : ""}
                </span>
                <ArrowUpRight className="h-3.5 w-3.5" />
              </button>
            </>
          )}
        </div>
      )}
    </div>
  );
}
