import { useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Check, Plus, Search, X } from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { Badge } from "@/components/ui/Badge";
import { DrugThumb } from "@/components/ui/DrugThumb";
import { ImeInput } from "@/components/ui/ImeInput";
import { useDebounce } from "@/hooks/useDebounce";
import { cn } from "@/lib/cn";
import type { TrayDrugItem } from "@/stores/useTrayStore";

interface DrugQuickPickerProps {
  selectedSeqs: ReadonlySet<string>;
  maxItems: number;
  onAdd: (drug: TrayDrugItem) => void;
  placeholder?: string;
}

export function DrugQuickPicker({
  selectedSeqs,
  maxItems,
  onAdd,
  placeholder = "추가할 약품명, 성분명 또는 보험코드·바코드를 입력하세요",
}: DrugQuickPickerProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);

  const trimmed = query.trim();
  const debounced = useDebounce(trimmed, 200);
  const isFull = selectedSeqs.size >= maxItems;

  const acQuery = useQuery({
    queryKey: queryKeys.drugs.autocomplete(debounced, true),
    enabled: open && debounced.length >= 2 && !isFull,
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

  const suggestions = debounced.length >= 2 ? (acQuery.data ?? []) : [];
  const showDropdown =
    open && !isFull && debounced.length >= 2 && (suggestions.length > 0 || !acQuery.isFetching);

  return (
    <div ref={containerRef} className="relative">
      <div
        className={cn(
          "flex h-11 items-center rounded-xl border bg-white px-3 transition",
          isFull
            ? "border-slate-200 bg-slate-50 opacity-60"
            : "border-slate-200 focus-within:border-brand-500 focus-within:ring-2 focus-within:ring-brand-100",
        )}
      >
        <Search className="h-4 w-4 shrink-0 text-slate-400" />
        <ImeInput
          type="text"
          value={query}
          disabled={isFull}
          onFocus={() => setOpen(true)}
          onValueChange={(value) => {
            setQuery(value);
            setOpen(true);
          }}
          placeholder={
            isFull ? `최대 ${maxItems}개까지 모두 선택되었습니다` : placeholder
          }
          className="min-w-0 flex-1 bg-transparent px-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none disabled:cursor-not-allowed"
        />
        {query && (
          <button
            type="button"
            onClick={() => setQuery("")}
            aria-label="입력 지우기"
            className="flex h-6 w-6 items-center justify-center rounded-full text-slate-400 hover:bg-slate-100 hover:text-slate-600"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        )}
      </div>

      {showDropdown && (
        <div className="absolute inset-x-0 top-full z-40 mt-1.5 overflow-hidden rounded-2xl border border-line bg-white shadow-xl">
          {suggestions.length === 0 ? (
            <p className="px-4 py-3.5 text-xs text-slate-500">
              &ldquo;{debounced}&rdquo;에 일치하는 유통 중 의약품이 없습니다.
            </p>
          ) : (
            <div className="max-h-72 divide-y divide-slate-100 overflow-y-auto">
              {suggestions.map((item) => {
                const alreadyAdded = selectedSeqs.has(item.item_seq);
                return (
                  <button
                    key={item.item_seq}
                    type="button"
                    disabled={alreadyAdded}
                    onClick={() => {
                      onAdd({
                        item_seq: item.item_seq,
                        item_name: item.item_name,
                        entp_name: item.entp_name,
                        etc_otc_name: item.etc_otc_name,
                        item_image: item.item_image,
                      });
                      setQuery("");
                      setOpen(false);
                    }}
                    className={cn(
                      "flex w-full items-center gap-3 px-3.5 py-2.5 text-left transition",
                      alreadyAdded
                        ? "cursor-default bg-slate-50/70 opacity-65"
                        : "hover:bg-brand-50/60",
                    )}
                  >
                    <DrugThumb src={item.item_image} alt={item.item_name} size="xs" />
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-xs font-bold text-slate-900 sm:text-sm">
                        {item.item_name}
                      </p>
                      <p className="mt-0.5 truncate text-[11px] text-slate-500">
                        {item.entp_name ?? "-"}
                        {item.edi_code ? ` · ${item.edi_code}` : ""}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-1.5">
                      <Badge
                        variant={item.pay_type_label === "급여" ? "emerald" : "slate"}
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
    </div>
  );
}
