import { useQuery } from "@tanstack/react-query";
import { useEffect, useRef, type KeyboardEvent } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { ApiError, apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Skeleton } from "@/components/ui/Skeleton";
import { AlternativesSection } from "@/features/drug-detail/AlternativesSection";
import { DiseasesTab } from "@/features/drug-detail/DiseasesTab";
import {
  DrugDetailHero,
  type DetailSectionKey,
} from "@/features/drug-detail/DrugDetailHero";
import { DurTab } from "@/features/drug-detail/DurTab";
import { GuideIdentTab } from "@/features/drug-detail/GuideIdentTab";
import { IngredientsFdaTab } from "@/features/drug-detail/IngredientsFdaTab";
import { PermitTab } from "@/features/drug-detail/PermitTab";
import { ReimbursementDiseaseTab } from "@/features/drug-detail/ReimbursementDiseaseTab";
import { SpecialRecallTab } from "@/features/drug-detail/SpecialRecallTab";
import { usePageMeta } from "@/hooks/usePageMeta";
import { formatPrice } from "@/lib/format";
import { useRecentStore } from "@/stores/useRecentStore";

const VALID_DETAIL_TABS: ReadonlySet<DetailSectionKey> = new Set([
  "permit",
  "guide",
  "ingredients",
  "dur",
  "reimbursement",
  "diseases",
  "special",
]);

function parseTabParam(raw: string | null): DetailSectionKey {
  if (raw && VALID_DETAIL_TABS.has(raw as DetailSectionKey)) {
    return raw as DetailSectionKey;
  }
  return "permit";
}

export function DrugDetailPage() {
  const { itemSeq = "" } = useParams();
  const [searchParams, setSearchParams] = useSearchParams();
  const activeSection = parseTabParam(searchParams.get("tab"));
  const tabRefs = useRef<Array<HTMLButtonElement | null>>([]);
  const recordRecentDrug = useRecentStore((s) => s.recordDrug);

  function setActiveSection(next: DetailSectionKey) {
    setSearchParams(
      (prev) => {
        const updated = new URLSearchParams(prev);
        if (next === "permit") {
          updated.delete("tab");
        } else {
          updated.set("tab", next);
        }
        return updated;
      },
      { replace: false },
    );
  }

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

  const detailData = detailQuery.data;
  const pageTitle = detailData
    ? `${detailData.item_name} — 성분·약가·DUR·대체조제 | YAK`
    : itemSeq
      ? `품목코드 ${itemSeq} 의약품 정보 | YAK`
      : "의약품 상세 정보 | YAK";
  const pageDescription = detailData
    ? [
        detailData.entp_name,
        detailData.etc_otc_name,
        detailData.max_price && detailData.max_price > 0
          ? `${detailData.pay_type_label} ${formatPrice(detailData.max_price)}`
          : detailData.pay_type_label,
        detailData.hira_ingr_summary ??
          detailData.main_ingr_kor ??
          detailData.main_ingr_eng,
        detailData.edi_code ? `보험코드 ${detailData.edi_code}` : null,
      ]
        .filter(Boolean)
        .join(" · ")
    : undefined;

  usePageMeta({
    title: pageTitle,
    description: pageDescription,
    canonicalPath: itemSeq ? `/drugs/${itemSeq}` : "/drugs",
  });

  useEffect(() => {
    const d = detailQuery.data;
    if (!d) return;
    recordRecentDrug({
      item_seq: d.item_seq,
      item_name: d.item_name,
      entp_name: d.entp_name,
      etc_otc_name: d.etc_otc_name,
      pay_type_label: d.pay_type_label,
      edi_code: d.edi_code,
    });
  }, [detailQuery.data, recordRecentDrug]);

  if (detailQuery.isPending) {
    return (
      <div className="mx-auto max-w-6xl space-y-5 px-3 py-4 sm:px-6 sm:py-6">
        <Skeleton className="h-8 w-40 rounded-full" />
        <Skeleton className="h-64 w-full rounded-2xl" />
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <Skeleton className="h-24 rounded-2xl" />
          <Skeleton className="h-24 rounded-2xl" />
          <Skeleton className="h-24 rounded-2xl" />
        </div>
        <Skeleton className="h-14 w-full rounded-xl" />
        <Skeleton className="h-72 w-full rounded-2xl" />
      </div>
    );
  }

  if (detailQuery.isError) {
    const isNotFound =
      detailQuery.error instanceof ApiError && detailQuery.error.status === 404;

    return (
      <div className="mx-auto max-w-4xl px-3 py-10 sm:px-6 sm:py-12">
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
  const pkgCount =
    detail.tab_counts.barcode_count || detail.tab_counts.edi_count;
  const regAlertCount =
    detail.tab_counts.recall_count +
    detail.tab_counts.supply_shortage_count +
    detail.tab_counts.admin_disposition_count +
    detail.tab_counts.safety_letter_count;
  const specialBadge: string | number | undefined =
    regAlertCount > 0
      ? regAlertCount
      : detail.tab_counts.patent_count > 0
        ? `특허 ${detail.tab_counts.patent_count}`
        : undefined;

  const sections: ReadonlyArray<{
    key: DetailSectionKey;
    label: string;
    badge?: number | string;
    alert?: boolean;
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
      label: "DUR·금기",
      badge: durTotal || undefined,
      alert: durTotal > 0,
    },
    {
      key: "reimbursement",
      label: "급여·포장",
      badge: pkgCount || undefined,
    },
    {
      key: "diseases",
      label: "상병코드",
      badge: detail.tab_counts.disease_link_count || undefined,
    },
    {
      key: "special",
      label: "규제·특허·수급",
      badge: specialBadge,
      alert:
        detail.safety_brief.has_active_recall ||
        detail.safety_brief.has_recent_supply_shortage ||
        detail.safety_brief.has_active_admin_disposition,
    },
  ];

  function scrollToSection(section: DetailSectionKey) {
    setActiveSection(section);
    window.requestAnimationFrame(() => {
      document
        .getElementById("drug-detail-content")
        ?.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  }

  function scrollToAlternatives() {
    document
      .getElementById("drug-alternatives-section")
      ?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function handleTabKeyDown(
    event: KeyboardEvent<HTMLButtonElement>,
    currentIndex: number,
  ) {
    let nextIndex: number | undefined;
    if (event.key === "ArrowRight") {
      nextIndex = (currentIndex + 1) % sections.length;
    } else if (event.key === "ArrowLeft") {
      nextIndex = (currentIndex - 1 + sections.length) % sections.length;
    } else if (event.key === "Home") {
      nextIndex = 0;
    } else if (event.key === "End") {
      nextIndex = sections.length - 1;
    }

    if (nextIndex === undefined) return;
    event.preventDefault();
    setActiveSection(sections[nextIndex].key);
    tabRefs.current[nextIndex]?.focus();
  }

  return (
    <div className="mx-auto max-w-6xl px-3 py-4 sm:px-6 sm:py-6">
      <DrugDetailHero
        detail={detail}
        onNavigateToSection={scrollToSection}
        onNavigateToAlternatives={scrollToAlternatives}
      />

      <nav
        aria-label="의약품 상세 정보"
        className="sticky top-[6.75rem] md:top-16 z-30 -mx-3 mt-5 border-y border-line bg-surface/95 px-3 backdrop-blur sm:mx-0 sm:rounded-xl sm:border"
      >
        <div
          role="tablist"
          aria-label="상세 정보 탭"
          className="no-scrollbar flex gap-0.5 overflow-x-auto overflow-y-hidden"
        >
          {sections.map((section, index) => {
            const selected = activeSection === section.key;
            return (
              <button
                key={section.key}
                ref={(element) => {
                  tabRefs.current[index] = element;
                }}
                id={`drug-detail-tab-${section.key}`}
                type="button"
                role="tab"
                aria-selected={selected}
                aria-controls="drug-detail-content"
                tabIndex={selected ? 0 : -1}
                onClick={() => setActiveSection(section.key)}
                onKeyDown={(event) => handleTabKeyDown(event, index)}
                className={`relative inline-flex min-h-12 shrink-0 items-center gap-1.5 px-3 text-xs font-bold transition sm:min-h-13 sm:px-3.5 sm:text-sm ${
                  selected
                    ? "text-brand-700 after:absolute after:inset-x-2.5 after:bottom-0 after:h-0.5 after:rounded-full after:bg-brand-600 sm:after:inset-x-3.5"
                    : "text-slate-500 hover:text-slate-800"
                }`}
              >
                {section.label}
                {section.badge !== undefined && (
                  <span
                    className={`rounded-full px-1.5 py-0.5 text-[10px] font-extrabold leading-none ${
                      section.alert
                        ? "bg-rose-600 text-white"
                        : selected
                          ? "bg-brand-600 text-white"
                          : "bg-slate-200/80 text-slate-600"
                    }`}
                  >
                    {section.badge}
                  </span>
                )}
              </button>
            );
          })}
        </div>
      </nav>

      <div
        id="drug-detail-content"
        role="tabpanel"
        aria-labelledby={`drug-detail-tab-${activeSection}`}
        tabIndex={0}
        className="mt-6 scroll-mt-32 focus-visible:outline-none"
      >
        {activeSection === "permit" && (
          <PermitTab key={detail.item_seq} detail={detail} />
        )}
        {activeSection === "guide" && (
          <GuideIdentTab
            key={detail.item_seq}
            itemSeq={detail.item_seq}
            eguideVideoUrl={null}
          />
        )}
        {activeSection === "ingredients" && (
          <IngredientsFdaTab key={detail.item_seq} itemSeq={detail.item_seq} />
        )}
        {activeSection === "dur" && (
          <DurTab key={detail.item_seq} itemSeq={detail.item_seq} />
        )}
        {activeSection === "reimbursement" && (
          <ReimbursementDiseaseTab
            key={detail.item_seq}
            itemSeq={detail.item_seq}
          />
        )}
        {activeSection === "diseases" && (
          <DiseasesTab key={detail.item_seq} itemSeq={detail.item_seq} />
        )}
        {activeSection === "special" && (
          <SpecialRecallTab key={detail.item_seq} detail={detail} />
        )}
      </div>

      <AlternativesSection
        key={detail.item_seq}
        itemSeq={detail.item_seq}
        sourceItemName={detail.item_name}
        sourceEntpName={detail.entp_name}
        sourceEdiCode={detail.edi_code}
        ingrCode={detail.ingr_code}
        bundleCount={detail.tab_counts.bundle_count}
        sourcePayTypeLabel={detail.pay_type_label}
        sourceMaxPrice={detail.max_price}
        sourceSpec={detail.hira_spec}
        sourceUnit={detail.hira_unit}
      />
    </div>
  );
}
