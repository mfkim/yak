from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel

from yak.api.schemas.common import PaginationMeta, ResponseMeta


class UpdatesSummaryResponse(BaseModel):
    latest_permit_date: date | None = None
    latest_cancel_date: date | None = None
    latest_change_date: date | None = None
    latest_price_apply_date: date | None = None
    recent_permits_30d: int
    recent_permits_90d: int
    recent_cancels_90d: int
    recent_changes_30d: int
    latest_price_notice_count: int
    expiring_exclusivity_36m: int
    active_recall_drugs: int
    recent_shortage_drugs: int


class UpdatesPermitItem(BaseModel):
    event_type: Literal["permit", "cancel"]
    event_date: date | None = None
    item_seq: str
    item_name: str
    entp_name: str | None = None
    etc_otc_name: str | None = None
    is_active_permit: bool
    cancel_status: str | None = None
    main_ingr_summary: str | None = None
    class_name: str | None = None
    edi_code: str | None = None
    pay_type_label: str
    max_price: int | None = None
    is_new_drug: bool = False
    is_comp_drug: bool = False
    is_bioeq: bool = False
    item_image: str | None = None
    route: str | None = None
    form_name: str | None = None


class UpdatesPermitsResponse(BaseModel):
    data: list[UpdatesPermitItem]
    pagination: PaginationMeta
    meta: ResponseMeta


ChangeCategoryCode = Literal[
    "efficacy",
    "dosage",
    "precaution",
    "storage",
    "appearance",
    "name",
    "manufacturer",
    "package",
    "ingredient",
    "other",
]


class ParsedChangeHistoryEvent(BaseModel):
    change_date: date | None = None
    category: ChangeCategoryCode
    category_label: str
    raw_label: str


class UpdatesChangeItem(BaseModel):
    item_seq: str
    item_name: str
    entp_name: str | None = None
    etc_otc_name: str | None = None
    is_active_permit: bool
    change_date: date | None = None
    latest_categories: list[str]
    timeline: list[ParsedChangeHistoryEvent]
    main_ingr_summary: str | None = None
    item_image: str | None = None
    route: str | None = None
    form_name: str | None = None


class UpdatesChangesResponse(BaseModel):
    data: list[UpdatesChangeItem]
    pagination: PaginationMeta
    meta: ResponseMeta


class UpdatesApplyDateBucket(BaseModel):
    apply_start_date: date
    drug_count: int


class UpdatesPricingItem(BaseModel):
    item_seq: str
    item_name: str
    entp_name: str | None = None
    etc_otc_name: str | None = None
    edi_code: str | None = None
    apply_start_date: date | None = None
    pay_type_label: str
    max_price: int | None = None
    prev_max_price: int | None = None
    price_change: int | None = None
    price_change_pct: float | None = None
    hira_spec: str | None = None
    hira_unit: str | None = None
    subst_possible_label: str | None = None
    main_ingr_summary: str | None = None
    item_image: str | None = None
    route: str | None = None
    form_name: str | None = None


class UpdatesPricingResponse(BaseModel):
    data: list[UpdatesPricingItem]
    recent_apply_dates: list[UpdatesApplyDateBucket]
    pagination: PaginationMeta
    meta: ResponseMeta


class UpdatesExclusivityItem(BaseModel):
    item_seq: str
    item_name: str
    entp_name: str | None = None
    etc_otc_name: str | None = None
    main_ingr_summary: str | None = None
    ingr_code: str | None = None
    pay_type_label: str
    max_price: int | None = None
    is_new_drug: bool = False
    is_comp_drug: bool = False
    active_patent_count: int
    earliest_patent_end: date | None = None
    latest_patent_end: date | None = None
    data_protect_end_date: date | None = None
    next_expiry_date: date
    final_expiry_date: date
    days_to_next_expiry: int
    d_day_label: str
    barrier_labels: list[str]
    same_ingr_peer_count: int
    item_image: str | None = None
    route: str | None = None
    form_name: str | None = None


class UpdatesExclusivityResponse(BaseModel):
    data: list[UpdatesExclusivityItem]
    pagination: PaginationMeta
    meta: ResponseMeta
