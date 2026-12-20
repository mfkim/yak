from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class CmoClusterItem(BaseModel):
    cmo_key: str = Field(..., description="정규화 제조소 클러스터 식별키")
    cmo_label: str = Field(..., description="화면 표시용 제조원명")
    plant_note: str | None = Field(None, description="대표 공장 위치 메모")
    drug_count: int = Field(
        ..., description="동일성분·함량 내 해당 제조원 생산 품목 수"
    )
    share_pct: float = Field(..., description="동일성분·함량 전체 대비 점유율(%)")
    includes_source_drug: bool = Field(
        False, description="현재 조회 중인 품목이 이 제조원에서 생산되는지 여부"
    )
    min_price: int | None = None
    max_price: int | None = None


class DrugMarketSpectrumResponse(BaseModel):
    item_seq: str
    ingr_code: str | None = None
    ingr_summary: str | None = None
    has_peer_market: bool = Field(
        ...,
        description="동일 주성분코드(ingr_code) 내 경쟁 품목 존재 여부 (2품목 이상)",
    )
    active_drug_count: int = Field(
        ..., description="동일 ingr_code 정상 허가 총 품목 수"
    )
    reimbursed_priced_count: int = Field(
        0, description="동일 기준규격 급여 상한가 보유 품목 수"
    )
    reference_spec_label: str | None = Field(
        None, description="약가 비교 기준 단위 (예: '1정', '1캡슐')"
    )
    excluded_diff_spec_count: int = Field(
        0, description="단위 규격 상이로 가격 분포 계산에서 분리된 급여 품목 수"
    )
    min_price: int | None = None
    median_price: int | None = None
    max_price: int | None = None
    cheapest_item_seq: str | None = None
    cheapest_item_name: str | None = None
    source_max_price: int | None = None
    source_pay_type_label: str
    source_marker_pct: float | None = Field(
        None, description="최저(0%)~최고(100%) 약가 바 위에서의 현재 품목 위치"
    )
    source_position_label: str | None = Field(
        None,
        description="현재 품목 약가 위치 요약 (예: '최고가', '최저가', '상위 35%')",
    )
    source_cmo_key: str | None = None
    source_cmo_label: str | None = None
    source_cmo_plant_note: str | None = None
    cmo_clusters: list[CmoClusterItem]
    singleton_self_or_import_count: int = Field(
        0,
        description="타사 수탁 없이 단독 자체제조·수입으로만 생산되는 1품목 제조원 합계",
    )


ExclusivityTrackKind = Literal["data_protection", "pms_reexam", "patent"]
ExclusivityTrackStatus = Literal["active", "expired", "info_only", "none"]


class ExclusivityBarrierItem(BaseModel):
    kind: ExclusivityTrackKind
    label: str
    status: ExclusivityTrackStatus
    start_date: date | None = None
    end_date: date | None = None
    secondary_end_date: date | None = Field(
        None,
        description="등재특허 복수 존속 시 최장 만료일 (end_date는 1차 최단 만료일)",
    )
    days_remaining: int | None = None
    d_day_label: str | None = None
    detail_note: str | None = None


class DrugExclusivityResponse(BaseModel):
    item_seq: str
    has_any_exclusivity: bool = Field(
        ..., description="특허 · 재심사(PMS) · 자료보호 중 하나라도 존재하는지 여부"
    )
    overall_status: Literal["protected", "expired", "untracked"]
    effective_end_date: date | None = Field(
        None, description="현재 유효한 모든 독점 장벽 중 최종 만료일"
    )
    earliest_milestone_date: date | None = Field(
        None, description="현재 유효한 독점 장벽 중 가장 먼저 도래하는 1차 만료일"
    )
    effective_d_day_label: str | None = None
    is_comp_drug: bool = False
    comp_drug_type: str | None = None
    is_new_drug: bool = False
    new_drug_class: str | None = None
    active_patent_count: int = 0
    total_patent_count: int = 0
    same_ingr_exact_peers: int = Field(
        0, description="동일 성분·함량(ingr_code) 기진입 타 품목 수"
    )
    same_ingr_base_peers: int = Field(
        0, description="동일 주성분(ingr_base_code) 기진입 타 품목 수"
    )
    barriers: list[ExclusivityBarrierItem]
