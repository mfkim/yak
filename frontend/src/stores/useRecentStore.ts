import { create } from "zustand";
import { persist } from "zustand/middleware";

export interface RecentDrugItem {
  item_seq: string;
  item_name: string;
  entp_name?: string | null;
  etc_otc_name?: string | null;
  pay_type_label?: string | null;
  edi_code?: string | null;
  viewed_at: string;
}

export interface RecentSearchQuery {
  query: string;
  mode: "standard" | "smart";
  searched_at: string;
}

interface RecentState {
  recentDrugs: RecentDrugItem[];
  recentQueries: RecentSearchQuery[];
  recordDrug: (drug: Omit<RecentDrugItem, "viewed_at">) => void;
  removeDrug: (itemSeq: string) => void;
  clearDrugs: () => void;
  recordQuery: (query: string, mode: "standard" | "smart") => void;
  removeQuery: (query: string) => void;
  clearQueries: () => void;
}

const MAX_RECENT_DRUGS = 8;
const MAX_RECENT_QUERIES = 8;

export const useRecentStore = create<RecentState>()(
  persist(
    (set) => ({
      recentDrugs: [],
      recentQueries: [],

      recordDrug: (drug) =>
        set((state) => {
          const seq = drug.item_seq.trim();
          if (!seq || !drug.item_name.trim()) return state;
          const entry: RecentDrugItem = {
            ...drug,
            item_seq: seq,
            viewed_at: new Date().toISOString(),
          };
          const deduped = state.recentDrugs.filter((d) => d.item_seq !== seq);
          return {
            recentDrugs: [entry, ...deduped].slice(0, MAX_RECENT_DRUGS),
          };
        }),

      removeDrug: (itemSeq) =>
        set((state) => ({
          recentDrugs: state.recentDrugs.filter((d) => d.item_seq !== itemSeq),
        })),

      clearDrugs: () => set({ recentDrugs: [] }),

      recordQuery: (rawQuery, mode) =>
        set((state) => {
          const clean = rawQuery.trim();
          if (clean.length < 2) return state;
          const entry: RecentSearchQuery = {
            query: clean,
            mode,
            searched_at: new Date().toISOString(),
          };
          const deduped = state.recentQueries.filter(
            (item) => item.query.toLowerCase() !== clean.toLowerCase(),
          );
          return {
            recentQueries: [entry, ...deduped].slice(0, MAX_RECENT_QUERIES),
          };
        }),

      removeQuery: (query) =>
        set((state) => ({
          recentQueries: state.recentQueries.filter(
            (item) => item.query.toLowerCase() !== query.toLowerCase(),
          ),
        })),

      clearQueries: () => set({ recentQueries: [] }),
    }),
    {
      name: "yak-recent-v1",
      version: 1,
    },
  ),
);
