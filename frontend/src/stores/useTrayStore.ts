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

interface TrayState {
  compareItems: TrayDrugItem[];
  durItems: TrayDrugItem[];
  toggleCompare: (drug: TrayDrugItem) => "added" | "removed" | "limit";
  removeCompare: (itemSeq: string) => void;
  clearCompare: () => void;
  toggleDur: (drug: TrayDrugItem) => "added" | "removed" | "limit";
  removeDur: (itemSeq: string) => void;
  clearDur: () => void;
  clearAll: () => void;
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
