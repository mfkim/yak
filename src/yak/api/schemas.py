from __future__ import annotations

import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class PageMeta(BaseModel):
    total: int
    page: int
    size: int
    total_pages: int


class DrugSummary(BaseModel):
    model_config = ConfigDict(extra="ignore")

    item_seq: str
    item_name: str
    item_eng_name: str | None = None
    entp_name: str | None = None
    etc_otc_code: str | None = None
    cancel_name: str | None = None
    edi_code: str | None = None
    pay_type: str | None = None
    max_price: int | None = None
    ingr_code: str | None = None
    hira_ingr_summary: str | None = None
    main_ingr_eng: str | None = None
    atc_code: str | None = None
    item_image: str | None = None
    is_bioeq: bool = False
    is_comp_drug: bool = False
    bioeq_badges: str | None = None
    dur_rule_count: int = 0
    dur_combo_count: int = 0
    has_active_recall: bool = False
    has_monograph: bool = False
    disease_link_count: int = 0


class DrugSearchResponse(BaseModel):
    meta: PageMeta
    items: list[DrugSummary]


class DrugSuggestItem(BaseModel):
    item_seq: str
    item_name: str
    entp_name: str | None = None
    etc_otc_code: str | None = None
    main_ingr_eng: str | None = None
    item_image: str | None = None


class DrugDetailResponse(BaseModel):
    master: dict[str, Any]
    ingredients: list[dict[str, Any]]
    materials: list[dict[str, Any]]
    packages: list[dict[str, Any]]
    dur_details: list[dict[str, Any]]
    recalls: list[dict[str, Any]]


class PillItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    item_seq: str
    item_name: str
    entp_name: str | None = None
    etc_otc_code: str | None = None
    item_image: str | None = None
    drug_shape: str | None = None
    color_class1: str | None = None
    color_class2: str | None = None
    print_front: str | None = None
    print_back: str | None = None
    line_front: str | None = None
    line_back: str | None = None
    leng_long: str | None = None
    leng_short: str | None = None
    thick: str | None = None
    class_name: str | None = None


class PillIdentifyResponse(BaseModel):
    meta: PageMeta
    items: list[PillItem]


class PillOptionsResponse(BaseModel):
    shapes: list[str]
    colors: list[str]
    lines: list[str]


class SafetyCheckRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"item_seqs": ["201305918", "199302514"]},
            ]
        }
    )

    item_seqs: list[str] = Field(
        ...,
        min_length=2,
        max_length=30,
        description="동시 복용 안전성을 점검할 식약처 품목기준코드 목록 (2~30개)",
    )


class SafetySummary(BaseModel):
    total_drugs: int
    combo_count: int
    dup_ingr_count: int
    dup_atc4_count: int
    dur_warning_count: int
    active_recall_count: int
    risk_level: str


class SafetyCheckResponse(BaseModel):
    summary: SafetySummary
    drugs: list[dict[str, Any]]
    missing_item_seqs: list[str]
    combo_contraindications: list[dict[str, Any]]
    duplicate_ingredients: list[dict[str, Any]]
    duplicate_efficacy_groups: list[dict[str, Any]]
    dur_warnings: list[dict[str, Any]]
    active_recalls: list[dict[str, Any]]


class DiseaseItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    sick_cd: str
    sick_cat3: str | None = None
    sick_kor_name: str
    sick_eng_name: str | None = None
    synonyms_kor: str | None = None
    alias_count: int = 0
    complete_yn: str | None = None
    med_type: str | None = None


class DiseaseSearchResponse(BaseModel):
    meta: PageMeta
    items: list[DiseaseItem]


class DiseaseDrugItem(DrugSummary):
    matched_term: str | None = None
    match_source: str | None = None
    match_score: int | None = None
    item_permit_date: datetime.date | None = None


class DiseaseDrugsResponse(BaseModel):
    disease: DiseaseItem
    meta: PageMeta
    items: list[DiseaseDrugItem]
