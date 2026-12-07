import {create} from "zustand";
import {persist} from "zustand/middleware";

export interface BasketDrug {
    item_seq: string;
    item_name: string;
    entp_name?: string | null;
    etc_otc_code?: string | null;
    item_image?: string | null;
}

interface BasketState {
    basket: BasketDrug[];
    bookmarks: BasketDrug[];
    toggleBasket: (drug: BasketDrug) => void;
    removeBasket: (itemSeq: string) => void;
    clearBasket: () => void;
    hasInBasket: (itemSeq: string) => boolean;
    toggleBookmark: (drug: BasketDrug) => void;
    hasBookmark: (itemSeq: string) => boolean;
}

export const useBasketStore = create<BasketState>()(
    persist(
        (set, get) => ({
            basket: [],
            bookmarks: [],
            toggleBasket: (drug) =>
                set((state) => {
                    const exists = state.basket.some((d) => d.item_seq === drug.item_seq);
                    if (exists) {
                        return {basket: state.basket.filter((d) => d.item_seq !== drug.item_seq)};
                    }
                    if (state.basket.length >= 30) return state;
                    return {basket: [...state.basket, drug]};
                }),
            removeBasket: (itemSeq) =>
                set((state) => ({
                    basket: state.basket.filter((d) => d.item_seq !== itemSeq),
                })),
            clearBasket: () => set({basket: []}),
            hasInBasket: (itemSeq) => get().basket.some((d) => d.item_seq === itemSeq),
            toggleBookmark: (drug) =>
                set((state) => {
                    const exists = state.bookmarks.some((d) => d.item_seq === drug.item_seq);
                    return {
                        bookmarks: exists
                            ? state.bookmarks.filter((d) => d.item_seq !== drug.item_seq)
                            : [drug, ...state.bookmarks],
                    };
                }),
            hasBookmark: (itemSeq) => get().bookmarks.some((d) => d.item_seq === itemSeq),
        }),
        {name: "yak-clinical-basket-v1"},
    ),
);
