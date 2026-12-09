import { useState } from "react";
import { AlertTriangle, BookOpen, Pill, ShieldAlert } from "lucide-react";
import type { DrugSummary } from "../types/api";

export function DrugPrice({
  price,
  payType,
  compact = false,
}: {
  price: number | null | undefined;
  payType?: string | null;
  compact?: boolean;
}) {
  const isNoncovered = Boolean(payType?.includes("비급여"));
  const isCovered = !isNoncovered && price !== null && price !== undefined && price > 0;
  const isMarkedCovered = Boolean(payType?.includes("급여"));
  const label = isNoncovered || (!isCovered && !isMarkedCovered) ? "비급여" : "급여";
  const value = isCovered
    ? `${price.toLocaleString("ko-KR")}원`
    : isMarkedCovered
      ? "금액 미등록"
      : "";

  return (
    <span className={`drug-price${isCovered ? " is-covered" : " is-noncovered"}${compact ? " is-compact" : ""}`}>
      <span className="drug-price-label">{label}</span>
      <span className="drug-price-value">{value}</span>
    </span>
  );
}

export function DrugThumb({
  src,
  alt,
  size = "md",
}: {
  src: string | null | undefined;
  alt: string;
  size?: "sm" | "md" | "lg";
}) {
  const [broken, setBroken] = useState(false);
  const dim =
    size === "sm"
      ? "h-10 w-14 rounded-lg"
      : size === "lg"
        ? "h-24 w-36 rounded-2xl"
        : "h-16 w-24 rounded-xl";

  if (!src || broken) {
    return (
      <div
        className={`${dim} flex shrink-0 items-center justify-center border border-slate-200 bg-slate-100 text-slate-400`}
      >
        <Pill className={size === "sm" ? "h-4 w-4" : "h-6 w-6"} />
      </div>
    );
  }

  return (
    <img
      src={src}
      alt={alt}
      loading="lazy"
      onError={() => setBroken(true)}
      className={`${dim} shrink-0 border border-slate-200 bg-white object-cover`}
    />
  );
}

export function DrugBadges({ drug }: { drug: Partial<DrugSummary> }) {
  return (
    <div className="flex flex-wrap items-center gap-1.5 text-xs font-medium">
      {drug.etc_otc_code && (
        <span
          className={`rounded-md px-2 py-0.5 ${
            drug.etc_otc_code === "전문의약품"
              ? "bg-blue-50 text-blue-700 ring-1 ring-blue-200/70"
              : "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200/70"
          }`}
        >
          {drug.etc_otc_code}
        </span>
      )}
      {drug.pay_type && (
        <span
          className={`rounded-md px-2 py-0.5 ${
            drug.pay_type.includes("급여") && !drug.pay_type.includes("비급여")
              ? "bg-sky-50 text-sky-700"
              : "bg-slate-100 text-slate-600"
          }`}
        >
          {drug.pay_type}
        </span>
      )}
      {drug.cancel_name && drug.cancel_name !== "정상" && (
        <span className="rounded-md bg-slate-200 px-2 py-0.5 text-slate-700">
          {drug.cancel_name}
        </span>
      )}
      {drug.is_comp_drug && (
        <span className="rounded-md bg-indigo-50 px-2 py-0.5 text-indigo-700">대조약</span>
      )}
      {drug.is_bioeq && (
        <span className="rounded-md bg-teal-50 px-2 py-0.5 text-teal-700">생동성</span>
      )}
      {drug.has_monograph && (
        <span className="inline-flex items-center gap-1 rounded-md bg-violet-50 px-2 py-0.5 text-violet-700">
          <BookOpen className="h-3 w-3" />
          FDA
        </span>
      )}
      {(drug.dur_rule_count ?? 0) + (drug.dur_combo_count ?? 0) > 0 && (
        <span className="inline-flex items-center gap-1 rounded-md bg-amber-50 px-2 py-0.5 text-amber-800">
          <ShieldAlert className="h-3 w-3" />
          DUR
        </span>
      )}
      {drug.has_active_recall && (
        <span className="inline-flex items-center gap-1 rounded-md bg-red-600 px-2 py-0.5 text-white">
          <AlertTriangle className="h-3 w-3" />
          회수경고
        </span>
      )}
    </div>
  );
}
