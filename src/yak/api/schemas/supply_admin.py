from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field

from yak.api.schemas.common import PaginationMeta, ResponseMeta


class DrugSupplyShortageItem(BaseModel):
    shortage_key: str
    item_seq: str | None = None
    item_name: str | None = None
    entp_name: str | None = None
    biz_reg_no: str | None = None
    std_codes_raw: str | None = None
    report_date: date | None = None
    is_recent: bool = False
    has_drug_detail: bool = False
    is_active_permit: bool = False
    etc_otc_name: str | None = None
    pay_type_label: str = "비급여"
    max_price: int | None = None
    bundle_count: int = 0


class DrugSupplyShortagesResponse(BaseModel):
    item_seq: str
    has_recent_shortage: bool
    total: int
    items: list[DrugSupplyShortageItem]


class SupplyShortageListResponse(BaseModel):
    data: list[DrugSupplyShortageItem]
    pagination: PaginationMeta
    meta: ResponseMeta


class AdminDispositionLinkedDrug(BaseModel):
    item_seq: str
    item_name: str


class DrugAdminDispositionItem(BaseModel):
    adm_disps_seq: str
    match_type: str | None = None
    entp_name: str | None = None
    entp_addr: str | None = None
    item_name_raw: str | None = None
    violated_law: str | None = None
    disposition_detail: str | None = None
    settle_date: date | None = None
    open_end_date: date | None = None
    is_active: bool = False


class DrugAdminDispositionsResponse(BaseModel):
    item_seq: str
    has_active_disposition: bool
    total: int
    items: list[DrugAdminDispositionItem]


class AdminDispositionListItem(BaseModel):
    adm_disps_seq: str
    entp_name: str | None = None
    entp_addr: str | None = None
    item_name_raw: str | None = None
    violated_law: str | None = None
    disposition_detail: str | None = None
    settle_date: date | None = None
    open_end_date: date | None = None
    is_active: bool = False
    linked_drug_count: int = 0
    linked_drugs: list[AdminDispositionLinkedDrug] = Field(default_factory=list)


class AdminDispositionListResponse(BaseModel):
    data: list[AdminDispositionListItem]
    pagination: PaginationMeta
    meta: ResponseMeta
