import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import { Pill, RotateCcw, Search } from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import type { PillIdentSearchQuery } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { DrugThumb } from "@/components/ui/DrugThumb";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { ImeInput } from "@/components/ui/ImeInput";
import { Pagination } from "@/components/ui/Pagination";
import { Skeleton } from "@/components/ui/Skeleton";
import { useDebounce } from "@/hooks/useDebounce";
import { cn } from "@/lib/cn";
import { formatNumber } from "@/lib/format";

const COLOR_SWATCH: Record<string, string> = {
  하양: "bg-white border-slate-300",
  노랑: "bg-yellow-300 border-yellow-400",
  주황: "bg-orange-400 border-orange-500",
  분홍: "bg-pink-300 border-pink-400",
  빨강: "bg-red-500 border-red-600",
  갈색: "bg-amber-800 border-amber-900",
  연두: "bg-lime-300 border-lime-400",
  초록: "bg-emerald-500 border-emerald-600",
  청록: "bg-teal-400 border-teal-500",
  파랑: "bg-blue-500 border-blue-600",
  남색: "bg-indigo-800 border-indigo-900",
  자주: "bg-fuchsia-700 border-fuchsia-800",
  보라: "bg-purple-500 border-purple-600",
  회색: "bg-slate-400 border-slate-500",
  검정: "bg-slate-900 border-slate-950",
  투명: "bg-slate-100 border-dashed border-slate-400",
};

const LINE_OPTIONS = [
  { value: "", label: "전체" },
  { value: "없음", label: "없음" },
  { value: "-", label: "- (일자)" },
  { value: "+", label: "+ (십자)" },
] as const;

function parsePage(raw: string | null): number {
  const n = Number(raw);
  return Number.isInteger(n) && n >= 1 ? n : 1;
}

export function PillIdentPage() {
  const [searchParams, setSearchParams] = useSearchParams();

  const shape = searchParams.get("shape") ?? "";
  const color = searchParams.get("color") ?? "";
  const line = searchParams.get("line") ?? "";
  const dosageForm = searchParams.get("dosage_form") ?? "";
  const printText = searchParams.get("print_text") ?? "";
  const activeOnly = searchParams.get("active_only") !== "0";
  const page = parsePage(searchParams.get("page"));

  const debouncedPrint = useDebounce(printText.trim(), 250);

  const metaQuery = useQuery({
    queryKey: queryKeys.metaFilters(),
    staleTime: 10 * 60_000,
    queryFn: async () =>
      unwrapApi(await apiClient.GET("/api/v1/meta/filters")).data,
  });

  const hasCondition = Boolean(
    shape || color || line || dosageForm || debouncedPrint,
  );

  const queryParams: PillIdentSearchQuery = {
    shape: shape || undefined,
    color: color || undefined,
    line: line || undefined,
    dosage_form: dosageForm || undefined,
    print_text: debouncedPrint || undefined,
    active_only: activeOnly,
    page,
    size: 20,
  };

  const identQuery = useQuery({
    queryKey: queryKeys.ident.search(queryParams),
    enabled: hasCondition,
    placeholderData: (prev) => prev,
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/ident/search", {
          params: { query: queryParams },
        }),
      ),
  });

  function update(updates: Record<string, string | null>, resetPage = true) {
    const next = new URLSearchParams(searchParams);
    for (const [k, v] of Object.entries(updates)) {
      if (v === null || v === "") {
        next.delete(k);
      } else {
        next.set(k, v);
      }
    }
    if (resetPage) {
      next.delete("page");
    }
    setSearchParams(next, { replace: true });
  }

  const shapes = metaQuery.data?.options.drug_shapes ?? [
    "원형",
    "타원형",
    "장방형",
    "반원형",
    "삼각형",
    "사각형",
    "마름모형",
    "오각형",
    "육각형",
    "팔각형",
    "기타",
  ];
  const colors = metaQuery.data?.options.colors ?? Object.keys(COLOR_SWATCH);
  const dosageForms = metaQuery.data?.options.dosage_forms ?? [];

  const items = identQuery.data?.data ?? [];
  const pagination = identQuery.data?.pagination;

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:px-6">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <span className="inline-flex items-center gap-1.5 text-xs font-bold text-brand-600">
            <Pill className="h-4 w-4" />
            낱알 외형 역검색
          </span>
          <h1 className="mt-1 text-2xl font-extrabold tracking-tight text-slate-900">
            약품 식별 검색
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            알약의 모양, 색상, 분할선, 표면에 새겨진 각인 문자로 의약품을 찾아보세요.
          </p>
        </div>

        <Button
          variant="ghost"
          size="sm"
          disabled={!hasCondition && activeOnly}
          onClick={() => setSearchParams({})}
        >
          <RotateCcw className="h-3.5 w-3.5" />
          조건 초기화
        </Button>
      </div>

      {/* 식별 조건 선택 카드 */}
      <Card className="space-y-5">
        {/* 각인 문자 + 제형 + 유통중 */}
        <div className="grid grid-cols-1 gap-3 md:grid-cols-12">
          <div className="md:col-span-6">
            <label className="mb-1.5 block text-xs font-bold text-slate-600">
              표시 각인 문자 (앞·뒷면)
            </label>
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <ImeInput
                type="search"
                value={printText}
                onValueChange={(value) =>
                  update({ print_text: value || null })
                }
                placeholder="예: TY, 500, LP, G10 등 알약 표면 문자 입력"
                className="h-10 w-full rounded-xl border border-slate-200 bg-surface-card pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-brand-500 focus:outline-none"
              />
            </div>
          </div>

          <div className="md:col-span-4">
            <label className="mb-1.5 block text-xs font-bold text-slate-600">
              제형
            </label>
            <select
              value={dosageForm}
              onChange={(e) => update({ dosage_form: e.target.value || null })}
              className="h-10 w-full rounded-xl border border-slate-200 bg-white px-3 text-sm font-medium text-slate-800 focus:border-brand-500 focus:outline-none"
            >
              <option value="">전체 제형</option>
              {dosageForms.map((f) => (
                <option key={f} value={f}>
                  {f}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-end md:col-span-2">
            <label className="flex h-10 w-full cursor-pointer items-center justify-center gap-2 rounded-xl border border-slate-200 bg-slate-50/70 px-3 text-xs font-semibold text-slate-700 hover:bg-slate-100">
              <input
                type="checkbox"
                checked={activeOnly}
                onChange={(e) =>
                  update({ active_only: e.target.checked ? null : "0" })
                }
                className="h-4 w-4 accent-brand-600"
              />
              유통 중만
            </label>
          </div>
        </div>

        {/* 모양 선택 */}
        <div>
          <p className="mb-2 text-xs font-bold text-slate-600">모양</p>
          <div className="flex flex-wrap gap-1.5">
            {shapes.map((s) => {
              const active = shape === s;
              return (
                <button
                  key={s}
                  type="button"
                  aria-pressed={active}
                  onClick={() => update({ shape: active ? null : s })}
                  className={cn(
                    "rounded-full border px-3 py-1.5 text-xs font-semibold transition",
                    active
                      ? "border-brand-600 bg-brand-600 text-white"
                      : "border-slate-200 bg-white text-slate-700 hover:border-brand-200 hover:bg-brand-50/60",
                  )}
                >
                  {s}
                </button>
              );
            })}
          </div>
        </div>

        {/* 색상 선택 */}
        <div>
          <p className="mb-2 text-xs font-bold text-slate-600">색상</p>
          <div className="flex flex-wrap gap-1.5">
            {colors.map((c) => {
              const active = color === c;
              return (
                <button
                  key={c}
                  type="button"
                  aria-pressed={active}
                  onClick={() => update({ color: active ? null : c })}
                  className={cn(
                    "inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-semibold transition",
                    active
                      ? "border-brand-600 bg-brand-50 text-brand-800 ring-1 ring-brand-500"
                      : "border-slate-200 bg-white text-slate-700 hover:border-slate-300 hover:bg-slate-50",
                  )}
                >
                  <span
                    aria-hidden="true"
                    className={cn(
                      "h-3 w-3 rounded-full border",
                      COLOR_SWATCH[c] ?? "bg-slate-200 border-slate-300",
                    )}
                  />
                  {c}
                </button>
              );
            })}
          </div>
        </div>

        {/* 분할선 선택 */}
        <div>
          <p className="mb-2 text-xs font-bold text-slate-600">분할선</p>
          <div className="flex flex-wrap gap-1.5">
            {LINE_OPTIONS.map((opt) => {
              const active = line === opt.value;
              return (
                <button
                  key={opt.label}
                  type="button"
                  aria-pressed={active}
                  onClick={() => update({ line: opt.value || null })}
                  className={cn(
                    "rounded-full border px-3.5 py-1.5 text-xs font-semibold transition",
                    active
                      ? "border-brand-600 bg-brand-600 text-white"
                      : "border-slate-200 bg-white text-slate-700 hover:border-brand-200 hover:bg-brand-50/60",
                  )}
                >
                  {opt.label}
                </button>
              );
            })}
          </div>
        </div>
      </Card>

      {/* 결과 영역 */}
      {!hasCondition ? (
        <EmptyState
          icon={<Pill className="h-6 w-6 text-brand-600" />}
          title="식별 조건을 1개 이상 선택하거나 각인 문자를 입력해 주세요"
          description="예: 모양 '원형' + 색상 '하양' + 분할선 '-' 조합으로 빠르게 좁힐 수 있습니다."
          action={
            <Button
              variant="secondary"
              size="sm"
              onClick={() =>
                update({ shape: "원형", color: "하양", line: "-" })
              }
            >
              예시: 원형 · 하양 · 분할선(-) 검색
            </Button>
          }
        />
      ) : identQuery.isError ? (
        <ErrorBanner
          error={identQuery.error}
          onRetry={() => void identQuery.refetch()}
        />
      ) : identQuery.isPending ? (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-28 rounded-2xl" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <EmptyState
          title="조건에 일치하는 낱알 식별 결과가 없습니다"
          description="색상이나 분할선 조건을 하나 줄이거나 각인 문자를 일부만 입력해 보세요."
        />
      ) : (
        <div className="space-y-4">
          <p className="text-xs font-semibold text-slate-500">
            식별 결과{" "}
            <strong className="text-brand-700">
              {formatNumber(pagination?.total)}
            </strong>
            건
          </p>

          <div
            className={cn(
              "grid grid-cols-1 gap-3 md:grid-cols-2 transition-opacity",
              identQuery.isFetching && "opacity-70",
            )}
          >
            {items.map((pill) => (
              <Link
                key={pill.item_seq}
                to={`/drugs/${pill.item_seq}`}
                className="group flex gap-3.5 rounded-2xl border border-line bg-white p-3.5 transition hover:border-brand-200 hover:shadow-[var(--shadow-card)]"
              >
                <DrugThumb
                  src={pill.item_image}
                  alt={pill.item_name}
                  size="md"
                />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-bold text-slate-900 group-hover:text-brand-700">
                    {pill.item_name}
                  </p>
                  <p className="mt-0.5 truncate text-xs text-slate-500">
                    {pill.entp_name ?? "-"}
                    {pill.class_name ? ` · ${pill.class_name}` : ""}
                  </p>

                  <div className="mt-2 flex flex-wrap items-center gap-1">
                    {pill.drug_shape && (
                      <Badge variant="slate">{pill.drug_shape}</Badge>
                    )}
                    {pill.color_front && (
                      <Badge variant="slate">
                        {pill.color_front}
                        {pill.color_back && pill.color_back !== pill.color_front
                          ? `/${pill.color_back}`
                          : ""}
                      </Badge>
                    )}
                    {(pill.print_front || pill.print_back) && (
                      <Badge variant="blue" className="font-mono">
                        각인 {pill.print_front ?? "-"} / {pill.print_back ?? "-"}
                      </Badge>
                    )}
                    {(pill.line_front || pill.line_back) && (
                      <Badge variant="sky">
                        분할선 {pill.line_front ?? "-"} / {pill.line_back ?? "-"}
                      </Badge>
                    )}
                  </div>

                  {pill.length_long && (
                    <p className="mt-1.5 font-mono text-[11px] text-slate-400">
                      크기 {pill.length_long} × {pill.length_short ?? "-"} ×{" "}
                      {pill.thickness ?? "-"} mm
                    </p>
                  )}
                </div>
              </Link>
            ))}
          </div>

          {pagination && pagination.total_pages > 1 && (
            <Pagination
              page={pagination.page}
              totalPages={pagination.total_pages}
              onChange={(p) => update({ page: String(p) }, false)}
            />
          )}
        </div>
      )}
    </div>
  );
}
