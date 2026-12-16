import { useState, type FormEvent } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import { ArrowRight, Search, Stethoscope } from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { DrugThumb } from "@/components/ui/DrugThumb";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { ImeInput } from "@/components/ui/ImeInput";
import { Pagination } from "@/components/ui/Pagination";
import { Skeleton } from "@/components/ui/Skeleton";
import { cn } from "@/lib/cn";
import { formatNumber, formatPrice } from "@/lib/format";

const QUICK_DISEASES = [
  { label: "E11 · 2형 당뇨병", q: "E11" },
  { label: "I10 · 본태성 고혈압", q: "I10" },
  { label: "E78 · 지질단백질대사장애", q: "E78" },
  { label: "K29 · 위염 및 십이지장염", q: "K29" },
  { label: "J06 · 급성 상기도감염", q: "J06" },
] as const;

function parsePage(raw: string | null): number {
  const n = Number(raw);
  return Number.isInteger(n) && n >= 1 ? n : 1;
}

export function DiseaseSearchPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const urlQ = searchParams.get("q") ?? "";
  const selectedCode = searchParams.get("code") ?? "";
  const activeOnly = searchParams.get("active_only") !== "0";
  const drugPage = parsePage(searchParams.get("page"));

  const [inputQ, setInputQ] = useState(urlQ);

  const diseaseSearchQuery = useQuery({
    queryKey: queryKeys.diseases.search(urlQ.trim(), 1, 20),
    enabled: urlQ.trim().length >= 1,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/diseases/search", {
          params: { query: { q: urlQ.trim(), page: 1, size: 20 } },
        }),
      ),
  });

  const drugsQuery = useQuery({
    queryKey: queryKeys.diseases.drugs(selectedCode, activeOnly, drugPage, 20),
    enabled: Boolean(selectedCode),
    placeholderData: (prev) => prev,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/diseases/{disease_code}/drugs", {
          params: {
            path: { disease_code: selectedCode },
            query: { active_only: activeOnly, page: drugPage, size: 20 },
          },
        }),
      ),
  });

  function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const clean = inputQ.trim();
    const next = new URLSearchParams();
    if (clean) {
      next.set("q", clean);
    }
    setSearchParams(next);
  }

  function selectDisease(code: string) {
    const next = new URLSearchParams(searchParams);
    next.set("code", code);
    next.delete("page");
    setSearchParams(next);
  }

  const diseases = diseaseSearchQuery.data?.data ?? [];

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:px-6">
      <div>
        <span className="inline-flex items-center gap-1.5 text-xs font-bold text-brand-600">
          <Stethoscope className="h-4 w-4" />
          상병코드 기반 역조회
        </span>
        <h1 className="mt-1 text-2xl font-extrabold tracking-tight text-slate-900">
          상병코드 의약품 역검색
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          상병코드(예: E11, I10) 또는 질환명으로 검색해 연관된 국내 허가 의약품을
          조회합니다.
        </p>
      </div>

      {/* 상병 검색 바 */}
      <Card>
        <form onSubmit={handleSubmit} className="flex flex-col gap-2.5 sm:flex-row">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
            <ImeInput
              type="search"
              value={inputQ}
              onValueChange={setInputQ}
              placeholder="상병코드(E11, I10) 또는 질환명(당뇨, 고혈압, 고지혈증) 입력"
              className="h-10 w-full rounded-xl border border-slate-200 bg-surface-card pl-10 pr-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none"
            />
          </div>
          <Button type="submit" variant="primary" size="md">
            상병 검색
          </Button>
        </form>

        <div className="mt-3 flex flex-wrap items-center gap-1.5">
          <span className="mr-1 text-xs font-semibold text-slate-400">
            자주 찾는 상병
          </span>
          {QUICK_DISEASES.map((d) => (
            <button
              key={d.q}
              type="button"
              onClick={() => {
                setInputQ(d.q);
                setSearchParams({ q: d.q, code: d.q });
              }}
              className="rounded-full bg-brand-50 px-3 py-1 text-xs font-medium text-brand-700 transition hover:bg-brand-100"
            >
              {d.label}
            </button>
          ))}
        </div>
      </Card>

      {/* 좌측 상병 목록 + 우측 연관 의약품 */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* 상병 검색 결과 */}
        <div className="lg:col-span-5">
          <Card className="h-full">
            <h2 className="text-sm font-bold text-slate-900">
              상병 목록
              {diseaseSearchQuery.data && (
                <span className="ml-1.5 text-brand-600">
                  ({formatNumber(diseaseSearchQuery.data.pagination.total)}건)
                </span>
              )}
            </h2>

            <div className="mt-3">
              {!urlQ.trim() ? (
                <p className="py-8 text-center text-xs text-slate-400">
                  상단에서 상병코드나 질환명을 검색하거나 예시 칩을 선택해 주세요.
                </p>
              ) : diseaseSearchQuery.isError ? (
                <ErrorBanner
                  error={diseaseSearchQuery.error}
                  onRetry={() => void diseaseSearchQuery.refetch()}
                />
              ) : diseaseSearchQuery.isPending ? (
                <div className="space-y-2">
                  {Array.from({ length: 5 }).map((_, i) => (
                    <Skeleton key={i} className="h-14 rounded-xl" />
                  ))}
                </div>
              ) : diseases.length === 0 ? (
                <p className="py-8 text-center text-xs text-slate-400">
                  일치하는 상병코드가 없습니다.
                </p>
              ) : (
                <div className="divide-y divide-slate-100 rounded-xl border border-line">
                  {diseases.map((d) => {
                    const active = selectedCode === d.disease_code;
                    return (
                      <button
                        key={d.disease_code}
                        type="button"
                        onClick={() => selectDisease(d.disease_code)}
                        className={cn(
                          "flex w-full items-center justify-between gap-2 px-3.5 py-3 text-left transition",
                          active
                            ? "bg-brand-50/90"
                            : "bg-white hover:bg-slate-50",
                        )}
                      >
                        <div className="min-w-0">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span className="font-mono text-xs font-extrabold text-brand-700">
                              {d.disease_code}
                            </span>
                            <Badge
                              variant={
                                d.is_complete_code !== false
                                  ? "emerald"
                                  : "slate"
                              }
                            >
                              {d.is_complete_code !== false
                                ? "완전코드"
                                : "상위분류"}
                            </Badge>
                            <Badge variant="blue">
                              의약품 {formatNumber(d.drug_count)}건
                            </Badge>
                          </div>
                          <p className="mt-1 truncate text-xs font-semibold text-slate-800">
                            {d.disease_kor_name ?? "-"}
                          </p>
                          {d.disease_eng_name && (
                            <p className="truncate text-[11px] text-slate-400">
                              {d.disease_eng_name}
                            </p>
                          )}
                        </div>
                        <ArrowRight className="h-4 w-4 shrink-0 text-slate-300" />
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          </Card>
        </div>

        {/* 선택 상병의 연관 의약품 */}
        <div className="lg:col-span-7">
          <Card className="h-full">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3.5">
              <div>
                <h2 className="text-sm font-bold text-slate-900">
                  {selectedCode ? (
                    <>
                      <span className="font-mono text-brand-700">
                        {selectedCode}
                      </span>{" "}
                      연관 의약품
                      {drugsQuery.data && (
                        <span className="ml-1.5 text-brand-600">
                          ({formatNumber(drugsQuery.data.pagination.total)}건)
                        </span>
                      )}
                    </>
                  ) : (
                    "연관 의약품 목록"
                  )}
                </h2>
                {drugsQuery.data?.disease_kor_name && (
                  <p className="mt-0.5 text-xs text-slate-500">
                    {drugsQuery.data.disease_kor_name}
                  </p>
                )}
              </div>

              {selectedCode && (
                <label className="flex cursor-pointer items-center gap-1.5 text-xs font-medium text-slate-600">
                  <input
                    type="checkbox"
                    checked={activeOnly}
                    onChange={(e) => {
                      const next = new URLSearchParams(searchParams);
                      if (e.target.checked) {
                        next.delete("active_only");
                      } else {
                        next.set("active_only", "0");
                      }
                      next.delete("page");
                      setSearchParams(next);
                    }}
                    className="h-3.5 w-3.5 accent-brand-600"
                  />
                  유통 중만
                </label>
              )}
            </div>

            <div className="mt-4">
              {!selectedCode ? (
                <EmptyState
                  icon={<Stethoscope className="h-6 w-6 text-slate-400" />}
                  title="좌측에서 상병코드를 선택해 주세요"
                  description="선택한 상병코드(하위 세부코드 및 상위 대표분류 포함)에 매핑된 국내 허가 의약품을 표시합니다."
                />
              ) : drugsQuery.isError ? (
                <ErrorBanner
                  error={drugsQuery.error}
                  onRetry={() => void drugsQuery.refetch()}
                />
              ) : drugsQuery.isPending ? (
                <div className="space-y-2.5">
                  {Array.from({ length: 5 }).map((_, i) => (
                    <Skeleton key={i} className="h-16 rounded-xl" />
                  ))}
                </div>
              ) : (drugsQuery.data?.data.length ?? 0) === 0 ? (
                <EmptyState title="매핑된 의약품이 없습니다" />
              ) : (
                <div className="space-y-3">
                  <div className="divide-y divide-slate-100 rounded-xl border border-line">
                    {drugsQuery.data?.data.map((drug) => (
                      <Link
                        key={drug.item_seq}
                        to={`/drugs/${drug.item_seq}`}
                        className="flex items-center gap-3 p-3 transition hover:bg-slate-50"
                      >
                        <DrugThumb
                          src={drug.item_image}
                          alt={drug.item_name}
                          size="xs"
                        />
                        <div className="min-w-0 flex-1">
                          <p className="truncate text-xs font-bold text-slate-900 sm:text-sm">
                            {drug.item_name}
                          </p>
                          <p className="mt-0.5 truncate text-[11px] text-slate-500">
                            {drug.entp_name ?? "-"}
                            {drug.matched_term
                              ? ` · 허가효능: ${drug.matched_term}`
                              : drug.main_ingr_kor
                                ? ` · ${drug.main_ingr_kor}`
                                : ""}
                          </p>
                        </div>
                        <div className="flex shrink-0 flex-col items-end gap-1">
                          <div className="flex items-center gap-1">
                            {drug.etc_otc_name && (
                              <Badge
                                variant={
                                  drug.etc_otc_name === "전문의약품"
                                    ? "blue"
                                    : "sky"
                                }
                              >
                                {drug.etc_otc_name === "전문의약품"
                                  ? "전문"
                                  : "일반"}
                              </Badge>
                            )}
                            <Badge
                              variant={
                                drug.pay_type_label === "급여"
                                  ? "emerald"
                                  : "slate"
                              }
                            >
                              {drug.pay_type_label}
                            </Badge>
                          </div>
                          {drug.max_price && drug.max_price > 0 && (
                            <span className="text-[11px] font-semibold text-slate-700">
                              {formatPrice(drug.max_price)}
                            </span>
                          )}
                        </div>
                      </Link>
                    ))}
                  </div>

                  {drugsQuery.data && drugsQuery.data.pagination.total_pages > 1 && (
                    <Pagination
                      page={drugsQuery.data.pagination.page}
                      totalPages={drugsQuery.data.pagination.total_pages}
                      onChange={(p) => {
                        const next = new URLSearchParams(searchParams);
                        next.set("page", String(p));
                        setSearchParams(next);
                      }}
                    />
                  )}
                </div>
              )}
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
