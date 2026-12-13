export const SEARCH_FLAG_FILTERS = [
  { key: "bioeq", label: "생동성 인정" },
  { key: "monograph", label: "FDA 모노그래프" },
  { key: "pregnancy", label: "임부금기 DUR" },
  { key: "recall", label: "활성 회수" },
  { key: "rare", label: "희귀의약품" },
  { key: "narcotic", label: "마약류" },
  { key: "rmp", label: "RMP 대상" },
] as const;

export type SearchFlagKey = (typeof SEARCH_FLAG_FILTERS)[number]["key"];
