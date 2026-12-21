import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { WatchlistScopePayload } from "@/api/types";

// 기본 티어 상수 (향후 B2B/Pro 티어 확장 시 서버 사용자 프로필 상한으로 치환 가능)
export const MAX_WATCHLIST_DRUGS = 300;
export const MAX_WATCHLIST_INGREDIENTS = 50;
export const MAX_WATCHLIST_COMPANIES = 50;

export interface WatchlistDrugItem {
  item_seq: string;
  item_name: string;
  entp_name?: string | null;
  edi_code?: string | null;
  ingr_code?: string | null;
  etc_otc_name?: string | null;
  added_at: string;
}

export interface WatchlistIngredientItem {
  ingr_code: string;
  label: string;
  added_at: string;
}

export interface WatchlistCompanyItem {
  company_key: string;
  display_name: string;
  biz_reg_no?: string | null;
  entp_names: string[];
  added_at: string;
}

export interface WatchlistSnapshotV1 {
  schema_version: 1;
  exported_at: string;
  updated_at: string;
  drugs: WatchlistDrugItem[];
  ingredients: WatchlistIngredientItem[];
  companies: WatchlistCompanyItem[];
}

export interface WatchlistBatchResult {
  added: number;
  skippedDuplicate: number;
  skippedLimit: number;
}

export interface WatchlistImportResult {
  ok: boolean;
  addedDrugs: number;
  addedIngredients: number;
  addedCompanies: number;
  error?: string;
}

type NewDrugInput = Omit<WatchlistDrugItem, "added_at">;
type NewIngredientInput = Omit<WatchlistIngredientItem, "added_at">;
type NewCompanyInput = Omit<WatchlistCompanyItem, "added_at">;

interface WatchlistState {
  drugs: WatchlistDrugItem[];
  ingredients: WatchlistIngredientItem[];
  companies: WatchlistCompanyItem[];
  updatedAt: string;

  toggleDrug: (drug: NewDrugInput) => "added" | "removed" | "limit";
  addManyDrugs: (drugs: NewDrugInput[]) => WatchlistBatchResult;
  removeDrug: (itemSeq: string) => void;

  toggleIngredient: (ingr: NewIngredientInput) => "added" | "removed" | "limit";
  removeIngredient: (ingrCode: string) => void;

  toggleCompany: (company: NewCompanyInput) => "added" | "removed" | "limit";
  removeCompany: (companyKey: string) => void;

  clearAll: () => void;
  exportSnapshot: () => WatchlistSnapshotV1;
  importSnapshot: (
    raw: unknown,
    mode?: "merge" | "replace",
  ) => WatchlistImportResult;
  toApiScope: () => WatchlistScopePayload;
}

function nowIso(): string {
  return new Date().toISOString();
}

function isRecord(val: unknown): val is Record<string, unknown> {
  return typeof val === "object" && val !== null && !Array.isArray(val);
}

function sanitizeDrugs(raw: unknown): WatchlistDrugItem[] {
  if (!Array.isArray(raw)) return [];
  const seen = new Set<string>();
  const out: WatchlistDrugItem[] = [];
  for (const row of raw) {
    if (!isRecord(row)) continue;
    const seq = typeof row.item_seq === "string" ? row.item_seq.trim() : "";
    const name = typeof row.item_name === "string" ? row.item_name.trim() : "";
    if (!seq || !name || seen.has(seq)) continue;
    seen.add(seq);
    out.push({
      item_seq: seq,
      item_name: name,
      entp_name: typeof row.entp_name === "string" ? row.entp_name : null,
      edi_code: typeof row.edi_code === "string" ? row.edi_code : null,
      ingr_code: typeof row.ingr_code === "string" ? row.ingr_code : null,
      etc_otc_name:
        typeof row.etc_otc_name === "string" ? row.etc_otc_name : null,
      added_at: typeof row.added_at === "string" ? row.added_at : nowIso(),
    });
    if (out.length >= MAX_WATCHLIST_DRUGS) break;
  }
  return out;
}

function sanitizeIngredients(raw: unknown): WatchlistIngredientItem[] {
  if (!Array.isArray(raw)) return [];
  const seen = new Set<string>();
  const out: WatchlistIngredientItem[] = [];
  for (const row of raw) {
    if (!isRecord(row)) continue;
    const code =
      typeof row.ingr_code === "string"
        ? row.ingr_code.trim().toUpperCase()
        : "";
    const label = typeof row.label === "string" ? row.label.trim() : code;
    if (!code || seen.has(code)) continue;
    seen.add(code);
    out.push({
      ingr_code: code,
      label: label || code,
      added_at: typeof row.added_at === "string" ? row.added_at : nowIso(),
    });
    if (out.length >= MAX_WATCHLIST_INGREDIENTS) break;
  }
  return out;
}

function sanitizeCompanies(raw: unknown): WatchlistCompanyItem[] {
  if (!Array.isArray(raw)) return [];
  const seen = new Set<string>();
  const out: WatchlistCompanyItem[] = [];
  for (const row of raw) {
    if (!isRecord(row)) continue;
    const key =
      typeof row.company_key === "string" ? row.company_key.trim() : "";
    const displayName =
      typeof row.display_name === "string" ? row.display_name.trim() : "";
    if (!key || !displayName || seen.has(key)) continue;
    seen.add(key);
    const entpNames = Array.isArray(row.entp_names)
      ? row.entp_names
          .filter((x): x is string => typeof x === "string" && x.trim() !== "")
          .map((x) => x.trim())
      : [displayName];
    out.push({
      company_key: key,
      display_name: displayName,
      biz_reg_no: typeof row.biz_reg_no === "string" ? row.biz_reg_no : null,
      entp_names: entpNames.length > 0 ? entpNames : [displayName],
      added_at: typeof row.added_at === "string" ? row.added_at : nowIso(),
    });
    if (out.length >= MAX_WATCHLIST_COMPANIES) break;
  }
  return out;
}

export const useWatchlistStore = create<WatchlistState>()(
  persist(
    (set, get) => ({
      drugs: [],
      ingredients: [],
      companies: [],
      updatedAt: nowIso(),

      toggleDrug: (drug) => {
        const cur = get().drugs;
        if (cur.some((i) => i.item_seq === drug.item_seq)) {
          set({
            drugs: cur.filter((i) => i.item_seq !== drug.item_seq),
            updatedAt: nowIso(),
          });
          return "removed";
        }
        if (cur.length >= MAX_WATCHLIST_DRUGS) {
          return "limit";
        }
        set({
          drugs: [{ ...drug, added_at: nowIso() }, ...cur],
          updatedAt: nowIso(),
        });
        return "added";
      },

      addManyDrugs: (incoming) => {
        const cur = get().drugs;
        const seen = new Set(cur.map((i) => i.item_seq));
        const addedItems: WatchlistDrugItem[] = [];
        let skippedDuplicate = 0;
        let skippedLimit = 0;
        const ts = nowIso();

        for (const item of incoming) {
          if (seen.has(item.item_seq)) {
            skippedDuplicate += 1;
            continue;
          }
          if (cur.length + addedItems.length >= MAX_WATCHLIST_DRUGS) {
            skippedLimit += 1;
            continue;
          }
          seen.add(item.item_seq);
          addedItems.push({ ...item, added_at: ts });
        }

        if (addedItems.length > 0) {
          set({
            drugs: [...addedItems, ...cur],
            updatedAt: ts,
          });
        }
        return {
          added: addedItems.length,
          skippedDuplicate,
          skippedLimit,
        };
      },

      removeDrug: (itemSeq) =>
        set((state) => ({
          drugs: state.drugs.filter((i) => i.item_seq !== itemSeq),
          updatedAt: nowIso(),
        })),

      toggleIngredient: (ingr) => {
        const code = ingr.ingr_code.trim().toUpperCase();
        if (!code) return "removed";
        const cur = get().ingredients;
        if (cur.some((i) => i.ingr_code === code)) {
          set({
            ingredients: cur.filter((i) => i.ingr_code !== code),
            updatedAt: nowIso(),
          });
          return "removed";
        }
        if (cur.length >= MAX_WATCHLIST_INGREDIENTS) {
          return "limit";
        }
        set({
          ingredients: [
            { ingr_code: code, label: ingr.label.trim() || code, added_at: nowIso() },
            ...cur,
          ],
          updatedAt: nowIso(),
        });
        return "added";
      },

      removeIngredient: (ingrCode) =>
        set((state) => ({
          ingredients: state.ingredients.filter(
            (i) => i.ingr_code !== ingrCode.trim().toUpperCase(),
          ),
          updatedAt: nowIso(),
        })),

      toggleCompany: (company) => {
        const key = company.company_key.trim();
        if (!key) return "removed";
        const cur = get().companies;
        if (cur.some((c) => c.company_key === key)) {
          set({
            companies: cur.filter((c) => c.company_key !== key),
            updatedAt: nowIso(),
          });
          return "removed";
        }
        if (cur.length >= MAX_WATCHLIST_COMPANIES) {
          return "limit";
        }
        set({
          companies: [
            {
              ...company,
              company_key: key,
              entp_names:
                company.entp_names.length > 0
                  ? company.entp_names
                  : [company.display_name],
              added_at: nowIso(),
            },
            ...cur,
          ],
          updatedAt: nowIso(),
        });
        return "added";
      },

      removeCompany: (companyKey) =>
        set((state) => ({
          companies: state.companies.filter((c) => c.company_key !== companyKey),
          updatedAt: nowIso(),
        })),

      clearAll: () =>
        set({
          drugs: [],
          ingredients: [],
          companies: [],
          updatedAt: nowIso(),
        }),

      exportSnapshot: () => {
        const s = get();
        return {
          schema_version: 1,
          exported_at: nowIso(),
          updated_at: s.updatedAt,
          drugs: s.drugs,
          ingredients: s.ingredients,
          companies: s.companies,
        };
      },

      importSnapshot: (raw, mode = "merge") => {
        if (!isRecord(raw)) {
          return {
            ok: false,
            addedDrugs: 0,
            addedIngredients: 0,
            addedCompanies: 0,
            error: "올바른 JSON 백업 파일 형식이 아닙니다.",
          };
        }
        const incDrugs = sanitizeDrugs(raw.drugs);
        const incIngrs = sanitizeIngredients(raw.ingredients);
        const incComps = sanitizeCompanies(raw.companies);

        if (
          incDrugs.length === 0 &&
          incIngrs.length === 0 &&
          incComps.length === 0
        ) {
          return {
            ok: false,
            addedDrugs: 0,
            addedIngredients: 0,
            addedCompanies: 0,
            error: "가져올 관심 품목·성분·제약사 항목이 없습니다.",
          };
        }

        if (mode === "replace") {
          set({
            drugs: incDrugs,
            ingredients: incIngrs,
            companies: incComps,
            updatedAt: nowIso(),
          });
          return {
            ok: true,
            addedDrugs: incDrugs.length,
            addedIngredients: incIngrs.length,
            addedCompanies: incComps.length,
          };
        }

        const cur = get();
        const seenDrugs = new Set(cur.drugs.map((d) => d.item_seq));
        const newDrugs = incDrugs
          .filter((d) => !seenDrugs.has(d.item_seq))
          .slice(0, Math.max(0, MAX_WATCHLIST_DRUGS - cur.drugs.length));

        const seenIngrs = new Set(cur.ingredients.map((i) => i.ingr_code));
        const newIngrs = incIngrs
          .filter((i) => !seenIngrs.has(i.ingr_code))
          .slice(
            0,
            Math.max(0, MAX_WATCHLIST_INGREDIENTS - cur.ingredients.length),
          );

        const seenComps = new Set(cur.companies.map((c) => c.company_key));
        const newComps = incComps
          .filter((c) => !seenComps.has(c.company_key))
          .slice(
            0,
            Math.max(0, MAX_WATCHLIST_COMPANIES - cur.companies.length),
          );

        set({
          drugs: [...newDrugs, ...cur.drugs],
          ingredients: [...newIngrs, ...cur.ingredients],
          companies: [...newComps, ...cur.companies],
          updatedAt: nowIso(),
        });
        return {
          ok: true,
          addedDrugs: newDrugs.length,
          addedIngredients: newIngrs.length,
          addedCompanies: newComps.length,
        };
      },

      toApiScope: () => {
        const s = get();
        const companyKeys: string[] = [];
        const entpNames: string[] = [];
        const seenKeys = new Set<string>();
        const seenNames = new Set<string>();

        for (const c of s.companies) {
          const k = (c.biz_reg_no ?? c.company_key).trim();
          if (k && !seenKeys.has(k)) {
            seenKeys.add(k);
            companyKeys.push(k);
          }
          for (const nm of c.entp_names) {
            const clean = nm.trim();
            if (clean && !seenNames.has(clean)) {
              seenNames.add(clean);
              entpNames.push(clean);
            }
          }
        }

        return {
          item_seqs: s.drugs.map((d) => d.item_seq),
          ingr_codes: s.ingredients.map((i) => i.ingr_code),
          company_keys: companyKeys,
          entp_names: entpNames,
        };
      },
    }),
    {
      name: "yak-watchlist-v1",
      version: 1,
      partialize: (state) => ({
        drugs: state.drugs,
        ingredients: state.ingredients,
        companies: state.companies,
        updatedAt: state.updatedAt,
      }),
    },
  ),
);
