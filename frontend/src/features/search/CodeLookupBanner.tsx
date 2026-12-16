import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { ArrowRight, Barcode } from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { Badge } from "@/components/ui/Badge";
import { DrugThumb } from "@/components/ui/DrugThumb";
import { formatPrice, isCodeQuery } from "@/lib/format";

const MATCH_LABEL = {
  barcode: "13자리 표준바코드(KD) 일치",
  edi: "9자리 보험코드(EDI) 일치",
  item_seq: "품목기준코드 일치",
} as const;

export function CodeLookupBanner({ code }: { code: string }) {
  const clean = code.trim();
  const enabled = isCodeQuery(clean);

  const byCodeQuery = useQuery({
    queryKey: queryKeys.drugs.byCode(clean),
    enabled,
    retry: false,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/by-code/{code}", {
          params: { path: { code: clean } },
        }),
      ).data,
  });

  if (!enabled || !byCodeQuery.data || byCodeQuery.data.items.length === 0) {
    return null;
  }

  const data = byCodeQuery.data;

  return (
    <section className="mb-5 rounded-2xl border border-brand-200 bg-brand-50/50 p-4 sm:p-5">
      <div className="flex flex-wrap items-center gap-2">
        <span className="inline-flex items-center gap-1.5 text-xs font-bold text-brand-700">
          <Barcode className="h-4 w-4" />
          {MATCH_LABEL[data.matched_by]}
        </span>
        <Badge variant="blue" className="font-mono">
          {data.code}
        </Badge>
      </div>

      <div className="mt-3 space-y-2.5">
        {data.items.map(({ drug, matched_packages }) => (
          <Link
            key={drug.item_seq}
            to={`/drugs/${drug.item_seq}`}
            className="flex items-center gap-3 rounded-xl border border-white bg-white p-3 shadow-2xs transition hover:border-brand-300"
          >
            <DrugThumb src={drug.item_image} alt={drug.item_name} size="sm" />
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-1.5">
                <p className="truncate text-sm font-bold text-slate-900">
                  {drug.item_name}
                </p>
                {matched_packages[0]?.is_safety_otc && (
                  <Badge variant="emerald">안전상비약</Badge>
                )}
              </div>
              <p className="mt-0.5 text-xs text-slate-500">
                {drug.entp_name ?? "-"} · {drug.pay_type_label}
                {drug.max_price ? ` (${formatPrice(drug.max_price)})` : ""}
              </p>
              {matched_packages[0]?.std_name && (
                <p className="mt-0.5 truncate text-[11px] text-brand-700">
                  포장명: {matched_packages[0].std_name}
                  {matched_packages[0].pack_total_qty
                    ? ` (총량 ${matched_packages[0].pack_total_qty})`
                    : ""}
                </p>
              )}
            </div>
            <ArrowRight className="h-4 w-4 shrink-0 text-brand-600" />
          </Link>
        ))}
      </div>
    </section>
  );
}
