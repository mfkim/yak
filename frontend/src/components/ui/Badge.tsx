import type { HTMLAttributes } from "react";
import { cn } from "@/lib/cn";

export type BadgeVariant =
  | "blue"
  | "emerald"
  | "slate"
  | "amber"
  | "rose"
  | "violet"
  | "sky";

const VARIANT_CLASSES: Record<BadgeVariant, string> = {
  blue: "bg-blue-50 text-blue-700 border-blue-200/70",
  emerald: "bg-emerald-50 text-emerald-700 border-emerald-200/70",
  slate: "bg-slate-100 text-slate-600 border-slate-200/80",
  amber: "bg-amber-50 text-amber-800 border-amber-200/80",
  rose: "bg-rose-50 text-rose-700 border-rose-200/80",
  violet: "bg-violet-50 text-violet-700 border-violet-200/70",
  sky: "bg-sky-50 text-sky-700 border-sky-200/70",
};

interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: BadgeVariant;
}

export function Badge({
  variant = "slate",
  className,
  children,
  ...rest
}: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-xs font-medium leading-tight whitespace-nowrap",
        VARIANT_CLASSES[variant],
        className,
      )}
      {...rest}
    >
      {children}
    </span>
  );
}
