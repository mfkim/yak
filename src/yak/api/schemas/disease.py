from __future__ import annotations

from pydantic import BaseModel, Field

from yak.api.schemas.common import PaginationMeta, ResponseMeta


class DiseaseSearchItem(BaseModel):
    disease_code: str
    disease_cat3: str | None = None
    disease_kor_name: str | None = None
    disease_eng_name: str | None = None
    drug_count: int = Field(..., ge=0, description="연관 국내 의약품 수")
    is_complete_code: bool = True


class DiseaseSearchResponse(BaseModel):
    data: list[DiseaseSearchItem]
    pagination: PaginationMeta
    meta: ResponseMeta


class DiseaseDrugItem(BaseModel):
    item_seq: str
    item_name: str
    entp_name: str | None = None
    etc_otc_name: str | None = None
    is_active_permit: bool
    pay_type: str | None = None
    pay_type_label: str
    max_price: int | None = None
    item_image: str | None = None
    main_ingr_kor: str | None = None
    main_ingr_eng: str | None = None
    matched_term: str | None = None
    match_source: str | None = None
    match_score: int | None = None
    matched_disease_code: str | None = None
    is_direct_match: bool = True


class DiseaseDrugsResponse(BaseModel):
    disease_code: str
    disease_kor_name: str | None = None
    disease_eng_name: str | None = None
    data: list[DiseaseDrugItem]
    pagination: PaginationMeta
    meta: ResponseMeta
