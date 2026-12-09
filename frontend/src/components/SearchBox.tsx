import { useEffect, useId, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Search, X } from "lucide-react";
import { api } from "../api/client";
import { DrugThumb } from "./DrugBadges";

interface SearchBoxProps {
  initialValue?: string;
  size?: "sm" | "lg";
  placeholder?: string;
  onSubmitQuery?: (q: string) => void;
}

export function SearchBox({
  initialValue = "",
  size = "sm",
  placeholder = "약품명, 성분명, 보험코드, 품목코드를 입력하세요",
  onSubmitQuery,
}: SearchBoxProps) {
  const navigate = useNavigate();
  const suggestionId = useId();
  const [value, setValue] = useState(initialValue);
  const [debounced, setDebounced] = useState(initialValue);
  const [open, setOpen] = useState(false);
  const [activeIdx, setActiveIdx] = useState(-1);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setValue(initialValue);
  }, [initialValue]);

  useEffect(() => {
    const timer = window.setTimeout(() => setDebounced(value.trim()), 180);
    return () => window.clearTimeout(timer);
  }, [value]);

  useEffect(() => {
    const onDocClick = (e: MouseEvent) => {
      if (!containerRef.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, []);

  const { data: suggestions = [] } = useQuery({
    queryKey: ["suggest", debounced],
    queryFn: () => api.suggestDrugs(debounced, 8),
    enabled: open && debounced.length >= 1,
    staleTime: 60_000,
  });

  const submitSearch = (q: string) => {
    const trimmed = q.trim();
    setOpen(false);
    if (onSubmitQuery) {
      onSubmitQuery(trimmed);
    } else {
      navigate(trimmed ? `/search?q=${encodeURIComponent(trimmed)}` : "/search");
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (!open || suggestions.length === 0) {
      if (e.key === "Enter") {
        e.preventDefault();
        submitSearch(value);
      }
      return;
    }
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActiveIdx((prev) => (prev + 1) % suggestions.length);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActiveIdx((prev) => (prev <= 0 ? suggestions.length - 1 : prev - 1));
    } else if (e.key === "Enter") {
      e.preventDefault();
      if (activeIdx >= 0 && suggestions[activeIdx]) {
        setOpen(false);
        navigate(`/drugs/${suggestions[activeIdx].item_seq}`);
      } else {
        submitSearch(value);
      }
    } else if (e.key === "Escape") {
      setOpen(false);
    }
  };

  const isLarge = size === "lg";

  return (
    <div ref={containerRef} className="relative w-full">
      <div
        className={`flex items-center border bg-white transition-all ${
          isLarge
            ? "h-14 rounded-2xl border-slate-200 px-4 shadow-sm shadow-slate-900/[0.03] focus-within:border-blue-400 focus-within:ring-4 focus-within:ring-blue-100/70 sm:px-5"
            : "h-10 rounded-xl border-slate-200 px-3.5 focus-within:border-blue-400 focus-within:ring-2 focus-within:ring-blue-100/70"
        }`}
      >
        <Search className={`${isLarge ? "h-5 w-5" : "h-4 w-4"} shrink-0 text-blue-600`} />
        <input
          type="text"
          value={value}
          onChange={(e) => {
            setValue(e.target.value);
            setActiveIdx(-1);
            setOpen(true);
          }}
          onFocus={() => setOpen(true)}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
          aria-label="의약품 검색"
          role="combobox"
          aria-autocomplete="list"
          aria-expanded={open && suggestions.length > 0}
          aria-controls={`${suggestionId}-suggestions`}
          aria-activedescendant={
            activeIdx >= 0 ? `${suggestionId}-option-${activeIdx}` : undefined
          }
          className={`w-full bg-transparent outline-none placeholder:text-slate-400 ${
            isLarge ? "px-3.5 text-base" : "px-2.5 text-sm"
          }`}
        />
        {value && (
          <button
            type="button"
            onClick={() => {
              setValue("");
              setDebounced("");
            }}
            className="mr-1 rounded-full p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
            aria-label="검색어 지우기"
          >
            <X className="h-4 w-4" />
          </button>
        )}
        <button
          type="button"
          onClick={() => submitSearch(value)}
          className={`shrink-0 rounded-xl bg-blue-700 font-medium text-white transition-colors hover:bg-blue-800 ${
            isLarge ? "px-5 py-2 text-sm" : "px-3.5 py-1 text-xs"
          }`}
        >
          검색
        </button>
      </div>

      {open && debounced.length >= 1 && suggestions.length > 0 && (
        <ul
          id={`${suggestionId}-suggestions`}
          role="listbox"
          className="absolute z-50 mt-2 w-full overflow-hidden rounded-2xl border border-slate-200 bg-white py-1.5 shadow-xl shadow-slate-900/10"
        >
          {suggestions.map((item, idx) => (
            <li key={item.item_seq}>
              <button
                type="button"
                id={`${suggestionId}-option-${idx}`}
                role="option"
                aria-selected={idx === activeIdx}
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => {
                  setOpen(false);
                  navigate(`/drugs/${item.item_seq}`);
                }}
                className={`flex w-full items-center gap-3 px-4 py-2.5 text-left transition ${
                  idx === activeIdx ? "bg-blue-50" : "hover:bg-slate-50"
                }`}
              >
                <DrugThumb src={item.item_image} alt={item.item_name} size="sm" />
                <div className="min-w-0 flex-1">
                  <div className="truncate text-sm font-semibold text-slate-900">
                    {item.item_name}
                  </div>
                  <div className="truncate text-xs text-slate-500">
                    {item.entp_name ?? "-"}
                    {item.main_ingr_eng ? ` · ${item.main_ingr_eng}` : ""}
                  </div>
                </div>
                {item.etc_otc_code && (
                  <span className="shrink-0 rounded bg-slate-100 px-2 py-0.5 text-[11px] text-slate-600">
                    {item.etc_otc_code}
                  </span>
                )}
              </button>
            </li>
          ))}
          <li className="border-t border-slate-100 px-4 py-2">
            <button
              type="button"
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => submitSearch(value)}
              className="text-xs font-medium text-blue-600 hover:underline"
            >
              “{debounced}” 전체 검색 결과 보기 →
            </button>
          </li>
        </ul>
      )}
    </div>
  );
}
