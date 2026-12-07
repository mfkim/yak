import type {
    DiseaseDrugsResponse,
    DiseaseSearchResponse,
    DrugAlternative,
    DrugDetailResponse,
    DrugDiseaseLink,
    DrugGuide,
    DrugMonograph,
    DrugSearchResponse,
    DrugSection,
    DrugSuggestItem,
    DurComboDrugItem,
    DurComboItem,
    HealthResponse,
    OrganDosingItem,
    PillIdentifyResponse,
    PillOptionsResponse,
    PriceHistoryItem,
    SafetyCheckResponse,
} from "../types/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
    const res = await fetch(path, {
        headers: {"Content-Type": "application/json", ...init?.headers},
        ...init,
    });
    if (!res.ok) {
        const detail = await res.text().catch(() => res.statusText);
        throw new Error(`API ${res.status}: ${detail}`);
    }
    return (await res.json()) as T;
}

function qs(params: Record<string, string | number | boolean | undefined | null>): string {
    const sp = new URLSearchParams();
    for (const [k, v] of Object.entries(params)) {
        if (v !== undefined && v !== null && String(v).trim() !== "") {
            sp.set(k, String(v));
        }
    }
    const s = sp.toString();
    return s ? `?${s}` : "";
}

export const api = {
    health: () => request<HealthResponse>("/health"),

    searchDrugs: (params: {
        q?: string;
        cancel_name?: string;
        etc_otc?: string;
        pay_type?: string;
        has_monograph?: boolean;
        exclude_additive?: string;
        page?: number;
        size?: number;
    }) => request<DrugSearchResponse>(`/api/v1/drugs/search${qs(params)}`),

    suggestDrugs: (q: string, limit = 8) =>
        request<DrugSuggestItem[]>(`/api/v1/drugs/suggest${qs({q, limit})}`),

    getDrugDetail: (itemSeq: string) =>
        request<DrugDetailResponse>(`/api/v1/drugs/${encodeURIComponent(itemSeq)}`),

    getDrugSections: (itemSeq: string, group?: "SUMMARY" | "DETAIL") =>
        request<{ item_seq: string; count: number; items: DrugSection[] }>(
            `/api/v1/drugs/${encodeURIComponent(itemSeq)}/sections${qs({group})}`,
        ),

    getDrugOrganDosing: (itemSeq: string) =>
        request<{ item_seq: string; count: number; items: OrganDosingItem[] }>(
            `/api/v1/drugs/${encodeURIComponent(itemSeq)}/organ-dosing`,
        ),

    getDrugMonographs: (itemSeq: string) =>
        request<{ item_seq: string; count: number; items: DrugMonograph[] }>(
            `/api/v1/drugs/${encodeURIComponent(itemSeq)}/monographs`,
        ),

    getDrugGuide: (itemSeq: string) =>
        request<{ item_seq: string; has_guide: boolean; guide: DrugGuide | null }>(
            `/api/v1/drugs/${encodeURIComponent(itemSeq)}/guide`,
        ),

    getDrugAlternatives: (itemSeq: string, altType?: string, limit = 60) =>
        request<{ item_seq: string; count: number; items: DrugAlternative[] }>(
            `/api/v1/drugs/${encodeURIComponent(itemSeq)}/alternatives${qs({
                alt_type: altType,
                limit,
            })}`,
        ),

    getDrugPriceHistory: (itemSeq: string) =>
        request<{ item_seq: string; count: number; items: PriceHistoryItem[] }>(
            `/api/v1/drugs/${encodeURIComponent(itemSeq)}/price-history`,
        ),

    getDrugInteractions: (itemSeq: string, drugLimit = 100) =>
        request<{
            item_seq: string;
            ingredient_count: number;
            drug_count: number;
            combo_ingredients: DurComboItem[];
            combo_drugs: DurComboDrugItem[];
        }>(
            `/api/v1/drugs/${encodeURIComponent(itemSeq)}/interactions${qs({
                drug_limit: drugLimit,
            })}`,
        ),

    getDrugDiseases: (itemSeq: string) =>
        request<{ item_seq: string; count: number; items: DrugDiseaseLink[] }>(
            `/api/v1/drugs/${encodeURIComponent(itemSeq)}/diseases`,
        ),

    getPillOptions: () => request<PillOptionsResponse>("/api/v1/pills/options"),

    identifyPills: (params: {
        shape?: string;
        color?: string;
        imprint?: string;
        line?: string;
        page?: number;
        size?: number;
    }) => request<PillIdentifyResponse>(`/api/v1/pills/identify${qs(params)}`),

    checkSafety: (itemSeqs: string[]) =>
        request<SafetyCheckResponse>("/api/v1/safety/check", {
            method: "POST",
            body: JSON.stringify({item_seqs: itemSeqs}),
        }),

    searchDiseases: (q: string, page = 1, size = 20) =>
        request<DiseaseSearchResponse>(`/api/v1/diseases/search${qs({q, page, size})}`),

    getDrugsByDisease: (sickCd: string, page = 1, size = 20, cancelName = "정상") =>
        request<DiseaseDrugsResponse>(
            `/api/v1/diseases/${encodeURIComponent(sickCd)}/drugs${qs({
                page,
                size,
                cancel_name: cancelName,
            })}`,
        ),
};
