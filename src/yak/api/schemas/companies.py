from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from yak.api.schemas.common import PaginationMeta, ResponseMeta

CompanySortOption = Literal[
    "active_desc",
    "new_comp_desc",
    "cmo_desc",
    "recent_permits_desc",
    "name_asc",
]
CompanyDrugScope = Literal["own", "flagship", "cmo", "inactive"]
CompanyDrugSort = Literal[
    "default", "permit_desc", "price_desc", "price_asc", "name_asc"
]


class CompanyDirectorySummary(BaseModel):
    total_active_companies: int
    cmo_provider_companies: int
    new_or_comp_companies: int


class CompanyListItem(BaseModel):
    company_key: str = Field(..., description="정규화 업체 식별키 (사업자번호 우선)")
    display_name: str = Field(..., description="화면 표시용 깔끔한 업체명")
    primary_entp_name: str = Field(..., description="식약처 원문 대표 업체명")
    entp_eng_name: str | None = None
    biz_reg_no: str | None = None
    active_permit_count: int
    etc_count: int
    otc_count: int
    reimbursed_count: int
    new_drug_count: int
    comp_drug_count: int
    cmo_client_drug_count: int
    recent_3y_permit_count: int
    top_class_name: str | None = None
    has_active_recall: bool


class CompanyListResponse(BaseModel):
    summary: CompanyDirectorySummary
    data: list[CompanyListItem]
    pagination: PaginationMeta
    meta: ResponseMeta


class CompanyClassShareItem(BaseModel):
    kfdc_class_no: str | None = None
    class_name: str
    drug_count: int
    share_pct: float


class CompanyCmoClientItem(BaseModel):
    company_key: str | None = None
    display_name: str
    entp_name: str
    drug_count: int


class CompanyCmoSummary(BaseModel):
    cmo_client_drug_count: int = Field(
        ..., description="타사 위탁을 받아 실제 생산해 주는 정상 허가 품목 수"
    )
    client_company_count: int = Field(..., description="위탁 고객 제약사 수")
    bundle_cluster_count: int = Field(
        ..., description="식약처 묶음의약품 수탁 제조원 클러스터 수"
    )
    plant_names: list[str]
    top_clients: list[CompanyCmoClientItem]
    top_cmo_classes: list[CompanyClassShareItem]


class CompanyYearTrendItem(BaseModel):
    year: int
    permit_count: int
    cancel_count: int
    new_or_comp_count: int


class CompanyRegulatoryDrugItem(BaseModel):
    item_seq: str
    item_name: str
    is_active_permit: bool
    has_active_recall: bool
    recall_count: int
    latest_recall_date: date | None = None
    has_recent_supply_shortage: bool
    supply_shortage_count: int
    latest_supply_shortage_date: date | None = None
    has_active_admin_disposition: bool
    admin_disposition_count: int


class CompanyRegulatorySummary(BaseModel):
    active_recall_drugs: int
    historical_recall_drugs: int
    total_recall_events: int
    recent_shortage_drugs: int
    historical_shortage_drugs: int
    supply_report_target_drugs: int
    active_admin_disp_drugs: int
    historical_admin_disp_drugs: int
    flagged_drugs: list[CompanyRegulatoryDrugItem]


class CompanyProfile(BaseModel):
    company_key: str
    display_name: str
    primary_entp_name: str
    entp_names: list[str]
    entp_eng_name: str | None = None
    biz_reg_no: str | None = None
    entp_no_count: int


class CompanyPortfolioSummary(BaseModel):
    active_permit_count: int
    inactive_permit_count: int
    etc_count: int
    otc_count: int
    etc_ratio_pct: float
    reimbursed_count: int
    imported_count: int
    self_manufactured_count: int
    outsourced_manufactured_count: int
    new_drug_count: int
    comp_drug_count: int
    bioeq_drug_count: int
    active_exclusivity_count: int
    top_therapeutic_classes: list[CompanyClassShareItem]


class CompanyDrugItem(BaseModel):
    item_seq: str
    item_name: str
    entp_name: str | None = None
    etc_otc_name: str | None = None
    is_active_permit: bool
    cancel_status: str | None = None
    permit_date: date | None = None
    edi_code: str | None = None
    pay_type_label: str
    max_price: int | None = None
    main_ingr_summary: str | None = None
    class_name: str | None = None
    is_new_drug: bool = False
    is_comp_drug: bool = False
    is_bioeq: bool = False
    has_active_exclusivity: bool = False
    has_active_recall: bool = False
    has_recent_supply_shortage: bool = False
    cmo_plant_name: str | None = None
    item_image: str | None = None
    route: str | None = None
    form_name: str | None = None


class CompanyDetailResponse(BaseModel):
    profile: CompanyProfile
    portfolio: CompanyPortfolioSummary
    flagship_drugs: list[CompanyDrugItem]
    cmo_summary: CompanyCmoSummary
    yearly_permits: list[CompanyYearTrendItem]
    regulatory: CompanyRegulatorySummary


class CompanyDrugsResponse(BaseModel):
    company_key: str
    scope: CompanyDrugScope
    data: list[CompanyDrugItem]
    pagination: PaginationMeta
    meta: ResponseMeta
