from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field

from yak.api.schemas.common import PaginationMeta, ResponseMeta


class DrugDurRuleItem(BaseModel):
    rule_key: str
    dur_type: str
    type_name: str | None = None
    ingr_code: str | None = None
    ingr_name: str | None = None
    ingr_eng_name: str | None = None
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
    base_ingr_code: str
    base_ingr_kor_name: str | None = None
    target_ingr_code: str
    target_ingr_kor_name: str | None = None
    target_ingr_eng_name: str | None = None
    target_class: str | None = None
    prohibit_content: str | None = None
    notice_date: date | None = None


class DrugDurComboDrugsResponse(BaseModel):
    data: list[DrugDurComboDrugItem]
    pagination: PaginationMeta
    meta: ResponseMeta
