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
  badgeText?: string | null;
  className?: string;
}

// 식약처 낱알식별 표준 비율(~1.82:1)에 맞춘 기본 프레임
const SIZE_MAP = {
  xs: "h-9 w-16 rounded-lg",
  sm: "h-11 w-20 rounded-xl",
  md: "h-12 w-[5.25rem] rounded-xl sm:h-14 sm:w-[6.5rem]",
  lg: "h-20 w-36 rounded-2xl",
} as const;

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
  toneClass: string;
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
    return {
      kind: "injection",
      label: "주사제",
      toneClass:
        "border-violet-200/70 bg-violet-500/10 text-violet-600 dark:border-violet-400/25 dark:bg-violet-500/15 dark:text-violet-300",
    };
  }

  if (/점안|점비|점이|안연고|안약/.test(cue)) {
    return {
      kind: "drops",
      label: "점안·점비",
      toneClass:
        "border-sky-200/70 bg-sky-500/10 text-sky-600 dark:border-sky-400/25 dark:bg-sky-500/15 dark:text-sky-300",
    };
  }

  if (/흡입|분무|스프레이|에어로솔|네뷸/.test(cue)) {
    return {
      kind: "inhaler",
      label: "흡입·분무",
      toneClass:
        "border-sky-200/70 bg-sky-500/10 text-sky-600 dark:border-sky-400/25 dark:bg-sky-500/15 dark:text-sky-300",
    };
  }

  if (/패취|패치|카타플라스마|첩부|플라스타|경피흡수/.test(cue)) {
    return {
      kind: "patch",
      label: "패취·첩부",
      toneClass:
        "border-amber-200/70 bg-amber-500/10 text-amber-700 dark:border-amber-400/25 dark:bg-amber-500/15 dark:text-amber-300",
    };
  }

  if (
    r !== "외용" &&
    (/시럽|현탁|엘릭서|드링크|내용액|액제/.test(f) ||
      /시럽|현탁액|내복액/.test(baseName))
  ) {
    return {
      kind: "liquid",
      label: "시럽·액제",
      toneClass:
        "border-amber-200/70 bg-amber-500/10 text-amber-700 dark:border-amber-400/25 dark:bg-amber-500/15 dark:text-amber-300",
    };
  }

  if (
    r === "외용" ||
    /크림|연고|겔|젤리|로션|외용|좌제|질정|가글|관장/.test(cue)
  ) {
    return {
      kind: "topical",
      label: "외용제",
      toneClass:
        "border-emerald-200/70 bg-emerald-500/10 text-emerald-700 dark:border-emerald-400/25 dark:bg-emerald-500/15 dark:text-emerald-300",
    };
  }

  if (/산제|과립|세립|가루/.test(f) || /(?:과립|세립|산$)/.test(baseName)) {
    return {
      kind: "powder",
      label: "산제·과립",
      toneClass:
        "border-blue-200/70 bg-blue-500/10 text-blue-600 dark:border-blue-400/25 dark:bg-blue-500/15 dark:text-blue-300",
    };
  }

  const isPillForm = /정|캡슐|캅셀|트로키|환/.test(cue);
  return {
    kind: "pill",
    label: isPillForm ? "정제·캡슐" : "사진 미등록",
    toneClass:
      "border-line bg-slate-500/8 text-slate-500 dark:bg-slate-400/10 dark:text-slate-400",
  };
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
  badgeText,
  className,
}: DrugThumbProps) {
  const proxiedSrc = toMfdsImageProxyUrl(src);
  const timerRef = useRef<number | null>(null);
  const [status, setStatus] = useState<{
    target: string | null;
    retry: number;
    resting: boolean;
    failed: boolean;
  }>({ target: null, retry: 0, resting: false, failed: false });

  const [dimState, setDimState] = useState<{
    target: string | null;
    ratio: number | null;
  }>({ target: null, ratio: null });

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

  const aspectRatio = dimState.target === proxiedSrc ? dimState.ratio : null;
  const useCover =
    fit === "cover" ||
    (fit === "auto" && (aspectRatio === null || aspectRatio >= 1.32));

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

  const visual = classifyDosageVisual(formName, route, alt);

  return (
    <div
      className={cn(
        "relative flex shrink-0 items-center justify-center overflow-hidden border",
        showImage ? "yak-thumb-photo" : visual.toneClass,
        SIZE_MAP[size],
        className,
      )}
    >
      {showImage ? (
        <>
          <img
            src={effectiveSrc}
            alt={alt}
            loading="lazy"
            decoding="async"
            referrerPolicy="no-referrer"
            onLoad={(e) => {
              const img = e.currentTarget;
              if (img.naturalHeight > 0) {
                setDimState({
                  target: proxiedSrc,
                  ratio: img.naturalWidth / img.naturalHeight,
                });
              }
            }}
            onError={handleError}
            className={cn(
              "h-full w-full",
              useCover
                ? "object-cover"
                : fit === "contain"
                  ? "object-contain p-1"
                  : "object-contain p-0.5",
            )}
          />
          {badgeText && (
            <span className="pointer-events-none absolute bottom-1 left-1 rounded bg-slate-900/72 px-1.5 py-0.5 text-[10px] font-bold leading-none text-white backdrop-blur-2xs">
              {badgeText}
            </span>
          )}
        </>
      ) : (
        <div className="flex flex-col items-center justify-center gap-0.5 px-1 text-center">
          <DosageIcon
            kind={visual.kind}
            className={size === "xs" ? "h-3.5 w-3.5" : "h-4 w-4"}
          />
          {size !== "xs" && !resting && (
            <span className="text-[10px] font-semibold leading-tight tracking-tight">
              {visual.label}
            </span>
          )}
        </div>
      )}
    </div>
  );
}
