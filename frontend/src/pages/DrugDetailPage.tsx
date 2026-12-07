import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  AlertOctagon,
  ArrowLeft,
  BookOpen,
  Check,
  ChevronDown,
  ChevronUp,
  Plus,
  ShieldAlert,
  Star,
} from "lucide-react";
import { api } from "../api/client";
import { DrugBadges, DrugThumb, formatPrice } from "../components/DrugBadges";
import { useBasketStore } from "../store/useBasketStore";
import type { DrugMonograph, DrugSection } from "../types/api";

type TabId =
  | "permit"
  | "monograph"
  | "guide"
  | "dur"
  | "alternatives"
  | "organ"
  | "diseases"
  | "price";

const SECTION_GROUPS: Array<{ id: string; title: string; codes: string[] }> = [
  { id: "ee_ud", title: "효능·효과 / 용법·용량", codes: ["INDICATION", "DOSAGE"] },
  {
    id: "caution",
    title: "사용상의 주의사항",
    codes: [
      "WARNING",
      "CONTRAINDICATION",
      "CAUTION_PATIENT",
      "ADVERSE_REACTION",
      "GENERAL_PRECAUTION",
      "INTERACTION",
    ],
  },
  {
    id: "special",
    title: "특수 대상 투여 정보",
    codes: ["PREGNANCY_LACTATION", "PEDIATRIC", "GERIATRIC", "SPECIAL_POPULATION", "LAB_EFFECT"],
  },
  {
    id: "extra",
    title: "부가정보 (과량투여 · 보관 · 전문가 정보)",
    codes: ["OVERDOSE", "ADMIN_PRECAUTION", "STORAGE_HANDLING", "EXPERT_INFO", "OTHER"],
  },
];

const DUR_STANDARD_ROWS: Array<{ key: string; label: string; empty: string }> = [
  { key: "age", label: "연령금기", empty: "현재 등록된 연령금기가 없습니다." },
  { key: "pregnancy", label: "임부금기", empty: "현재 등록된 임부금기가 없습니다." },
  { key: "elderly", label: "노인주의", empty: "현재 등록된 노인주의 항목이 없습니다." },
  { key: "dosage", label: "용량주의", empty: "현재 등록된 1일 최대용량 주의가 없습니다." },
  { key: "duration", label: "투여기간주의", empty: "현재 등록된 투여기간 주의가 없습니다." },
  { key: "efficacy_dup", label: "효능군중복", empty: "효능군중복 관리 대상이 아닙니다." },
  { key: "split", label: "분할주의", empty: "분할주의(서방정·장용정 등) 대상이 아닙니다." },
];

const FDA_FIELDS: Array<{ key: keyof DrugMonograph; label: string }> = [
  { key: "indications_and_usage", label: "Clinical Uses (적응증)" },
  { key: "mechanism_of_action", label: "Mechanism of Action (작용기전)" },
  { key: "pharmacokinetics", label: "Pharmacokinetics (약동학 · ADME)" },
  { key: "pharmacodynamics", label: "Pharmacodynamics (약력학)" },
  { key: "dosage_and_administration", label: "Usual Dosage (용법·용량)" },
  { key: "contraindications", label: "Contraindications (금기)" },
  { key: "warnings_and_cautions", label: "Warnings & Precautions (경고·주의)" },
  { key: "adverse_reactions", label: "Adverse Reactions (이상반응)" },
  { key: "drug_interactions", label: "Drug Interactions (상호작용)" },
  { key: "pregnancy", label: "Pregnancy Risk Factor (임부 PLLR)" },
  { key: "use_in_specific_populations", label: "Specific Populations (신·간장애/수유)" },
  { key: "overdosage", label: "Overdosage / Toxicology (과량투여)" },
  { key: "clinical_studies", label: "Clinical Studies (임상시험)" },
];

export function DrugDetailPage() {
  const { itemSeq = "" } = useParams();
  const navigate = useNavigate();
  const [tab, setTab] = useState<TabId>("permit");
  const [openGroups, setOpenGroups] = useState<Record<string, boolean>>({ ee_ud: true });
  const [altFilter, setAltFilter] = useState<string>("");
  const { toggleBasket, hasInBasket, toggleBookmark, hasBookmark } = useBasketStore();

  const { data: detail, isLoading, error } = useQuery({
    queryKey: ["drug-detail", itemSeq],
    queryFn: () => api.getDrugDetail(itemSeq),
    enabled: Boolean(itemSeq),
  });

  const { data: sectionsData } = useQuery({
    queryKey: ["drug-sections", itemSeq],
    queryFn: () => api.getDrugSections(itemSeq),
    enabled: Boolean(itemSeq) && (tab === "permit" || tab === "guide"),
  });

  const { data: monoData, isLoading: monoLoading } = useQuery({
    queryKey: ["drug-monographs", itemSeq],
    queryFn: () => api.getDrugMonographs(itemSeq),
    enabled: Boolean(itemSeq) && tab === "monograph",
  });

  const { data: guideData } = useQuery({
    queryKey: ["drug-guide", itemSeq],
    queryFn: () => api.getDrugGuide(itemSeq),
    enabled: Boolean(itemSeq) && tab === "guide",
  });

  const { data: interData } = useQuery({
    queryKey: ["drug-interactions", itemSeq],
    queryFn: () => api.getDrugInteractions(itemSeq, 100),
    enabled: Boolean(itemSeq) && tab === "dur",
  });

  const { data: altData, isLoading: altLoading } = useQuery({
    queryKey: ["drug-alternatives", itemSeq, altFilter],
    queryFn: () => api.getDrugAlternatives(itemSeq, altFilter || undefined, 80),
    enabled: Boolean(itemSeq) && tab === "alternatives",
  });

  const { data: organData } = useQuery({
    queryKey: ["drug-organ", itemSeq],
    queryFn: () => api.getDrugOrganDosing(itemSeq),
    enabled: Boolean(itemSeq) && tab === "organ",
  });

  const { data: diseaseData } = useQuery({
    queryKey: ["drug-diseases", itemSeq],
    queryFn: () => api.getDrugDiseases(itemSeq),
    enabled: Boolean(itemSeq) && tab === "diseases",
  });

  const { data: priceData } = useQuery({
    queryKey: ["drug-price-history", itemSeq],
    queryFn: () => api.getDrugPriceHistory(itemSeq),
    enabled: Boolean(itemSeq) && tab === "price",
  });

  if (isLoading) {
    return <div className="h-72 animate-pulse rounded-2xl border border-slate-200 bg-white" />;
  }

  if (error || !detail) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center">
        <p className="text-base font-bold text-slate-800">의약품 정보를 찾을 수 없습니다.</p>
        <button
          type="button"
          onClick={() => navigate(-1)}
          className="mt-4 rounded-xl bg-blue-600 px-4 py-2 text-sm font-semibold text-white"
        >
          뒤로 가기
        </button>
      </div>
    );
  }

  const { master, ingredients, materials, packages, dur_details, recalls } = detail;
  const inBasket = hasInBasket(master.item_seq);
  const bookmarked = hasBookmark(master.item_seq);
  const mainIngrs = ingredients.filter((i) => i.role === "MAIN");
  const additives = ingredients.filter((i) => i.role === "ADDITIVE");

  const tabs: Array<{ id: TabId; label: string; badge?: number | string }> = [
    { id: "permit", label: "허가정보" },
    {
      id: "monograph",
      label: "성분정보 (FDA)",
      badge: master.monograph_count > 0 ? master.monograph_count : undefined,
    },
    { id: "guide", label: "복약정보" },
    {
      id: "dur",
      label: "DUR · 상호작용",
      badge:
        master.dur_rule_count + master.dur_combo_count > 0
          ? master.dur_rule_count + master.dur_combo_count
          : undefined,
    },
    { id: "alternatives", label: "대체가능" },
    {
      id: "organ",
      label: "신·간장애 용량",
      badge: master.has_renal_info || master.has_hepatic_info ? "!" : undefined,
    },
    {
      id: "diseases",
      label: "상병코드",
      badge: master.disease_link_count > 0 ? master.disease_link_count : undefined,
    },
    { id: "price", label: "포장 · 약가이력", badge: packages.length || undefined },
  ];

  const groupSections = (items: DrugSection[]) => {
    const known = new Set(SECTION_GROUPS.flatMap((g) => g.codes));
    return SECTION_GROUPS.map((g) => ({
      ...g,
      items: items.filter((s) =>
        g.id === "extra"
          ? g.codes.includes(s.section_code) || !known.has(s.section_code)
          : g.codes.includes(s.section_code),
      ),
    })).filter((g) => g.items.length > 0);
  };

  return (
    <div className="space-y-6">
      <button
        type="button"
        onClick={() => navigate(-1)}
        className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50"
      >
        <ArrowLeft className="h-3.5 w-3.5" />
        목록으로
      </button>

      {/* 활성 회수 경고 배너 */}
      {master.has_active_recall && (
        <div className="flex items-start gap-3 rounded-2xl border border-red-200 bg-red-50 p-4 text-red-900">
          <AlertOctagon className="mt-0.5 h-5 w-5 shrink-0 text-red-600" />
          <div className="space-y-1 text-sm">
            <p className="font-bold">식약처 회수·판매중지 활성 경고 ({master.recall_count}건)</p>
            {recalls
              .filter((r) => r.is_active)
              .map((r) => (
                <p key={r.recall_key} className="text-xs text-red-800">
                  · 사유: {r.rtrvl_resn ?? "상세 확인"} / 제조번호: {r.mnfctur_no ?? "-"}
                </p>
              ))}
          </div>
        </div>
      )}

      {/* 상단 기본정보 요약 카드 */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs">
        <div className="flex flex-col gap-5 md:flex-row md:items-start md:justify-between">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-start">
            <DrugThumb src={master.item_image} alt={master.item_name} size="lg" />
            <div className="space-y-2">
              <DrugBadges drug={master} />
              <h1 className="text-xl font-extrabold text-slate-900 sm:text-2xl">
                {master.item_name}
              </h1>
              {master.item_eng_name && (
                <p className="text-xs font-medium text-slate-400">{master.item_eng_name}</p>
              )}
              <p className="text-sm font-medium text-slate-600">
                {master.entp_name}
                {master.item_permit_date ? ` · 허가일 ${master.item_permit_date}` : ""}
              </p>
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-2">
            <button
              type="button"
              onClick={() =>
                toggleBasket({
                  item_seq: master.item_seq,
                  item_name: master.item_name,
                  entp_name: master.entp_name,
                  etc_otc_code: master.etc_otc_code,
                  item_image: master.item_image,
                })
              }
              className={`inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-semibold transition ${
                inBasket
                  ? "bg-blue-600 text-white"
                  : "border border-blue-200 bg-blue-50 text-blue-700 hover:bg-blue-100"
              }`}
            >
              {inBasket ? <Check className="h-4 w-4" /> : <Plus className="h-4 w-4" />}
              {inBasket ? "점검함 담김" : "안전성 점검함 담기"}
            </button>
            <button
              type="button"
              onClick={() =>
                toggleBookmark({
                  item_seq: master.item_seq,
                  item_name: master.item_name,
                  entp_name: master.entp_name,
                  etc_otc_code: master.etc_otc_code,
                  item_image: master.item_image,
                })
              }
              className="rounded-xl border border-slate-200 p-2 text-slate-400 hover:bg-slate-50 hover:text-amber-500"
              aria-label="즐겨찾기"
            >
              <Star className={`h-4 w-4 ${bookmarked ? "fill-amber-400 text-amber-400" : ""}`} />
            </button>
          </div>
        </div>

        {/* 메타 그리드 (6칸) */}
        <dl className="mt-6 grid grid-cols-1 gap-4 border-t border-slate-100 pt-5 text-sm sm:grid-cols-2 lg:grid-cols-3">
          <div>
            <dt className="text-xs text-slate-400">성분 · 함량</dt>
            <dd className="mt-0.5 font-semibold text-slate-800">
              {master.hira_ingr_summary || master.main_ingr_eng || "-"}
            </dd>
          </div>
          <div>
            <dt className="text-xs text-slate-400">보험코드 · 상한가</dt>
            <dd className="mt-0.5 font-semibold text-slate-800">
              {master.edi_code ?? "-"} ·{" "}
              <span className="text-blue-700">{formatPrice(master.max_price)}</span>
            </dd>
          </div>
          <div>
            <dt className="text-xs text-slate-400">품목기준코드 · 주성분코드</dt>
            <dd className="mt-0.5 font-mono text-xs font-semibold text-slate-800">
              {master.item_seq} / {master.ingr_code ?? "-"}
            </dd>
          </div>
          <div>
            <dt className="text-xs text-slate-400">복지부분류 · 제형/경로</dt>
            <dd className="mt-0.5 font-medium text-slate-700">
              {master.class_name ? `[${master.class_no}] ${master.class_name}` : "-"}
              {master.route ? ` · ${master.route}` : ""}
            </dd>
          </div>
          <div>
            <dt className="text-xs text-slate-400">WHO ATC 분류</dt>
            <dd className="mt-0.5 font-medium text-slate-700">
              {master.atc_code ? `${master.atc_code} (${master.atc_name ?? "-"})` : "-"}
            </dd>
          </div>
          <div>
            <dt className="text-xs text-slate-400">성상 · 저장방법</dt>
            <dd className="mt-0.5 line-clamp-2 text-xs text-slate-600">
              {master.chart || "-"} {master.storage_method ? `/ ${master.storage_method}` : ""}
            </dd>
          </div>
        </dl>

        {master.rare_drug_yn === "Y" && (
          <div className="mt-4 flex items-center justify-between rounded-xl border border-indigo-100 bg-indigo-50/60 px-4 py-2.5 text-xs">
            <span className="font-semibold text-indigo-900">
              희귀의약품 · 특수 관리 대상 의약품입니다.
            </span>
            <span className="rounded-full bg-indigo-100 px-2.5 py-0.5 font-bold text-indigo-700">
              희귀의약품
            </span>
          </div>
        )}
      </section>

      {/* 세그먼트 탭바 */}
      <div className="sticky top-16 z-20 -mx-4 overflow-x-auto bg-slate-50/95 px-4 py-2 backdrop-blur">
        <div className="inline-flex min-w-full gap-1.5 rounded-2xl border border-slate-200 bg-white p-1.5">
          {tabs.map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setTab(t.id)}
              className={`inline-flex shrink-0 items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold transition sm:text-sm ${
                tab === t.id
                  ? "bg-blue-600 text-white shadow-xs"
                  : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
              }`}
            >
              {t.label}
              {t.badge !== undefined && (
                <span
                  className={`rounded-full px-1.5 py-0.5 text-[10px] font-bold ${
                    tab === t.id ? "bg-white/20 text-white" : "bg-slate-100 text-slate-600"
                  }`}
                >
                  {t.badge}
                </span>
              )}
            </button>
          ))}
        </div>
      </div>

      {/* 탭 본문 */}
      {tab === "permit" && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-slate-900">식약처 허가사항</h2>
            <span className="text-xs text-slate-400">출처: 식품의약품안전처 의약품통합정보시스템</span>
          </div>

          {groupSections(sectionsData?.items ?? []).map((grp) => {
            const isOpen = Boolean(openGroups[grp.id]);
            return (
              <div
                key={grp.id}
                className="overflow-hidden rounded-2xl border border-slate-200 bg-white"
              >
                <button
                  type="button"
                  onClick={() =>
                    setOpenGroups((prev) => ({ ...prev, [grp.id]: !prev[grp.id] }))
                  }
                  className="flex w-full flex-wrap items-center justify-between gap-2 px-5 py-4 text-left hover:bg-slate-50/70"
                >
                  <span className="text-base font-bold text-slate-900">{grp.title}</span>
                  <div className="flex flex-wrap items-center gap-1.5">
                    {grp.items.slice(0, 6).map((s) => (
                      <span
                        key={`${s.doc_type}-${s.section_seq}`}
                        className="rounded-md border border-slate-200 bg-slate-50 px-2 py-0.5 text-[11px] font-medium text-slate-600"
                      >
                        {s.section_title.replace(/^\d+\.\s*/, "").slice(0, 14)}
                      </span>
                    ))}
                    {isOpen ? (
                      <ChevronUp className="ml-1 h-4 w-4 text-slate-500" />
                    ) : (
                      <ChevronDown className="ml-1 h-4 w-4 text-slate-500" />
                    )}
                  </div>
                </button>

                {isOpen && (
                  <div className="space-y-5 border-t border-slate-100 px-6 py-5">
                    {grp.items.map((sec) => (
                      <div key={`${sec.doc_type}-${sec.section_seq}`} className="space-y-1.5">
                        <h3 className="flex items-center gap-2 text-sm font-bold text-blue-700">
                          <span className="h-1.5 w-1.5 rounded-full bg-blue-600" />
                          {sec.section_title}
                        </h3>
                        <p className="whitespace-pre-line text-sm leading-relaxed text-slate-700">
                          {sec.content}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            );
          })}

          {/* 원료약품 및 분량 + 첨가제 */}
          <div className="grid gap-4 lg:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-5">
              <h3 className="text-sm font-bold text-slate-900">
                원료약품 및 분량 ({materials.length}건)
              </h3>
              {materials.length === 0 ? (
                <p className="mt-2 text-xs text-slate-400">등록된 정형 원료 정보가 없습니다.</p>
              ) : (
                <div className="mt-3 overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-100 text-slate-400">
                      <tr>
                        <th className="py-2 pr-2">성분명</th>
                        <th className="py-2 pr-2">분량</th>
                        <th className="py-2">규격</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {materials.map((m) => (
                        <tr key={m.seq_no}>
                          <td className="py-2 pr-2 font-medium text-slate-800">{m.ingr_name}</td>
                          <td className="py-2 pr-2 text-slate-600">
                            {m.amount ?? "-"} {m.unit ?? ""}
                          </td>
                          <td className="py-2 text-slate-500">{m.standard ?? "-"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5">
              <h3 className="text-sm font-bold text-slate-900">
                주성분 ({mainIngrs.length}) · 첨가제 ({additives.length})
              </h3>
              <div className="mt-3 space-y-3">
                <div>
                  <p className="mb-1.5 text-xs font-semibold text-blue-700">주성분</p>
                  <div className="flex flex-wrap gap-1.5">
                    {mainIngrs.map((i) => (
                      <span
                        key={`${i.role}-${i.display_order}-${i.ingr_name}`}
                        className="rounded-lg bg-blue-50 px-2.5 py-1 text-xs font-medium text-blue-800"
                      >
                        {i.ingr_name}
                      </span>
                    ))}
                  </div>
                </div>
                <div>
                  <p className="mb-1.5 text-xs font-semibold text-slate-500">첨가제</p>
                  <div className="flex flex-wrap gap-1.5">
                    {additives.length === 0 ? (
                      <span className="text-xs text-slate-400">정보 없음</span>
                    ) : (
                      additives.map((i) => (
                        <span
                          key={`${i.role}-${i.display_order}-${i.ingr_name}`}
                          className="rounded-lg bg-slate-100 px-2.5 py-1 text-xs text-slate-600"
                        >
                          {i.ingr_name}
                        </span>
                      ))
                    )}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {tab === "monograph" && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-slate-900">
              성분 임상약리 모노그래프 (NIH RxNorm · OpenFDA)
            </h2>
            <span className="rounded-full bg-violet-50 px-2.5 py-0.5 text-xs font-semibold text-violet-700">
              전면 무료 개방
            </span>
          </div>

          {monoLoading ? (
            <div className="h-48 animate-pulse rounded-2xl bg-white" />
          ) : !monoData || monoData.items.length === 0 ? (
            <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
              매칭된 미국 FDA 단일제 라벨 모노그래프가 없습니다. (생약·국내 특화 성분 등)
            </div>
          ) : (
            monoData.items.map((mg) => (
              <div
                key={mg.monograph_key}
                className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6"
              >
                <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4">
                  <div>
                    <div className="flex items-center gap-2">
                      <BookOpen className="h-5 w-5 text-violet-600" />
                      <h3 className="text-lg font-extrabold capitalize text-slate-900">
                        {mg.canonical_name}
                      </h3>
                    </div>
                    <p className="mt-1 font-mono text-xs text-slate-500">
                      UNII: {mg.unii ?? "-"} · RxCUI: {mg.rxcui ?? "-"} · FDA 개정:{" "}
                      {mg.fda_effective_time ?? "-"}
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {(mg.pharm_class_epc ?? []).map((tag) => (
                      <span
                        key={tag}
                        className="rounded-lg bg-violet-50 px-2.5 py-1 text-xs font-semibold text-violet-700"
                      >
                        {tag}
                      </span>
                    ))}
                  </div>
                </div>

                {mg.boxed_warning && (
                  <div className="rounded-xl border border-red-200 bg-red-50 p-4">
                    <p className="text-xs font-extrabold uppercase tracking-wide text-red-700">
                      FDA Boxed Warning
                    </p>
                    <p className="mt-1.5 whitespace-pre-line text-xs leading-relaxed text-red-900">
                      {mg.boxed_warning}
                    </p>
                  </div>
                )}

                <div className="divide-y divide-slate-100">
                  {FDA_FIELDS.map(({ key, label }) => {
                    const val = mg[key];
                    if (!val || typeof val !== "string") return null;
                    return (
                      <details key={key} className="group py-3">
                        <summary className="flex cursor-pointer list-none items-center justify-between text-sm font-bold text-slate-800 hover:text-blue-700">
                          {label}
                          <ChevronDown className="h-4 w-4 text-slate-400 transition group-open:rotate-180" />
                        </summary>
                        <p className="mt-2.5 whitespace-pre-line rounded-xl bg-slate-50 p-4 text-xs leading-relaxed text-slate-700">
                          {val}
                        </p>
                      </details>
                    );
                  })}
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {tab === "guide" && (
        <div className="space-y-4">
          <h2 className="text-lg font-bold text-slate-900">복약정보 (환자용 안내)</h2>
          {guideData?.has_guide && guideData.guide ? (
            <div className="space-y-3">
              {[
                { q: "이 약은 무슨 약입니까? (효능)", a: guideData.guide.efcy_qesitm },
                { q: "이 약은 어떻게 복용합니까? (복용 방법)", a: guideData.guide.use_method_qesitm },
                {
                  q: "복용 전 의사·약사에게 알려야 할 사항",
                  a: guideData.guide.atpn_warn_qesitm,
                },
                { q: "복용 중 특별히 주의해야 할 사항", a: guideData.guide.atpn_qesitm },
                { q: "주의해야 할 음식과 약물", a: guideData.guide.intrc_qesitm },
                { q: "나타날 수 있는 이상반응", a: guideData.guide.se_qesitm },
                { q: "보관 방법", a: guideData.guide.deposit_method_qesitm },
              ]
                .filter((row) => Boolean(row.a))
                .map((row) => (
                  <div
                    key={row.q}
                    className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs"
                  >
                    <h3 className="flex items-center gap-2.5 text-sm font-bold text-slate-900">
                      <span className="flex h-6 w-6 items-center justify-center rounded-lg bg-blue-50">
                        <span className="h-2 w-2 rounded-full bg-blue-600" />
                      </span>
                      {row.q}
                    </h3>
                    <p className="mt-3 whitespace-pre-line pl-8 text-sm leading-relaxed text-slate-700">
                      {row.a}
                    </p>
                  </div>
                ))}
            </div>
          ) : (
            <div className="space-y-3">
              <div className="rounded-xl border border-blue-100 bg-blue-50/70 px-4 py-3 text-xs text-blue-800">
                식약처 e약은요 등록 대상이 아닌 전문의약품입니다. 허가사항 핵심 요약을 대신 표시합니다.
              </div>
              {(sectionsData?.items ?? [])
                .filter((s) => s.section_group === "SUMMARY")
                .slice(0, 4)
                .map((s) => (
                  <div
                    key={`${s.doc_type}-${s.section_seq}`}
                    className="rounded-2xl border border-slate-200 bg-white p-5"
                  >
                    <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900">
                      <span className="h-2 w-2 rounded-full bg-blue-600" />
                      {s.section_title}
                    </h3>
                    <p className="mt-2 whitespace-pre-line text-sm leading-relaxed text-slate-700">
                      {s.content}
                    </p>
                  </div>
                ))}
            </div>
          )}
        </div>
      )}

      {tab === "dur" && (
        <div className="space-y-6">
          <div>
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-lg font-bold text-slate-900">DUR 점검 정보</h2>
              <span className="text-xs text-slate-400">의약품안전사용서비스(DUR) 고시 기준</span>
            </div>

            <div className="divide-y divide-slate-100 overflow-hidden rounded-2xl border border-slate-200 bg-white">
              {/* 병용금기 행 */}
              <div className="flex flex-col justify-between gap-2 px-5 py-4 sm:flex-row sm:items-center">
                <span className="w-32 shrink-0 text-sm font-bold text-slate-900">병용금기</span>
                <p className="flex-1 text-sm text-slate-600">
                  {master.dur_combo_count > 0
                    ? `총 ${master.dur_combo_count}개 성분과 병용금기 기준이 등록되어 있습니다.`
                    : "현재 등록된 병용금기 성분이 없습니다."}
                </p>
                <span
                  className={`shrink-0 rounded-full px-3 py-1 text-xs font-bold ${
                    master.dur_combo_count > 0
                      ? "bg-red-100 text-red-700"
                      : "bg-slate-100 text-slate-500"
                  }`}
                >
                  {master.dur_combo_count > 0 ? `${master.dur_combo_count}건 주의` : "해당 없음"}
                </span>
              </div>

              {/* 나머지 DUR 7종 행 */}
              {DUR_STANDARD_ROWS.map((row) => {
                const matched = dur_details.filter((d) => d.dur_type === row.key);
                return (
                  <div
                    key={row.key}
                    className="flex flex-col justify-between gap-2 px-5 py-4 sm:flex-row sm:items-center"
                  >
                    <span className="w-32 shrink-0 text-sm font-bold text-slate-900">
                      {row.label}
                    </span>
                    <div className="flex-1 space-y-1 text-sm text-slate-600">
                      {matched.length === 0 ? (
                        <span>{row.empty}</span>
                      ) : (
                        matched.map((m, idx) => (
                          <p key={idx} className="text-slate-800">
                            {m.prohbt_content || m.effect_name || m.sers_name || m.ingr_name}
                            {m.remark ? ` (${m.remark})` : ""}
                          </p>
                        ))
                      )}
                    </div>
                    <span
                      className={`shrink-0 rounded-full px-3 py-1 text-xs font-bold ${
                        matched.length > 0
                          ? "bg-amber-100 text-amber-800"
                          : "bg-slate-100 text-slate-500"
                      }`}
                    >
                      {matched.length > 0 ? `${matched.length}건 해당` : "해당 없음"}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>

          {interData && interData.combo_ingredients.length > 0 && (
            <div className="rounded-2xl border border-slate-200 bg-white p-5">
              <h3 className="mb-3 flex items-center gap-2 text-base font-bold text-slate-900">
                <ShieldAlert className="h-5 w-5 text-red-600" />
                병용금기 상대 성분 ({interData.ingredient_count}건) · 국내 유통 상대 품목 (
                {interData.drug_count}건+)
              </h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-200 text-slate-500">
                    <tr>
                      <th className="py-2 pr-3">상대 성분</th>
                      <th className="py-2 pr-3">약효군</th>
                      <th className="py-2">금기 사유</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {interData.combo_ingredients.map((c, idx) => (
                      <tr key={`${c.target_ingr_code}-${idx}`}>
                        <td className="py-2.5 pr-3 font-semibold text-slate-900">
                          {c.target_ingr_kor_name}
                          <div className="font-normal text-slate-400">{c.target_ingr_eng_name}</div>
                        </td>
                        <td className="py-2.5 pr-3 text-slate-600">{c.target_class ?? "-"}</td>
                        <td className="py-2.5 text-red-700">{c.prohbt_content ?? "-"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {tab === "alternatives" && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-lg font-bold text-slate-900">대체가능 의약품 및 약가 비교</h2>
            <div className="flex flex-wrap gap-1.5">
              {[
                { key: "", label: "전체" },
                { key: "SAME_INGR_EXACT", label: "동일함량" },
                { key: "SAME_INGR_BASE", label: "동일성분(타함량)" },
                { key: "SAME_INGR_ATC7", label: "동일 ATC7" },
                { key: "SAME_EFFICACY_ATC4", label: "동일 약효군(ATC4)" },
              ].map((f) => (
                <button
                  key={f.key}
                  type="button"
                  onClick={() => setAltFilter(f.key)}
                  className={`rounded-full px-3 py-1 text-xs font-semibold ${
                    altFilter === f.key
                      ? "bg-blue-600 text-white"
                      : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                  }`}
                >
                  {f.label}
                </button>
              ))}
            </div>
          </div>

          {altLoading ? (
            <div className="h-40 animate-pulse rounded-2xl bg-white" />
          ) : !altData || altData.items.length === 0 ? (
            <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
              조건에 맞는 정상 유통 대체 의약품이 없습니다.
            </div>
          ) : (
            <div className="divide-y divide-slate-100 overflow-hidden rounded-2xl border border-slate-200 bg-white">
              {altData.items.map((a) => (
                <Link
                  key={`${a.alt_type}-${a.alt_item_seq}`}
                  to={`/drugs/${a.alt_item_seq}`}
                  className="flex items-center justify-between gap-4 px-5 py-3.5 transition hover:bg-blue-50/40"
                >
                  <div className="flex min-w-0 items-center gap-3">
                    <DrugThumb src={a.alt_item_image} alt={a.alt_item_name} size="sm" />
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="truncate text-sm font-bold text-slate-900">
                          {a.alt_item_name}
                        </span>
                        {a.alt_is_comp_drug && (
                          <span className="rounded bg-indigo-50 px-1.5 py-0.5 text-[10px] font-bold text-indigo-700">
                            대조
                          </span>
                        )}
                        {a.alt_is_bioeq && (
                          <span className="rounded bg-teal-50 px-1.5 py-0.5 text-[10px] font-bold text-teal-700">
                            생동
                          </span>
                        )}
                      </div>
                      <p className="truncate text-xs text-slate-500">
                        {a.alt_entp_name} · {a.alt_hira_ingr_summary ?? a.alt_type}
                      </p>
                    </div>
                  </div>
                  <div className="shrink-0 text-right">
                    <div className="text-sm font-bold text-slate-800">
                      {formatPrice(a.alt_max_price)}
                    </div>
                    {a.price_diff !== null && a.price_diff !== 0 && (
                      <div
                        className={`text-xs font-semibold ${
                          a.price_diff < 0 ? "text-emerald-600" : "text-rose-600"
                        }`}
                      >
                        {a.price_diff > 0 ? `+${a.price_diff.toLocaleString()}` : a.price_diff.toLocaleString()}원
                      </div>
                    )}
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>
      )}

      {tab === "organ" && (
        <div className="space-y-4">
          <h2 className="text-lg font-bold text-slate-900">신장애 · 간장애 용량조절 및 주의 발췌</h2>
          {!organData || organData.items.length === 0 ? (
            <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
              허가사항 내 별도 신장애·간장애 발췌 문단이 없습니다.
            </div>
          ) : (
            organData.items.map((o) => (
              <div
                key={`${o.doc_type}-${o.section_seq}`}
                className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5"
              >
                <h3 className="text-sm font-bold text-slate-900">{o.section_title}</h3>
                {o.renal_snippet && (
                  <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-3.5 text-sm leading-relaxed text-amber-950">
                    <span className="mb-1 block text-xs font-bold text-amber-800">신장애 관련</span>
                    {o.renal_snippet}
                  </div>
                )}
                {o.hepatic_snippet && (
                  <div className="rounded-xl border border-sky-200 bg-sky-50/70 p-3.5 text-sm leading-relaxed text-sky-950">
                    <span className="mb-1 block text-xs font-bold text-sky-800">간장애 관련</span>
                    {o.hepatic_snippet}
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      )}

      {tab === "diseases" && (
        <div className="space-y-4">
          <h2 className="text-lg font-bold text-slate-900">
            연관 KCD 상병코드 ({diseaseData?.count ?? 0}건)
          </h2>
          {!diseaseData || diseaseData.items.length === 0 ? (
            <div className="rounded-2xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
              자동 매핑된 연관 상병코드가 없습니다.
            </div>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {diseaseData.items.map((d) => (
                <Link
                  key={d.sick_cd}
                  to={`/diseases?code=${encodeURIComponent(d.sick_cd)}`}
                  className="rounded-2xl border border-slate-200 bg-white p-4 transition hover:border-blue-300 hover:bg-blue-50/30"
                >
                  <div className="flex items-center justify-between">
                    <span className="rounded-md bg-blue-50 px-2 py-0.5 font-mono text-xs font-bold text-blue-700">
                      {d.sick_cd}
                    </span>
                    <span className="text-[11px] text-slate-400">
                      매칭 “{d.matched_term}”
                    </span>
                  </div>
                  <p className="mt-2 text-sm font-bold text-slate-900">{d.sick_kor_name}</p>
                  {d.sick_eng_name && (
                    <p className="mt-0.5 truncate text-xs text-slate-400">{d.sick_eng_name}</p>
                  )}
                </Link>
              ))}
            </div>
          )}
        </div>
      )}

      {tab === "price" && (
        <div className="space-y-6">
          <div className="rounded-2xl border border-slate-200 bg-white p-5">
            <h2 className="mb-3 text-base font-bold text-slate-900">
              포장단위 · 13자리 표준코드 ({packages.length}건)
            </h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 text-slate-500">
                  <tr>
                    <th className="py-2 pr-3">표준바코드</th>
                    <th className="py-2 pr-3">보험코드</th>
                    <th className="py-2 pr-3">포장수량</th>
                    <th className="py-2 pr-3">급여구분</th>
                    <th className="py-2">상한가</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {packages.map((p) => (
                    <tr key={p.kd_barcode}>
                      <td className="py-2 pr-3 font-mono font-semibold text-slate-800">
                        {p.kd_barcode}
                      </td>
                      <td className="py-2 pr-3 font-mono text-slate-600">{p.edi_code ?? "-"}</td>
                      <td className="py-2 pr-3 text-slate-700">{p.pack_total_qty ?? "-"}</td>
                      <td className="py-2 pr-3 text-slate-600">{p.hira_pay_type ?? "-"}</td>
                      <td className="py-2 font-semibold text-blue-700">
                        {formatPrice(p.hira_max_price)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-5">
            <h2 className="mb-3 text-base font-bold text-slate-900">
              보험 상한가 변천사 ({priceData?.count ?? 0}건)
            </h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 text-slate-500">
                  <tr>
                    <th className="py-2 pr-3">적용일자</th>
                    <th className="py-2 pr-3">보험코드</th>
                    <th className="py-2 pr-3">급여구분</th>
                    <th className="py-2 pr-3">상한가</th>
                    <th className="py-2">규격/단위</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(priceData?.items ?? []).map((h, i) => (
                    <tr key={`${h.edi_code}-${h.apply_start_date}-${i}`}>
                      <td className="py-2 pr-3 font-mono text-slate-700">{h.apply_start_date}</td>
                      <td className="py-2 pr-3 font-mono text-slate-600">{h.edi_code}</td>
                      <td className="py-2 pr-3 text-slate-700">{h.pay_type ?? "-"}</td>
                      <td className="py-2 pr-3 font-semibold text-slate-900">
                        {formatPrice(h.max_price)}
                      </td>
                      <td className="py-2 text-slate-500">
                        {h.spec ?? "-"} {h.unit ?? ""}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
