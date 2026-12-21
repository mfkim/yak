import { Star } from "lucide-react";
import { cn } from "@/lib/cn";
import {
  MAX_WATCHLIST_COMPANIES,
  MAX_WATCHLIST_DRUGS,
  MAX_WATCHLIST_INGREDIENTS,
  useWatchlistStore,
} from "@/stores/useWatchlistStore";

type WatchlistTarget =
  | {
      kind: "drug";
      item_seq: string;
      item_name: string;
      entp_name?: string | null;
      edi_code?: string | null;
      ingr_code?: string | null;
      etc_otc_name?: string | null;
    }
  | {
      kind: "ingredient";
      ingr_code: string;
      label: string;
    }
  | {
      kind: "company";
      company_key: string;
      display_name: string;
      biz_reg_no?: string | null;
      entp_names: string[];
    };

interface WatchlistButtonProps {
  target: WatchlistTarget;
  variant?: "icon" | "pill";
  label?: string;
  onNotice?: (message: string) => void;
  className?: string;
}

export function WatchlistButton({
  target,
  variant = "icon",
  label,
  onNotice,
  className,
}: WatchlistButtonProps) {
  const isSaved = useWatchlistStore((s) => {
    if (target.kind === "drug") {
      return s.drugs.some((d) => d.item_seq === target.item_seq);
    }
    if (target.kind === "ingredient") {
      const code = target.ingr_code.trim().toUpperCase();
      return s.ingredients.some((i) => i.ingr_code === code);
    }
    return s.companies.some((c) => c.company_key === target.company_key);
  });

  const toggleDrug = useWatchlistStore((s) => s.toggleDrug);
  const toggleIngredient = useWatchlistStore((s) => s.toggleIngredient);
  const toggleCompany = useWatchlistStore((s) => s.toggleCompany);

  const entityLabel =
    target.kind === "drug"
      ? "품목"
      : target.kind === "ingredient"
        ? "주성분"
        : "제약사";

  function handleClick() {
    if (target.kind === "drug") {
      const res = toggleDrug({
        item_seq: target.item_seq,
        item_name: target.item_name,
        entp_name: target.entp_name,
        edi_code: target.edi_code,
        ingr_code: target.ingr_code,
        etc_otc_name: target.etc_otc_name,
      });
      if (res === "limit") {
        onNotice?.(
          `관심 품목은 최대 ${MAX_WATCHLIST_DRUGS}개까지 등록할 수 있습니다.`,
        );
      }
      return;
    }
    if (target.kind === "ingredient") {
      const res = toggleIngredient({
        ingr_code: target.ingr_code,
        label: target.label,
      });
      if (res === "limit") {
        onNotice?.(
          `관심 성분은 최대 ${MAX_WATCHLIST_INGREDIENTS}개까지 등록할 수 있습니다.`,
        );
      }
      return;
    }
    const res = toggleCompany({
      company_key: target.company_key,
      display_name: target.display_name,
      biz_reg_no: target.biz_reg_no,
      entp_names: target.entp_names,
    });
    if (res === "limit") {
      onNotice?.(
        `관심 제약사는 최대 ${MAX_WATCHLIST_COMPANIES}개까지 등록할 수 있습니다.`,
      );
    }
  }

  const title = isSaved
    ? `관심 ${entityLabel}에서 해제`
    : `관심 ${entityLabel}으로 등록`;

  if (variant === "pill") {
    return (
      <button
        type="button"
        aria-pressed={isSaved}
        title={title}
        onClick={handleClick}
        className={cn(
          "inline-flex h-8 items-center gap-1.5 rounded-lg border px-2.5 text-xs font-semibold transition",
          isSaved
            ? "border-amber-300 bg-amber-50 text-amber-800"
            : "border-line bg-white text-slate-700 hover:bg-slate-50",
          className,
        )}
      >
        <Star
          className={cn(
            "h-3.5 w-3.5",
            isSaved ? "fill-amber-500 text-amber-500" : "text-slate-400",
          )}
        />
        <span>{label ?? (isSaved ? "관심 중" : "관심")}</span>
      </button>
    );
  }

  return (
    <button
      type="button"
      aria-pressed={isSaved}
      aria-label={title}
      title={title}
      onClick={handleClick}
      className={cn(
        "inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border transition",
        isSaved
          ? "border-amber-300 bg-amber-50 text-amber-500"
          : "border-line bg-white text-slate-400 hover:border-amber-300 hover:text-amber-500",
        className,
      )}
    >
      <Star className={cn("h-3.5 w-3.5", isSaved && "fill-amber-500")} />
    </button>
  );
}
