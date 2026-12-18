import { useEffect, useRef, useState } from "react";
import { Pill } from "lucide-react";
import { cn } from "@/lib/cn";
import { toMfdsImageProxyUrl } from "@/lib/mfds";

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
  const proxiedSrc = toMfdsImageProxyUrl(src);
  const timerRef = useRef<number | null>(null);
  const [status, setStatus] = useState<{
    target: string | null;
    retry: number;
    resting: boolean;
    failed: boolean;
  }>({ target: null, retry: 0, resting: false, failed: false });

  useEffect(() => {
    return () => {
      if (timerRef.current !== null) {
        window.clearTimeout(timerRef.current);
      }
    };
  }, []);

  const isSame = status.target === proxiedSrc;
  const retry = isSame ? status.retry : 0;
  const resting = isSame ? status.resting : false;
  const failed = isSame ? status.failed : false;
  const showImage = Boolean(proxiedSrc && !failed && !resting);

  const effectiveSrc =
    proxiedSrc && retry > 0
      ? `${proxiedSrc}${proxiedSrc.includes("?") ? "&" : "?"}_r=${retry}`
      : (proxiedSrc ?? undefined);

  function handleError() {
    if (!proxiedSrc) return;
    if (retry < 1) {
      setStatus({ target: proxiedSrc, retry, resting: true, failed: false });
      const delay = 700 + Math.floor(Math.random() * 500);
      timerRef.current = window.setTimeout(() => {
        setStatus({
          target: proxiedSrc,
          retry: retry + 1,
          resting: false,
          failed: false,
        });
      }, delay);
    } else {
      setStatus({ target: proxiedSrc, retry, resting: false, failed: true });
    }
  }

  return (
    <div
      className={cn(
        "relative flex shrink-0 items-center justify-center overflow-hidden border border-slate-200/80 bg-white",
        SIZE_MAP[size],
        className,
      )}
    >
      {showImage ? (
        <img
          src={effectiveSrc}
          alt={alt}
          loading="lazy"
          decoding="async"
          referrerPolicy="no-referrer"
          onError={handleError}
          className="h-full w-full object-contain p-1"
        />
      ) : (
        <div className="flex flex-col items-center justify-center gap-0.5 text-slate-400">
          <Pill className={size === "xs" ? "h-4 w-4" : "h-5 w-5"} />
          {size !== "xs" && size !== "sm" && !resting && (
            <span className="text-[10px] font-medium">이미지 없음</span>
          )}
        </div>
      )}
    </div>
  );
}
