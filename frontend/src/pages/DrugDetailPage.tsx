import { useQuery } from "@tanstack/react-query";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { ApiError, apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Skeleton } from "@/components/ui/Skeleton";
import { AlternativesSection } from "@/features/drug-detail/AlternativesSection";
import {
  DrugDetailHero,
  type DetailTabKey,
} from "@/features/drug-detail/DrugDetailHero";
import { DurTab } from "@/features/drug-detail/DurTab";
import { GuideIdentTab } from "@/features/drug-detail/GuideIdentTab";
import { IngredientsFdaTab } from "@/features/drug-detail/IngredientsFdaTab";
import { PermitTab } from "@/features/drug-detail/PermitTab";
import { ReimbursementDiseaseTab } from "@/features/drug-detail/ReimbursementDiseaseTab";
import { SpecialRecallTab } from "@/features/drug-detail/SpecialRecallTab";
import { cn } from "@/lib/cn";

const VALID_TABS: readonly DetailTabKey[] = [
  "permit",
  "guide",
  "ingredients",
  "dur",
  "reimbursement",
  "special",
];

function parseTab(raw: string | null): DetailTabKey {
  if (raw && (VALID_TABS as readonly string[]).includes(raw)) {
    return raw as DetailTabKey;
  }
  return "permit";
}

export function DrugDetailPage() {
  const { itemSeq = "" } = useParams();
  const [searchParams, setSearchParams] = useSearchParams();
  const activeTab = parseTab(searchParams.get("tab"));

  const detailQuery = useQuery({
    queryKey: queryKeys.drugs.detail(itemSeq),
    enabled: Boolean(itemSeq),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}", {
          params: { path: { item_seq: itemSeq } },
        }),
      ).data,
  });

  function selectTab(nextTab: DetailTabKey) {
    const next = new URLSearchParams(searchParams);
    if (nextTab === "permit") {
      next.delete("tab");
    } else {
      next.set("tab", nextTab);
    }
    setSearchParams(next, { replace: true });
  }

  if (detailQuery.isPending) {
    return (
      <div className="mx-auto max-w-6xl space-y-5 px-4 py-6 sm:px-6">
        <Skeleton className="h-8 w-40 rounded-full" />
        <Skeleton className="h-64 w-full rounded-2xl" />
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <Skeleton className="h-24 rounded-2xl" />
          <Skeleton className="h-24 rounded-2xl" />
          <Skeleton className="h-24 rounded-2xl" />
        </div>
        <Skeleton className="h-12 w-full rounded-xl" />
        <Skeleton className="h-72 w-full rounded-2xl" />
      </div>
    );
  }

  if (detailQuery.isError) {
    const isNotFound =
      detailQuery.error instanceof ApiError && detailQuery.error.status === 404;

    return (
      <div className="mx-auto max-w-4xl px-4 py-12 sm:px-6">
        {isNotFound ? (
          <EmptyState
            title={`품목기준코드 '${itemSeq}' 의약품을 찾을 수 없습니다`}
            description="품목기준코드가 올바른지 확인하거나 통합 검색에서 제품명·성분명으로 다시 조회해 주세요."
            action={
              <Link to="/drugs">
                <Button variant="primary" size="sm">
                  의약품 통합 검색으로 이동
                </Button>
              </Link>
            }
          />
        ) : (
          <ErrorBanner
            error={detailQuery.error}
            onRetry={() => void detailQuery.refetch()}
          />
        )}
      </div>
    );
  }

  const detail = detailQuery.data;
  const durTotal =
    detail.tab_counts.dur_rule_count + detail.tab_counts.dur_combo_count;

  const tabs: ReadonlyArray<{
    key: DetailTabKey;
    label: string;
    badge?: number;
  }> = [
    { key: "permit", label: "허가사항" },
    { key: "guide", label: "복약·식별" },
    {
      key: "ingredients",
      label: "성분·FDA",
      badge: detail.tab_counts.monograph_count || undefined,
    },
    {
      key: "dur",
      label: "DUR정보(금기)",
      badge: durTotal || undefined,
    },
    {
      key: "reimbursement",
      label: "급여·포장·상병",
      badge: detail.tab_counts.disease_link_count || undefined,
    },
    {
      key: "special",
      label: "특수의약품·회수",
      badge: detail.tab_counts.recall_count || undefined,
    },
  ];

  return (
    <div className="mx-auto max-w-6xl px-4 py-6 sm:px-6">
      <DrugDetailHero detail={detail} onSelectTab={selectTab} />

      {/* 리뉴얼 드러그인포 6개 세그먼트 탭 바 */}
      <section className="mt-8">
        <div
          role="tablist"
          aria-label="의약품 상세 정보 탭"
          className="grid grid-cols-2 gap-1 rounded-2xl bg-slate-200/70 p-1.5 sm:grid-cols-3 lg:grid-cols-6"
        >
          {tabs.map((tab) => {
            const active = activeTab === tab.key;
            return (
              <button
                key={tab.key}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => selectTab(tab.key)}
                className={cn(
                  "flex items-center justify-center gap-1.5 rounded-xl px-3 py-2.5 text-xs font-bold transition sm:text-sm",
                  active
                    ? "bg-white text-brand-700 shadow-xs"
                    : "text-slate-600 hover:bg-white/60 hover:text-slate-900",
                )}
              >
                <span className="truncate">{tab.label}</span>
                {tab.badge !== undefined && (
                  <span
                    className={cn(
                      "rounded-full px-1.5 py-0.5 text-[10px] font-bold leading-none",
                      active
                        ? "bg-brand-50 text-brand-700"
                        : "bg-slate-300/70 text-slate-600",
                    )}
                  >
                    {tab.badge}
                  </span>
                )}
              </button>
            );
          })}
        </div>

        <div className="mt-5">
          {activeTab === "permit" && (
            <PermitTab key={detail.item_seq} detail={detail} />
          )}
          {activeTab === "guide" && <GuideIdentTab key={detail.item_seq} itemSeq={detail.item_seq} />}
          {activeTab === "ingredients" && (
            <IngredientsFdaTab key={detail.item_seq} itemSeq={detail.item_seq} />
          )}
          {activeTab === "dur" && <DurTab key={detail.item_seq} itemSeq={detail.item_seq} />}
          {activeTab === "reimbursement" && (
            <ReimbursementDiseaseTab key={detail.item_seq} itemSeq={detail.item_seq} />
          )}
          {activeTab === "special" && (
            <SpecialRecallTab key={detail.item_seq} detail={detail} />
          )}
        </div>
      </section>

      {/* 하단 고정 대체가능 의약품 (동일성분 / 동일약효 2탭) */}
      <AlternativesSection key={detail.item_seq} itemSeq={detail.item_seq} />
    </div>
  );
}
