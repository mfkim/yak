import { create } from "zustand";
import { persist } from "zustand/middleware";

export const MAX_COMPARE_ITEMS = 5;
export const MAX_DUR_ITEMS = 20;

export interface TrayDrugItem {
  item_seq: string;
  item_name: string;
  entp_name?: string | null;
  etc_otc_name?: string | null;
  item_image?: string | null;
}

export interface BatchAddResult {
  added: number;
  skippedDuplicate: number;
  skippedLimit: number;
}

interface TrayState {
  compareItems: TrayDrugItem[];
  durItems: TrayDrugItem[];
  toggleCompare: (drug: TrayDrugItem) => "added" | "removed" | "limit";
  addManyCompare: (drugs: TrayDrugItem[]) => BatchAddResult;
  replaceCompare: (drugs: TrayDrugItem[]) => void;
  removeCompare: (itemSeq: string) => void;
  clearCompare: () => void;
  toggleDur: (drug: TrayDrugItem) => "added" | "removed" | "limit";
  addManyDur: (drugs: TrayDrugItem[]) => BatchAddResult;
  replaceDur: (drugs: TrayDrugItem[]) => void;
  removeDur: (itemSeq: string) => void;
  clearDur: () => void;
  clearAll: () => void;
}

function mergeBatchItems(
  current: TrayDrugItem[],
  incoming: TrayDrugItem[],
  maxLimit: number,
): { next: TrayDrugItem[]; result: BatchAddResult } {
  const seen = new Set(current.map((i) => i.item_seq));
  const next = [...current];
  let added = 0;
  let skippedDuplicate = 0;
  let skippedLimit = 0;

  for (const drug of incoming) {
    if (seen.has(drug.item_seq)) {
      skippedDuplicate += 1;
      continue;
    }
    if (next.length >= maxLimit) {
      skippedLimit += 1;
      continue;
    }
    seen.add(drug.item_seq);
    next.push(drug);
    added += 1;
  }

  return {
    next,
    result: { added, skippedDuplicate, skippedLimit },
  };
}

export const useTrayStore = create<TrayState>()(
  persist(
    (set, get) => ({
      compareItems: [],
      durItems: [],

      toggleCompare: (drug) => {
        const cur = get().compareItems;
        if (cur.some((i) => i.item_seq === drug.item_seq)) {
          set({ compareItems: cur.filter((i) => i.item_seq !== drug.item_seq) });
          return "removed";
        }
        if (cur.length >= MAX_COMPARE_ITEMS) {
          return "limit";
        }
        set({ compareItems: [...cur, drug] });
        return "added";
      },

      addManyCompare: (drugs) => {
        const { next, result } = mergeBatchItems(
          get().compareItems,
          drugs,
          MAX_COMPARE_ITEMS,
        );
        if (result.added > 0) {
          set({ compareItems: next });
        }
        return result;
      },

      replaceCompare: (drugs) => {
        const { next } = mergeBatchItems([], drugs, MAX_COMPARE_ITEMS);
        set({ compareItems: next });
      },

      removeCompare: (itemSeq) =>
        set((state) => ({
          compareItems: state.compareItems.filter((i) => i.item_seq !== itemSeq),
        })),

      clearCompare: () => set({ compareItems: [] }),

      toggleDur: (drug) => {
        const cur = get().durItems;
        if (cur.some((i) => i.item_seq === drug.item_seq)) {
          set({ durItems: cur.filter((i) => i.item_seq !== drug.item_seq) });
          return "removed";
        }
        if (cur.length >= MAX_DUR_ITEMS) {
          return "limit";
        }
        set({ durItems: [...cur, drug] });
        return "added";
      },

      addManyDur: (drugs) => {
        const { next, result } = mergeBatchItems(
          get().durItems,
          drugs,
          MAX_DUR_ITEMS,
        );
        if (result.added > 0) {
          set({ durItems: next });
        }
        return result;
      },

      replaceDur: (drugs) => {
        const { next } = mergeBatchItems([], drugs, MAX_DUR_ITEMS);
        set({ durItems: next });
      },

      removeDur: (itemSeq) =>
        set((state) => ({
          durItems: state.durItems.filter((i) => i.item_seq !== itemSeq),
        })),

      clearDur: () => set({ durItems: [] }),

      clearAll: () => set({ compareItems: [], durItems: [] }),
    }),
    {
      name: "yak-tray-storage-v1",
      version: 1,
    },
  ),
);
