import { useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  AlertOctagon,
  AlertTriangle,
  ArrowLeft,
  Check,
  ChevronDown,
  ChevronUp,
  ClipboardCopy,
  ExternalLink,
  GitCompareArrows,
  Link2,
  Maximize2,
  Printer,
  ShieldAlert,
  Stethoscope,
} from "lucide-react";
import type { DrugDetail } from "@/api/types";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { DrugThumb } from "@/components/ui/DrugThumb";
import { DispenseSignalBadges } from "@/features/common/DispenseSignalBadges";
import { WatchlistButton } from "@/features/common/WatchlistButton";
import { DrugImageDialog } from "@/features/drug-detail/DrugImageDialog";
import { cn } from "@/lib/cn";
import { toCompanyPath } from "@/lib/company";
import { buildDrugSummaryText } from "@/lib/drugSummaryCopy";
import { formatDate, formatPrice } from "@/lib/format";
import { getMfdsItemDetailUrl } from "@/lib/mfds";
import {
  MAX_COMPARE_ITEMS,
  MAX_DUR_ITEMS,
  useTrayStore,
} from "@/stores/useTrayStore";

export type DetailSectionKey =
  | "permit"
  | "guide"
  | "ingredients"
  | "dur"
  | "reimbursement"
  | "diseases"
  | "special";

interface ConsignEntry {
  company: string;
  steps: string[];
}

function parseConsignManufacturers(
  raw: string | null | undefined,
): ConsignEntry[] {
  if (!raw || !raw.trim()) {
    return [];
  }
  const text = raw.trim();
  const taggedMatches = Array.from(text.matchAll(/\[([^\]]+)\]\s*([^[]+)/g));

  if (taggedMatches.length > 0) {
    const byCompany = new Map<string, string[]>();
    for (const m of taggedMatches) {
      const step = m[1].trim();
      const company = m[2].replace(/[\s,;/]+$/g, "").trim();
      if (!company) continue;
      const prev = byCompany.get(company) ?? [];
      if (step && !prev.includes(step)) {
        prev.push(step);
      }
      byCompany.set(company, prev);
    }
    const entries = Array.from(byCompany.entries()).map(([company, steps]) => ({
      company,
      steps,
    }));
    // 핵심 제조 공정('제조'·'전공정') 보유 제조원을 단순 포장 공정보다 먼저 표시
    entries.sort((a, b) => {
      const aCore = a.steps.some((s) => s.includes("제조") || s.includes("전공정"))
        ? 1
        : 0;
      const bCore = b.steps.some((s) => s.includes("제조") || s.includes("전공정"))
        ? 1
        : 0;
      return bCore - aCore;
    });
    return entries;
  }

  const parts = text
    .split(/\s*[;/]\s*/)
    .map((p) => p.trim())
    .filter(Boolean);
  const unique = Array.from(new Set(parts));
  return unique.map((company) => ({ company, steps: [] }));
}

interface DrugDetailHeroProps {
  detail: DrugDetail;
  onNavigateToSection: (section: DetailSectionKey) => void;
  onNavigateToAlternatives?: () => void;
}

export function DrugDetailHero({
  detail,
  onNavigateToSection,
  onNavigateToAlternatives,
}: DrugDetailHeroProps) {
  const navigate = useNavigate();
  const [notice, setNotice] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [summaryCopied, setSummaryCopied] = useState(false);
  const [consignOpen, setConsignOpen] = useState(false);
  const [imageDialogOpen, setImageDialogOpen] = useState(false);

  const inCompare = useTrayStore((s) =>
    s.compareItems.some((i) => i.item_seq === detail.item_seq),
  );
  const inDur = useTrayStore((s) =>
    s.durItems.some((i) => i.item_seq === detail.item_seq),
  );
  const toggleCompare = useTrayStore((s) => s.toggleCompare);
  const toggleDur = useTrayStore((s) => s.toggleDur);

  const trayItem = {
    item_seq: detail.item_seq,
    item_name: detail.item_name,
    entp_name: detail.entp_name,
    etc_otc_name: detail.etc_otc_name,
    item_image: detail.item_image,
  };

  const consignEntries = useMemo(
    () => parseConsignManufacturers(detail.consign_manufacturer),
    [detail.consign_manufacturer],
  );
  const primaryConsign = consignEntries[0];
  const hasConsignDetail =
    consignEntries.length > 1 ||
    (primaryConsign !== undefined &&
      (primaryConsign.steps.length > 0 ||
        primaryConsign.company.length > 36));

  const mfdsDetailUrl = getMfdsItemDetailUrl(detail.item_seq);
  const fullImageUrl = detail.big_image_url || detail.item_image;
  const etcShort =
    detail.etc_otc_name === "전문의약품"
      ? "전문"
      : detail.etc_otc_name === "일반의약품"
        ? "일반"
        : detail.etc_otc_name;

  function handleCopyLink() {
    void navigator.clipboard.writeText(window.location.href).then(() => {
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    });
  }

  function handleCopySummary() {
    const summaryText = buildDrugSummaryText(detail, window.location.href);
    void navigator.clipboard.writeText(summaryText).then(() => {
      setSummaryCopied(true);
      setNotice("복약·실무 핵심 요약을 클립보드에 복사했습니다.");
      window.setTimeout(() => {
        setSummaryCopied(false);
        setNotice((cur) =>
          cur === "복약·실무 핵심 요약을 클립보드에 복사했습니다." ? null : cur,
        );
      }, 2200);
    });
  }

  const secondaryTags: Array<{
    key: string;
    label: string;
    title?: string;
    onClick?: () => void;
  }> = [];
  if (detail.special_flags.is_comp_drug) {
    secondaryTags.push({
      key: "comp",
      label: "대조약",
      title: "생물학적동등성 시험 기준 대조약",
    });
  }
  if (detail.special_flags.is_bioeq) {
    secondaryTags.push({
      key: "bioeq",
      label: "생동인정",
      title: "생물학적동등성 인정 품목",
    });
  }
  if (detail.special_flags.is_safety_otc) {
    secondaryTags.push({ key: "safety_otc", label: "안전상비약" });
  }
  if (detail.special_flags.is_rare_drug) {
    secondaryTags.push({ key: "rare", label: "희귀의약품" });
  }
  if (detail.tab_counts.safety_letter_count > 0) {
    secondaryTags.push({
      key: "safety_letter",
      label: `안전성서한 ${detail.tab_counts.safety_letter_count}건`,
      onClick: () => onNavigateToSection("special"),
    });
  }

  return (
    <div className="space-y-3">
      {/* 상단 내비게이션 & 품목코드/허가일 */}
      <div className="no-print flex flex-wrap items-center justify-between gap-2">
        <button
          type="button"
          onClick={() => {
            if (window.history.length > 1) {
              navigate(-1);
            } else {
              navigate("/drugs");
            }
          }}
          className="inline-flex items-center gap-1.5 rounded-lg px-2 py-1 text-xs font-semibold text-slate-600 transition hover:bg-slate-200/60 hover:text-slate-900"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          검색결과
        </button>

        <span className="font-mono text-[11px] text-slate-400">
          품목코드 {detail.item_seq}
          {detail.permit_date ? ` · 허가 ${formatDate(detail.permit_date)}` : ""}
          {detail.change_date ? ` · 변경 ${formatDate(detail.change_date)}` : ""}
        </span>
      </div>

      {/* 중대 안전 경고 배너 (활성 회수 / 최근 1년 공급부족이 있을 때만 노출) */}
      {detail.safety_brief.has_active_recall && (
        <div
          role="alert"
          className="flex flex-col gap-3 rounded-2xl border border-rose-300 bg-rose-50 px-4 py-3 sm:flex-row sm:items-center sm:justify-between"
        >
          <div className="flex items-start gap-2.5">
            <AlertOctagon className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
            <div>
              <p className="text-xs font-bold text-rose-900 sm:text-sm">
                활성 회수 · 판매중지 명령 품목
              </p>
              <p className="mt-0.5 text-xs text-rose-700">
                이력 {detail.safety_brief.recall_count}건
                {detail.safety_brief.latest_recall_date
                  ? ` · 최근 명령일 ${formatDate(detail.safety_brief.latest_recall_date)}`
                  : ""}{" "}
                — 제조번호(Lot)를 확인하세요.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => onNavigateToSection("special")}
            className="no-print shrink-0 rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-bold text-white transition hover:bg-rose-700"
          >
            회수 내역
          </button>
        </div>
      )}

      {detail.safety_brief.has_recent_supply_shortage && (
        <div
          role="status"
          className="flex flex-col gap-3 rounded-2xl border border-amber-300 bg-amber-50/90 px-4 py-3 sm:flex-row sm:items-center sm:justify-between"
        >
          <div className="flex items-start gap-2.5">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
            <div>
              <p className="text-xs font-bold text-amber-900 sm:text-sm">
                최근 1년 내 식약처 공급부족 보고 품목
              </p>
              <p className="mt-0.5 text-xs text-amber-800">
                최근 보고일{" "}
                {formatDate(detail.safety_brief.latest_supply_shortage_date)} ·
                누적 {detail.safety_brief.supply_shortage_count}건
              </p>
            </div>
          </div>
          <div className="no-print flex shrink-0 items-center gap-1.5">
            {onNavigateToAlternatives && (
              <button
                type="button"
                onClick={onNavigateToAlternatives}
                className="rounded-lg border border-amber-300 bg-white px-2.5 py-1.5 text-xs font-bold text-amber-900 transition hover:bg-amber-100/60"
              >
                대체·묶음약
              </button>
            )}
            <button
              type="button"
              onClick={() => onNavigateToSection("special")}
              className="rounded-lg bg-amber-600 px-2.5 py-1.5 text-xs font-bold text-white transition hover:bg-amber-700"
            >
              보고 이력
            </button>
          </div>
        </div>
      )}

      <Card className="p-4 sm:p-6">
        {/* 상단 헤더: 이미지 + 핵심 배지/제품명/업체 + 우측 한 줄 아이콘 툴바 */}
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="flex min-w-0 items-start gap-3.5 sm:gap-4">
            <div className="shrink-0">
              {fullImageUrl ? (
                <button
                  type="button"
                  onClick={() => setImageDialogOpen(true)}
                  aria-haspopup="dialog"
                  aria-label={`${detail.item_name} 이미지 크게 보기`}
                  className="group relative block rounded-2xl focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600"
                >
                  <DrugThumb
                    src={detail.item_image ?? fullImageUrl}
                    alt={detail.item_name}
                    size="lg"
                    formName={detail.form_name}
                    route={detail.route}
                    className="transition-shadow group-hover:ring-2 group-hover:ring-brand-300"
                  />
                  <span className="no-print absolute inset-0 flex items-end justify-end rounded-2xl bg-gradient-to-t from-slate-950/35 to-transparent p-1.5 opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100">
                    <Maximize2 className="h-3.5 w-3.5 text-white" />
                  </span>
                </button>
              ) : (
                <DrugThumb
                  src={detail.item_image}
                  alt={detail.item_name}
                  size="lg"
                  formName={detail.form_name}
                  route={detail.route}
                  />
              )}
            </div>

            <div className="min-w-0 flex-1">
              {/* 핵심 태그만 간결하게 노출 (정상 배지 및 중복 약가 생략, 실제 경고만 solid 강조) */}
              <div className="flex flex-wrap items-center gap-1.5">
                {etcShort && (
                  <Badge variant={etcShort === "전문" ? "blue" : "sky"}>
                    {etcShort}
                  </Badge>
                )}
                <Badge
                  variant={
                    detail.pay_type_label === "급여" ? "emerald" : "slate"
                  }
                >
                  {detail.pay_type_label}
                </Badge>
                {!detail.is_active_permit && (
                  <Badge variant="rose" emphasis="solid">
                    {detail.cancel_status ?? "유통중지"}
                  </Badge>
                )}

                {detail.safety_brief.has_active_recall && (
                  <Badge variant="rose" emphasis="solid">
                    회수중
                  </Badge>
                )}
                {detail.safety_brief.has_recent_supply_shortage && (
                  <Badge variant="amber" emphasis="solid">
                    공급부족
                  </Badge>
                )}
                {detail.safety_brief.has_active_admin_disposition && (
                  <Badge variant="rose" emphasis="solid">
                    행정처분
                  </Badge>
                )}
                {detail.special_flags.is_narcotic && (
                  <Badge variant="rose" emphasis="solid">
                    {detail.special_flags.narcotic_kind ?? "마약류"}
                  </Badge>
                )}
              </div>

              <h1 className="mt-2 text-xl font-extrabold tracking-tight text-slate-900 sm:text-2xl">
                {detail.item_name}
              </h1>

              {detail.item_eng_name && (
                <p className="mt-0.5 truncate text-xs font-medium text-slate-400 sm:text-sm">
                  {detail.item_eng_name}
                </p>
              )}

              {secondaryTags.length > 0 && (
                <div className="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-[11px] font-medium text-slate-500">
                  {secondaryTags.map((tag, idx) => (
                    <span
                      key={tag.key}
                      className="inline-flex items-center gap-2"
                    >
                      {idx > 0 && <span className="text-slate-300">·</span>}
                      {tag.onClick ? (
                        <button
                          type="button"
                          onClick={tag.onClick}
                          className="font-semibold text-amber-700 hover:underline"
                        >
                          {tag.label}
                        </button>
                      ) : (
                        <span title={tag.title}>{tag.label}</span>
                      )}
                    </span>
                  ))}
                </div>
              )}

              {/* 제조·판매사 + 정규화된 한 줄 위탁제조 요약 */}
              <div className="mt-2 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-slate-500">
                {detail.entp_name ? (
                  <Link
                    to={toCompanyPath(detail.biz_reg_no ?? detail.entp_name)}
                    title={`${detail.entp_name} 포트폴리오 · CMO 리포트 보기`}
                    className="font-bold text-slate-800 transition hover:text-brand-600 hover:underline"
                  >
                    {detail.entp_name}
                  </Link>
                ) : (
                  <span className="font-bold text-slate-800">업체 정보 없음</span>
                )}
                {detail.entp_eng_name && (
                  <span className="text-slate-400">
                    ({detail.entp_eng_name})
                  </span>
                )}

                {primaryConsign && (
                  <span className="inline-flex flex-wrap items-center gap-1.5 text-slate-500">
                    <span className="text-slate-300">·</span>
                    <span>
                      위탁제조{" "}
                      <strong className="font-semibold text-slate-700">
                        {primaryConsign.company.length > 34
                          ? `${primaryConsign.company.slice(0, 34)}…`
                          : primaryConsign.company}
                      </strong>
                      {consignEntries.length > 1
                        ? ` 외 ${consignEntries.length - 1}곳`
                        : ""}
                    </span>
                    {hasConsignDetail && (
                      <button
                        type="button"
                        aria-expanded={consignOpen}
                        onClick={() => setConsignOpen((prev) => !prev)}
                        className="no-print inline-flex items-center gap-0.5 rounded bg-slate-100 px-1.5 py-0.5 text-[11px] font-semibold text-slate-600 transition hover:bg-slate-200/80 hover:text-slate-900"
                      >
                        {consignOpen ? (
                          <>
                            접기
                            <ChevronUp className="h-3 w-3" />
                          </>
                        ) : (
                          <>
                            공정
                            <ChevronDown className="h-3 w-3" />
                          </>
                        )}
                      </button>
                    )}
                  </span>
                )}

                {detail.tab_counts.bundle_count > 0 && (
                  <span className="no-print inline-flex items-center gap-1.5">
                    <span className="text-slate-300">·</span>
                    <button
                      type="button"
                      onClick={() => {
                        window.dispatchEvent(
                          new CustomEvent("yak:open-alt-tab", {
                            detail: "bundle",
                          }),
                        );
                        onNavigateToAlternatives?.();
                      }}
                      className="font-semibold text-brand-600 transition hover:underline"
                    >
                      동일제조 {detail.tab_counts.bundle_count}품목 ↓
                    </button>
                  </span>
                )}
              </div>

              {consignOpen && consignEntries.length > 0 && (
                <div className="mt-2 space-y-1 rounded-xl border border-line bg-slate-50/80 px-3 py-2 text-xs">
                  {consignEntries.map((entry) => (
                    <div
                      key={entry.company}
                      className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-0.5"
                    >
                      <span className="font-semibold text-slate-800">
                        {entry.company}
                      </span>
                      {entry.steps.length > 0 && (
                        <span className="text-[11px] text-slate-500">
                          {entry.steps.join(" · ")}
                        </span>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* 우측 액션: 한 줄 컴팩트 툴바 (짧은 토글 2개 + 아이콘 버튼 3개) */}
          <div className="no-print flex shrink-0 items-center gap-1.5 self-end sm:self-start">
            <WatchlistButton
              variant="pill"
              target={{
                kind: "drug",
                item_seq: detail.item_seq,
                item_name: detail.item_name,
                entp_name: detail.entp_name,
                edi_code: detail.edi_code,
                ingr_code: detail.ingr_code,
                etc_otc_name: detail.etc_otc_name,
              }}
              onNotice={(msg) => setNotice(msg)}
            />

            <button
              type="button"
              aria-pressed={inCompare}
              title={inCompare ? "비교함에서 제거" : "비교함에 담기"}
              onClick={() => {
                const res = toggleCompare(trayItem);
                if (res === "limit") {
                  setNotice(
                    `비교함은 최대 ${MAX_COMPARE_ITEMS}개까지 담을 수 있습니다.`,
                  );
                } else {
                  setNotice(null);
                }
              }}
              className={cn(
                "inline-flex h-8 items-center gap-1.5 rounded-lg border px-2.5 text-xs font-semibold transition",
                inCompare
                  ? "border-brand-300 bg-brand-50 text-brand-700"
                  : "border-line bg-white text-slate-700 hover:bg-slate-50",
              )}
            >
              <GitCompareArrows className="h-3.5 w-3.5" />
              <span>비교</span>
            </button>

            <button
              type="button"
              aria-pressed={inDur}
              title={inDur ? "DUR 점검함에서 제거" : "DUR 점검함에 담기"}
              onClick={() => {
                const res = toggleDur(trayItem);
                if (res === "limit") {
                  setNotice(
                    `DUR 점검함은 최대 ${MAX_DUR_ITEMS}개까지 담을 수 있습니다.`,
                  );
                } else {
                  setNotice(null);
                }
              }}
              className={cn(
                "inline-flex h-8 items-center gap-1.5 rounded-lg border px-2.5 text-xs font-semibold transition",
                inDur
                  ? "border-amber-300 bg-amber-50 text-amber-800"
                  : "border-line bg-white text-slate-700 hover:bg-slate-50",
              )}
            >
              <ShieldAlert className="h-3.5 w-3.5" />
              <span>DUR</span>
            </button>

            <div className="inline-flex h-8 items-center rounded-lg border border-line bg-slate-50/70 p-0.5">
              <button
                type="button"
                onClick={handleCopySummary}
                title={summaryCopied ? "복약 요약 복사됨" : "복약·실무 핵심 요약 복사"}
                aria-label="복약·실무 핵심 요약 복사"
                className="inline-flex h-7 w-7 items-center justify-center rounded-md text-slate-600 transition hover:bg-white hover:text-brand-700"
              >
                {summaryCopied ? (
                  <Check className="h-3.5 w-3.5 text-emerald-600" />
                ) : (
                  <ClipboardCopy className="h-3.5 w-3.5" />
                )}
              </button>

              <button
                type="button"
                onClick={handleCopyLink}
                title={copied ? "링크 복사됨" : "현재 페이지 링크 복사"}
                aria-label="현재 페이지 링크 복사"
                className="inline-flex h-7 w-7 items-center justify-center rounded-md text-slate-600 transition hover:bg-white hover:text-slate-900"
              >
                {copied ? (
                  <Check className="h-3.5 w-3.5 text-emerald-600" />
                ) : (
                  <Link2 className="h-3.5 w-3.5" />
                )}
              </button>

              <button
                type="button"
                onClick={() => window.print()}
                title="인쇄"
                aria-label="인쇄"
                className="inline-flex h-7 w-7 items-center justify-center rounded-md text-slate-600 transition hover:bg-white hover:text-slate-900"
              >
                <Printer className="h-3.5 w-3.5" />
              </button>

              <a
                href={mfdsDetailUrl}
                target="_blank"
                rel="noreferrer"
                title="식약처 의약품안전나라 원문 보기"
                aria-label="식약처 의약품안전나라 원문 보기"
                className="inline-flex h-7 w-7 items-center justify-center rounded-md text-slate-600 transition hover:bg-white hover:text-brand-700"
              >
                <ExternalLink className="h-3.5 w-3.5" />
              </a>
            </div>
          </div>
        </div>

        {notice && (
          <p className="no-print mt-3 rounded-lg bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-800">
            {notice}
          </p>
        )}

        {/* 핵심 제원 3x2 그리드 (불필요한 이중 구분선을 없애고 성상까지 한눈에 배치) */}
        <dl className="mt-5 grid grid-cols-2 gap-x-4 gap-y-3.5 border-t border-slate-100 pt-4 text-xs lg:grid-cols-3">
          <div>
            <dt className="text-[11px] font-medium text-slate-400">주성분</dt>
            <dd className="mt-0.5 flex items-center gap-1.5 break-words font-semibold text-slate-800">
              <span>
                {detail.hira_ingr_summary ??
                  detail.main_ingr_eng ??
                  detail.main_ingr_kor ??
                  "-"}
              </span>
              {detail.ingr_code && (
                <WatchlistButton
                  target={{
                    kind: "ingredient",
                    ingr_code: detail.ingr_code,
                    label:
                      detail.hira_ingr_summary ??
                      detail.main_ingr_kor ??
                      detail.main_ingr_eng ??
                      detail.ingr_code,
                  }}
                  onNotice={(msg) => setNotice(msg)}
                  className="no-print h-6 w-6"
                />
              )}
            </dd>
          </div>

          <div>
            <dt className="text-[11px] font-medium text-slate-400">
              보험코드 · 상한가
            </dt>
            <dd className="mt-0.5 break-words font-semibold text-slate-800">
              <span className="font-mono">{detail.edi_code ?? "-"}</span>
              {detail.max_price && detail.max_price > 0
                ? ` · ${formatPrice(detail.max_price)} / ${detail.hira_spec ?? "1"}${detail.hira_unit ?? ""}`
                : ` · ${detail.pay_type_label}`}
            </dd>
          </div>

          <div>
            <dt className="text-[11px] font-medium text-slate-400">
              제형 · 경로 · 보관
            </dt>
            <dd className="mt-0.5 break-words font-semibold text-slate-800">
              <div className="flex flex-wrap items-center gap-1.5">
                <span>
                  {[detail.form_name, detail.route, detail.storage_method]
                    .filter(Boolean)
                    .join(" · ") || "-"}
                </span>
                <DispenseSignalBadges
                  signal={detail.dispense_signal}
                  mode="compact"
                  hideWhenNonSolid
                />
              </div>
            </dd>
          </div>

          <div>
            <dt className="text-[11px] font-medium text-slate-400">약효분류</dt>
            <dd className="mt-0.5 break-words font-semibold text-slate-800">
              {detail.kfdc_class_no ? `[${detail.kfdc_class_no}] ` : ""}
              {detail.class_name ?? "-"}
            </dd>
          </div>

          <div>
            <dt className="text-[11px] font-medium text-slate-400">ATC 분류</dt>
            <dd className="mt-0.5 break-words font-semibold text-slate-800">
              {detail.atc_code ? (
                <span className="inline-flex flex-wrap items-center gap-x-1.5 gap-y-0.5">
                  <span className="font-mono text-brand-700">
                    {detail.atc_code}
                  </span>
                  {detail.atc_name && (
                    <span className="text-slate-700">· {detail.atc_name}</span>
                  )}
                  {detail.atc_lvl4 && (
                    <Link
                      to={`/drugs?atc_lvl4=${encodeURIComponent(detail.atc_lvl4)}`}
                      className="no-print text-[11px] font-semibold text-brand-600 hover:underline"
                    >
                      동일 계열 →
                    </Link>
                  )}
                </span>
              ) : (
                "-"
              )}
            </dd>
          </div>

          <div>
            <dt className="text-[11px] font-medium text-slate-400">
              {detail.appearance ? "성상" : "허가 · 최근 변경일"}
            </dt>
            <dd
              title={detail.appearance ?? undefined}
              className="mt-0.5 line-clamp-2 break-words font-semibold text-slate-800"
            >
              {detail.appearance
                ? detail.appearance
                : `${formatDate(detail.permit_date)} / ${formatDate(detail.change_date)}`}
            </dd>
          </div>
        </dl>

        {/* 하단 주요 효능 요약 바 (반짝이 아이콘과 파란 테두리를 걷어낸 차분한 임상 콜아웃) */}
        {detail.efficacy_summary && (
          <div className="mt-4 flex items-start justify-between gap-3 rounded-xl bg-slate-50 px-3.5 py-2.5 text-xs">
            <div className="flex min-w-0 items-start gap-2">
              <Stethoscope className="mt-0.5 h-3.5 w-3.5 shrink-0 text-brand-600" />
              <p className="line-clamp-2 leading-relaxed text-slate-600">
                <strong className="mr-1.5 font-bold text-slate-800">
                  주요 효능
                </strong>
                {detail.efficacy_summary}
              </p>
            </div>
            <button
              type="button"
              onClick={() =>
                onNavigateToSection(
                  detail.efficacy_source === "easy_guide" ? "guide" : "permit",
                )
              }
              className="no-print mt-0.5 shrink-0 text-[11px] font-semibold text-brand-600 hover:underline"
            >
              더보기 →
            </button>
          </div>
        )}
      </Card>

      {imageDialogOpen && fullImageUrl && (
        <DrugImageDialog
          detail={detail}
          imageUrl={fullImageUrl}
          onClose={() => setImageDialogOpen(false)}
        />
      )}
    </div>
  );
}
