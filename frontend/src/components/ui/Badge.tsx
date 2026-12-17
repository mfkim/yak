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

export type BadgeEmphasis = "soft" | "solid";
export type BadgeSize = "sm" | "md";

interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: BadgeVariant;
  emphasis?: BadgeEmphasis;
  size?: BadgeSize;
  dot?: boolean;
}

export function Badge({
  variant = "slate",
  emphasis = "soft",
  size = "sm",
  dot = false,
  className,
  children,
  ...rest
}: BadgeProps) {
  return (
    <span
      className={cn(
        "yak-badge",
        size === "md" ? "yak-badge-md" : "yak-badge-sm",
        `yak-badge-${emphasis}-${variant}`,
        className,
      )}
      {...rest}
    >
      {dot && <span aria-hidden="true" className="yak-badge-dot" />}
      {children}
    </span>
  );
}
