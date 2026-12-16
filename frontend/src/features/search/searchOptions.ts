export const SEARCH_FLAG_FILTERS = [
  { key: "bioeq", label: "생동성 인정" },
  { key: "safety_otc", label: "안전상비약" },
  { key: "bundle", label: "위수탁 묶음" },
  { key: "patent", label: "등재특허" },
  { key: "monograph", label: "FDA 모노그래프" },
  { key: "pregnancy", label: "임부금기" },
  { key: "safety_letter", label: "안전성 서한" },
  { key: "recall", label: "활성 회수" },
  { key: "rare", label: "희귀의약품" },
  { key: "narcotic", label: "마약류" },
] as const;

export type SearchFlagKey = (typeof SEARCH_FLAG_FILTERS)[number]["key"];
