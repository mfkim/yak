import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Search, Stethoscope } from "lucide-react";
import { api } from "../api/client";
import { DrugBadges, DrugPrice, DrugThumb } from "../components/DrugBadges";
import { PageHeading } from "../components/PageHeading";

export function DiseaseSearchPage() {
  const [sp, setSp] = useSearchParams();
  const selectedCode = sp.get("code") ?? "";
  const [query, setQuery] = useState(sp.get("q") ?? "고혈압");
  const [submitted, setSubmitted] = useState(sp.get("q") ?? "고혈압");
  const [drugPage, setDrugPage] = useState(1);

  const { data: diseaseList, isLoading: listLoading } = useQuery({
    queryKey: ["disease-search", submitted],
    queryFn: () => api.searchDiseases(submitted, 1, 30),
    enabled: submitted.trim().length >= 1,
  });

  const activeCode = selectedCode || diseaseList?.items[0]?.sick_cd || "";

  const { data: linkedDrugs, isLoading: drugsLoading } = useQuery({
    queryKey: ["disease-drugs", activeCode, drugPage],
    queryFn: () => api.getDrugsByDisease(activeCode, drugPage, 20, "정상"),
    enabled: Boolean(activeCode),
    placeholderData: (prev) => prev,
  });

  const onSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) return;
    setSubmitted(trimmed);
    setDrugPage(1);
    setSp({ q: trimmed });
  };

  return (
    <div className="page-stack">
      <PageHeading
        icon={Stethoscope}
        eyebrow="DISEASE SEARCH"
        title="질환으로 의약품 찾기"
        description="KCD 상병코드나 질환명으로 검색해 관련 허가 의약품을 확인하세요."
      />

      <form onSubmit={onSearch} className="page-panel flex gap-2 p-3">
        <div className="flex min-w-0 flex-1 items-center rounded-xl border border-slate-200 bg-slate-50 px-3.5 focus-within:border-blue-500 focus-within:bg-white">
          <Search className="h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="상병코드 또는 상병명 입력 (예: 고혈압, 당뇨, 두통, I10)"
            className="w-full px-3 py-2.5 text-sm outline-none"
          />
        </div>
        <button
          type="submit"
          className="rounded-xl bg-blue-700 px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-blue-800"
        >
          검색
        </button>
      </form>

      <div className="grid gap-5 lg:grid-cols-12">
        {/* 좌측 상병 목록 */}
        <div className="space-y-2 lg:col-span-5">
          <p className="text-xs font-bold text-slate-500">
            상병 검색 결과 ({diseaseList?.meta.total.toLocaleString("ko-KR") ?? 0}건)
          </p>
          <div className="max-h-[640px] divide-y divide-slate-100 overflow-y-auto rounded-2xl border border-slate-200 bg-white">
            {listLoading ? (
              <div className="p-6 text-center text-xs text-slate-400">불러오는 중...</div>
            ) : (diseaseList?.items ?? []).length === 0 ? (
              <div className="p-6 text-center text-xs text-slate-400">일치하는 상병코드가 없습니다.</div>
            ) : (
              (diseaseList?.items ?? []).map((d) => {
                const active = d.sick_cd === activeCode;
                return (
                  <button
                    key={d.sick_cd}
                    type="button"
                    onClick={() => {
                      setDrugPage(1);
                      setSp({ q: submitted, code: d.sick_cd });
                    }}
                    className={`block w-full px-4 py-3 text-left transition ${
                      active ? "bg-blue-50" : "hover:bg-slate-50"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="rounded bg-blue-100/80 px-2 py-0.5 font-mono text-xs font-bold text-blue-700">
                        {d.sick_cd}
                      </span>
                      {d.alias_count > 0 && (
                        <span className="text-[11px] text-slate-400">동의어 {d.alias_count}</span>
                      )}
                    </div>
                    <p className="mt-1.5 text-sm font-bold text-slate-900">{d.sick_kor_name}</p>
                    {d.sick_eng_name && (
                      <p className="truncate text-xs text-slate-400">{d.sick_eng_name}</p>
                    )}
                  </button>
                );
              })
            )}
          </div>
        </div>

        {/* 우측 연관 의약품 */}
        <div className="space-y-3 lg:col-span-7">
          {linkedDrugs && (
            <div className="rounded-2xl border border-blue-100 bg-blue-50/70 p-4">
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs font-bold text-blue-700">
                  {linkedDrugs.disease.sick_cd}
                </span>
                <span className="text-xs font-semibold text-blue-800">
                  연관 정상 의약품 {linkedDrugs.meta.total.toLocaleString("ko-KR")}품목
                </span>
              </div>
              <h2 className="mt-1 text-base font-extrabold text-slate-900">
                {linkedDrugs.disease.sick_kor_name}
              </h2>
            </div>
          )}

          {drugsLoading ? (
            <div className="h-56 animate-pulse rounded-2xl bg-white" />
          ) : !linkedDrugs || linkedDrugs.items.length === 0 ? (
            <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
              이 상병코드에 직접 매핑된 정상 유통 의약품이 없습니다.
            </div>
          ) : (
            <div className="space-y-2.5">
              {linkedDrugs.items.map((item) => (
                <Link
                  key={item.item_seq}
                  to={`/drugs/${item.item_seq}`}
                  className="flex items-center gap-3.5 rounded-2xl border border-slate-200 bg-white p-3.5 transition hover:border-blue-300"
                >
                  <DrugThumb src={item.item_image} alt={item.item_name} size="sm" />
                  <div className="min-w-0 flex-1 space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <p className="truncate text-sm font-bold text-slate-900">{item.item_name}</p>
                      <DrugPrice price={item.max_price} payType={item.pay_type} compact />
                    </div>
                    <p className="truncate text-xs text-slate-500">
                      {item.entp_name} · 매칭어 “{item.matched_term}”
                    </p>
                    <DrugBadges drug={item} />
                  </div>
                </Link>
              ))}

              {linkedDrugs.meta.total_pages > 1 && (
                <div className="flex justify-center gap-2 pt-2">
                  <button
                    type="button"
                    disabled={drugPage <= 1}
                    onClick={() => setDrugPage((p) => p - 1)}
                    className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium disabled:opacity-40"
                  >
                    이전
                  </button>
                  <span className="px-2 py-1.5 text-xs text-slate-500">
                    {drugPage} / {linkedDrugs.meta.total_pages}
                  </span>
                  <button
                    type="button"
                    disabled={drugPage >= linkedDrugs.meta.total_pages}
                    onClick={() => setDrugPage((p) => p + 1)}
                    className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium disabled:opacity-40"
                  >
                    다음
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
