from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field

from yak.api.schemas.common import PaginationMeta, ResponseMeta
from yak.api.schemas.dispense import DrugDispenseSignal


class DrugDurRuleItem(BaseModel):
    rule_key: str
    dur_type: str
    type_name: str | None = None
    ingr_code: str | None = None
    ingr_name: str | None = None
    ingr_eng_name: str | None = None
    form_name: str | None = None
    preg_grade: str | None = None
    max_qty: str | None = None
    max_dosage_term: str | None = None
    age_base: str | None = None
    mix_type: str | None = None
    mix_ingr: str | None = None
    main_ingr: str | None = None
    effect_group_name: str | None = None
    series_name: str | None = None
    prohibit_content: str | None = None
    remark: str | None = None
    permit_date: date | None = None
    notice_date: date | None = None
    change_date: date | None = None


class DrugDurComboSummaryItem(BaseModel):
    combo_key: str
    base_ingr_code: str
    base_ingr_kor_name: str | None = None
    target_ingr_code: str
    target_ingr_kor_name: str | None = None
    target_ingr_eng_name: str | None = None
    target_class: str | None = None
    prohibit_content: str | None = None
    remark: str | None = None
    notice_date: date | None = None


class DrugDurResponse(BaseModel):
    item_seq: str
    total_rules: int
    total_combos: int
    rule_counts_by_type: dict[str, int] = Field(default_factory=dict)
    rules: list[DrugDurRuleItem]
    combos: list[DrugDurComboSummaryItem]


class DrugDurComboDrugItem(BaseModel):
    target_item_seq: str
    target_item_name: str
    target_entp_name: str | None = None
    target_etc_otc_name: str | None = None
    target_edi_code: str | None = None
    target_pay_type: str | None = None
    target_pay_type_label: str
    target_max_price: int | None = None
    target_item_image: str | None = None
    target_route: str | None = None
    target_form_name: str | None = None
    base_ingr_code: str
    base_ingr_kor_name: str | None = None
    target_ingr_code: str
    target_ingr_kor_name: str | None = None
    target_ingr_eng_name: str | None = None
    target_class: str | None = None
    prohibit_content: str | None = None
    remark: str | None = None
    notice_date: date | None = None


class DrugDurComboDrugsResponse(BaseModel):
    data: list[DrugDurComboDrugItem]
    pagination: PaginationMeta
    meta: ResponseMeta


class DurCheckRequest(BaseModel):
    item_seqs: list[str] = Field(
        ...,
        min_length=2,
        max_length=20,
        description="동시 복용 점검할 품목기준코드 목록 (2~20개)",
    )


class DurCheckDrugBrief(BaseModel):
    item_seq: str
    item_name: str
    entp_name: str | None = None
    etc_otc_name: str | None = None
    is_active_permit: bool
    edi_code: str | None = None
    route: str | None = None
    form_name: str | None = None
    item_image: str | None = None
    ingr_code: str | None = None
    ingr_base_code: str | None = None
    main_ingr_kor: str | None = None
    dispense_signal: DrugDispenseSignal


class DurCheckComboAlert(BaseModel):
    item_seq_a: str
    item_name_a: str
    item_seq_b: str
    item_name_b: str
    base_ingr_code: str
    base_ingr_kor_name: str | None = None
    target_ingr_code: str
    target_ingr_kor_name: str | None = None
    prohibit_content: str | None = None
    remark: str | None = None
    notice_date: date | None = None


class DurCheckEfficacyDupAlert(BaseModel):
    effect_group_name: str
    series_name: str | None = None
    item_seqs: list[str]
    item_names: list[str]


class DurCheckSameIngrAlert(BaseModel):
    ingr_base_code: str
    item_seqs: list[str]
    item_names: list[str]


class DurCheckIndividualAlert(BaseModel):
    item_seq: str
    item_name: str
    dur_type: str
    type_name: str | None = None
    ingr_name: str | None = None
    form_name: str | None = None
    preg_grade: str | None = None
    max_qty: str | None = None
    max_dosage_term: str | None = None
    age_base: str | None = None
    prohibit_content: str | None = None
    remark: str | None = None


class DurCheckSummary(BaseModel):
    checked_count: int
    combo_alert_count: int
    efficacy_dup_count: int
    same_ingr_count: int
    individual_alert_count: int
    crush_prohibit_count: int = Field(0, description="산제(가루약) 분쇄 불가 품목 수")
    split_caution_count: int = Field(0, description="반알 분할 불가·주의 품목 수")
    has_critical_alert: bool = Field(
        ..., description="병용금기 또는 임부금기 등 중대 경고 존재 여부"
    )


class DurCheckResponse(BaseModel):
    summary: DurCheckSummary
    drugs: list[DurCheckDrugBrief]
    missing_item_seqs: list[str] = Field(default_factory=list)
    combo_alerts: list[DurCheckComboAlert] = Field(default_factory=list)
    efficacy_dup_alerts: list[DurCheckEfficacyDupAlert] = Field(default_factory=list)
    same_ingr_alerts: list[DurCheckSameIngrAlert] = Field(default_factory=list)
    individual_alerts: list[DurCheckIndividualAlert] = Field(default_factory=list)
