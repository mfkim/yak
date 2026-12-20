import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { TrayDrugItem } from "@/stores/useTrayStore";

export interface DurHistorySummarySnapshot {
  checkedCount: number;
  comboCount: number;
  dupCount: number;
  individualCount: number;
  crushProhibitCount: number;
  hasCritical: boolean;
}

export interface DurHistoryEntry {
  id: string;
  signature: string;
  checkedAt: string;
  drugs: TrayDrugItem[];
  summary: DurHistorySummarySnapshot;
}

interface DurHistoryState {
  entries: DurHistoryEntry[];
  mergeIntoLatest: boolean;
  recordCheck: (
    drugs: TrayDrugItem[],
    summary: DurHistorySummarySnapshot,
  ) => void;
  startNewSession: () => void;
  removeEntry: (id: string) => void;
  clearHistory: () => void;
}

const MAX_HISTORY_ENTRIES = 10;
const SESSION_MERGE_WINDOW_MS = 15 * 60 * 1000;

export const useDurHistoryStore = create<DurHistoryState>()(
  persist(
    (set, get) => ({
      entries: [],
      mergeIntoLatest: false,

      recordCheck: (drugs, summary) => {
        if (drugs.length < 2) return;
        const signature = [...drugs.map((d) => d.item_seq)].sort().join(",");
        const cur = get().entries;

        // 직전 기록과 동일한 조합이면 불필요한 상태 갱신 생략
        if (cur[0]?.signature === signature) {
          return;
        }

        const nowIso = new Date().toISOString();
        const latest = cur[0];
        const incomingSet = new Set(drugs.map((d) => d.item_seq));
        const withinWindow =
          latest !== undefined &&
          Date.now() - new Date(latest.checkedAt).getTime() <
            SESSION_MERGE_WINDOW_MS;

        // 한 처방전을 1개씩 연속 스캔·추가 중일 때는 중간 단계(2종->3종->4종)를 하나로 합침
        const isSupersetUpgrade =
          get().mergeIntoLatest &&
          withinWindow &&
          latest !== undefined &&
          latest.drugs.length < drugs.length &&
          latest.drugs.every((d) => incomingSet.has(d.item_seq));

        if (isSupersetUpgrade && latest) {
          const upgraded: DurHistoryEntry = {
            ...latest,
            signature,
            checkedAt: nowIso,
            drugs,
            summary,
          };
          const rest = cur
            .slice(1)
            .filter((item) => item.signature !== signature);
          set({
            entries: [upgraded, ...rest].slice(0, MAX_HISTORY_ENTRIES),
            mergeIntoLatest: true,
          });
          return;
        }

        const newEntry: DurHistoryEntry = {
          id: `dur-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
          signature,
          checkedAt: nowIso,
          drugs,
          summary,
        };
        const deduped = cur.filter((item) => item.signature !== signature);
        set({
          entries: [newEntry, ...deduped].slice(0, MAX_HISTORY_ENTRIES),
          mergeIntoLatest: true,
        });
      },

      startNewSession: () => {
        if (get().mergeIntoLatest) {
          set({ mergeIntoLatest: false });
        }
      },

      removeEntry: (id) =>
        set((state) => ({
          entries: state.entries.filter((e) => e.id !== id),
        })),

      clearHistory: () => set({ entries: [], mergeIntoLatest: false }),
    }),
    {
      name: "yak-dur-history-v1",
      version: 1,
      partialize: (state) => ({ entries: state.entries }),
    },
  ),
);
