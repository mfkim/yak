import { useEffect, useRef, useState } from "react";
import {
  Droplet,
  Droplets,
  FlaskConical,
  Layers,
  Package,
  Pill,
  Syringe,
  Wind,
} from "lucide-react";
import { cn } from "@/lib/cn";
import { toMfdsImageProxyUrl } from "@/lib/mfds";

export interface DrugThumbProps {
  src?: string | null;
  alt: string;
  size?: "xs" | "sm" | "md" | "lg";
  fit?: "auto" | "cover" | "contain";
  formName?: string | null;
  route?: string | null;
  className?: string;
}

// 실측 식약처 낱알식별 비율(1.83:1)에 맞춘 단일 스케일 (호출처 크기 오버라이드 충돌 방지)
const SIZE_MAP = {
  xs: "h-8 w-[3.625rem] rounded-lg",
  sm: "h-10 w-[4.5rem] rounded-xl",
  md: "h-[3.25rem] w-24 rounded-xl",
  lg: "h-[4.75rem] w-[8.75rem] rounded-2xl",
} as const;

const COVER_RATIO_TOLERANCE = 1.12;

// 404 등 영구 실패 URL은 세션 내 재요청·재깜빡임 방지
const failedImageUrls = new Set<string>();

type DosageVisualKind =
  | "injection"
  | "drops"
  | "inhaler"
  | "patch"
  | "liquid"
  | "topical"
  | "powder"
  | "pill";

function classifyDosageVisual(
  formName: string | null | undefined,
  route: string | null | undefined,
  itemName: string,
): {
  kind: DosageVisualKind;
  label: string;
} {
  const f = (formName ?? "").trim();
  const r = (route ?? "").trim();
  const baseName = itemName.split("(")[0].trim();
  const cue = `${f} ${baseName}`;

  if (
    r === "주사" ||
    /주사|수액|프리필드|바이알|앰플|펜주|키트주|점적|정주|근주|동결건조/.test(f) ||
    /(?:주사액|주사제|프리필드시린지|주\d|주$|주\(|\d+밀리그램주)/.test(itemName)
  ) {
    return { kind: "injection", label: "주사제" };
  }
  if (/점안|점비|점이|안연고|안약/.test(cue)) {
    return { kind: "drops", label: "점안·점비" };
  }
  if (/흡입|분무|스프레이|에어로솔|네뷸/.test(cue)) {
    return { kind: "inhaler", label: "흡입·분무" };
  }
  if (/패취|패치|카타플라스마|첩부|플라스타|경피흡수/.test(cue)) {
    return { kind: "patch", label: "패취·첩부" };
  }
  if (
    r !== "외용" &&
    (/시럽|현탁|엘릭서|드링크|내용액|액제/.test(f) ||
      /시럽|현탁액|내복액/.test(baseName))
  ) {
    return { kind: "liquid", label: "시럽·액제" };
  }
  if (
    r === "외용" ||
    /크림|연고|겔|젤리|로션|외용|좌제|질정|가글|관장/.test(cue)
  ) {
    return { kind: "topical", label: "외용제" };
  }
  if (/산제|과립|세립|가루/.test(f) || /(?:과립|세립|산$)/.test(baseName)) {
    return { kind: "powder", label: "산제·과립" };
  }

  return { kind: "pill", label: "이미지 없음" };
}

function DosageIcon({
  kind,
  className,
}: {
  kind: DosageVisualKind;
  className: string;
}) {
  switch (kind) {
    case "injection":
      return <Syringe className={className} />;
    case "drops":
      return <Droplets className={className} />;
    case "inhaler":
      return <Wind className={className} />;
    case "patch":
      return <Layers className={className} />;
    case "liquid":
      return <FlaskConical className={className} />;
    case "topical":
      return <Droplet className={className} />;
    case "powder":
      return <Package className={className} />;
    default:
      return <Pill className={className} />;
  }
}

export function DrugThumb({
  src,
  alt,
  size = "md",
  fit = "auto",
  formName,
  route,
  className,
}: DrugThumbProps) {
  const proxiedSrc = toMfdsImageProxyUrl(src);
  const containerRef = useRef<HTMLDivElement>(null);
  const imgRef = useRef<HTMLImageElement>(null);

  const [failedTarget, setFailedTarget] = useState<string | null>(null);
  const [fitState, setFitState] = useState<{
    target: string | null;
    imgRatio: number | null;
    boxRatio: number | null;
  }>({ target: null, imgRatio: null, boxRatio: null });

  const isFailed = Boolean(
    proxiedSrc &&
      (failedImageUrls.has(proxiedSrc) || failedTarget === proxiedSrc),
  );
  const isLoaded = Boolean(
    proxiedSrc && !isFailed && fitState.target === proxiedSrc,
  );
  const shouldRenderImg = Boolean(proxiedSrc && !isFailed);

  function handleLoad(img: HTMLImageElement) {
    if (!proxiedSrc || img.naturalWidth <= 0 || img.naturalHeight <= 0) {
      return;
    }
    const box = containerRef.current;
    const boxRatio =
      box && box.clientHeight > 0 ? box.clientWidth / box.clientHeight : 1.83;
    setFitState((prev) =>
      prev.target === proxiedSrc
        ? prev
        : {
            target: proxiedSrc,
            imgRatio: img.naturalWidth / img.naturalHeight,
            boxRatio,
          },
    );
  }

  useEffect(() => {
    const img = imgRef.current;
    if (
      !shouldRenderImg ||
      !proxiedSrc ||
      !img ||
      !img.complete ||
      img.naturalWidth <= 0 ||
      img.naturalHeight <= 0
    ) {
      return;
    }
    const frameId = window.requestAnimationFrame(() => {
      const box = containerRef.current;
      const boxRatio =
        box && box.clientHeight > 0 ? box.clientWidth / box.clientHeight : 1.83;
      setFitState((prev) =>
        prev.target === proxiedSrc
          ? prev
          : {
              target: proxiedSrc,
              imgRatio: img.naturalWidth / img.naturalHeight,
              boxRatio,
            },
      );
    });
    return () => window.cancelAnimationFrame(frameId);
  }, [shouldRenderImg, proxiedSrc]);

  const ratioDiff =
    isLoaded && fitState.imgRatio && fitState.boxRatio
      ? Math.max(
          fitState.imgRatio / fitState.boxRatio,
          fitState.boxRatio / fitState.imgRatio,
        )
      : null;

  const useCover =
    fit === "cover" ||
    (fit === "auto" && ratioDiff !== null && ratioDiff <= COVER_RATIO_TOLERANCE);

  function handleError() {
    if (!proxiedSrc) return;
    failedImageUrls.add(proxiedSrc);
    setFailedTarget(proxiedSrc);
  }

  const visual = classifyDosageVisual(formName, route, alt);
  const showPlaceholderLabel = size !== "xs" && (!proxiedSrc || isFailed);

  return (
    <div
      ref={containerRef}
      className={cn(
        "relative flex shrink-0 items-center justify-center overflow-hidden border",
        isLoaded
          ? "yak-thumb-photo shadow-[inset_0_0_0_1px_rgba(15,23,42,0.05)]"
          : "border-line bg-slate-100/80 text-slate-400 dark:bg-slate-800/55 dark:text-slate-500",
        SIZE_MAP[size],
        className,
      )}
    >
      {!isLoaded && (
        <div className="flex flex-col items-center justify-center gap-0.5 px-1 text-center">
          <DosageIcon
            kind={visual.kind}
            className={size === "xs" ? "h-3.5 w-3.5" : "h-4 w-4"}
          />
          {showPlaceholderLabel && (
            <span className="text-[10px] font-medium leading-tight tracking-tight">
              {visual.label}
            </span>
          )}
        </div>
      )}
      {shouldRenderImg && (
        <img
          ref={imgRef}
          src={proxiedSrc ?? undefined}
          alt={alt}
          loading="lazy"
          decoding="async"
          referrerPolicy="no-referrer"
          onLoad={(e) => handleLoad(e.currentTarget)}
          onError={handleError}
          className={cn(
            "absolute inset-0 h-full w-full transition-opacity duration-150",
            isLoaded ? "opacity-100" : "opacity-0",
            useCover
              ? "object-cover"
              : fit === "contain"
                ? "object-contain p-1.5"
                : "object-contain p-0.5",
          )}
        />
      )}
    </div>
  );
}
