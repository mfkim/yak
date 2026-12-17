import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";
import {
  AlertOctagon,
  AlertTriangle,
  Check,
  Copy,
  Layers,
  Pill,
  ShieldAlert,
  ShieldCheck,
  Trash2,
  X,
} from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Skeleton } from "@/components/ui/Skeleton";
import { DrugQuickPicker } from "@/features/common/DrugQuickPicker";
import { formatDate } from "@/lib/format";
import { MAX_DUR_ITEMS, useTrayStore } from "@/stores/useTrayStore";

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
  return out.slice(0, MAX_DUR_ITEMS);
}

export function DurCheckPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [copied, setCopied] = useState(false);

  const durItems = useTrayStore((s) => s.durItems);
  const toggleDur = useTrayStore((s) => s.toggleDur);
  const removeDur = useTrayStore((s) => s.removeDur);
  const clearDur = useTrayStore((s) => s.clearDur);

  const urlSeqs = parseItemsParam(searchParams.get("items"));
  const usingUrlSnapshot = urlSeqs.length >= 2 && durItems.length === 0;
  const activeSeqs = usingUrlSnapshot
    ? urlSeqs
    : durItems.map((item) => item.item_seq);

  const selectedSet = new Set(activeSeqs);

  const checkQuery = useQuery({
    queryKey: queryKeys.dur.check(activeSeqs),
    enabled: activeSeqs.length >= 2,
    queryFn: async () =>
      unwrapApi(
        await apiClient.POST("/api/v1/dur/check", {
          body: { item_seqs: activeSeqs },
        }),
      ).data,
  });

  function copyShareLink() {
    if (activeSeqs.length < 2) {
      return;
    }
    const url = `${window.location.origin}/dur?items=${encodeURIComponent(activeSeqs.join(","))}`;
    void navigator.clipboard.writeText(url).then(() => {
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    });
  }

  const data = checkQuery.data;
  const comboAlerts = data?.combo_alerts ?? [];
  const efficacyDupAlerts = data?.efficacy_dup_alerts ?? [];
  const sameIngrAlerts = data?.same_ingr_alerts ?? [];
  const individualAlerts = data?.individual_alerts ?? [];
  const missingSeqs = data?.missing_item_seqs ?? [];

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:px-6">
      {/* 페이지 헤더 */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <span className="inline-flex items-center gap-1.5 text-xs font-bold text-amber-700">
            <ShieldAlert className="h-4 w-4" />
            다제 처방 안전성 분석
          </span>
          <h1 className="mt-1 text-2xl font-extrabold tracking-tight text-slate-900">
            다제 DUR 통합 점검
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            2~{MAX_DUR_ITEMS}개 의약품을 동시에 선택하면 병용금기, 효능군 중복,
            동일성분 중복 및 개별 DUR 주의사항을 한 번에 점검합니다.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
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
                  점검 링크 공유
                </>
              )}
            </Button>
          )}
          {(durItems.length > 0 || usingUrlSnapshot) && (
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                clearDur();
                if (searchParams.has("items")) {
                  setSearchParams({});
                }
              }}
            >
              <Trash2 className="h-3.5 w-3.5" />
              전체 비우기
            </Button>
          )}
        </div>
      </div>

      {/* 의약품 선택 & 피커 카드 */}
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="text-sm font-bold text-slate-900">
            점검 대상 의약품{" "}
            <span className="text-brand-600">
              ({activeSeqs.length}/{MAX_DUR_ITEMS})
            </span>
          </p>
          <span className="text-xs text-slate-400">
            검색 결과 카드의 체크박스로도 바로 담을 수 있습니다
          </span>
        </div>

        <div className="mt-3">
          <DrugQuickPicker
            selectedSeqs={selectedSet}
            maxItems={MAX_DUR_ITEMS}
            onAdd={(drug) => {
              if (usingUrlSnapshot && data) {
                for (const d of data.drugs) {
                  toggleDur({
                    item_seq: d.item_seq,
                    item_name: d.item_name,
                    entp_name: d.entp_name,
                    etc_otc_name: d.etc_otc_name,
                  });
                }
                setSearchParams({});
              }
              toggleDur(drug);
            }}
          />
        </div>

        {/* 선택된 의약품 칩 */}
        {activeSeqs.length > 0 && (
          <div className="mt-4 flex flex-wrap gap-2">
            {usingUrlSnapshot
              ? (data?.drugs ?? activeSeqs.map((seq) => ({ item_seq: seq, item_name: seq }))).map(
                  (d) => (
                    <span
                      key={d.item_seq}
                      className="inline-flex items-center gap-1.5 rounded-full border border-brand-200 bg-brand-50/70 px-3 py-1.5 text-xs font-semibold text-brand-900"
                    >
                      <Link
                        to={`/drugs/${d.item_seq}`}
                        className="hover:underline"
                      >
                        {d.item_name}
                      </Link>
                      <button
                        type="button"
                        aria-label={`${d.item_name} 제거`}
                        onClick={() => {
                          const remain = activeSeqs.filter(
                            (s) => s !== d.item_seq,
                          );
                          setSearchParams(
                            remain.length > 0 ? { items: remain.join(",") } : {},
                          );
                        }}
                        className="rounded-full p-0.5 text-brand-600 hover:bg-brand-100"
                      >
                        <X className="h-3 w-3" />
                      </button>
                    </span>
                  ),
                )
              : durItems.map((item) => (
                  <span
                    key={item.item_seq}
                    className="inline-flex items-center gap-1.5 rounded-full border border-brand-200 bg-brand-50/70 px-3 py-1.5 text-xs font-semibold text-brand-900"
                  >
                    <Link
                      to={`/drugs/${item.item_seq}`}
                      className="hover:underline"
                    >
                      {item.item_name}
                    </Link>
                    <button
                      type="button"
                      aria-label={`${item.item_name} 제거`}
                      onClick={() => removeDur(item.item_seq)}
                      className="rounded-full p-0.5 text-brand-600 hover:bg-brand-100"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  </span>
                ))}
          </div>
        )}
      </Card>

      {/* 분석 결과 본문 */}
      {activeSeqs.length < 2 ? (
        <EmptyState
          icon={<ShieldAlert className="h-6 w-6 text-amber-500" />}
          title="최소 2개 이상의 의약품을 선택해 주세요"
          description="위 검색창에서 복용 중인 의약품을 2개 이상 추가하거나, 통합 검색 결과에서 체크박스를 선택하면 자동으로 상호작용을 분석합니다."
          action={
            <Link to="/drugs">
              <Button variant="primary" size="sm">
                통합 검색에서 의약품 담기
              </Button>
            </Link>
          }
        />
      ) : checkQuery.isError ? (
        <ErrorBanner
          error={checkQuery.error}
          onRetry={() => void checkQuery.refetch()}
        />
      ) : checkQuery.isPending || !data ? (
        <div className="space-y-4">
          <Skeleton className="h-28 w-full rounded-2xl" />
          <Skeleton className="h-44 w-full rounded-2xl" />
        </div>
      ) : (
        <div className="space-y-5">
          {/* 최상단 종합 판정 배너 */}
          <div
            role="status"
            className={
              data.summary.has_critical_alert
                ? "rounded-2xl border-2 border-rose-300 bg-rose-50 p-5"
                : data.summary.efficacy_dup_count +
                      data.summary.same_ingr_count +
                      data.summary.individual_alert_count >
                    0
                  ? "rounded-2xl border border-amber-300 bg-amber-50/80 p-5"
                  : "rounded-2xl border border-emerald-200 bg-emerald-50/70 p-5"
            }
          >
            <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-start gap-3">
                {data.summary.has_critical_alert ? (
                  <AlertOctagon className="mt-0.5 h-6 w-6 shrink-0 text-rose-600" />
                ) : data.summary.efficacy_dup_count +
                    data.summary.same_ingr_count +
                    data.summary.individual_alert_count >
                  0 ? (
                  <AlertTriangle className="mt-0.5 h-6 w-6 shrink-0 text-amber-600" />
                ) : (
                  <ShieldCheck className="mt-0.5 h-6 w-6 shrink-0 text-emerald-600" />
                )}
                <div>
                  <h2 className="text-base font-extrabold text-slate-900">
                    {data.summary.has_critical_alert
                      ? "중대 DUR 경고(병용금기 또는 임부금기 등)가 감지되었습니다"
                      : data.summary.efficacy_dup_count +
                            data.summary.same_ingr_count +
                            data.summary.individual_alert_count >
                          0
                        ? "중복 투여 또는 개별 DUR 주의사항 확인이 필요합니다"
                        : "선택한 품목 간 등록된 DUR 금기·중복 경고가 없습니다"}
                  </h2>
                  <p className="mt-1 text-xs text-slate-600">
                    총 {data.summary.checked_count}개 품목 점검 완료
                    {missingSeqs.length > 0
                      ? ` · 미조회 코드 ${missingSeqs.length}건(${missingSeqs.join(", ")})`
                      : ""}
                  </p>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                <div className="rounded-xl bg-white/90 px-3 py-2 text-center shadow-2xs">
                  <p className="text-[11px] font-medium text-slate-500">병용금기</p>
                  <p className="text-lg font-extrabold text-rose-600">
                    {data.summary.combo_alert_count}
                  </p>
                </div>
                <div className="rounded-xl bg-white/90 px-3 py-2 text-center shadow-2xs">
                  <p className="text-[11px] font-medium text-slate-500">효능군 중복</p>
                  <p className="text-lg font-extrabold text-amber-600">
                    {data.summary.efficacy_dup_count}
                  </p>
                </div>
                <div className="rounded-xl bg-white/90 px-3 py-2 text-center shadow-2xs">
                  <p className="text-[11px] font-medium text-slate-500">동일성분</p>
                  <p className="text-lg font-extrabold text-amber-600">
                    {data.summary.same_ingr_count}
                  </p>
                </div>
                <div className="rounded-xl bg-white/90 px-3 py-2 text-center shadow-2xs">
                  <p className="text-[11px] font-medium text-slate-500">개별 DUR</p>
                  <p className="text-lg font-extrabold text-brand-700">
                    {data.summary.individual_alert_count}
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* 1. 병용금기 상세 */}
          {comboAlerts.length > 0 && (
            <Card className="border-rose-200">
              <h3 className="flex items-center gap-2 text-base font-bold text-rose-800">
                <AlertOctagon className="h-4 w-4" />
                병용금기 경고 ({comboAlerts.length}건)
              </h3>
              <div className="mt-3 space-y-2.5">
                {comboAlerts.map((a, idx) => (
                  <div
                    key={`${a.item_seq_a}-${a.item_seq_b}-${a.base_ingr_code}-${idx}`}
                    className="rounded-xl border border-rose-200/80 bg-rose-50/40 p-4 text-xs"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-1.5 font-bold text-slate-900">
                        <Link
                          to={`/drugs/${a.item_seq_a}`}
                          className="text-brand-700 hover:underline"
                        >
                          {a.item_name_a}
                        </Link>
                        <span className="text-rose-500">✕</span>
                        <Link
                          to={`/drugs/${a.item_seq_b}`}
                          className="text-brand-700 hover:underline"
                        >
                          {a.item_name_b}
                        </Link>
                      </div>
                      {a.notice_date && (
                        <span className="font-mono text-[11px] text-slate-400">
                          고시 {formatDate(a.notice_date)}
                        </span>
                      )}
                    </div>
                    <p className="mt-1.5 font-semibold text-rose-700">
                      금기 성분 조합:{" "}
                      {a.base_ingr_kor_name ?? a.base_ingr_code} +{" "}
                      {a.target_ingr_kor_name ?? a.target_ingr_code}
                    </p>
                    {a.prohibit_content && (
                      <p className="mt-1.5 leading-relaxed text-slate-700">
                        {a.prohibit_content}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </Card>
          )}

          {/* 2. 효능군 중복 & 동일성분 중복 */}
          {(efficacyDupAlerts.length > 0 || sameIngrAlerts.length > 0) && (
            <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
              {efficacyDupAlerts.length > 0 && (
                <Card className="border-amber-200">
                  <h3 className="flex items-center gap-2 text-base font-bold text-amber-900">
                    <Layers className="h-4 w-4 text-amber-600" />
                    효능군 중복 ({efficacyDupAlerts.length}건)
                  </h3>
                  <div className="mt-3 space-y-2.5">
                    {efficacyDupAlerts.map((e, i) => (
                      <div
                        key={`${e.effect_group_name}-${i}`}
                        className="rounded-xl border border-amber-200/70 bg-amber-50/40 p-3.5 text-xs"
                      >
                        <div className="flex flex-wrap items-center gap-1.5">
                          <Badge variant="amber">{e.effect_group_name}</Badge>
                          {e.series_name && (
                            <Badge variant="slate">{e.series_name}</Badge>
                          )}
                        </div>
                        <div className="mt-2 flex flex-wrap gap-1.5">
                          {e.item_seqs.map((seq, j) => (
                            <Link
                              key={seq}
                              to={`/drugs/${seq}`}
                              className="rounded-lg border border-white bg-white px-2.5 py-1 font-semibold text-slate-800 hover:text-brand-700"
                            >
                              {e.item_names[j] ?? seq}
                            </Link>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                </Card>
              )}

              {sameIngrAlerts.length > 0 && (
                <Card className="border-amber-200">
                  <h3 className="flex items-center gap-2 text-base font-bold text-amber-900">
                    <Pill className="h-4 w-4 text-amber-600" />
                    동일 주성분 중복 ({sameIngrAlerts.length}건)
                  </h3>
                  <div className="mt-3 space-y-2.5">
                    {sameIngrAlerts.map((s) => (
                      <div
                        key={s.ingr_base_code}
                        className="rounded-xl border border-amber-200/70 bg-amber-50/40 p-3.5 text-xs"
                      >
                        <Badge variant="amber" className="font-mono">
                          성분코드 {s.ingr_base_code}
                        </Badge>
                        <div className="mt-2 flex flex-wrap gap-1.5">
                          {s.item_seqs.map((seq, j) => (
                            <Link
                              key={seq}
                              to={`/drugs/${seq}`}
                              className="rounded-lg border border-white bg-white px-2.5 py-1 font-semibold text-slate-800 hover:text-brand-700"
                            >
                              {s.item_names[j] ?? seq}
                            </Link>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                </Card>
              )}
            </div>
          )}

          {/* 3. 개별 품목 DUR 주의사항 */}
          {individualAlerts.length > 0 && (
            <Card>
              <h3 className="text-base font-bold text-slate-900">
                개별 품목 DUR 주의사항 ({individualAlerts.length}건)
              </h3>
              <div className="mt-3 divide-y divide-slate-100 rounded-xl border border-line">
                {individualAlerts.map((ind, idx) => (
                  <div
                    key={`${ind.item_seq}-${ind.dur_type}-${idx}`}
                    className="p-3.5 text-xs"
                  >
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Badge
                        variant={
                          ind.dur_type === "pregnancy" || ind.dur_type === "age"
                            ? "rose"
                            : "amber"
                        }
                        emphasis={
                          ind.dur_type === "pregnancy" || ind.dur_type === "age"
                            ? "solid"
                            : "soft"
                        }
                      >
                        {ind.type_name ?? ind.dur_type}
                      </Badge>
                      {ind.preg_grade && (
                        <Badge
                          variant="rose"
                          emphasis={
                            ind.preg_grade.startsWith("1") ? "solid" : "soft"
                          }
                        >
                          임부 {ind.preg_grade}
                        </Badge>
                      )}
                      {ind.age_base && (
                        <Badge variant="rose">{ind.age_base}</Badge>
                      )}
                      {ind.max_qty && (
                        <Badge variant="amber">1일 최대 {ind.max_qty}</Badge>
                      )}
                      {ind.max_dosage_term && (
                        <Badge variant="amber">
                          최대 {ind.max_dosage_term}
                        </Badge>
                      )}
                      <Link
                        to={`/drugs/${ind.item_seq}`}
                        className="font-bold text-slate-900 hover:text-brand-700 hover:underline"
                      >
                        {ind.item_name}
                      </Link>
                      {ind.ingr_name && (
                        <span className="text-slate-500">({ind.ingr_name})</span>
                      )}
                    </div>
                    {ind.prohibit_content && (
                      <p className="mt-1.5 leading-relaxed text-slate-700">
                        {ind.prohibit_content}
                      </p>
                    )}
                    {ind.remark && (
                      <p className="mt-1 text-slate-500">비고: {ind.remark}</p>
                    )}
                  </div>
                ))}
              </div>
            </Card>
          )}
        </div>
      )}
    </div>
  );
}
