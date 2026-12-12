from __future__ import annotations

from pydantic import BaseModel

from yak.api.schemas.common import PaginationMeta, ResponseMeta


class PillIdentSearchItem(BaseModel):
    item_seq: str
    item_name: str
    entp_name: str | None = None
    etc_otc_name: str | None = None
    is_active_permit: bool
    pay_type: str | None = None
    pay_type_label: str
    item_image: str | None = None
    drug_shape: str | None = None
    color_front: str | None = None
    color_back: str | None = None
    print_front: str | None = None
    print_back: str | None = None
    line_front: str | None = None
    line_back: str | None = None
    length_long: str | None = None
    length_short: str | None = None
    thickness: str | None = None
    form_name: str | None = None
    class_name: str | None = None


class PillIdentSearchResponse(BaseModel):
    data: list[PillIdentSearchItem]
    pagination: PaginationMeta
    meta: ResponseMeta
