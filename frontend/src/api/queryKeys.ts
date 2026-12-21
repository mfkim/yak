import type {
  AdminDispositionListQuery,
  CompanyDrugsQuery,
  CompanyListQuery,
  DrugAlternativesQuery,
  DrugDurComboDrugsQuery,
  DrugSearchQuery,
  PillIdentSearchQuery,



  RecallListQuery,
  SafetyLetterListQuery,
  SupplyShortageListQuery,
  UpdatesChangesQuery,
  UpdatesExclusivityQuery,
  UpdatesPermitsQuery,
  UpdatesPricingQuery,
  WatchlistSafetyRequest,
  WatchlistUpdatesRequest,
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
    bundles: (itemSeq: string) => ["drugs", "detail", itemSeq, "bundles"] as const,
    marketSpectrum: (itemSeq: string) =>
      ["drugs", "detail", itemSeq, "market-spectrum"] as const,
    exclusivity: (itemSeq: string) =>
      ["drugs", "detail", itemSeq, "exclusivity"] as const,
    patents: (itemSeq: string) => ["drugs", "detail", itemSeq, "patents"] as const,
    revaluations: (itemSeq: string) =>
      ["drugs", "detail", itemSeq, "revaluations"] as const,
    safetyLetters: (itemSeq: string) =>
      ["drugs", "detail", itemSeq, "safety-letters"] as const,
    supplyShortages: (itemSeq: string) =>
      ["drugs", "detail", itemSeq, "supply-shortages"] as const,
    adminDispositions: (itemSeq: string) =>
      ["drugs", "detail", itemSeq, "admin-dispositions"] as const,
    dur: (itemSeq: string) => ["drugs", "detail", itemSeq, "dur"] as const,
    durComboDrugs: (itemSeq: string, params: DrugDurComboDrugsQuery) =>
      ["drugs", "detail", itemSeq, "dur-combo-drugs", params] as const,
    diseases: (
      itemSeq: string,
      q?: string,
      page = 1,
      size = 20,
      parentCode?: string,
    ) =>
      [
        "drugs",
        "detail",
        itemSeq,
        "diseases",
        { q, page, size, parentCode },
      ] as const,
    recalls: (itemSeq: string) => ["drugs", "detail", itemSeq, "recalls"] as const,
    monographs: (itemSeq: string, summaryOnly = false) =>
      ["drugs", "detail", itemSeq, "monographs", { summaryOnly }] as const,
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

  recalls: {
    list: (params: RecallListQuery) => ["recalls", "list", params] as const,
  },

  safetyLetters: {
    list: (params: SafetyLetterListQuery) =>
      ["safety-letters", "list", params] as const,
  },

  supplyShortages: {
    list: (params: SupplyShortageListQuery) =>
      ["supply-shortages", "list", params] as const,
  },

  companies: {
    list: (params: CompanyListQuery) => ["companies", "list", params] as const,
    detail: (identifier: string) =>
      ["companies", "detail", identifier] as const,
    drugs: (identifier: string, params: CompanyDrugsQuery) =>
      ["companies", "detail", identifier, "drugs", params] as const,
  },

  updates: {
    summary: () => ["updates", "summary"] as const,
    permits: (params: UpdatesPermitsQuery) =>
      ["updates", "permits", params] as const,
    changes: (params: UpdatesChangesQuery) =>
      ["updates", "changes", params] as const,
    pricing: (params: UpdatesPricingQuery) =>
      ["updates", "pricing", params] as const,
    exclusivity: (params: UpdatesExclusivityQuery) =>
      ["updates", "exclusivity", params] as const,
  },

  adminDispositions: {
    list: (params: AdminDispositionListQuery) =>
      ["admin-dispositions", "list", params] as const,
  },

  watchlist: {
    updates: (body: WatchlistUpdatesRequest) =>
      ["watchlist", "updates", body] as const,
    safety: (body: WatchlistSafetyRequest) =>
      ["watchlist", "safety", body] as const,
  },
} as const;
