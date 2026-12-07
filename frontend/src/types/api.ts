export interface PageMeta {
    total: number;
    page: number;
    size: number;
    total_pages: number;
}

export interface HealthResponse {
    status: string;
    db: string;
    drugs: number;
}

export interface DrugSummary {
    item_seq: string;
    item_name: string;
    item_eng_name: string | null;
    entp_name: string | null;
    etc_otc_code: string | null;
    cancel_name: string | null;
    edi_code: string | null;
    pay_type: string | null;
    max_price: number | null;
    ingr_code: string | null;
    hira_ingr_summary: string | null;
    main_ingr_eng: string | null;
    atc_code: string | null;
    item_image: string | null;
    is_bioeq: boolean;
    is_comp_drug: boolean;
    bioeq_badges: string | null;
    dur_rule_count: number;
    dur_combo_count: number;
    has_active_recall: boolean;
    has_monograph: boolean;
    disease_link_count: number;
}

export interface DrugSearchResponse {
    meta: PageMeta;
    items: DrugSummary[];
}

export interface DrugSuggestItem {
    item_seq: string;
    item_name: string;
    entp_name: string | null;
    etc_otc_code: string | null;
    main_ingr_eng: string | null;
    item_image: string | null;
}

export interface DrugMaster extends DrugSummary {
    entp_eng_name: string | null;
    item_permit_date: string | null;
    cancel_date: string | null;
    change_date: string | null;
    rare_drug_yn: string | null;
    chart: string | null;
    pack_unit: string | null;
    storage_method: string | null;
    valid_term: string | null;
    main_item_ingr: string | null;
    price_apply_date: string | null;
    hira_spec: string | null;
    hira_unit: string | null;
    sbst_psbl_type: string | null;
    edi_count: number;
    barcode_count: number;
    ingr_base_code: string | null;
    class_no: string | null;
    class_name: string | null;
    route: string | null;
    form_name: string | null;
    atc_lvl4: string | null;
    atc_name: string | null;
    drug_shape: string | null;
    color_class1: string | null;
    color_class2: string | null;
    print_front: string | null;
    print_back: string | null;
    line_front: string | null;
    line_back: string | null;
    leng_long: string | null;
    leng_short: string | null;
    thick: string | null;
    has_easy_guide: boolean;
    dur_types: string | null;
    has_dur_pregnancy: boolean;
    has_dur_age: boolean;
    has_dur_elderly: boolean;
    has_dur_dosage: boolean;
    has_dur_duration: boolean;
    has_dur_efficacy_dup: boolean;
    has_dur_split: boolean;
    recall_count: number;
    latest_recall_date: string | null;
    has_renal_info: boolean;
    has_hepatic_info: boolean;
    main_ingr_count: number;
    additive_count: number;
    monograph_count: number;
}

export interface DrugIngredient {
    item_seq: string;
    role: "MAIN" | "ADDITIVE" | string;
    raw_code: string | null;
    ingr_name: string;
    display_order: number;
}

export interface DrugMaterial {
    item_seq: string;
    seq_no: number;
    total_qty: string | null;
    ingr_name: string;
    amount: string | null;
    unit: string | null;
    standard: string | null;
    ingr_info: string | null;
}

export interface DrugPackage {
    item_seq: string;
    kd_barcode: string;
    edi_code: string | null;
    std_name: string | null;
    pack_total_qty: number | null;
    hira_pay_type: string | null;
    hira_max_price: number | null;
    hira_spec: string | null;
    hira_unit: string | null;
    sbst_psbl_type: string | null;
    apply_start_date: string | null;
    apply_end_date: string | null;
}

export interface DurDetail {
    item_seq: string;
    dur_type: string;
    type_name: string | null;
    ingr_code: string | null;
    ingr_name: string | null;
    ingr_eng_name: string | null;
    effect_name: string | null;
    sers_name: string | null;
    prohbt_content: string | null;
    remark: string | null;
    notification_date: string | null;
}

export interface DrugRecall {
    recall_key: string;
    item_seq: string;
    prduct: string | null;
    entrps: string | null;
    rtrvl_resn: string | null;
    mnfctur_no: string | null;
    command_date?: string | null;
    recall_command_date?: string | null;
    open_end_date: string | null;
    is_active: boolean;
}

export interface DrugDetailResponse {
    master: DrugMaster;
    ingredients: DrugIngredient[];
    materials: DrugMaterial[];
    packages: DrugPackage[];
    dur_details: DurDetail[];
    recalls: DrugRecall[];
}

export interface DrugSection {
    item_seq: string;
    doc_type: "EE" | "UD" | "NB" | string;
    section_seq: number;
    section_code: string;
    section_group: "SUMMARY" | "DETAIL" | string;
    section_title: string;
    content: string;
}

export interface OrganDosingItem {
    item_seq: string;
    doc_type: string;
    section_seq: number;
    section_code: string;
    section_title: string;
    has_renal_info: boolean;
    renal_snippet: string | null;
    has_hepatic_info: boolean;
    hepatic_snippet: string | null;
}

export interface DrugMonograph {
    item_seq: string;
    display_order: number;
    raw_ingr_norm: string;
    monograph_key: string;
    canonical_name: string;
    unii: string | null;
    rxcui: string | null;
    synonyms: string[] | null;
    pharm_class_epc: string[] | null;
    pharm_class_moa: string[] | null;
    pharm_class_cs: string[] | null;
    fda_set_id: string | null;
    fda_effective_time: string | null;
    fda_product_type: string | null;
    section_score: number;
    boxed_warning: string | null;
    description: string | null;
    indications_and_usage: string | null;
    dosage_and_administration: string | null;
    contraindications: string | null;
    warnings_and_cautions: string | null;
    adverse_reactions: string | null;
    drug_interactions: string | null;
    use_in_specific_populations: string | null;
    pregnancy: string | null;
    pediatric_use: string | null;
    geriatric_use: string | null;
    overdosage: string | null;
    clinical_pharmacology: string | null;
    mechanism_of_action: string | null;
    pharmacodynamics: string | null;
    pharmacokinetics: string | null;
    nonclinical_toxicology: string | null;
    clinical_studies: string | null;
    recent_major_changes: string | null;
}

export interface DrugGuide {
    item_seq: string;
    efcy_qesitm: string | null;
    use_method_qesitm: string | null;
    atpn_warn_qesitm: string | null;
    atpn_qesitm: string | null;
    intrc_qesitm: string | null;
    se_qesitm: string | null;
    deposit_method_qesitm: string | null;
}

export interface DrugAlternative {
    source_item_seq: string;
    alt_type: "SAME_INGR_EXACT" | "SAME_INGR_BASE" | "SAME_INGR_ATC7" | "SAME_EFFICACY_ATC4";
    match_key: string | null;
    alt_item_seq: string;
    alt_item_name: string;
    alt_entp_name: string | null;
    alt_etc_otc: string | null;
    alt_edi_code: string | null;
    alt_pay_type: string | null;
    alt_max_price: number | null;
    alt_item_image: string | null;
    alt_is_bioeq: boolean;
    alt_is_comp_drug: boolean;
    alt_bioeq_badges: string | null;
    source_max_price: number | null;
    price_diff: number | null;
    alt_hira_ingr_summary: string | null;
}

export interface PriceHistoryItem {
    item_seq: string;
    edi_code: string;
    apply_start_date: string;
    pay_type: string | null;
    max_price: number | null;
    spec: string | null;
    unit: string | null;
    sbst_psbl_type: string | null;
    prev_edi_code: string | null;
    next_edi_code: string | null;
}

export interface DurComboItem {
    item_seq: string;
    base_ingr_code: string;
    base_ingr_kor_name: string | null;
    target_ingr_code: string;
    target_ingr_kor_name: string | null;
    target_ingr_eng_name: string | null;
    target_class: string | null;
    prohbt_content: string | null;
    remark: string | null;
    notification_date: string | null;
}

export interface DurComboDrugItem {
    source_item_seq: string;
    target_item_seq: string;
    target_item_name: string;
    target_entp_name: string | null;
    base_ingr_kor_name: string | null;
    target_ingr_kor_name: string | null;
    prohbt_content: string | null;
}

export interface DrugDiseaseLink {
    item_seq: string;
    sick_cd: string;
    sick_cat3: string | null;
    sick_kor_name: string;
    sick_eng_name: string | null;
    matched_term: string;
    match_source: string;
    match_score: number;
}

export interface PillItem {
    item_seq: string;
    item_name: string;
    entp_name: string | null;
    etc_otc_code: string | null;
    item_image: string | null;
    drug_shape: string | null;
    color_class1: string | null;
    color_class2: string | null;
    print_front: string | null;
    print_back: string | null;
    line_front: string | null;
    line_back: string | null;
    leng_long: string | null;
    leng_short: string | null;
    thick: string | null;
    class_name: string | null;
}

export interface PillIdentifyResponse {
    meta: PageMeta;
    items: PillItem[];
}

export interface PillOptionsResponse {
    shapes: string[];
    colors: string[];
    lines: string[];
}

export type RiskLevel = "HIGH" | "MEDIUM" | "CAUTION" | "LOW";

export interface SafetyCheckResponse {
    summary: {
        total_drugs: number;
        combo_count: number;
        dup_ingr_count: number;
        dup_atc4_count: number;
        dur_warning_count: number;
        active_recall_count: number;
        risk_level: RiskLevel;
    };
    drugs: Array<{
        item_seq: string;
        item_name: string;
        entp_name: string | null;
        etc_otc_code: string | null;
        cancel_name: string | null;
        hira_ingr_summary: string | null;
        atc_code: string | null;
        dur_types: string | null;
        has_active_recall: boolean;
        has_renal_info: boolean;
        has_hepatic_info: boolean;
    }>;
    missing_item_seqs: string[];
    combo_contraindications: Array<{
        source_item_seq: string;
        source_item_name: string;
        target_item_seq: string;
        target_item_name: string;
        base_ingr_kor_name: string | null;
        target_ingr_kor_name: string | null;
        prohbt_content: string | null;
        remark: string | null;
    }>;
    duplicate_ingredients: Array<{
        ingr_key: string;
        ingr_name: string;
        drugs: Array<{
            item_seq: string;
            item_name: string;
            hira_ingr_summary: string | null;
        }>;
    }>;
    duplicate_efficacy_groups: Array<{
        source: string;
        group_key: string;
        drugs: Array<{
            item_seq: string;
            item_name: string;
            atc_code: string | null;
            atc_name?: string | null;
        }>;
    }>;
    dur_warnings: Array<DurDetail & { item_name: string }>;
    active_recalls: DrugRecall[];
}

export interface DiseaseItem {
    sick_cd: string;
    sick_cat3: string | null;
    sick_kor_name: string;
    sick_eng_name: string | null;
    synonyms_kor: string | null;
    alias_count: number;
    complete_yn: string | null;
    med_type: string | null;
}

export interface DiseaseSearchResponse {
    meta: PageMeta;
    items: DiseaseItem[];
}

export interface DiseaseDrugsResponse {
    disease: DiseaseItem;
    meta: PageMeta;
    items: Array<
        DrugSummary & {
        matched_term: string | null;
        match_source: string | null;
        match_score: number | null;
        item_permit_date: string | null;
    }
    >;
}
