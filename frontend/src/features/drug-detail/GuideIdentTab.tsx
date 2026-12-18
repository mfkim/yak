import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  AlertCircle,
  BookOpen,
  ChevronDown,
  ChevronUp,
  Clock,
  ExternalLink,
  PackageCheck,
  Pill,
  PlayCircle,
  ShieldAlert,
  Stethoscope,
  Utensils,
} from "lucide-react";
import { apiClient, unwrapApi } from "@/api/client";
import { queryKeys } from "@/api/queryKeys";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { DrugThumb } from "@/components/ui/DrugThumb";
import { EmptyState } from "@/components/ui/EmptyState";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { Skeleton } from "@/components/ui/Skeleton";
import { cn } from "@/lib/cn";
import { formatDate } from "@/lib/format";

interface GuideIdentTabProps {
  itemSeq: string;
  eguideVideoUrl?: string | null;
}

function dedupCommaPhrases(line: string): string {
  if (!line.includes(",")) return line;
  const tokens: string[] = [];
  let buf = "";
  let depth = 0;
  for (const ch of line) {
    if (ch === "(" || ch === "[") depth += 1;
    else if ((ch === ")" || ch === "]") && depth > 0) depth -= 1;
    if (ch === "," && depth === 0) {
      if (buf.trim()) tokens.push(buf.trim());
      buf = "";
    } else {
      buf += ch;
    }
  }
  if (buf.trim()) tokens.push(buf.trim());

  const out: string[] = [];
  let i = 0;
  while (i < tokens.length) {
    let matchedW = 0;
    const maxW = Math.min(8, Math.floor((tokens.length - i) / 2));
    for (let w = maxW; w >= 1; w--) {
      let same = true;
      for (let k = 0; k < w; k++) {
        if (
          tokens[i + k].replace(/\s+/g, "") !==
          tokens[i + w + k].replace(/\s+/g, "")
        ) {
          same = false;
          break;
        }
      }
      if (same) {
        matchedW = w;
        break;
      }
    }
    if (matchedW > 0) {
      out.push(...tokens.slice(i, i + matchedW));
      i += matchedW * 2;
    } else {
      out.push(tokens[i]);
      i += 1;
    }
  }
  return out.join(", ");
}

/** 괄호 내부의 마침표나 소수점(15 mg/주 등)을 건드리지 않고 한국어 종결 문장 단위로 안전하게 분리 */
function splitKoreanSentences(raw: string | null | undefined): string[] {
  if (!raw || !raw.trim()) return [];
  const sentences: string[] = [];

  for (const rawLine of raw.split(/\n+/)) {
    const cleanedLine = dedupCommaPhrases(rawLine.trim());
    if (!cleanedLine) continue;

    let buf = "";
    let depth = 0;
    for (let i = 0; i < cleanedLine.length; i++) {
      const ch = cleanedLine[i];
      if (ch === "(" || ch === "[") depth += 1;
      else if ((ch === ")" || ch === "]") && depth > 0) depth -= 1;
      buf += ch;

      if (ch === "." && depth === 0) {
        const prev = i > 0 ? cleanedLine[i - 1] : "";
        const next = i + 1 < cleanedLine.length ? cleanedLine[i + 1] : "";
        if (
          /[다요음함임됨]$/.test(prev) &&
          (next === "" || /\s/.test(next))
        ) {
          const trimmed = buf.trim();
          if (trimmed) sentences.push(trimmed);
          buf = "";
        }
      }
    }
    if (buf.trim()) {
      sentences.push(buf.trim());
    }
  }

  return sentences;
}

function classifyRuleTone(
  sentence: string,
): "prohibit" | "consult" | "normal" {
  if (
    /(?:복용|사용|투여|병용)하지\s*(?:마십|않습)|금기/.test(sentence)
  ) {
    return "prohibit";
  }
  if (/(?:의사|약사).*(?:상의|알리)|즉시\s*복용을\s*중지/.test(sentence)) {
    return "consult";
  }
  return "normal";
}

export function GuideIdentTab({
  itemSeq,
  eguideVideoUrl,
}: GuideIdentTabProps) {
  const [sideEffectsExpanded, setSideEffectsExpanded] = useState(false);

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

  const efficacyLines = splitKoreanSentences(guide?.efficacy_text);
  const usageLines = splitKoreanSentences(guide?.usage_text);
  const storageLines = splitKoreanSentences(guide?.storage_text);
  const warningLines = splitKoreanSentences(guide?.warning_text);
  const precautionLines = splitKoreanSentences(guide?.precaution_text);
  const interactionLines = splitKoreanSentences(guide?.interaction_text);
  const sideEffectText = guide?.side_effect_text
    ? splitKoreanSentences(guide.side_effect_text).join(" ")
    : "";

  const hasAnyGuide =
    efficacyLines.length > 0 ||
    usageLines.length > 0 ||
    storageLines.length > 0 ||
    warningLines.length > 0 ||
    precautionLines.length > 0 ||
    interactionLines.length > 0 ||
    Boolean(sideEffectText);

  const isLongSideEffect = sideEffectText.length > 180;

  return (
    <div className="space-y-5">
      {/* 1. e약은요 환자용 쉬운 복약안내 */}
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-4">
          <div className="flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-brand-600" />
            <h3 className="text-base font-bold text-slate-900">
              쉬운 복약안내
            </h3>
            <Badge variant="slate">식약처 e약은요</Badge>
          </div>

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
              <span className="font-mono text-xs text-slate-400">
                갱신 {formatDate(guide.update_date)}
              </span>
            )}
          </div>
        </div>

        <div className="mt-5">
          {guideQuery.isError ? (
            <ErrorBanner
              error={guideQuery.error}
              onRetry={() => void guideQuery.refetch()}
            />
          ) : guideQuery.isPending ? (
            <div className="space-y-3">
              <Skeleton className="h-24 w-full rounded-xl" />
              <Skeleton className="h-36 w-full rounded-xl" />
            </div>
          ) : !guide || !hasAnyGuide ? (
            <EmptyState
              title="등록된 e약은요 쉬운 복약안내가 없습니다"
              description="전문의약품 등 일부 품목은 식약처 e약은요 대상에서 제외됩니다. 허가사항 탭에서 공식 효능·용법·주의사항을 확인하세요."
            />
          ) : (
            <div className="space-y-6">
              {guide.image_url && guide.image_url !== ident?.image_url && (
                <div className="flex items-center gap-3 rounded-xl bg-slate-50/80 p-3 text-xs text-slate-500">
                  <DrugThumb
                    src={guide.image_url}
                    alt={`${guide.item_name ?? "의약품"} 복약안내 이미지`}
                    size="md"
                  />
                  <span>식약처 e약은요 복약안내 등록 이미지</span>
                </div>
              )}

              {/* 상단 핵심 요약 (효능·효과 / 복용 방법 2열 + 보관 방법 바) */}
              {(efficacyLines.length > 0 || usageLines.length > 0) && (
                <div className="grid grid-cols-1 gap-3.5 md:grid-cols-2">
                  {efficacyLines.length > 0 && (
                    <section className="rounded-xl bg-slate-50/90 p-4">
                      <h4 className="flex items-center gap-1.5 text-xs font-bold text-slate-900">
                        <Stethoscope className="h-3.5 w-3.5 text-brand-600" />
                        효능 · 효과
                      </h4>
                      <div className="mt-2 space-y-1.5 text-sm leading-relaxed text-slate-700">
                        {efficacyLines.map((line, idx) => (
                          <p key={idx}>{line}</p>
                        ))}
                      </div>
                    </section>
                  )}

                  {usageLines.length > 0 && (
                    <section className="rounded-xl bg-slate-50/90 p-4">
                      <h4 className="flex items-center gap-1.5 text-xs font-bold text-slate-900">
                        <Clock className="h-3.5 w-3.5 text-emerald-600" />
                        복용 방법
                      </h4>
                      <ul className="mt-2 space-y-1.5 text-sm leading-relaxed text-slate-700">
                        {usageLines.map((line, idx) => (
                          <li key={idx} className="flex items-start gap-2">
                            <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-emerald-500" />
                            <span>{line}</span>
                          </li>
                        ))}
                      </ul>
                    </section>
                  )}
                </div>
              )}

              {storageLines.length > 0 && (
                <div className="flex flex-col gap-1.5 rounded-xl bg-slate-50/70 px-4 py-3 text-xs sm:flex-row sm:items-center sm:gap-4">
                  <span className="inline-flex shrink-0 items-center gap-1.5 font-bold text-slate-800">
                    <PackageCheck className="h-3.5 w-3.5 text-slate-500" />
                    보관 방법
                  </span>
                  <p className="leading-relaxed text-slate-600">
                    {storageLines.join(" · ")}
                  </p>
                </div>
              )}

              {/* 하단 상세 주의 · 병용 · 이상반응 (중첩 테두리 없이 깔끔한 구분선 리스트) */}
              <div className="divide-y divide-slate-100 border-t border-slate-100">
                {warningLines.length > 0 && (
                  <section className="py-5 first:pt-5">
                    <h4 className="flex items-center gap-1.5 text-sm font-bold text-rose-700">
                      <ShieldAlert className="h-4 w-4 text-rose-600" />
                      복용 전 필수 경고
                    </h4>
                    <ul className="mt-3 space-y-2 text-sm leading-relaxed text-slate-700">
                      {warningLines.map((line, idx) => (
                        <li key={idx} className="flex items-start gap-2.5">
                          <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-rose-500" />
                          <span>{line}</span>
                        </li>
                      ))}
                    </ul>
                  </section>
                )}

                {precautionLines.length > 0 && (
                  <section className="py-5">
                    <h4 className="flex items-center gap-1.5 text-sm font-bold text-slate-900">
                      <ShieldAlert className="h-4 w-4 text-amber-600" />
                      복용 시 주의사항
                    </h4>
                    <ul className="mt-3 space-y-2.5 text-sm leading-relaxed text-slate-700">
                      {precautionLines.map((line, idx) => {
                        const tone = classifyRuleTone(line);
                        return (
                          <li key={idx} className="flex items-start gap-2.5">
                            <span
                              className={cn(
                                "mt-2 h-1.5 w-1.5 shrink-0 rounded-full",
                                tone === "prohibit"
                                  ? "bg-rose-500"
                                  : tone === "consult"
                                    ? "bg-amber-500"
                                    : "bg-slate-400",
                              )}
                            />
                            <div className="min-w-0 flex-1">
                              {tone === "prohibit" && (
                                <Badge variant="rose" className="mr-1.5 align-middle">
                                  복용금지
                                </Badge>
                              )}
                              {tone === "consult" && (
                                <Badge variant="amber" className="mr-1.5 align-middle">
                                  사전상의
                                </Badge>
                              )}
                              <span
                                className={cn(
                                  tone === "prohibit" &&
                                    "font-medium text-slate-900",
                                )}
                              >
                                {line}
                              </span>
                            </div>
                          </li>
                        );
                      })}
                    </ul>
                  </section>
                )}

                {interactionLines.length > 0 && (
                  <section className="py-5">
                    <h4 className="flex items-center gap-1.5 text-sm font-bold text-slate-900">
                      <Utensils className="h-4 w-4 text-amber-600" />
                      함께 복용 시 주의할 약 · 음식
                    </h4>
                    <ul className="mt-3 space-y-2.5 text-sm leading-relaxed text-slate-700">
                      {interactionLines.map((line, idx) => {
                        const tone = classifyRuleTone(line);
                        return (
                          <li key={idx} className="flex items-start gap-2.5">
                            <span
                              className={cn(
                                "mt-2 h-1.5 w-1.5 shrink-0 rounded-full",
                                tone === "prohibit"
                                  ? "bg-rose-500"
                                  : "bg-amber-500",
                              )}
                            />
                            <div className="min-w-0 flex-1">
                              {tone === "prohibit" && (
                                <Badge variant="rose" className="mr-1.5 align-middle">
                                  병용금지
                                </Badge>
                              )}
                              <span
                                className={cn(
                                  tone === "prohibit" &&
                                    "font-medium text-slate-900",
                                )}
                              >
                                {line}
                              </span>
                            </div>
                          </li>
                        );
                      })}
                    </ul>
                  </section>
                )}

                {sideEffectText && (
                  <section className="pt-5">
                    <div className="flex items-center justify-between gap-2">
                      <h4 className="flex items-center gap-1.5 text-sm font-bold text-slate-900">
                        <AlertCircle className="h-4 w-4 text-slate-500" />
                        나타날 수 있는 이상반응
                      </h4>
                      {isLongSideEffect && (
                        <button
                          type="button"
                          onClick={() =>
                            setSideEffectsExpanded((prev) => !prev)
                          }
                          className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:underline"
                        >
                          {sideEffectsExpanded ? (
                            <>
                              접기
                              <ChevronUp className="h-3.5 w-3.5" />
                            </>
                          ) : (
                            <>
                              전체 증상 보기
                              <ChevronDown className="h-3.5 w-3.5" />
                            </>
                          )}
                        </button>
                      )}
                    </div>

                    <p
                      className={cn(
                        "mt-2.5 text-sm leading-relaxed text-slate-600",
                        isLongSideEffect &&
                          !sideEffectsExpanded &&
                          "line-clamp-3",
                      )}
                    >
                      {sideEffectText}
                    </p>
                  </section>
                )}
              </div>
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
            <span className="font-mono text-xs text-slate-400">
              변경 {formatDate(ident.change_date)}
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
            <div className="flex flex-col gap-5 md:flex-row md:items-start">
              <div className="shrink-0">
                <DrugThumb
                  src={ident.image_url}
                  alt="낱알 식별 이미지"
                  size="lg"
                  className="h-28 w-52"
                />
              </div>

              <div className="min-w-0 flex-1 space-y-4">
                {ident.appearance && (
                  <p className="rounded-xl bg-slate-50 px-3.5 py-2.5 text-xs leading-relaxed text-slate-700">
                    <strong className="mr-2 font-bold text-slate-900">
                      성상
                    </strong>
                    {ident.appearance}
                  </p>
                )}

                <dl className="grid grid-cols-2 gap-x-6 gap-y-3.5 border-t border-slate-100 pt-3.5 text-xs sm:grid-cols-3">
                  <div>
                    <dt className="text-[11px] font-medium text-slate-400">
                      모양 · 제형
                    </dt>
                    <dd className="mt-0.5 font-semibold text-slate-900">
                      {[ident.drug_shape, ident.dosage_form_name]
                        .filter(Boolean)
                        .join(" · ") || "-"}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-[11px] font-medium text-slate-400">
                      색상 (앞 / 뒤)
                    </dt>
                    <dd className="mt-0.5 font-semibold text-slate-900">
                      {ident.color_front ?? "-"}
                      {ident.color_back ? ` / ${ident.color_back}` : ""}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-[11px] font-medium text-slate-400">
                      각인 (앞 / 뒤)
                    </dt>
                    <dd className="mt-0.5 font-mono font-bold text-brand-700">
                      {ident.print_front ?? "없음"} /{" "}
                      {ident.print_back ?? "없음"}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-[11px] font-medium text-slate-400">
                      분할선 (앞 / 뒤)
                    </dt>
                    <dd className="mt-0.5 font-semibold text-slate-900">
                      {ident.line_front ?? "없음"} / {ident.line_back ?? "없음"}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-[11px] font-medium text-slate-400">
                      크기 (장축 × 단축 × 두께)
                    </dt>
                    <dd className="mt-0.5 font-mono font-semibold text-slate-900">
                      {[ident.length_long, ident.length_short, ident.thickness]
                        .filter(Boolean)
                        .join(" × ") || "-"}
                      {ident.length_long ? " mm" : ""}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-[11px] font-medium text-slate-400">
                      식별 마크
                    </dt>
                    <dd className="mt-0.5 font-semibold text-slate-900">
                      {[ident.mark_front_desc, ident.mark_back_desc]
                        .filter(Boolean)
                        .join(" / ") || "없음"}
                    </dd>
                  </div>
                </dl>
              </div>
            </div>
          )}
        </div>
      </Card>
    </div>
  );
}
