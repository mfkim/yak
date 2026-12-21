from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from yak.api.schemas.common import PaginationMeta, ResponseMeta
from yak.api.schemas.recall import DrugRecallItem
from yak.api.schemas.safety_letter import SafetyLetterItem
from yak.api.schemas.supply_admin import (
    AdminDispositionListItem,
    DrugSupplyShortageItem,
)
from yak.api.schemas.updates import (
    UpdatesApplyDateBucket,
    UpdatesChangeItem,
    UpdatesExclusivityItem,
    UpdatesPermitItem,
    UpdatesPricingItem,
)

# 기본 티어 상수 (향후 B2B/Pro 티어 확장 시 사용자별 상한으로 대체 가능)
MAX_WATCHLIST_DRUGS = 300
MAX_WATCHLIST_INGREDIENTS = 50
MAX_WATCHLIST_COMPANIES = 50
MAX_WATCHLIST_PAGE_SIZE = 300


class WatchlistScope(BaseModel):
    """비로그인 Local-First 워치리스트 필터 범위 (추후 서버 동기화 프로필과 동일 스키마)."""

    item_seqs: list[str] = Field(
        default_factory=list,
        max_length=MAX_WATCHLIST_DRUGS,
        description="관심 품목기준코드 목록 (최대 300건)",
    )
    ingr_codes: list[str] = Field(
        default_factory=list,
        max_length=MAX_WATCHLIST_INGREDIENTS,
        description="관심 주성분코드 목록 (최대 50건)",
    )
    company_keys: list[str] = Field(
        default_factory=list,
        max_length=MAX_WATCHLIST_COMPANIES,
        description="관심 제약사 사업자등록번호/식별키 목록 (최대 50건)",
    )
    entp_names: list[str] = Field(
        default_factory=list,
        max_length=MAX_WATCHLIST_COMPANIES * 3,
        description="관심 제약사 원문 업체명 목록 (복수 업허가/사업자번호 미기재 폴백)",
    )


class WatchlistUpdatesCounts(BaseModel):
    recent_permits_90d: int = 0
    recent_cancels_90d: int = 0
    recent_changes_30d: int = 0
    recent_pricing_120d: int = 0
    expiring_exclusivity_36m: int = 0


class WatchlistUpdatesRequest(BaseModel):
    scope: WatchlistScope
    tab: Literal["permits", "changes", "pricing", "exclusivity"] = "permits"
    # permits
    kind: Literal["permit", "cancel", "all"] = "permit"
    days: int = Field(default=90, ge=0, le=3650)
    etc_otc: str | None = Field(default=None, max_length=30)
    only_new_or_comp: bool = False
    # changes
    category: Literal["all", "efficacy", "dosage", "precaution", "other"] = "all"
    active_only: bool = True
    # pricing
    apply_date: date | None = None
    pay_type: str | None = Field(default=None, max_length=20)
    # exclusivity
    horizon_months: int = Field(default=36, ge=0, le=240)
    barrier: Literal["all", "patent", "data_protection"] = "all"
    unentered_only: bool = False
    # common
    q: str | None = Field(default=None, max_length=80)
    page: int = Field(default=1, ge=1, le=200)
    size: int = Field(default=15, ge=1, le=MAX_WATCHLIST_PAGE_SIZE)


class WatchlistUpdatesResponse(BaseModel):
    tab: Literal["permits", "changes", "pricing", "exclusivity"]
    counts: WatchlistUpdatesCounts
    permits: list[UpdatesPermitItem] = Field(default_factory=list)
    changes: list[UpdatesChangeItem] = Field(default_factory=list)
    pricing: list[UpdatesPricingItem] = Field(default_factory=list)
    recent_apply_dates: list[UpdatesApplyDateBucket] = Field(default_factory=list)
    exclusivity: list[UpdatesExclusivityItem] = Field(default_factory=list)
    pagination: PaginationMeta
    meta: ResponseMeta


class WatchlistSafetyCounts(BaseModel):
    recalls: int = 0
    supply_shortages: int = 0
    admin_dispositions: int = 0
    safety_letters: int = 0


class WatchlistSafetyRequest(BaseModel):
    scope: WatchlistScope
    tab: Literal[
        "recalls", "supply-shortages", "admin-dispositions", "safety-letters"
    ] = "recalls"
    active_only: bool = True
    recent_only: bool = True
    drugs_only: bool = False
    q: str | None = Field(default=None, max_length=80)
    page: int = Field(default=1, ge=1, le=200)
    size: int = Field(default=20, ge=1, le=MAX_WATCHLIST_PAGE_SIZE)


class WatchlistSafetyResponse(BaseModel):
    tab: Literal["recalls", "supply-shortages", "admin-dispositions", "safety-letters"]
    counts: WatchlistSafetyCounts
    recalls: list[DrugRecallItem] = Field(default_factory=list)
    supply_shortages: list[DrugSupplyShortageItem] = Field(default_factory=list)
    admin_dispositions: list[AdminDispositionListItem] = Field(default_factory=list)
    safety_letters: list[SafetyLetterItem] = Field(default_factory=list)
    pagination: PaginationMeta
    meta: ResponseMeta
