from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class MetaCounts(BaseModel):
    total_drugs: int = Field(..., description="전체 의약품 품목 수")
    active_permits: int = Field(..., description="유통 중(정상 허가) 품목 수")
    inactive_permits: int = Field(
        ..., description="유통 중지(취하·만료·취소 등) 품목 수"
    )
    with_pill_ident: int = Field(..., description="낱알 식별 정보 보유 품목 수")
    with_easy_guide: int = Field(..., description="e약은요 복약안내 보유 품목 수")
    with_monograph: int = Field(..., description="해외 FDA 모노그래프 보유 품목 수")
    with_active_recall: int = Field(..., description="활성 회수·판매중지 품목 수")


class FilterOptions(BaseModel):
    etc_otc_names: list[str] = Field(..., description="전문/일반 구분 목록")
    pay_types: list[str] = Field(..., description="급여 구분 목록 (비급여 포함)")
    cancel_statuses: list[str] = Field(..., description="허가 상태 구분 목록")
    drug_shapes: list[str] = Field(..., description="낱알 모양 드롭다운 목록")
    colors: list[str] = Field(..., description="낱알 색상 드롭다운 목록")
    dosage_forms: list[str] = Field(..., description="제형 드롭다운 목록")
    routes: list[str] = Field(..., description="투여 경로 목록")


class FilterMetaResponse(BaseModel):
    counts: MetaCounts
    options: FilterOptions
    suggested_queries: list[str] = Field(..., description="홈 화면 예시 검색어 칩")
    latest_permit_date: date | None = Field(None, description="최신 허가일자 기준")
    latest_change_date: date | None = Field(None, description="최신 변경일자 기준")
    latest_price_apply_date: date | None = Field(
        None, description="최신 심평원 약가 고시 적용일 기준"
    )
    latest_recall_date: date | None = Field(
        None, description="최신 위해의약품 회수·판매중지 명령일 기준"
    )
    latest_shortage_date: date | None = Field(
        None, description="최신 의약품 공급부족 보고일 기준"
    )
    latest_safety_letter_date: date | None = Field(
        None, description="최신 의약품 안전성 서한·속보 공지일 기준"
    )
