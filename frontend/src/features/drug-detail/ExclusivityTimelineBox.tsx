import { Clock, Lock, Unlock } from "lucide-react";
import type { DrugExclusivityPayload } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { cn } from "@/lib/cn";
import { formatDate, formatNumber } from "@/lib/format";

interface ExclusivityTimelineBoxProps {
  exclusivity: DrugExclusivityPayload;
}

export function ExclusivityTimelineBox({
  exclusivity,
}: ExclusivityTimelineBoxProps) {
  if (!exclusivity.has_any_exclusivity) {
    return null;
  }

  const isProtected = exclusivity.overall_status === "protected";

  return (
    <div className="mb-4 rounded-2xl border border-line bg-slate-50/90 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          {isProtected ? (
            <Lock className="h-4 w-4 text-amber-500" />
          ) : (
            <Unlock className="h-4 w-4 text-slate-400" />
          )}
          <h4 className="text-xs font-extrabold text-slate-900 sm:text-sm">
            독점권 보호 · 만료 타임라인
          </h4>
          <Badge
            variant={isProtected ? "amber" : "slate"}
            emphasis={isProtected ? "solid" : "soft"}
          >
            {isProtected ? "독점권 존속 중" : "독점기간 만료·종료"}
          </Badge>
          {exclusivity.effective_d_day_label && isProtected && (
            <Badge variant="violet">{exclusivity.effective_d_day_label}</Badge>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-1.5 text-xs">
          {exclusivity.is_new_drug && (
            <Badge variant="violet">
              {exclusivity.new_drug_class ?? "신약"}
            </Badge>
          )}
          {exclusivity.is_comp_drug && (
            <Badge variant="blue">
              {exclusivity.comp_drug_type ?? "대조약"}
            </Badge>
          )}
          <Badge
            variant={
              exclusivity.same_ingr_exact_peers === 0 ? "emerald" : "slate"
            }
          >
            {exclusivity.same_ingr_exact_peers === 0
              ? "동일성분·함량 단독 (미진입)"
              : `동일성분·함량 경쟁 ${formatNumber(exclusivity.same_ingr_exact_peers)}품목`}
          </Badge>
        </div>
      </div>

      <div
        className={cn(
          "mt-3 grid grid-cols-1 gap-2.5",
          exclusivity.barriers.length >= 3
            ? "md:grid-cols-3"
            : exclusivity.barriers.length === 2
              ? "md:grid-cols-2"
              : "md:grid-cols-1",
        )}
      >
        {exclusivity.barriers.map((b) => {
          const active = b.status === "active";
          return (
            <div
              key={b.kind}
              className={cn(
                "rounded-xl border px-3.5 py-3 text-xs",
                active
                  ? "border-amber-300/70 bg-amber-500/8"
                  : "border-line bg-surface-card",
              )}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-bold text-slate-800">{b.label}</span>
                {b.d_day_label ? (
                  <Badge
                    variant={active ? "amber" : "slate"}
                    emphasis={active ? "solid" : "soft"}
                  >
                    {b.d_day_label}
                  </Badge>
                ) : (
                  <Badge variant="slate">기간 참고</Badge>
                )}
              </div>

              {(b.end_date || b.start_date) && (
                <p className="mt-1.5 inline-flex flex-wrap items-center gap-1 font-mono text-xs font-bold text-slate-900">
                  <Clock className="h-3 w-3 text-slate-400" />
                  {b.secondary_end_date ? (
                    <span>
                      1차 {formatDate(b.end_date)} → 최장{" "}
                      {formatDate(b.secondary_end_date)}
                    </span>
                  ) : b.start_date && b.end_date ? (
                    <span>
                      {formatDate(b.start_date)} ~ {formatDate(b.end_date)}
                    </span>
                  ) : (
                    <span>만료일 {formatDate(b.end_date)}</span>
                  )}
                </p>
              )}

              {b.detail_note && (
                <p className="mt-1 text-[11px] leading-relaxed text-slate-500">
                  {b.detail_note}
                </p>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
