import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import {
  AlertOctagon,
  Check,
  Copy,
  Factory,
  GitCompareArrows,
  Megaphone,
  RotateCcw,
  ShieldAlert,
  Trash2,
  X,
} from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { DrugThumb } from "@/components/ui/DrugThumb";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Skeleton } from "@/components/ui/Skeleton";
import { CsvExportButton } from "@/features/common/CsvExportButton";
import { DispenseSignalBadges } from "@/features/common/DispenseSignalBadges";
import { UnifiedDrugSearchBar } from "@/features/common/UnifiedDrugSearchBar";
import { WatchlistQuickPicker } from "@/features/common/WatchlistQuickPicker";
import { toCompanyPath } from "@/lib/company";
import { downloadCsv } from "@/lib/csv";
import { formatDate, formatPrice } from "@/lib/format";
import {
  MAX_COMPARE_ITEMS,
  useTrayStore,
  type BatchAddResult,
  type TrayDrugItem,
} from "@/stores/useTrayStore";

function parseItemsParam(raw: string | null): string[] {
  if (!raw) {
    return [];
  }
  const seen = new Set<string>();
  const out: string[] = [];
  for (const token of raw.split(",")) {
    const clean = token.trim();
    if (clean && !seen.has(clean)) {
      seen.add(clean);
      out.push(clean);
    }
  }
  return out.slice(0, MAX_COMPARE_ITEMS);
}

export function ComparePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [copied, setCopied] = useState(false);
  const [csvNotice, setCsvNotice] = useState<string | null>(null);
  const [scannerResetKey, setScannerResetKey] = useState(0);
  const [undoSnapshot, setUndoSnapshot] = useState<TrayDrugItem[] | null>(null);

  function resetScanner() {
    setScannerResetKey((k) => k + 1);
  }

  const compareItems = useTrayStore((s) => s.compareItems);
  const toggleCompare = useTrayStore((s) => s.toggleCompare);
  const addManyCompare = useTrayStore((s) => s.addManyCompare);
  const replaceCompare = useTrayStore((s) => s.replaceCompare);
  const removeCompare = useTrayStore((s) => s.removeCompare);
  const clearCompare = useTrayStore((s) => s.clearCompare);

  const urlSeqs = parseItemsParam(searchParams.get("items"));
  const usingUrlSnapshot = urlSeqs.length > 0;
  const activeSeqs = usingUrlSnapshot
    ? urlSeqs
    : compareItems.map((i) => i.item_seq);

  const selectedSet = new Set(activeSeqs);

  const compareQuery = useQuery({
    queryKey: queryKeys.drugs.compare(activeSeqs),
    enabled: activeSeqs.length >= 2,
    queryFn: async () =>
      unwrapApi(
        await apiClient.POST("/api/v1/drugs/compare", {
          body: { item_seqs: activeSeqs },
        }),
      ).data,
  });

  const singleUrlSeq =
    usingUrlSnapshot && activeSeqs.length === 1 ? activeSeqs[0] : "";
  const singleUrlDrugQuery = useQuery({
    queryKey: queryKeys.drugs.detail(singleUrlSeq),
    enabled: Boolean(singleUrlSeq),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}", {
          params: { path: { item_seq: singleUrlSeq } },
        }),
      ).data,
  });

  function copyShareLink() {
    if (activeSeqs.length < 2) {
      return;
    }
    const url = `${window.location.origin}/compare?items=${encodeURIComponent(activeSeqs.join(","))}`;
    void navigator.clipboard.writeText(url).then(() => {
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    });
  }

  function handleToggleCompareDrug(drug: TrayDrugItem) {
    setUndoSnapshot(null);
    if (usingUrlSnapshot) {
      if (selectedSet.has(drug.item_seq)) {
        const remain = activeSeqs.filter((s) => s !== drug.item_seq);
        setSearchParams(remain.length > 0 ? { items: remain.join(",") } : {});
      } else if (activeSeqs.length < MAX_COMPARE_ITEMS) {
        setSearchParams({
          items: [...activeSeqs, drug.item_seq].join(","),
        });
      }
      return;
    }
    toggleCompare(drug);
  }

  function handleAddCompareBatch(incoming: TrayDrugItem[]): BatchAddResult {
    setUndoSnapshot(null);
    if (usingUrlSnapshot) {
      const seen = new Set(activeSeqs);
      const nextSeqs = [...activeSeqs];
      let added = 0;
      let skippedDuplicate = 0;
      let skippedLimit = 0;
      for (const d of incoming) {
        if (seen.has(d.item_seq)) {
          skippedDuplicate += 1;
          continue;
        }
        if (nextSeqs.length >= MAX_COMPARE_ITEMS) {
          skippedLimit += 1;
          continue;
        }
        seen.add(d.item_seq);
        nextSeqs.push(d.item_seq);
        added += 1;
      }
      if (added > 0) {
        setSearchParams({ items: nextSeqs.join(",") });
      }
      return { added, skippedDuplicate, skippedLimit };
    }
    return addManyCompare(incoming);
  }

  const items = compareQuery.data?.items ?? [];
  const validPrices = items
    .map((d) => d.max_price)
    .filter((p): p is number => typeof p === "number" && p > 0);
  const minPrice = validPrices.length > 0 ? Math.min(...validPrices) : null;

  // 비교 품목 간 동일 제조소 묶음(쌍둥이약) 클러스터 자동 감지
  const bundleClusterFreq = new Map<string, number>();
  for (const d of items) {
    if (d.bundle_trust_seq) {
      bundleClusterFreq.set(
        d.bundle_trust_seq,
        (bundleClusterFreq.get(d.bundle_trust_seq) ?? 0) + 1,
      );
    }
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:px-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <span className="inline-flex items-center gap-1.5 text-xs font-bold text-brand-600">
            <GitCompareArrows className="h-4 w-4" />
            다중 품목 매트릭스
          </span>
          <h1 className="mt-1 text-2xl font-extrabold tracking-tight text-slate-900">
            의약품 비교
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            최대 {MAX_COMPARE_ITEMS}개 의약품의 주성분, 상한가, 위수탁 제조소(묶음),
            등재특허·재평가, DUR·안전성 서한을 한눈에 비교합니다.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {activeSeqs.length >= 2 && (
            <Link
              to={`/dur?items=${encodeURIComponent(activeSeqs.join(","))}`}
            >
              <Button variant="secondary" size="sm">
                <ShieldAlert className="h-3.5 w-3.5 text-amber-600" />
                이 품목들 DUR 점검
              </Button>
            </Link>
          )}
          {activeSeqs.length >= 2 && (
            <Button variant="secondary" size="sm" onClick={copyShareLink}>
              {copied ? (
                <>
                  <Check className="h-3.5 w-3.5 text-emerald-600" />
                  링크 복사됨
                </>
              ) : (
                <>
                  <Copy className="h-3.5 w-3.5" />
                  비교 링크 공유
                </>
              )}
            </Button>
          )}
          {items.length >= 2 && (
            <CsvExportButton
              totalCount={items.length}
              maxRows={items.length}
              onExport={() => {
                downloadCsv(
                  "yak_compare",
                  [
                    { header: "품목기준코드", value: (d) => d.item_seq, asCode: true },
                    { header: "제품명", value: (d) => d.item_name },
                    { header: "업체명", value: (d) => d.entp_name },
                    { header: "전문/일반", value: (d) => d.etc_otc_name },
                    { header: "허가상태", value: (d) => (d.is_active_permit ? "정상" : "취하·취소") },
                    { header: "주성분", value: (d) => d.main_ingr_summary },
                    { header: "보험코드(EDI)", value: (d) => d.edi_code, asCode: true },
                    { header: "급여구분", value: (d) => d.pay_type_label },
                    { header: "상한가(원)", value: (d) => d.max_price },
                    { header: "제형", value: (d) => d.form_name },
                    { header: "반알분할", value: (d) => d.dispense_signal.split_label },
                    { header: "산제분쇄", value: (d) => d.dispense_signal.crush_label },
                    { header: "생동성", value: (d) => d.special_flags.is_bioeq },
                    { header: "대조약", value: (d) => d.special_flags.is_comp_drug },
                    { header: "묶음제조소", value: (d) => d.bundle_manuf_name },
                    { header: "주의첨가제", value: (d) => (d.caution_additive_labels ?? []).join(" · ") },
                    { header: "DUR규칙건수", value: (d) => d.safety_brief.dur_rule_count },
                    { header: "병용금기건수", value: (d) => d.safety_brief.dur_combo_count },
                    { header: "활성회수", value: (d) => d.safety_brief.has_active_recall },
                    { header: "특허건수", value: (d) => d.patent_count },
                  ],
                  items,
                );
                return items.length;
              }}
              onNotice={(msg) => {
                setCsvNotice(msg);
                window.setTimeout(() => setCsvNotice(null), 3000);
              }}
            />
          )}
        </div>
      </div>

      {csvNotice && (
        <p className="rounded-xl bg-emerald-50 px-3.5 py-2 text-xs font-medium text-emerald-800">
          {csvNotice}
        </p>
      )}

      {/* 추가 피커 */}
      <Card>
        {usingUrlSnapshot && (
          <div className="mb-3.5 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-brand-200/80 bg-brand-50/65 px-3.5 py-2.5 text-xs text-brand-900">
            <span>
              링크·대체약에서 선택한{" "}
              <strong>{activeSeqs.length}개 품목</strong>을 비교 중입니다.
              {compareItems.length > 0
                ? ` (기존 내 비교함 ${compareItems.length}개 별도 보관 중)`
                : ""}
            </span>
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={() => {
                  const resolvedForTray: TrayDrugItem[] =
                    items.length > 0
                      ? items.map((d) => ({
                          item_seq: d.item_seq,
                          item_name: d.item_name,
                          entp_name: d.entp_name,
                          etc_otc_name: d.etc_otc_name,
                          item_image: d.item_image,
                        }))
                      : activeSeqs.length === 1 && singleUrlDrugQuery.data
                        ? [
                            {
                              item_seq: singleUrlDrugQuery.data.item_seq,
                              item_name: singleUrlDrugQuery.data.item_name,
                              entp_name: singleUrlDrugQuery.data.entp_name,
                              etc_otc_name: singleUrlDrugQuery.data.etc_otc_name,
                              item_image: singleUrlDrugQuery.data.item_image,
                            },
                          ]
                        : activeSeqs.map((seq) => ({
                            item_seq: seq,
                            item_name: seq,
                          }));
                  replaceCompare(resolvedForTray);
                  setSearchParams({});
                  resetScanner();
                }}
                className="rounded-lg bg-brand-600 px-2.5 py-1 font-bold text-white transition hover:bg-brand-700"
              >
                내 비교함에 반영
              </button>
              {compareItems.length > 0 && (
                <button
                  type="button"
                  onClick={() => {
                    setSearchParams({});
                    resetScanner();
                  }}
                  className="font-semibold text-brand-700 hover:underline"
                >
                  기존 비교함 보기
                </button>
              )}
            </div>
          </div>
        )}
        <UnifiedDrugSearchBar
          key={scannerResetKey}
          selectedSeqs={selectedSet}
          maxItems={MAX_COMPARE_ITEMS}
          context="compare"
          onAddSingle={handleToggleCompareDrug}
          onAddBatch={handleAddCompareBatch}
        />

        <WatchlistQuickPicker
          selectedSeqs={selectedSet}
          maxItems={MAX_COMPARE_ITEMS}
          context="compare"
          onToggleDrug={handleToggleCompareDrug}
          onAddBatch={handleAddCompareBatch}
        />

        {activeSeqs.length > 0 && (
          <div className="mt-4 border-t border-slate-100 pt-3.5">
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-bold text-slate-600">
                비교 대상 의약품{" "}
                <span className="text-brand-600">
                  ({activeSeqs.length}/{MAX_COMPARE_ITEMS})
                </span>
              </span>
              <button
                type="button"
                onClick={() => {
                  resetScanner();
                  if (usingUrlSnapshot && compareItems.length > 0) {
                    setSearchParams({});
                    return;
                  }
                  if (!usingUrlSnapshot && compareItems.length > 0) {
                    setUndoSnapshot(compareItems);
                  } else if (usingUrlSnapshot && items.length > 0) {
                    setUndoSnapshot(
                      items.map((d) => ({
                        item_seq: d.item_seq,
                        item_name: d.item_name,
                        entp_name: d.entp_name,
                        etc_otc_name: d.etc_otc_name,
                        item_image: d.item_image,
                      })),
                    );
                  }
                  clearCompare();
                  if (searchParams.has("items")) {
                    setSearchParams({});
                  }
                }}
                title={
                  usingUrlSnapshot && compareItems.length > 0
                    ? "공유 보기 닫기"
                    : "선택 품목 전체 비우기"
                }
                aria-label="선택 품목 전체 비우기"
                className="inline-flex h-7 w-7 items-center justify-center rounded-lg text-slate-400 transition hover:bg-rose-50 hover:text-rose-600"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>

            <div className="mt-2 flex flex-wrap gap-2">
              {(usingUrlSnapshot
                ? items.length > 0
                  ? items
                  : activeSeqs.length === 1 && singleUrlDrugQuery.data
                    ? [singleUrlDrugQuery.data]
                    : activeSeqs.map((seq) => ({ item_seq: seq, item_name: seq }))
                : compareItems
              ).map((d) => (
                <span
                  key={d.item_seq}
                  className="inline-flex items-center gap-1.5 rounded-full border border-brand-200 bg-brand-50/70 px-3 py-1.5 text-xs font-semibold text-brand-900"
                >
                  <Link to={`/drugs/${d.item_seq}`} className="hover:underline">
                    {d.item_name}
                  </Link>
                  <button
                    type="button"
                    aria-label={`${d.item_name} 제거`}
                    onClick={() => {
                      if (usingUrlSnapshot) {
                        const remain = activeSeqs.filter((s) => s !== d.item_seq);
                        if (remain.length === 0) {
                          resetScanner();
                        }
                        setSearchParams(
                          remain.length > 0 ? { items: remain.join(",") } : {},
                        );
                      } else {
                        if (compareItems.length <= 1) {
                          resetScanner();
                        }
                        removeCompare(d.item_seq);
                      }
                    }}
                    className="rounded-full p-0.5 text-brand-600 hover:bg-brand-100"
                  >
                    <X className="h-3 w-3" />
                  </button>
                </span>
              ))}
            </div>
          </div>
        )}

        {activeSeqs.length === 0 && undoSnapshot && undoSnapshot.length > 0 && (
          <div className="mt-3.5 flex items-center justify-between gap-2 rounded-xl bg-slate-50 px-3.5 py-2 text-xs text-slate-600">
            <span>
              선택했던 <strong>{undoSnapshot.length}개 품목</strong>을 비웠습니다.
            </span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => {
                  replaceCompare(undoSnapshot);
                  setUndoSnapshot(null);
                }}
                className="inline-flex items-center gap-1 font-bold text-brand-600 hover:underline"
              >
                <RotateCcw className="h-3 w-3" />
                되돌리기
              </button>
              <button
                type="button"
                onClick={() => setUndoSnapshot(null)}
                aria-label="되돌리기 안내 닫기"
                className="rounded p-0.5 text-slate-400 hover:text-slate-600"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        )}
      </Card>

      {/* 비교 매트릭스 */}
      {activeSeqs.length < 2 ? (
        <EmptyState
          icon={<GitCompareArrows className="h-6 w-6 text-brand-600" />}
          title="비교할 의약품을 2개 이상 담아 주세요"
          description="동일성분 제네릭과 오리지널 대조약의 약가·위수탁 제조소·특허·DUR 경고를 한눈에 비교할 수 있습니다."
          action={
            <Link to="/drugs">
              <Button variant="primary" size="sm">
                의약품 검색하러 가기
              </Button>
            </Link>
          }
        />
      ) : compareQuery.isError ? (
        <ErrorBanner
          error={compareQuery.error}
          onRetry={() => void compareQuery.refetch()}
        />
      ) : compareQuery.isPending ? (
        <Skeleton className="h-96 w-full rounded-2xl" />
      ) : (
        <Card padded={false} className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[680px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-line bg-slate-50/80">
                  <th className="sticky left-0 z-10 w-36 bg-slate-50 px-4 py-4 font-bold text-slate-500">
                    비교 항목
                  </th>
                  {items.map((drug) => (
                    <th key={drug.item_seq} className="min-w-48 px-4 py-4 align-top">
                      <div className="flex flex-col gap-2">
                        <Link to={`/drugs/${drug.item_seq}`}>
                          <DrugThumb
                            src={drug.item_image}
                            alt={drug.item_name}
                            size="sm"
                          />
                        </Link>
                        <Link
                          to={`/drugs/${drug.item_seq}`}
                          className="text-sm font-extrabold text-slate-900 hover:text-brand-700 hover:underline"
                        >
                          {drug.item_name}
                        </Link>
                        {drug.entp_name ? (
                          <Link
                            to={toCompanyPath(drug.entp_name)}
                            className="text-[11px] font-medium text-slate-500 transition hover:text-brand-600 hover:underline"
                          >
                            {drug.entp_name}
                          </Link>
                        ) : (
                          <span className="text-[11px] font-medium text-slate-500">
                            -
                          </span>
                        )}
                      </div>
                    </th>
                  ))}
                </tr>
              </thead>

              <tbody className="divide-y divide-slate-100 bg-white">
                <tr>
                  <th className="sticky left-0 z-10 bg-slate-50 px-4 py-3 font-semibold text-slate-500">
                    구분 · 허가/유통
                  </th>
                  {items.map((d) => (
                    <td key={d.item_seq} className="px-4 py-3">
                      <div className="flex flex-wrap gap-1">
                        {d.etc_otc_name && (
                          <Badge
                            variant={
                              d.etc_otc_name === "전문의약품" ? "blue" : "sky"
                            }
                          >
                            {d.etc_otc_name}
                          </Badge>
                        )}
                        <Badge variant={d.is_active_permit ? "emerald" : "rose"}>
                          {d.is_active_permit ? "유통 중" : "유통 중지"}
                        </Badge>
                      </div>
                      {d.permit_date && (
                        <p className="mt-1 font-mono text-[11px] text-slate-400">
                          허가일 {formatDate(d.permit_date)}
                        </p>
                      )}
                    </td>
                  ))}
                </tr>

                <tr>
                  <th className="sticky left-0 z-10 bg-slate-50 px-4 py-3 font-semibold text-slate-500">
                    급여 · 상한가
                  </th>
                  {items.map((d) => {
                    const isCheapest =
                      minPrice !== null &&
                      validPrices.length > 1 &&
                      d.max_price === minPrice;
                    return (
                      <td key={d.item_seq} className="px-4 py-3">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <Badge
                            variant={
                              d.pay_type_label === "급여" ? "emerald" : "slate"
                            }
                          >
                            {d.pay_type_label}
                          </Badge>
                          <span className="text-sm font-extrabold text-slate-900">
                            {formatPrice(d.max_price)}
                          </span>
                          {isCheapest && <Badge variant="emerald">최저가</Badge>}
                        </div>
                        {d.edi_code && (
                          <p className="mt-1 font-mono text-[11px] text-slate-400">
                            EDI {d.edi_code}
                            {d.hira_spec
                              ? ` · ${d.hira_spec}${d.hira_unit ?? ""}`
                              : ""}
                          </p>
                        )}
                      </td>
                    );
                  })}
                </tr>

                <tr>
                  <th className="sticky left-0 z-10 bg-slate-50 px-4 py-3 font-semibold text-slate-500">
                    주성분
                  </th>
                  {items.map((d) => (
                    <td
                      key={d.item_seq}
                      className="px-4 py-3 leading-relaxed text-slate-800"
                    >
                      <p className="font-semibold">
                        {d.main_ingr_summary ?? d.main_ingr_kor ?? "-"}
                      </p>
                      {d.main_ingr_eng && (
                        <p className="mt-0.5 text-[11px] text-slate-400">
                          {d.main_ingr_eng}
                        </p>
                      )}
                    </td>
                  ))}
                </tr>

                <tr>
                  <th className="sticky left-0 z-10 bg-slate-50 px-4 py-3 font-semibold text-slate-500">
                    제형 · 투여경로 · ATC
                  </th>
                  {items.map((d) => (
                    <td key={d.item_seq} className="px-4 py-3 text-slate-700">
                      <p>{[d.form_name, d.route].filter(Boolean).join(" · ") || "-"}</p>
                      {d.atc_code && (
                        <p className="mt-1 font-mono text-[11px] text-brand-700">
                          {d.atc_code}
                          {d.atc_name ? ` (${d.atc_name})` : ""}
                        </p>
                      )}
                    </td>
                  ))}
                </tr>

                <tr>
                  <th className="sticky left-0 z-10 bg-slate-50 px-4 py-3 font-semibold text-slate-500">
                    산제(분쇄) · 분할선
                  </th>
                  {items.map((d) => (
                    <td key={d.item_seq} className="px-4 py-3">
                      <DispenseSignalBadges
                        signal={d.dispense_signal}
                        mode="matrix"
                      />
                    </td>
                  ))}
                </tr>

                <tr>
                  <th className="sticky left-0 z-10 bg-slate-50 px-4 py-3 font-semibold text-slate-500">
                    주의 첨가제
                  </th>
                  {items.map((d) => {
                    const labels = d.caution_additive_labels ?? [];
                    return (
                      <td key={d.item_seq} className="px-4 py-3">
                        {labels.length > 0 ? (
                          <div className="flex flex-wrap gap-1">
                            {labels.map((lbl) => (
                              <Badge key={lbl} variant="amber">
                                {lbl}
                              </Badge>
                            ))}
                          </div>
                        ) : d.has_additive_data ? (
                          <span className="text-emerald-700">
                            주요 주의 첨가제 미감지
                          </span>
                        ) : (
                          <span className="text-slate-400">
                            원문 첨가제 미등재
                          </span>
                        )}
                      </td>
                    );
                  })}
                </tr>

                <tr>
                  <th className="sticky left-0 z-10 bg-slate-50 px-4 py-3 font-semibold text-slate-500">
                    위수탁 묶음 · 제조원
                  </th>
                  {items.map((d) => {
                    const isSharedBundle = Boolean(
                      d.bundle_trust_seq &&
                        (bundleClusterFreq.get(d.bundle_trust_seq) ?? 0) >= 2,
                    );
                    const manufLabel =
                      d.bundle_manuf_name ?? d.consign_manufacturer;
                    const peerCount = d.bundle_count ?? 0;

                    return (
                      <td key={d.item_seq} className="px-4 py-3">
                        <div className="space-y-1.5">
                          <div className="flex flex-wrap gap-1">
                            {isSharedBundle && (
                              <Badge variant="blue">
                                <Factory className="h-3 w-3" />
                                비교 품목 간 동일제조
                              </Badge>
                            )}
                            {d.bundle_role === "TRUST" && (
                              <Badge variant="violet">수탁(제조원 대표)</Badge>
                            )}
                            {d.bundle_role === "CONSIGN" && (
                              <Badge variant="slate">위탁 품목</Badge>
                            )}
                            {peerCount > 0 && (
                              <Badge variant="blue">묶음 {peerCount}품목</Badge>
                            )}
                          </div>
                          {manufLabel ? (
                            <p className="text-[11px] leading-snug text-slate-600">
                              제조소: <strong className="text-slate-800">{manufLabel}</strong>
                            </p>
                          ) : (
                            peerCount === 0 && (
                              <span className="text-slate-400">
                                단독 허가 / 묶음 없음
                              </span>
                            )
                          )}
                        </div>
                      </td>
                    );
                  })}
                </tr>

                <tr>
                  <th className="sticky left-0 z-10 bg-slate-50 px-4 py-3 font-semibold text-slate-500">
                    생동성 · 특수지정
                  </th>
                  {items.map((d) => (
                    <td key={d.item_seq} className="px-4 py-3">
                      <div className="flex flex-wrap gap-1">
                        {d.special_flags.is_comp_drug && (
                          <Badge variant="violet">대조약</Badge>
                        )}
                        {d.special_flags.is_bioeq && (
                          <Badge variant="emerald">생동성 인정</Badge>
                        )}
                        {d.special_flags.is_safety_otc && (
                          <Badge variant="emerald">편의점 안전상비</Badge>
                        )}
                        {d.special_flags.is_new_drug && (
                          <Badge variant="violet">신약</Badge>
                        )}
                        {d.special_flags.is_imported && (
                          <Badge variant="sky">수입</Badge>
                        )}
                        {d.special_flags.is_rare_drug && (
                          <Badge variant="amber">희귀</Badge>
                        )}
                        {d.special_flags.is_narcotic && (
                          <Badge variant="rose">마약류</Badge>
                        )}
                        {d.special_flags.subst_possible_type && (
                          <Badge variant="blue">
                            {d.special_flags.subst_possible_type}
                          </Badge>
                        )}
                        {d.special_flags.low_price_ess_type && (
                          <Badge variant="blue">
                            {d.special_flags.low_price_ess_type}
                          </Badge>
                        )}
                        {!d.special_flags.is_comp_drug &&
                          !d.special_flags.is_bioeq &&
                          !d.special_flags.is_safety_otc &&
                          !d.special_flags.is_new_drug &&
                          !d.special_flags.is_imported &&
                          !d.special_flags.is_rare_drug &&
                          !d.special_flags.is_narcotic &&
                          !d.special_flags.subst_possible_type &&
                          !d.special_flags.low_price_ess_type && (
                            <span className="text-slate-400">특이 지정 없음</span>
                          )}
                      </div>
                    </td>
                  ))}
                </tr>

                <tr>
                  <th className="sticky left-0 z-10 bg-slate-50 px-4 py-3 font-semibold text-slate-500">
                    등재특허 · 재평가
                  </th>
                  {items.map((d) => {
                    const patentCnt = d.patent_count ?? 0;
                    const activePatentCnt = d.active_patent_count ?? 0;
                    const revalCnt = d.reval_count ?? 0;
                    const hasProtect = Boolean(
                      d.special_flags.data_protect_end_date ||
                        d.special_flags.reexam_target,
                    );

                    return (
                      <td key={d.item_seq} className="px-4 py-3">
                        {patentCnt === 0 && revalCnt === 0 && !hasProtect ? (
                          <span className="text-slate-400">해당 없음</span>
                        ) : (
                          <div className="space-y-1">
                            <div className="flex flex-wrap gap-1">
                              {patentCnt > 0 && (
                                <Badge
                                  variant={
                                    activePatentCnt > 0 ? "violet" : "slate"
                                  }
                                >
                                  특허 {patentCnt}건
                                  {activePatentCnt > 0
                                    ? ` (존속 ${activePatentCnt})`
                                    : ""}
                                </Badge>
                              )}
                              {revalCnt > 0 && (
                                <Badge variant="slate">재평가 {revalCnt}건</Badge>
                              )}
                              {d.special_flags.reexam_target && (
                                <Badge variant="amber">재심사 대상</Badge>
                              )}
                            </div>
                            {d.latest_patent_end_date && (
                              <p className="font-mono text-[11px] text-slate-500">
                                최장 만료 {formatDate(d.latest_patent_end_date)}
                              </p>
                            )}
                            {d.special_flags.data_protect_end_date && (
                              <p className="font-mono text-[11px] text-amber-700">
                                자료보호 ~{" "}
                                {formatDate(
                                  d.special_flags.data_protect_end_date,
                                )}
                              </p>
                            )}
                          </div>
                        )}
                      </td>
                    );
                  })}
                </tr>

                <tr>
                  <th className="sticky left-0 z-10 bg-slate-50 px-4 py-3 font-semibold text-slate-500">
                    DUR · 안전성 요약
                  </th>
                  {items.map((d) => {
                    const durTypes = d.safety_brief.dur_type_names ?? [];
                    const sLetterCnt =
                      d.safety_letter_count ??
                      d.safety_brief.safety_letter_count ??
                      0;
                    return (
                      <td key={d.item_seq} className="px-4 py-3">
                        <div className="space-y-1.5">
                          <div className="flex flex-wrap gap-1">
                            {d.safety_brief.has_active_recall && (
                              <Badge variant="rose">
                                <AlertOctagon className="h-3 w-3" />
                                활성 회수
                              </Badge>
                            )}
                            {sLetterCnt > 0 && (
                              <Badge variant="amber">
                                <Megaphone className="h-3 w-3" />
                                안전성 서한 {sLetterCnt}건
                              </Badge>
                            )}
                          </div>
                          <p className="font-semibold text-slate-800">
                            DUR 규칙 {d.safety_brief.dur_rule_count}건 · 병용금기{" "}
                            {d.safety_brief.dur_combo_count}건
                          </p>
                          {durTypes.length > 0 && (
                            <p className="text-[11px] text-amber-800">
                              {durTypes.join(" · ")}
                            </p>
                          )}
                          <div className="flex flex-wrap gap-1 pt-0.5">
                            {d.safety_brief.has_renal_info && (
                              <Badge variant="amber">신장애 주의</Badge>
                            )}
                            {d.safety_brief.has_hepatic_info && (
                              <Badge variant="amber">간장애 주의</Badge>
                            )}
                            {d.safety_brief.has_monograph && (
                              <Badge variant="sky">FDA 라벨</Badge>
                            )}
                          </div>
                        </div>
                      </td>
                    );
                  })}
                </tr>
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
