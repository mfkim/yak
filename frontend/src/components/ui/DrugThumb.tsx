import { useState } from "react";
import { Pill } from "lucide-react";
import { cn } from "@/lib/cn";

interface DrugThumbProps {
  src?: string | null;
  alt: string;
  size?: "xs" | "sm" | "md" | "lg";
  className?: string;
}

const SIZE_MAP = {
  xs: "h-9 w-12 rounded-lg",
  sm: "h-12 w-16 rounded-xl",
  md: "h-16 w-24 rounded-xl sm:h-[72px] sm:w-28",
  lg: "h-24 w-36 rounded-2xl",
} as const;

export function DrugThumb({ src, alt, size = "md", className }: DrugThumbProps) {
  const [failedSrc, setFailedSrc] = useState<string | null>(null);
  const showImage = Boolean(src && failedSrc !== src);

  return (
    <div
      className={cn(
        "relative flex shrink-0 items-center justify-center overflow-hidden border border-slate-200/80 bg-slate-100/80",
        SIZE_MAP[size],
        className,
      )}
    >
      {showImage ? (
        <img
          src={src ?? undefined}
          alt={alt}
          loading="lazy"
          decoding="async"
          onError={() => setFailedSrc(src ?? null)}
          className="h-full w-full object-cover"
        />
      ) : (
        <div className="flex flex-col items-center justify-center gap-0.5 text-slate-400">
          <Pill className={size === "xs" ? "h-4 w-4" : "h-5 w-5"} />
          {size !== "xs" && size !== "sm" && (
            <span className="text-[10px] font-medium">이미지 없음</span>
          )}
        </div>
      )}
    </div>
  );
}
