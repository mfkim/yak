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
export type DrugNedrugDocs = Json200<
  "/api/v1/drugs/{item_seq}/nedrug-docs",
  "get"
>["data"];
export type DrugProductionPayload = Json200<
  "/api/v1/drugs/{item_seq}/production",
  "get"
>["data"];
export type DrugChangeHistoryQuery = QueryOf<
  "/api/v1/drugs/{item_seq}/change-history",
  "get"
>;
export type DrugChangeHistoryResponse = Json200<
  "/api/v1/drugs/{item_seq}/change-history",
  "get"
>;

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

export type AtcHierarchyPayload = Json200<
  "/api/v1/atc/{atc_code}/hierarchy",
  "get"
>["data"];
export type AtcLevelNode = NonNullable<AtcHierarchyPayload["levels"]>[number];
