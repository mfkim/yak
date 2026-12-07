import { useMemo } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { CheckSquare, Filter, RotateCcw, Square, Star } from "lucide-react";
import { api } from "../api/client";
import { DrugBadges, DrugThumb, formatPrice } from "../components/DrugBadges";
import { SearchBox } from "../components/SearchBox";
import { useBasketStore } from "../store/useBasketStore";

const ADDITIVE_PRESETS = ["유당", "타르색소", "파라벤", "벤조산", "아스파탐"];

export function SearchPage() {
  const [sp, setSp] = useSearchParams();
  const { toggleBasket, hasInBasket, toggleBookmark, hasBookmark } = useBasketStore();

  const q = sp.get("q") ?? "";
  const cancelName = sp.get("cancel_name") ?? "정상";
  const etcOtc = sp.get("etc_otc") ?? "";
  const payType = sp.get("pay_type") ?? "";
  const hasMonograph = sp.get("has_monograph") === "true" ? true : undefined;
  const excludeAdditive = sp.get("exclude_additive") ?? "";
  const page = Math.max(1, Number(sp.get("page") ?? "1") || 1);

  const updateParam = (patch: Record<string, string | undefined>) => {
    const next = new URLSearchParams(sp);
    for (const [k, v] of Object.entries(patch)) {
      if (!v) next.delete(k);
      else next.set(k, v);
    }
    if (!("page" in patch)) next.delete("page");
    setSp(next);
  };

  const { data, isLoading, isFetching } = useQuery({
    queryKey: ["drugs-search", q, cancelName, etcOtc, payType, hasMonograph, excludeAdditive, page],
    queryFn: () =>
      api.searchDrugs({
        q: q || undefined,
        cancel_name: cancelName,
        etc_otc: etcOtc || undefined,
        pay_type: payType || undefined,
        has_monograph: hasMonograph,
        exclude_additive: excludeAdditive || undefined,
        page,
        size: 20,
      }),
    placeholderData: (prev) => prev,
  });

  const pageNumbers = useMemo(() => {
    const totalPages = data?.meta.total_pages ?? 0;
    const start = Math.max(1, page - 2);
    const end = Math.min(totalPages, start + 4);
    const nums: number[] = [];
    for (let i = start; i <= end; i += 1) nums.push(i);
    return nums;
  }, [data?.meta.total_pages, page]);

  return (
    <div className="space-y-5">
      <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
        <SearchBox
          initialValue={q}
          size="sm"
          onSubmitQuery={(val) => updateParam({ q: val || undefined })}
        />

        <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3.5">
          <span className="inline-flex items-center gap-1 text-xs font-semibold text-slate-500">
            <Filter className="h-3.5 w-3.5" />
            필터
          </span>

          <select
            value={etcOtc}
            onChange={(e) => updateParam({ etc_otc: e.target.value || undefined })}
            className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 outline-none focus:border-blue-500"
          >
            <option value="">전문/일반 전체</option>
            <option value="전문의약품">전문의약품</option>
            <option value="일반의약품">일반의약품</option>
          </select>

          <select
            value={payType}
            onChange={(e) => updateParam({ pay_type: e.target.value || undefined })}
            className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 outline-none focus:border-blue-500"
          >
            <option value="">보험구분 전체</option>
            <option value="급여">급여</option>
            <option value="비급여">비급여</option>
          </select>

          <button
            type="button"
            onClick={() => updateParam({ has_monograph: hasMonograph ? undefined : "true" })}
            className={`rounded-lg border px-2.5 py-1.5 text-xs font-medium transition ${
              hasMonograph
                ? "border-violet-300 bg-violet-50 text-violet-700"
                : "border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100"
            }`}
          >
            FDA 모노그래프 보유만
          </button>

          <div className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs">
            <span className="text-slate-500">첨가제 제외:</span>
            <input
              type="text"
              value={excludeAdditive}
              onChange={(e) => updateParam({ exclude_additive: e.target.value || undefined })}
              placeholder="예: 유당"
              className="w-20 bg-transparent text-slate-800 outline-none"
            />
          </div>

          <button
            type="button"
            onClick={() => setSp(q ? { q } : {})}
            className="ml-auto inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs font-medium text-slate-500 hover:bg-slate-100 hover:text-slate-800"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            초기화
          </button>
        </div>

        <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
          <span className="text-[11px] text-slate-400">빠른 첨가제 제외:</span>
          {ADDITIVE_PRESETS.map((add) => {
            const active = excludeAdditive === add;
            return (
              <button
                key={add}
                type="button"
                onClick={() => updateParam({ exclude_additive: active ? undefined : add })}
                className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium transition ${
                  active
                    ? "bg-rose-600 text-white"
                    : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                }`}
              >
                {active ? `✕ ${add} 제외중` : `- ${add}`}
              </button>
            );
          })}
        </div>
      </div>

      {/* 유통 상태 탭 & 총 건수 */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-3">
        <div className="flex items-center gap-1">
          {[
            { key: "정상", label: "유통 중 (정상)" },
            { key: "ALL", label: "취하·취소 포함 전체" },
          ].map((t) => (
            <button
              key={t.key}
              type="button"
              onClick={() => updateParam({ cancel_name: t.key })}
              className={`rounded-lg px-3 py-1.5 text-sm font-semibold transition ${
                cancelName === t.key
                  ? "bg-blue-600 text-white"
                  : "text-slate-600 hover:bg-slate-200/70"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
        <div className="text-sm text-slate-500">
          총{" "}
          <span className="font-bold text-slate-900">
            {(data?.meta.total ?? 0).toLocaleString("ko-KR")}
          </span>
          건 {isFetching && <span className="ml-1 text-xs text-blue-600">갱신 중...</span>}
        </div>
      </div>

      {/* 검색 결과 리스트 */}
      {isLoading ? (
        <div className="space-y-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="h-24 animate-pulse rounded-2xl border border-slate-200 bg-white" />
          ))}
        </div>
      ) : !data || data.items.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white py-16 text-center">
          <p className="text-base font-semibold text-slate-700">일치하는 의약품이 없습니다.</p>
          <p className="mt-1 text-sm text-slate-400">
            검색어를 줄이거나 필터 조건(첨가제 제외·허가상태)을 완화해 보세요.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {data.items.map((drug) => {
            const inBasket = hasInBasket(drug.item_seq);
            const bookmarked = hasBookmark(drug.item_seq);
            return (
              <div
                key={drug.item_seq}
                className={`flex items-center gap-3.5 rounded-2xl border bg-white p-4 transition hover:border-blue-300 hover:shadow-md hover:shadow-blue-950/5 ${
                  inBasket ? "border-blue-400 ring-1 ring-blue-200" : "border-slate-200"
                }`}
              >
                <button
                  type="button"
                  onClick={() =>
                    toggleBasket({
                      item_seq: drug.item_seq,
                      item_name: drug.item_name,
                      entp_name: drug.entp_name,
                      etc_otc_code: drug.etc_otc_code,
                      item_image: drug.item_image,
                    })
                  }
                  className="shrink-0 text-slate-400 hover:text-blue-600"
                  title="다제 안전성 점검함에 담기"
                >
                  {inBasket ? (
                    <CheckSquare className="h-5 w-5 text-blue-600" />
                  ) : (
                    <Square className="h-5 w-5" />
                  )}
                </button>

                <Link
                  to={`/drugs/${drug.item_seq}`}
                  className="flex min-w-0 flex-1 items-center gap-4"
                >
                  <DrugThumb src={drug.item_image} alt={drug.item_name} size="md" />
                  <div className="min-w-0 flex-1 space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="truncate text-base font-bold text-slate-900">
                        {drug.item_name}
                      </h2>
                      <span className="text-xs text-slate-500">{drug.entp_name}</span>
                    </div>

                    <p className="truncate text-xs text-slate-600">
                      {drug.hira_ingr_summary || drug.main_ingr_eng || "주성분 정보 상세 확인"}
                    </p>

                    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-500">
                      <span>품목코드 {drug.item_seq}</span>
                      {drug.edi_code && <span>보험코드 {drug.edi_code}</span>}
                      <span className="font-semibold text-slate-700">
                        {formatPrice(drug.max_price)}
                      </span>
                      {drug.atc_code && <span className="font-mono text-slate-500">{drug.atc_code}</span>}
                    </div>

                    <DrugBadges drug={drug} />
                  </div>
                </Link>

                <button
                  type="button"
                  onClick={() =>
                    toggleBookmark({
                      item_seq: drug.item_seq,
                      item_name: drug.item_name,
                      entp_name: drug.entp_name,
                      etc_otc_code: drug.etc_otc_code,
                      item_image: drug.item_image,
                    })
                  }
                  className="shrink-0 rounded-lg p-2 text-slate-300 hover:bg-slate-100 hover:text-amber-500"
                  aria-label="즐겨찾기"
                >
                  <Star
                    className={`h-5 w-5 ${bookmarked ? "fill-amber-400 text-amber-400" : ""}`}
                  />
                </button>
              </div>
            );
          })}
        </div>
      )}

      {/* 페이지네이션 */}
      {data && data.meta.total_pages > 1 && (
        <div className="flex items-center justify-center gap-1.5 pt-2">
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => updateParam({ page: String(page - 1) })}
            className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-600 disabled:opacity-40"
          >
            이전
          </button>
          {pageNumbers.map((num) => (
            <button
              key={num}
              type="button"
              onClick={() => updateParam({ page: String(num) })}
              className={`h-8 w-8 rounded-lg text-xs font-semibold ${
                num === page
                  ? "bg-blue-600 text-white"
                  : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              {num}
            </button>
          ))}
          <button
            type="button"
            disabled={page >= data.meta.total_pages}
            onClick={() => updateParam({ page: String(page + 1) })}
            className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-600 disabled:opacity-40"
          >
            다음
          </button>
        </div>
      )}
    </div>
  );
}
