import { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Pill, RotateCcw } from "lucide-react";
import { api } from "../api/client";
import { DrugThumb } from "../components/DrugBadges";

export function PillIdentifyPage() {
  const [shape, setShape] = useState("");
  const [color, setColor] = useState("");
  const [imprint, setImprint] = useState("");
  const [line, setLine] = useState("");
  const [page, setPage] = useState(1);

  const { data: options } = useQuery({
    queryKey: ["pill-options"],
    queryFn: api.getPillOptions,
    staleTime: 600_000,
  });

  const { data, isLoading } = useQuery({
    queryKey: ["pill-identify", shape, color, imprint, line, page],
    queryFn: () =>
      api.identifyPills({
        shape: shape || undefined,
        color: color || undefined,
        imprint: imprint.trim() || undefined,
        line: line || undefined,
        page,
        size: 24,
      }),
    placeholderData: (prev) => prev,
  });

  const reset = () => {
    setShape("");
    setColor("");
    setImprint("");
    setLine("");
    setPage(1);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-extrabold text-slate-900">
            <Pill className="h-6 w-6 text-blue-600" />
            스마트 낱알 식별기
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            식약처 낱알식별 25,515품목 DB에서 모양·색상·각인·분할선으로 알약을 찾습니다.
          </p>
        </div>
        <button
          type="button"
          onClick={reset}
          className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"
        >
          <RotateCcw className="h-3.5 w-3.5" />
          조건 초기화
        </button>
      </div>

      <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-5">
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="mb-1.5 block text-xs font-bold text-slate-600">각인 문자 (앞/뒤)</label>
            <input
              type="text"
              value={imprint}
              onChange={(e) => {
                setImprint(e.target.value);
                setPage(1);
              }}
              placeholder="예: TY, 500, A10"
              className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-sm outline-none focus:border-blue-500 focus:bg-white"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-bold text-slate-600">분할선</label>
            <div className="flex flex-wrap gap-1.5">
              {["", ...(options?.lines ?? [])].map((ln) => (
                <button
                  key={ln || "all"}
                  type="button"
                  onClick={() => {
                    setLine(ln);
                    setPage(1);
                  }}
                  className={`rounded-lg px-3 py-2 text-xs font-semibold ${
                    line === ln
                      ? "bg-blue-600 text-white"
                      : "border border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100"
                  }`}
                >
                  {ln || "전체"}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-bold text-slate-600">모양</label>
          <div className="flex flex-wrap gap-1.5">
            {["", ...(options?.shapes ?? [])].map((s) => (
              <button
                key={s || "all"}
                type="button"
                onClick={() => {
                  setShape(s);
                  setPage(1);
                }}
                className={`rounded-full px-3 py-1 text-xs font-medium ${
                  shape === s
                    ? "bg-blue-600 text-white"
                    : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                }`}
              >
                {s || "전체"}
              </button>
            ))}
          </div>
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-bold text-slate-600">색상</label>
          <div className="flex flex-wrap gap-1.5">
            {["", ...(options?.colors ?? [])].map((c) => (
              <button
                key={c || "all"}
                type="button"
                onClick={() => {
                  setColor(c);
                  setPage(1);
                }}
                className={`rounded-full px-3 py-1 text-xs font-medium ${
                  color === c
                    ? "bg-blue-600 text-white"
                    : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                }`}
              >
                {c || "전체"}
              </button>
            ))}
          </div>
        </div>
      </section>

      <div className="text-sm text-slate-500">
        검색 결과{" "}
        <span className="font-bold text-slate-900">
          {(data?.meta.total ?? 0).toLocaleString("ko-KR")}
        </span>
        건
      </div>

      {isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="h-36 animate-pulse rounded-2xl bg-white" />
          ))}
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {(data?.items ?? []).map((p) => (
            <Link
              key={p.item_seq}
              to={`/drugs/${p.item_seq}`}
              className="flex flex-col gap-3 rounded-2xl border border-slate-200 bg-white p-4 transition hover:border-blue-300 hover:shadow-md"
            >
              <div className="flex items-start gap-3">
                <DrugThumb src={p.item_image} alt={p.item_name} size="md" />
                <div className="min-w-0 flex-1">
                  <p className="line-clamp-2 text-sm font-bold text-slate-900">{p.item_name}</p>
                  <p className="mt-0.5 truncate text-xs text-slate-500">{p.entp_name}</p>
                </div>
              </div>
              <div className="flex flex-wrap gap-1.5 text-[11px] text-slate-600">
                {p.drug_shape && (
                  <span className="rounded bg-slate-100 px-2 py-0.5">{p.drug_shape}</span>
                )}
                {p.color_class1 && (
                  <span className="rounded bg-slate-100 px-2 py-0.5">
                    {p.color_class1}
                    {p.color_class2 ? `/${p.color_class2}` : ""}
                  </span>
                )}
                {(p.print_front || p.print_back) && (
                  <span className="rounded bg-blue-50 px-2 py-0.5 font-mono text-blue-700">
                    각인: {p.print_front || "-"} / {p.print_back || "-"}
                  </span>
                )}
              </div>
            </Link>
          ))}
        </div>
      )}

      {data && data.meta.total_pages > 1 && (
        <div className="flex justify-center gap-2">
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => setPage((p) => p - 1)}
            className="rounded-lg border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-medium disabled:opacity-40"
          >
            이전
          </button>
          <span className="px-2 py-1.5 text-xs font-semibold text-slate-600">
            {page} / {data.meta.total_pages}
          </span>
          <button
            type="button"
            disabled={page >= data.meta.total_pages}
            onClick={() => setPage((p) => p + 1)}
            className="rounded-lg border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-medium disabled:opacity-40"
          >
            다음
          </button>
        </div>
      )}
    </div>
  );
}
