import type { DrugDispenseSignal } from "@/api/types";
import { Badge } from "@/components/ui/Badge";

interface DispenseSignalBadgesProps {
  signal: DrugDispenseSignal;
  mode?: "compact" | "matrix";
  hideWhenNonSolid?: boolean;
}

export function DispenseSignalBadges({
  signal,
  mode = "compact",
  hideWhenNonSolid = false,
}: DispenseSignalBadgesProps) {
  if (hideWhenNonSolid && !signal.is_oral_solid) {
    return null;
  }

  const reasons = signal.reasons ?? [];
  const tooltip = reasons.length > 0 ? reasons.join(" · ") : undefined;

  if (mode === "compact") {
    if (!signal.is_oral_solid) {
      if (signal.crush_status === "already_powder_liquid") {
        return <Badge variant="sky">{signal.crush_label}</Badge>;
      }
      return <span className="text-xs text-slate-400">비경구</span>;
    }

    // 분할·분쇄 모두 불가한 경우(장용·무분할선 서방·연질·설하) 단일 경고 배지로 깔끔하게 통합
    if (
      signal.crush_status === "prohibit" &&
      signal.split_status === "prohibit"
    ) {
      const tagMatch = /\(([^)]+)\)/.exec(signal.crush_label);
      const tagSuffix = tagMatch ? ` (${tagMatch[1]})` : "";
      return (
        <span title={tooltip} className="inline-flex">
          <Badge variant="rose">분할·분쇄 불가{tagSuffix}</Badge>
        </span>
      );
    }

    // 반알 분할은 허용/주의이나 가루 분쇄는 금기인 핵심 임상 구분 케이스
    if (
      signal.crush_status === "prohibit" &&
      (signal.split_status === "caution" || signal.split_status === "scored")
    ) {
      return (
        <span title={tooltip} className="inline-flex flex-wrap gap-1">
          <Badge variant="amber">반알만 가능</Badge>
          <Badge variant="rose">{signal.crush_label}</Badge>
        </span>
      );
    }

    if (signal.crush_status === "caution") {
      return (
        <span title={tooltip} className="inline-flex flex-wrap gap-1">
          <Badge variant="amber">{signal.crush_label}</Badge>
          {signal.split_status === "prohibit" && (
            <Badge variant="slate">{signal.split_label}</Badge>
          )}
        </span>
      );
    }

    if (signal.has_score_line && signal.score_line_label) {
      return (
        <span title={tooltip} className="inline-flex">
          <Badge variant="sky">{signal.score_line_label}</Badge>
        </span>
      );
    }

    return (
      <span title={tooltip} className="inline-flex">
        <Badge variant="slate">분할선 없음</Badge>
      </span>
    );
  }

  // matrix 모드 (/dur 점검표 · /compare 비교 행)
  if (signal.crush_status === "na") {
    return <span className="text-xs text-slate-400">비경구 (해당 없음)</span>;
  }

  if (signal.crush_status === "already_powder_liquid") {
    return (
      <div className="flex flex-wrap items-center gap-1.5">
        <Badge variant="sky">{signal.crush_label}</Badge>
      </div>
    );
  }

  return (
    <div className="space-y-1">
      <div className="flex flex-wrap items-center gap-1.5">
        <Badge
          variant={
            signal.crush_status === "prohibit"
              ? "rose"
              : signal.crush_status === "caution"
                ? "amber"
                : "slate"
          }
          emphasis={signal.crush_status === "prohibit" ? "solid" : "soft"}
        >
          산제: {signal.crush_label}
        </Badge>
        <Badge
          variant={
            signal.split_status === "prohibit"
              ? "rose"
              : signal.split_status === "caution"
                ? "amber"
                : signal.split_status === "scored"
                  ? "sky"
                  : "slate"
          }
        >
          분할: {signal.split_label}
        </Badge>
      </div>
      {(signal.crush_status === "prohibit" ||
        signal.crush_status === "caution" ||
        signal.split_status === "caution") &&
        reasons.length > 0 && (
          <p className="text-[11px] leading-snug text-slate-600">
            {reasons[0]}
          </p>
        )}
    </div>
  );
}
