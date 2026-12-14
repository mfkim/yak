import type {
  DrugAlternativesQuery,
  DrugChangeHistoryQuery,
  DrugDurComboDrugsQuery,
  DrugSearchQuery,
  PillIdentSearchQuery,
  RecallListQuery,
} from "./types";

export const queryKeys = {
  metaFilters: () => ["meta", "filters"] as const,

  drugs: {
    all: () => ["drugs"] as const,
    search: (params: DrugSearchQuery) => ["drugs", "search", params] as const,
    autocomplete: (q: string, activeOnly = true) =>
      ["drugs", "autocomplete", { q, activeOnly }] as const,
    byCode: (code: string) => ["drugs", "by-code", code] as const,
    compare: (itemSeqs: string[]) => ["drugs", "compare", itemSeqs] as const,
    detail: (itemSeq: string) => ["drugs", "detail", itemSeq] as const,
    ident: (itemSeq: string) => ["drugs", "detail", itemSeq, "ident"] as const,
    easyGuide: (itemSeq: string) =>
      ["drugs", "detail", itemSeq, "easy-guide"] as const,
    ingredients: (itemSeq: string) =>
      ["drugs", "detail", itemSeq, "ingredients"] as const,
    sections: (itemSeq: string, docType?: string, organOnly?: boolean) =>
      ["drugs", "detail", itemSeq, "sections", { docType, organOnly }] as const,
    organDosing: (itemSeq: string) =>
      ["drugs", "detail", itemSeq, "organ-dosing"] as const,
    packages: (itemSeq: string) => ["drugs", "detail", itemSeq, "packages"] as const,
    priceHistory: (itemSeq: string, ediCode?: string) =>
      ["drugs", "detail", itemSeq, "price-history", { ediCode }] as const,
    alternatives: (itemSeq: string, params: DrugAlternativesQuery) =>
      ["drugs", "detail", itemSeq, "alternatives", params] as const,
    dur: (itemSeq: string) => ["drugs", "detail", itemSeq, "dur"] as const,
    durComboDrugs: (itemSeq: string, params: DrugDurComboDrugsQuery) =>
      ["drugs", "detail", itemSeq, "dur-combo-drugs", params] as const,
    diseases: (itemSeq: string, q?: string, page = 1, size = 20) =>
      ["drugs", "detail", itemSeq, "diseases", { q, page, size }] as const,
    recalls: (itemSeq: string) => ["drugs", "detail", itemSeq, "recalls"] as const,
    monographs: (itemSeq: string, summaryOnly = false) =>
      ["drugs", "detail", itemSeq, "monographs", { summaryOnly }] as const,
    nedrugDocs: (itemSeq: string) =>
      ["drugs", "detail", itemSeq, "nedrug-docs"] as const,
    production: (itemSeq: string) =>
      ["drugs", "detail", itemSeq, "production"] as const,
    changeHistory: (itemSeq: string, params: DrugChangeHistoryQuery = {}) =>
      ["drugs", "detail", itemSeq, "change-history", params] as const,
  },

  ident: {
    search: (params: PillIdentSearchQuery) => ["ident", "search", params] as const,
  },

  diseases: {
    search: (q: string, page = 1, size = 20) =>
      ["diseases", "search", { q, page, size }] as const,
    drugs: (code: string, activeOnly = true, page = 1, size = 20) =>
      ["diseases", "drugs", code, { activeOnly, page, size }] as const,
  },

  dur: {
    check: (itemSeqs: string[]) => ["dur", "check", itemSeqs] as const,
  },

  atc: {
    hierarchy: (atcCode: string) =>
      ["atc", "hierarchy", atcCode.trim().toUpperCase()] as const,
  },

  recalls: {
    list: (params: RecallListQuery) => ["recalls", "list", params] as const,
  },
} as const;
