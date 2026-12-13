import { useQuery } from "@tanstack/react-query";
import { BookOpen, ExternalLink, Pill, PlayCircle } from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { DrugThumb } from "@/components/ui/DrugThumb";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Skeleton } from "@/components/ui/Skeleton";
import { formatDate } from "@/lib/format";

interface GuideIdentTabProps {
  itemSeq: string;
  eguideVideoUrl?: string | null;
}

export function GuideIdentTab({
  itemSeq,
  eguideVideoUrl,
}: GuideIdentTabProps) {
  const guideQuery = useQuery({
    queryKey: queryKeys.drugs.easyGuide(itemSeq),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/easy-guide", {
          params: { path: { item_seq: itemSeq } },
        }),
      ).data,
  });

  const identQuery = useQuery({
    queryKey: queryKeys.drugs.ident(itemSeq),
    queryFn: async () =>
      unwrapApi(
        await apiClient.GET("/api/v1/drugs/{item_seq}/ident", {
          params: { path: { item_seq: itemSeq } },
        }),
      ).data,
  });

  const guide = guideQuery.data;
  const ident = identQuery.data;

  const guideBlocks = guide
    ? ([
        { title: "이 약의 효능은 무엇입니까?", body: guide.efficacy_text, tone: "blue" },
        { title: "이 약은 어떻게 사용합니까?", body: guide.usage_text, tone: "emerald" },
        { title: "사용 전 반드시 알아야 할 경고", body: guide.warning_text, tone: "rose" },
        { title: "사용상 주의사항", body: guide.precaution_text, tone: "amber" },
        { title: "함께 먹으면 주의할 약·음식", body: guide.interaction_text, tone: "amber" },
        { title: "나타날 수 있는 이상반응", body: guide.side_effect_text, tone: "slate" },
        { title: "보관 방법", body: guide.storage_text, tone: "slate" },
      ] as const).filter((b) => Boolean(b.body && b.body.trim()))
    : [];

  return (
    <div className="space-y-5">
      {/* 1. e약은요 환자용 쉬운 복약안내 */}
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-4">
          <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <BookOpen className="h-4 w-4 text-brand-600" />
            e약은요 쉬운 복약안내
          </h3>
          <div className="flex flex-wrap items-center gap-2">
            {eguideVideoUrl && (
              <a
                href={eguideVideoUrl}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-lg border border-brand-200 bg-brand-50 px-2.5 py-1 text-xs font-semibold text-brand-700 transition hover:bg-brand-100"
              >
                <PlayCircle className="h-3.5 w-3.5" />
                복약안내 동영상
                <ExternalLink className="h-3 w-3 opacity-70" />
              </a>
            )}
            {guide?.update_date && (
              <span className="text-xs text-slate-400">
                갱신일 {formatDate(guide.update_date)}
              </span>
            )}
          </div>
        </div>

        <div className="mt-4">
          {guideQuery.isError ? (
            <ErrorBanner
              error={guideQuery.error}
              onRetry={() => void guideQuery.refetch()}
            />
          ) : guideQuery.isPending ? (
            <div className="space-y-3">
              <Skeleton className="h-20 w-full rounded-xl" />
              <Skeleton className="h-20 w-full rounded-xl" />
            </div>
          ) : !guide || guideBlocks.length === 0 ? (
            <EmptyState
              title="등록된 e약은요 쉬운 복약안내가 없습니다"
              description="전문의약품 등 일부 품목은 식약처 e약은요 대상에서 제외됩니다. 허가사항 탭에서 공식 효능·용법·주의사항을 확인하세요."
            />
          ) : (
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {guideBlocks.map((b) => (
                <div
                  key={b.title}
                  className="rounded-xl border border-line bg-slate-50/60 p-4"
                >
                  <Badge variant={b.tone}>{b.title}</Badge>
                  <p className="mt-2.5 whitespace-pre-line text-sm leading-relaxed text-slate-700">
                    {b.body}
                  </p>
                </div>
              ))}
            </div>
          )}
        </div>
      </Card>

      {/* 2. 낱알식별 상세 정보 */}
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-4">
          <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <Pill className="h-4 w-4 text-brand-600" />
            낱알 식별 정보
          </h3>
          {ident?.change_date && (
            <span className="text-xs text-slate-400">
              변경일 {formatDate(ident.change_date)}
            </span>
          )}
        </div>

        <div className="mt-4">
          {identQuery.isError ? (
            <ErrorBanner
              error={identQuery.error}
              onRetry={() => void identQuery.refetch()}
            />
          ) : identQuery.isPending ? (
            <Skeleton className="h-40 w-full rounded-xl" />
          ) : !ident ? (
            <EmptyState
              title="등록된 낱알 식별 정보가 없습니다"
              description="주사제·외용제·산제 등 정제·캡슐 외 제형은 낱알 식별 데이터가 제공되지 않습니다."
            />
          ) : (
            <div className="flex flex-col gap-6 md:flex-row">
              <div className="shrink-0">
                <DrugThumb
                  src={ident.image_url}
                  alt="낱알 식별 이미지"
                  size="lg"
                  className="h-32 w-48"
                />
                {ident.appearance && (
                  <p className="mt-2 max-w-48 text-xs leading-relaxed text-slate-500">
                    {ident.appearance}
                  </p>
                )}
              </div>

              <dl className="grid flex-1 grid-cols-2 gap-4 text-xs sm:grid-cols-3">
                <div className="rounded-xl bg-slate-50 p-3">
                  <dt className="text-slate-400">모양 · 제형</dt>
                  <dd className="mt-1 font-bold text-slate-900">
                    {[ident.drug_shape, ident.dosage_form_name]
                      .filter(Boolean)
                      .join(" · ") || "-"}
                  </dd>
                </div>
                <div className="rounded-xl bg-slate-50 p-3">
                  <dt className="text-slate-400">색상 (앞 / 뒤)</dt>
                  <dd className="mt-1 font-bold text-slate-900">
                    {ident.color_front ?? "-"}
                    {ident.color_back ? ` / ${ident.color_back}` : ""}
                  </dd>
                </div>
                <div className="rounded-xl bg-slate-50 p-3">
                  <dt className="text-slate-400">표시 각인 (앞 / 뒤)</dt>
                  <dd className="mt-1 font-mono font-bold text-brand-700">
                    {ident.print_front ?? "없음"} / {ident.print_back ?? "없음"}
                  </dd>
                </div>
                <div className="rounded-xl bg-slate-50 p-3">
                  <dt className="text-slate-400">분할선 (앞 / 뒤)</dt>
                  <dd className="mt-1 font-bold text-slate-900">
                    {ident.line_front ?? "없음"} / {ident.line_back ?? "없음"}
                  </dd>
                </div>
                <div className="rounded-xl bg-slate-50 p-3">
                  <dt className="text-slate-400">크기 (장축 × 단축 × 두께)</dt>
                  <dd className="mt-1 font-mono font-bold text-slate-900">
                    {[ident.length_long, ident.length_short, ident.thickness]
                      .filter(Boolean)
                      .join(" × ") || "-"}
                    {ident.length_long ? " mm" : ""}
                  </dd>
                </div>
                <div className="rounded-xl bg-slate-50 p-3">
                  <dt className="text-slate-400">식별 마크</dt>
                  <dd className="mt-1 font-bold text-slate-900">
                    {[ident.mark_front_desc, ident.mark_back_desc]
                      .filter(Boolean)
                      .join(" / ") || "없음"}
                  </dd>
                </div>
              </dl>
            </div>
          )}
        </div>
      </Card>
    </div>
  );
}
