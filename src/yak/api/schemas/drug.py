from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from yak.api.schemas.common import PaginationMeta, ResponseMeta
from yak.api.schemas.dispense import DrugDispenseSignal


class DrugSearchFacets(BaseModel):
    active_permit: int = Field(..., ge=0, description="유통 중(정상 허가) 건수")
    inactive_permit: int = Field(..., ge=0, description="유통 중지 건수")
    total: int = Field(..., ge=0, description="전체 합계 건수")


class DrugSearchItem(BaseModel):
    item_seq: str
    item_name: str
    item_eng_name: str | None = None
    entp_name: str | None = None
    etc_otc_name: str | None = None
    cancel_status: str | None = None
    is_active_permit: bool
    permit_date: date | None = None
    main_ingr_summary: str | None = Field(
        None, description="카드 표시용 대표 주성분 요약"
    )
    main_ingr_kor: str | None = None
    main_ingr_eng: str | None = None
    main_ingr_count: int | None = None
    edi_code: str | None = None
    pay_type: str | None = Field(
        None, description="심평원 원천 급여구분 (비급여 시 null)"
    )
    pay_type_label: str = Field(
        ..., description="화면 표시용 급여구분 (null -> 비급여)"
    )
    max_price: int | None = None
    hira_spec: str | None = None
    hira_unit: str | None = None
    class_name: str | None = None
    route: str | None = None
    form_name: str | None = None
    atc_code: str | None = None
    atc_lvl4: str | None = None
    item_image: str | None = None
    has_pill_ident: bool = False
    has_easy_guide: bool = False
    is_bioeq: bool = False
    is_comp_drug: bool = False
    is_rare_drug: bool = False
    is_narcotic: bool = False
    has_dur_pregnancy: bool = False
    has_active_recall: bool = False
    has_renal_info: bool = False
    has_hepatic_info: bool = False
    has_monograph: bool = False
    is_safety_otc: bool = False
    dur_rule_count: int = 0
    dur_combo_count: int = 0
    bundle_count: int = 0
    patent_count: int = 0
    reval_count: int = 0
    safety_letter_count: int = 0
    supply_shortage_count: int = 0
    has_recent_supply_shortage: bool = False
    is_supply_report_target: bool = False
    admin_disposition_count: int = 0
    has_active_admin_disposition: bool = False


class DrugSearchResponse(BaseModel):
    data: list[DrugSearchItem]
    facets: DrugSearchFacets
    pagination: PaginationMeta
    meta: ResponseMeta


class DrugAutocompleteItem(BaseModel):
    item_seq: str
    item_name: str
    entp_name: str | None = None
    etc_otc_name: str | None = None
    is_active_permit: bool
    pay_type: str | None = None
    pay_type_label: str
    edi_code: str | None = None
    item_image: str | None = None


class DrugByCodePackage(BaseModel):
    kd_barcode: str | None = None
    edi_code: str | None = None
    std_name: str | None = None
    pack_total_qty: int | None = None
    hira_pay_type: str | None = None
    hira_max_price: int | None = None
    hira_spec: str | None = None
    hira_unit: str | None = None
    is_safety_otc: bool = False
    is_special_drug: bool = False


class DrugByCodeMatch(BaseModel):
    drug: DrugSearchItem
    matched_packages: list[DrugByCodePackage]


class DrugByCodeResponse(BaseModel):
    code: str
    matched_by: Literal["barcode", "edi", "item_seq"]
    items: list[DrugByCodeMatch]


class DrugResolveCodesRequest(BaseModel):
    raw_text: str | None = Field(
        None,
        max_length=4000,
        description="여러 줄·공백·쉼표로 구분된 보험코드(EDI)·표준바코드(KD)·GS1-128·품목기준코드",
    )
    codes: list[str] = Field(
        default_factory=list,
        max_length=100,
        description="개별 코드 토큰 배열 (raw_text와 병행 또는 단독 전달 가능)",
    )


class ResolvedCodeDrugItem(BaseModel):
    input_token: str = Field(..., description="입력·스캔한 원본 코드 토큰")
    normalized_code: str = Field(..., description="정규화된 매칭 코드")
    matched_by: Literal["barcode", "edi", "item_seq", "legacy_edi"]
    legacy_from_edi: str | None = Field(
        None, description="구 보험코드 전환 매칭 시 입력된 구 코드"
    )
    matched_pack_summary: str | None = Field(
        None, description="바코드 매칭 포장 단위 요약 (예: '30정 PTP')"
    )
    item_seq: str
    item_name: str
    entp_name: str | None = None
    etc_otc_name: str | None = None
    is_active_permit: bool
    cancel_status: str | None = None
    edi_code: str | None = None
    pay_type_label: str
    max_price: int | None = None
    item_image: str | None = None
    route: str | None = None
    form_name: str | None = None
    dispense_signal: DrugDispenseSignal


class DrugResolveCodesResponse(BaseModel):
    total_input_tokens: int
    resolved_unique_count: int
    duplicate_skipped_count: int = 0
    inactive_permit_count: int = 0
    resolved: list[ResolvedCodeDrugItem]
    unresolved: list[str]


class DrugCompareRequest(BaseModel):
    item_seqs: list[str] = Field(
        ...,
        min_length=2,
        max_length=5,
        description="비교할 품목기준코드 목록 (2~5개)",
    )


class DrugSpecialFlags(BaseModel):
    is_safety_otc: bool = Field(False, description="안전상비의약품 여부")
    is_special_drug: bool = Field(False, description="특수의약품 지정 여부")
    is_rare_drug: bool = Field(False, description="희귀의약품 여부")
    is_narcotic: bool = Field(False, description="마약류·향정신성 여부")
    narcotic_kind: str | None = None
    is_new_drug: bool = Field(False, description="신약 여부")
    new_drug_class: str | None = None
    is_bioeq: bool = Field(False, description="생물학적동등성 인정 여부")
    bioeq_notice_date: date | None = None
    is_comp_drug: bool = Field(False, description="대조약 여부")
    comp_drug_type: str | None = None
    comp_notice_date: date | None = None
    is_imported: bool = Field(False, description="수입의약품 여부")
    subst_possible_type: str | None = Field(None, description="대체조제 가능 구분")
    low_price_ess_type: str | None = Field(None, description="퇴장방지의약품 구분")
    low_price_ess_add_price: int | None = None
    reexam_target: str | None = None
    reexam_period: str | None = None
    data_protect_start_date: date | None = None
    data_protect_end_date: date | None = None
    is_supply_report_target: bool = Field(
        False, description="생산·수입·공급중단 보고대상 의약품 여부"
    )
    supply_report_year: int | None = Field(
        None, description="공급중단 보고대상 최근 공고연도"
    )


class DrugSafetyBrief(BaseModel):
    has_active_recall: bool = False
    recall_count: int = 0
    latest_recall_date: date | None = None
    safety_letter_count: int = 0
    supply_shortage_count: int = 0
    has_recent_supply_shortage: bool = False
    latest_supply_shortage_date: date | None = None
    admin_disposition_count: int = 0
    has_active_admin_disposition: bool = False
    dur_rule_count: int = 0
    dur_combo_count: int = 0
    dur_type_codes: list[str] = Field(default_factory=list)
    dur_type_names: list[str] = Field(default_factory=list)
    has_renal_info: bool = False
    has_hepatic_info: bool = False
    has_monograph: bool = False


class DrugTabCounts(BaseModel):
    edi_count: int = 0
    barcode_count: int = 0
    main_ingr_count: int = 0
    parsed_main_ingr_count: int = 0
    additive_count: int = 0
    dur_rule_count: int = 0
    dur_combo_count: int = 0
    disease_link_count: int = 0
    recall_count: int = 0
    monograph_count: int = 0
    bundle_count: int = 0
    patent_count: int = 0
    reval_count: int = 0
    safety_letter_count: int = 0
    supply_shortage_count: int = 0
    admin_disposition_count: int = 0


class DrugDetailResponse(BaseModel):
    item_seq: str
    item_name: str
    item_eng_name: str | None = None
    entp_name: str | None = None
    entp_eng_name: str | None = None
    entp_no: str | None = None
    biz_reg_no: str | None = None
    permit_no: str | None = None
    consign_manufacturer: str | None = None
    etc_otc_name: str | None = None
    permit_kind_name: str | None = None
    product_category: str | None = None
    industry_type: str | None = None
    cancel_status: str | None = None
    is_active_permit: bool
    permit_date: date | None = None
    cancel_date: date | None = None
    change_date: date | None = None
    appearance: str | None = None
    efficacy_summary: str | None = None
    efficacy_source: Literal["easy_guide", "permit_ee"] | None = None
    total_content: str | None = None
    package_unit: str | None = None
    storage_method: str | None = None
    validity_period: str | None = None
    change_history: str | None = None
    main_ingr_kor: str | None = None
    main_ingr_eng: str | None = None
    hira_ingr_summary: str | None = None
    ingr_code: str | None = None
    ingr_base_code: str | None = None
    edi_code: str | None = None
    pay_type: str | None = None
    pay_type_label: str
    max_price: int | None = None
    price_apply_date: date | None = None
    hira_spec: str | None = None
    hira_unit: str | None = None
    sell_expect_date: date | None = None
    opt_compound_type: str | None = None
    kfdc_class_no: str | None = None
    meft_div_no: str | None = None
    class_name: str | None = None
    route: str | None = None
    form_name: str | None = None
    atc_code: str | None = None
    atc_lvl4: str | None = None
    atc_name: str | None = None
    item_image: str | None = None
    big_image_url: str | None = None
    has_pill_ident: bool = False
    has_easy_guide: bool = False
    has_pn_doc: bool = False
    ee_doc_url: str | None = None
    ud_doc_url: str | None = None
    nb_doc_url: str | None = None
    insert_file_url: str | None = None
    dispense_signal: DrugDispenseSignal
    special_flags: DrugSpecialFlags
    safety_brief: DrugSafetyBrief
    tab_counts: DrugTabCounts


class DrugCompareItem(BaseModel):
    item_seq: str
    item_name: str
    entp_name: str | None = None
    etc_otc_name: str | None = None
    is_active_permit: bool
    permit_date: date | None = None
    consign_manufacturer: str | None = None
    item_image: str | None = None
    main_ingr_summary: str | None = None
    main_ingr_kor: str | None = None
    main_ingr_eng: str | None = None
    ingr_base_code: str | None = None
    edi_code: str | None = None
    pay_type: str | None = None
    pay_type_label: str
    max_price: int | None = None
    hira_spec: str | None = None
    hira_unit: str | None = None
    route: str | None = None
    form_name: str | None = None
    atc_code: str | None = None
    atc_name: str | None = None
    bundle_count: int = 0
    bundle_trust_seq: str | None = None
    bundle_role: str | None = None
    bundle_manuf_name: str | None = None
    patent_count: int = 0
    active_patent_count: int = 0
    latest_patent_end_date: date | None = None
    reval_count: int = 0
    safety_letter_count: int = 0
    supply_shortage_count: int = 0
    has_recent_supply_shortage: bool = False
    is_supply_report_target: bool = False
    admin_disposition_count: int = 0
    has_active_admin_disposition: bool = False
    has_additive_data: bool = False
    caution_additive_labels: list[str] = Field(
        ..., description="감지된 주요 주의 첨가제 라벨 목록"
    )
    dispense_signal: DrugDispenseSignal
    special_flags: DrugSpecialFlags
    safety_brief: DrugSafetyBrief


class DrugCompareResponse(BaseModel):
    items: list[DrugCompareItem]
    missing_item_seqs: list[str] = Field(default_factory=list)


class DrugIdentResponse(BaseModel):
    item_seq: str
    appearance: str | None = None
    image_url: str | None = None
    print_front: str | None = None
    print_back: str | None = None
    drug_shape: str | None = None
    color_front: str | None = None
    color_back: str | None = None
    line_front: str | None = None
    line_back: str | None = None
    length_long: str | None = None
    length_short: str | None = None
    thickness: str | None = None
    dosage_form_name: str | None = None
    class_no: str | None = None
    class_name: str | None = None
    etc_otc_name: str | None = None
    mark_front_desc: str | None = None
    mark_back_desc: str | None = None
    mark_front_img_url: str | None = None
    mark_back_img_url: str | None = None
    mark_front_code: str | None = None
    mark_back_code: str | None = None
    permit_date: date | None = None
    image_regist_date: date | None = None
    change_date: date | None = None


class DrugEasyGuideResponse(BaseModel):
    item_seq: str
    item_name: str | None = None
    entp_name: str | None = None
    efficacy_text: str | None = None
    usage_text: str | None = None
    warning_text: str | None = None
    precaution_text: str | None = None
    interaction_text: str | None = None
    side_effect_text: str | None = None
    storage_text: str | None = None
    image_url: str | None = None
    open_date: date | None = None
    update_date: date | None = None


class MainIngrItem(BaseModel):
    ingr_key: str
    total_amount_seq: str | None = None
    material_seq: str | None = None
    material_code: str | None = None
    material_name: str | None = None
    quantity: str | None = None
    unit_name: str | None = None
    main_ingr_eng: str | None = None
    active_content_note: str | None = None


class ParsedIngredientItem(BaseModel):
    role: str
    raw_code: str | None = None
    ingr_name: str | None = None
    display_order: int | None = None
    caution_codes: list[str] = Field(
        ..., description="감지된 식약처 주의 첨가제 분류 코드"
    )


class CautionAdditiveAlert(BaseModel):
    code: str
    label: str
    severity: Literal["high", "caution"]
    clinical_note: str
    matched_additives: list[str]


class MaterialItem(BaseModel):
    seq_no: int | None = None
    total_qty: str | None = None
    ingr_name: str | None = None
    amount: str | None = None
    unit: str | None = None
    standard: str | None = None
    ingr_info: str | None = None


class DrugIngredientsResponse(BaseModel):
    item_seq: str
    main_ingrs: list[MainIngrItem]
    parsed_main_ingrs: list[ParsedIngredientItem]
    additives: list[ParsedIngredientItem]
    has_additive_data: bool = Field(
        ..., description="식약처 허가원문 첨가제(ADDITIVE) 등재 여부"
    )
    caution_additives: list[CautionAdditiveAlert]
    materials: list[MaterialItem]
