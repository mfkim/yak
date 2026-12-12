import { cn } from "@/lib/cn";

interface YakLogoProps {
  size?: "sm" | "lg";
  className?: string;
}

export function YakLogo({ size = "sm", className }: YakLogoProps) {
  return (
    <span
      className={cn(
        "inline-flex font-extrabold tracking-[0.12em] text-brand-700",
        size === "lg" ? "text-3xl sm:text-4xl" : "text-lg",
        className,
      )}
    >
      YAK
    </span>
  );
}
