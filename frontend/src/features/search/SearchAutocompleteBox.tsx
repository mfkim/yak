import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { ArrowUpRight, Network, Search, X } from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { Badge } from "@/components/ui/Badge";
import { DrugThumb } from "@/components/ui/DrugThumb";
import { ImeInput } from "@/components/ui/ImeInput";
import { useDebounce } from "@/hooks/useDebounce";
import { cn } from "@/lib/cn";
import { isCodeQuery } from "@/lib/format";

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

  const [query, setQuery] = useState(initialQuery);
  const [smartMode, setSmartMode] = useState(initialSmart);
  const [open, setOpen] = useState(false);
  const [activeIdx, setActiveIdx] = useState(-1);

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

  function goSearch(rawQuery: string, useSmart: boolean) {
    const clean = rawQuery.trim();
    const next = new URLSearchParams();
    if (clean) {
      next.set("q", clean);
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
  const showDropdown =
    open &&
    (suggestions.length > 0 ||
      (canAutocomplete && acQuery.isFetching) ||
      isCodeQuery(trimmed));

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
          role="switch"
          aria-checked={smartMode}
          aria-label="연관 검색"
          onClick={() => {
            const next = !smartMode;
            setSmartMode(next);
            if (isHero) {
              window.dispatchEvent(
                new CustomEvent("yak:hero-smart-mode", { detail: next }),
              );
            }
          }}
          title="질환명과 효능군까지 검색 범위를 넓힙니다"
          className={cn(
            "flex shrink-0 items-center gap-1.5 rounded-full transition",
            isHero ? "px-3 py-1.5" : "px-2 py-1",
            smartMode
              ? "bg-brand-50 text-brand-700"
              : "text-slate-600 hover:bg-slate-100/80",
          )}
        >
          <Network
            className={cn(
              "shrink-0 transition-colors",
              isHero ? "h-4 w-4" : "h-3.5 w-3.5",
              smartMode ? "text-brand-600" : "text-slate-400",
            )}
          />
          <span
            className={cn(
              "font-semibold whitespace-nowrap",
              isHero
                ? "hidden text-xs sm:inline sm:text-sm"
                : "hidden text-xs sm:inline",
            )}
          >
            연관 검색
          </span>
          <span
            aria-hidden="true"
            className={cn(
              "relative inline-flex shrink-0 items-center rounded-full transition-colors",
              isHero ? "h-5 w-9" : "hidden h-4 w-7 md:inline-flex",
              smartMode ? "bg-brand-600" : "bg-slate-300",
            )}
          >
            <span
              className={cn(
                "inline-block rounded-full bg-white shadow-xs transition-transform",
                isHero ? "h-3.5 w-3.5" : "h-3 w-3",
                smartMode
                  ? isHero
                    ? "translate-x-4.5"
                    : "translate-x-3.5"
                  : "translate-x-0.5",
              )}
            />
          </span>
        </button>

        <span
          aria-hidden="true"
          className={cn(
            "mx-2 h-5 w-px shrink-0 bg-slate-200",
            !isHero && "hidden sm:block",
          )}
        />

        <ImeInput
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
              : "약품명, 성분명, 보험코드(9자리), 표준바코드(13자리)를 입력하세요."
          }
          className={cn(
            "min-w-0 flex-1 appearance-none bg-transparent text-slate-900 placeholder:text-slate-400 focus:outline-none dark:bg-transparent dark:text-slate-900 dark:placeholder:text-slate-400",
            isHero ? "px-1 text-sm sm:text-base" : "px-2 text-sm",
          )}
        />

        {query && (
          <button
            type="button"
            onClick={() => {
              setQuery("");
              setActiveIdx(-1);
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
          {isCodeQuery(trimmed) ? (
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
