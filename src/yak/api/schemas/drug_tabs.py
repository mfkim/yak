from __future__ import annotations

from datetime import date, datetime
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
    edi_code: str | None = None
    std_name: str | None = None
    pack_total_qty: int | None = None
    kpis_max_price: int | None = None
    kpis_pay_type_code: str | None = None
    hira_pay_type: str | None = None
    hira_pay_type_label: str
    hira_max_price: int | None = None
    hira_spec: str | None = None
    hira_unit: str | None = None
    subst_possible_type: str | None = None
    sell_expect_date: date | None = None
    low_price_ess_type: str | None = None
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
    prev_edi_code: str | None = None
    next_edi_code: str | None = None
    hira_item_name: str | None = None
    sell_expect_date: date | None = None
    low_price_ess_type: str | None = None
    low_price_ess_add_price: int | None = None


class DrugPriceHistoryResponse(BaseModel):
    item_seq: str
    edi_codes: list[str] = Field(default_factory=list)
    total: int
    items: list[DrugPriceHistoryItem]


class DrugAlternativeCounts(BaseModel):
    same_ingredient: int = Field(0, description="동일성분 의약품 탭 건수 (EXACT + BASE)")
    same_efficacy: int = Field(0, description="동일약효 의약품 탭 건수 (ATC7 + ATC4)")
    exact_ingr: int = 0
    base_ingr: int = 0
    atc7: int = 0
    atc4: int = 0
    total: int = 0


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
    alt_hira_ingr_summary: str | None = None
    alt_latest_prod_year: int | None = None
    alt_latest_prod_amount: int | None = None
    source_max_price: int | None = None
    price_diff: int | None = None
    price_diff_pct: float | None = Field(
        None, description="기준 약가 대비 증감률(%)"
    )
    monthly_saving_1x: int | None = Field(
        None, description="1일 1회 30일 기준 예상 절감액(저렴할 때만 양수)"
    )
    monthly_saving_3x: int | None = Field(
        None, description="1일 3회 30일 기준 예상 절감액(저렴할 때만 양수)"
    )


class DrugAlternativesResponse(BaseModel):
    data: list[DrugAlternativeItem]
    counts: DrugAlternativeCounts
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


class DrugDiseasesResponse(BaseModel):
    data: list[DrugDiseaseItem]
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


class DrugNedrugDocsResponse(BaseModel):
    item_seq: str
    ee_html: str | None = None
    ud_html: str | None = None
    nb_html: str | None = None
    has_html_table: bool = False
    unit_weight_text: str | None = None
    pack_detail_text: str | None = None
    eguide_video_url: str | None = None
    insert_pdf_url: str | None = None
    source_url: str | None = None
    last_checked_at: datetime | None = None


class DrugProductionItem(BaseModel):
    prod_year: int
    prod_amount_thousand: int = Field(..., ge=0, description="생산실적 (단위: 천원)")
    yoy_change_pct: float | None = Field(
        None, description="전년 대비 증감률(%)"
    )
    source_channel: str


class DrugProductionResponse(BaseModel):
    item_seq: str
    latest_prod_year: int | None = None
    latest_prod_amount: int | None = None
    avg_3y_prod_amount: int | None = None
    total: int
    items: list[DrugProductionItem] = Field(default_factory=list)


class DrugChangeHistoryItem(BaseModel):
    change_key: str
    doc_scope: str
    change_date: date | None = None
    change_date_raw: str | None = None
    change_type: str | None = None
    change_summary: str | None = None
    detail_url: str | None = None


class DrugChangeHistoryResponse(BaseModel):
    data: list[DrugChangeHistoryItem]
    counts_by_scope: dict[str, int] = Field(default_factory=dict)
    pagination: PaginationMeta
    meta: ResponseMeta
