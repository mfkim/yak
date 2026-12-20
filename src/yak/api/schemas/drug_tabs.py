from __future__ import annotations

from datetime import date
from typing import Any

from pydantic import BaseModel, Field

from yak.api.schemas.common import PaginationMeta, ResponseMeta


class DrugSectionItem(BaseModel):
    doc_type: str
    section_seq: int | None = None
    section_code: str | None = None
    section_group: str | None = None
    section_title: str | None = None
    content: str | None = None
    content_html: str | None = None
    has_renal_info: bool = False
    has_hepatic_info: bool = False


class DrugSectionsResponse(BaseModel):
    item_seq: str
    counts_by_doc_type: dict[str, int] = Field(default_factory=dict)
    total: int
    items: list[DrugSectionItem]


class OrganDosingItem(BaseModel):
    doc_type: str
    section_seq: int | None = None
    section_code: str | None = None
    section_title: str | None = None
    has_renal_info: bool = False
    renal_snippet: str | None = None
    has_hepatic_info: bool = False
    hepatic_snippet: str | None = None


class FdaSpecificPopulationRef(BaseModel):
    monograph_key: str
    canonical_name: str | None = None
    use_in_specific_populations: str


class DrugOrganDosingResponse(BaseModel):
    item_seq: str
    has_renal_info: bool
    has_hepatic_info: bool
    items: list[OrganDosingItem]
    fda_specific_populations: list[FdaSpecificPopulationRef] = Field(
        default_factory=list
    )


class DrugPackageItem(BaseModel):
    kd_barcode: str | None = None
    rep_kd_barcode: str | None = None
    edi_code: str | None = None
    std_name: str | None = None
    drug_spec: str | None = None
    pack_total_qty: int | None = None
    pack_form: str | None = None
    hira_pay_type: str | None = None
    hira_pay_type_label: str
    hira_max_price: int | None = None
    hira_spec: str | None = None
    hira_unit: str | None = None
    subst_possible_type: str | None = None
    sell_expect_date: date | None = None
    low_price_ess_type: str | None = None
    special_mgmt_type: str | None = None
    is_safety_otc: bool = False
    is_special_drug: bool = False
    apply_start_date: date | None = None
    apply_end_date: date | None = None


class DrugPackagesResponse(BaseModel):
    item_seq: str
    total: int
    items: list[DrugPackageItem]


class DrugPriceHistoryItem(BaseModel):
    edi_code: str | None = None
    apply_start_date: date | None = None
    pay_type: str | None = None
    pay_type_label: str
    max_price: int | None = None
    price_change: int | None = Field(
        None, description="동일 보험코드 직전 약가 대비 증감액(원)"
    )
    price_change_pct: float | None = Field(
        None, description="동일 보험코드 직전 약가 대비 증감률(%)"
    )
    spec: str | None = None
    unit: str | None = None
    etc_otc: str | None = None
    subst_possible_type: str | None = None
    subst_possible_label: str | None = None
    is_legacy_code: bool = False
    prev_edi_code: str | None = None
    next_edi_code: str | None = None
    hira_item_name: str | None = None
    sell_expect_date: date | None = None
    low_price_ess_type: str | None = None
    low_price_ess_add_price: int | None = None


class DrugCodeTransitionItem(BaseModel):
    from_edi_code: str
    to_edi_code: str
    deleted_date: date | None = None


class DrugPriceHistoryResponse(BaseModel):
    item_seq: str
    edi_codes: list[str] = Field(default_factory=list)
    latest_edi_code: str | None = None
    latest_pay_type_label: str | None = None
    latest_max_price: int | None = None
    latest_spec: str | None = None
    latest_unit: str | None = None
    latest_apply_date: date | None = None
    subst_possible_label: str | None = None
    has_price_change: bool = False
    code_transitions: list[DrugCodeTransitionItem] = Field(default_factory=list)
    total: int
    items: list[DrugPriceHistoryItem]


class DrugAlternativeCounts(BaseModel):
    same_ingredient: int = Field(
        ..., description="동일성분 의약품 탭 건수 (EXACT + BASE)"
    )
    same_efficacy: int = Field(..., description="동일약효 의약품 탭 건수 (ATC7 + ATC4)")
    exact_ingr: int
    base_ingr: int
    atc7: int
    atc4: int
    total: int
    safe_subst_total: int = Field(
        ...,
        description="원클릭 안심 대체조제 후보 건수 (동일성분·함량 + 급여 + 생동/대조/위수탁 + 회수·공급부족 미보고)",
    )
    twin_safe_total: int = Field(
        ..., description="안심 대체조제 후보 중 동일 제조소 쌍둥이약 건수"
    )
    unlisted_additive_excluded: int = Field(
        ...,
        description="주의 첨가제 제외 필터 적용 시 원문 첨가제 미등재로 인해 안전 제외된 동일성분 품목 수",
    )


class DrugTwinBrief(BaseModel):
    manuf_name: str | None = None
    peer_total_count: int
    safe_peer_count: int
    cheapest_item_seq: str | None = None
    cheapest_item_name: str | None = None
    cheapest_max_price: int | None = None
    cheapest_price_diff: int | None = None


class DrugAlternativeItem(BaseModel):
    alt_type: str
    tab_group: str = Field(..., description="same_ingredient | same_efficacy")
    match_key: str | None = None
    alt_item_seq: str
    alt_item_name: str
    alt_entp_name: str | None = None
    alt_etc_otc_name: str | None = None
    alt_edi_code: str | None = None
    alt_pay_type: str | None = None
    alt_pay_type_label: str
    alt_max_price: int | None = None
    alt_ingr_code: str | None = None
    alt_atc_code: str | None = None
    alt_item_image: str | None = None
    alt_is_bioeq: bool = False
    alt_is_comp_drug: bool = False
    alt_is_same_bundle: bool = False
    alt_cmo_key: str | None = None
    alt_cmo_label: str | None = None
    alt_subst_possible_type: str | None = None
    alt_subst_possible_label: str | None = None
    alt_is_safe_subst: bool
    alt_has_active_recall: bool
    alt_has_recent_supply_shortage: bool
    alt_latest_supply_shortage_date: date | None = None
    alt_has_additive_data: bool
    alt_caution_additive_codes: list[str]
    alt_caution_additive_labels: list[str]
    alt_hira_ingr_summary: str | None = None
    source_max_price: int | None = None
    price_diff: int | None = None
    price_diff_pct: float | None = Field(None, description="기준 약가 대비 증감률(%)")
    monthly_saving_1x: int | None = Field(
        None, description="1일 1회 30일 기준 예상 절감액(저렴할 때만 양수)"
    )
    monthly_saving_3x: int | None = Field(
        None, description="1일 3회 30일 기준 예상 절감액(저렴할 때만 양수)"
    )


class DrugAlternativesResponse(BaseModel):
    data: list[DrugAlternativeItem]
    counts: DrugAlternativeCounts
    twin_brief: DrugTwinBrief | None = None
    pagination: PaginationMeta
    meta: ResponseMeta


class DrugDiseaseItem(BaseModel):
    disease_code: str
    disease_cat3: str | None = None
    disease_kor_name: str | None = None
    disease_eng_name: str | None = None
    matched_term: str | None = None
    match_source: str | None = None
    match_score: int | None = None
    complete_flag: str | None = None
    main_disease_flag: str | None = None
    infect_type: str | None = None
    is_complete_code: bool = True
    is_main_disease: bool = True
    subcode_count: int = 0
    parent_code: str | None = None
    is_subcode: bool = False


class DrugDiseasesResponse(BaseModel):
    data: list[DrugDiseaseItem]
    total_with_subcodes: int = 0
    pagination: PaginationMeta
    meta: ResponseMeta


class MonographSectionItem(BaseModel):
    key: str
    label_kor: str
    label_eng: str
    content: str


class MonographMappingInfo(BaseModel):
    display_order: int | None = None
    raw_ingr_norm: str | None = None


class MonographAttribution(BaseModel):
    nlm: str
    openfda: str


class DrugMonographItem(BaseModel):
    mapping: MonographMappingInfo
    monograph_key: str
    unii: str | None = None
    rxcui: str | None = None
    canonical_name: str | None = None
    synonyms: list[str] = Field(default_factory=list)
    pharm_class_epc: list[str] = Field(default_factory=list)
    pharm_class_moa: list[str] = Field(default_factory=list)
    pharm_class_cs: list[str] = Field(default_factory=list)
    fda_set_id: str | None = None
    fda_effective_date: date | None = None
    fda_product_type: str | None = None
    fda_brand_name: str | None = None
    fda_generic_name: str | None = None
    fda_route: list[str] = Field(default_factory=list)
    is_single_ingredient_label: bool = False
    section_score: int | None = None
    boxed_warning: str | None = None
    summary_kor: dict[str, Any] | list[Any] | str | None = None
    summary_model_name: str | None = None
    sections: list[MonographSectionItem] = Field(default_factory=list)


class DrugMonographsResponse(BaseModel):
    item_seq: str
    total: int
    summary_only: bool
    items: list[DrugMonographItem]
    attribution: MonographAttribution


class DrugBundleMemberItem(BaseModel):
    cluster_trust_seq: str
    member_item_seq: str
    member_role: str = Field(..., description="TRUST(수탁 제조원 대표) | CONSIGN(위탁)")
    is_self: bool = False
    manuf_name: str | None = None
    trust_main_ingr: str | None = None
    member_item_name: str | None = None
    member_entp_name: str | None = None
    member_etc_otc_name: str | None = None
    member_edi_code: str | None = None
    member_pay_type: str | None = None
    member_pay_type_label: str
    member_max_price: int | None = None
    member_permit_date: date | None = None
    member_cancel_status: str | None = None
    member_is_active_permit: bool = False
    member_is_bioeq: bool = False
    member_is_comp_drug: bool = False
    member_item_image: str | None = None
    member_subst_possible_label: str | None = None
    member_has_active_recall: bool = False
    member_has_recent_supply_shortage: bool = False


class DrugBundlesResponse(BaseModel):
    item_seq: str
    cluster_trust_seq: str | None = None
    manuf_name: str | None = None
    total: int
    items: list[DrugBundleMemberItem]


class DrugPatentItem(BaseModel):
    record_key: str
    patent_no: str | None = None
    page_category: str | None = None
    patent_type: str | None = None
    invention_title: str | None = None
    patentee: str | None = None
    patent_status: str | None = None
    patent_reg_date: date | None = None
    patent_end_date: date | None = None
    pms_end_date: date | None = None
    is_active_patent: bool = False


class DrugPatentsResponse(BaseModel):
    item_seq: str
    total: int
    active_count: int = 0
    items: list[DrugPatentItem]


class DrugRevaluationItem(BaseModel):
    reval_key: str
    reeval_year: int | None = None
    reeval_type: str | None = None
    result_date: date | None = None
    class_name: str | None = None
    item_name: str | None = None
    entp_name: str | None = None
    permit_date: date | None = None


class DrugRevaluationsResponse(BaseModel):
    item_seq: str
    total: int
    items: list[DrugRevaluationItem]


class DrugSafetyLetterItem(BaseModel):
    letter_no: str
    matched_term: str
    match_type: str
    title: str
    notice_no: str | None = None
    div_name: str | None = None
    notice_date: date | None = None
    summary: str | None = None
    content: str | None = None
    action_detail: str | None = None
    dept_name: str | None = None
    attach_file_url: str | None = None


class DrugSafetyLettersResponse(BaseModel):
    item_seq: str
    total: int
    items: list[DrugSafetyLetterItem]
