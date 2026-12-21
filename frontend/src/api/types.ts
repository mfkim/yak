import type { paths } from "./schema";

type Json200<
  P extends keyof paths,
  M extends keyof paths[P],
> = paths[P][M] extends {
  responses: { 200: { content: { "application/json": infer R } } };
}
  ? R
  : never;

type QueryOf<
  P extends keyof paths,
  M extends keyof paths[P],
> = paths[P][M] extends { parameters: { query?: infer Q } } ? NonNullable<Q> : never;

type BodyOf<
  P extends keyof paths,
  M extends keyof paths[P],
> = paths[P][M] extends {
  requestBody: { content: { "application/json": infer B } };
}
  ? B
  : never;

export type FilterMetaPayload = Json200<"/api/v1/meta/filters", "get">["data"];

export type DrugSearchQuery = QueryOf<"/api/v1/drugs", "get">;
export type DrugSearchResponse = Json200<"/api/v1/drugs", "get">;
export type DrugSearchItem = DrugSearchResponse["data"][number];
export type DrugSearchFacets = DrugSearchResponse["facets"];
export type PaginationMeta = DrugSearchResponse["pagination"];

export type DrugAutocompleteItem = Json200<
  "/api/v1/drugs/autocomplete",
  "get"
>["data"][number];

export type DrugByCodePayload = Json200<"/api/v1/drugs/by-code/{code}", "get">["data"];
export type DrugResolveCodesRequest = BodyOf<"/api/v1/drugs/resolve-codes", "post">;
export type DrugResolveCodesPayload = Json200<"/api/v1/drugs/resolve-codes", "post">["data"];
export type ResolvedCodeDrugItem = NonNullable<DrugResolveCodesPayload["resolved"]>[number];
export type DrugDispenseSignal = DrugDetail["dispense_signal"];

export type DrugCompareRequest = BodyOf<"/api/v1/drugs/compare", "post">;
export type DrugComparePayload = Json200<"/api/v1/drugs/compare", "post">["data"];

export type DrugDetail = Json200<"/api/v1/drugs/{item_seq}", "get">["data"];
export type DrugIdent = Json200<"/api/v1/drugs/{item_seq}/ident", "get">["data"];
export type DrugEasyGuide = Json200<"/api/v1/drugs/{item_seq}/easy-guide", "get">["data"];
export type DrugIngredients = Json200<
  "/api/v1/drugs/{item_seq}/ingredients",
  "get"
>["data"];
export type DrugSections = Json200<"/api/v1/drugs/{item_seq}/sections", "get">["data"];
export type DrugOrganDosing = Json200<
  "/api/v1/drugs/{item_seq}/organ-dosing",
  "get"
>["data"];
export type DrugPackages = Json200<"/api/v1/drugs/{item_seq}/packages", "get">["data"];
export type DrugPriceHistory = Json200<
  "/api/v1/drugs/{item_seq}/price-history",
  "get"
>["data"];
export type DrugAlternativesQuery = QueryOf<
  "/api/v1/drugs/{item_seq}/alternatives",
  "get"
>;
export type DrugAlternativesResponse = Json200<
  "/api/v1/drugs/{item_seq}/alternatives",
  "get"
>;
export type DrugBundlesPayload = Json200<
  "/api/v1/drugs/{item_seq}/bundles",
  "get"
>["data"];
export type DrugPatentsPayload = Json200<
  "/api/v1/drugs/{item_seq}/patents",
  "get"
>["data"];
export type DrugRevaluationsPayload = Json200<
  "/api/v1/drugs/{item_seq}/revaluations",
  "get"
>["data"];
export type DrugSafetyLettersPayload = Json200<
  "/api/v1/drugs/{item_seq}/safety-letters",
  "get"
>["data"];
export type DrugSupplyShortagesPayload = Json200<
  "/api/v1/drugs/{item_seq}/supply-shortages",
  "get"
>["data"];
export type DrugAdminDispositionsPayload = Json200<
  "/api/v1/drugs/{item_seq}/admin-dispositions",
  "get"
>["data"];
export type DrugDurPayload = Json200<"/api/v1/drugs/{item_seq}/dur", "get">["data"];
export type DrugDurComboDrugsQuery = QueryOf<
  "/api/v1/drugs/{item_seq}/dur/combo-drugs",
  "get"
>;
export type DrugDurComboDrugsResponse = Json200<
  "/api/v1/drugs/{item_seq}/dur/combo-drugs",
  "get"
>;
export type DrugDiseasesResponse = Json200<
  "/api/v1/drugs/{item_seq}/diseases",
  "get"
>;
export type DrugRecallsPayload = Json200<
  "/api/v1/drugs/{item_seq}/recalls",
  "get"
>["data"];
export type DrugMonographsPayload = Json200<
  "/api/v1/drugs/{item_seq}/monographs",
  "get"
>["data"];

export type PillIdentSearchQuery = QueryOf<"/api/v1/ident/search", "get">;
export type PillIdentSearchResponse = Json200<"/api/v1/ident/search", "get">;

export type DiseaseSearchResponse = Json200<"/api/v1/diseases/search", "get">;
export type DiseaseDrugsResponse = Json200<
  "/api/v1/diseases/{disease_code}/drugs",
  "get"
>;

export type DurCheckRequest = BodyOf<"/api/v1/dur/check", "post">;
export type DurCheckPayload = Json200<"/api/v1/dur/check", "post">["data"];

export type RecallListQuery = QueryOf<"/api/v1/recalls", "get">;
export type RecallListResponse = Json200<"/api/v1/recalls", "get">;

export type SafetyLetterListQuery = QueryOf<"/api/v1/safety-letters", "get">;
export type SafetyLetterListResponse = Json200<"/api/v1/safety-letters", "get">;

export type SupplyShortageListQuery = QueryOf<"/api/v1/supply-shortages", "get">;
export type SupplyShortageListResponse = Json200<"/api/v1/supply-shortages", "get">;

export type AdminDispositionListQuery = QueryOf<"/api/v1/admin-dispositions", "get">;
export type AdminDispositionListResponse = Json200<"/api/v1/admin-dispositions", "get">;

export type DrugMarketSpectrumPayload = Json200<"/api/v1/drugs/{item_seq}/market-spectrum", "get">["data"];
export type DrugExclusivityPayload = Json200<"/api/v1/drugs/{item_seq}/exclusivity", "get">["data"];

export type UpdatesSummaryPayload = Json200<"/api/v1/updates/summary", "get">["data"];
export type UpdatesPermitsQuery = QueryOf<"/api/v1/updates/permits", "get">;
export type UpdatesPermitsResponse = Json200<"/api/v1/updates/permits", "get">;
export type UpdatesPermitItem = UpdatesPermitsResponse["data"][number];
export type UpdatesChangesQuery = QueryOf<"/api/v1/updates/changes", "get">;
export type UpdatesChangesResponse = Json200<"/api/v1/updates/changes", "get">;
export type UpdatesChangeItem = UpdatesChangesResponse["data"][number];
export type UpdatesPricingQuery = QueryOf<"/api/v1/updates/pricing", "get">;
export type UpdatesPricingResponse = Json200<"/api/v1/updates/pricing", "get">;
export type UpdatesPricingItem = UpdatesPricingResponse["data"][number];
export type UpdatesExclusivityQuery = QueryOf<"/api/v1/updates/exclusivity", "get">;
export type UpdatesExclusivityResponse = Json200<"/api/v1/updates/exclusivity", "get">;
export type UpdatesExclusivityItem = UpdatesExclusivityResponse["data"][number];

export type CompanyListQuery = QueryOf<"/api/v1/companies", "get">;
export type CompanyListResponse = Json200<"/api/v1/companies", "get">;
export type CompanyListItem = CompanyListResponse["data"][number];
export type CompanyDetailPayload = Json200<
  "/api/v1/companies/{identifier}",
  "get"
>["data"];
export type CompanyDrugsQuery = QueryOf<
  "/api/v1/companies/{identifier}/drugs",
  "get"
>;
export type CompanyDrugsResponse = Json200<
  "/api/v1/companies/{identifier}/drugs",
  "get"
>;

export type WatchlistUpdatesRequest = BodyOf<"/api/v1/watchlist/updates", "post">;
export type WatchlistUpdatesResponse = Json200<"/api/v1/watchlist/updates", "post">;
export type WatchlistScopePayload = WatchlistUpdatesRequest["scope"];
export type WatchlistSafetyRequest = BodyOf<"/api/v1/watchlist/safety", "post">;
export type WatchlistSafetyResponse = Json200<"/api/v1/watchlist/safety", "post">;
