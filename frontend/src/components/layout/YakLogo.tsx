import { cn } from "@/lib/cn";

interface YakLogoProps {
  size?: "sm" | "lg";
  className?: string;
}

export function YakLogo({ size = "sm", className }: YakLogoProps) {
  const isLarge = size === "lg";
  return (
    <span className={cn("inline-flex items-center gap-2 select-none", className)}>
      <span
        className={cn(
          "inline-flex items-center justify-center rounded-xl bg-brand-600 text-white shadow-xs",
          isLarge ? "h-12 w-12 rounded-2xl" : "h-8 w-8 rounded-lg",
        )}
      >
        <svg
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
          className={isLarge ? "h-7 w-7" : "h-5 w-5"}
        >
          <path
            d="M12 4.5v15M4.5 12h15"
            stroke="currentColor"
            strokeWidth="2.8"
            strokeLinecap="round"
          />
        </svg>
      </span>
      <span className="inline-flex items-baseline gap-1.5">
        <span
          className={cn(
            "font-extrabold tracking-tight text-brand-700",
            isLarge ? "text-4xl sm:text-[42px]" : "text-xl",
          )}
        >
          yak
        </span>
        {isLarge && (
          <span className="rounded-md bg-brand-600 px-2 py-0.5 text-xs font-bold text-white shadow-xs">
            v3
          </span>
        )}
      </span>
    </span>
  );
}
