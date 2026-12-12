from __future__ import annotations

from datetime import date

from pydantic import BaseModel


class DrugRecallItem(BaseModel):
    recall_key: str
    item_seq: str | None = None
    item_name: str | None = None
    entp_name: str | None = None
    recall_reason: str | None = None
    lot_no: str | None = None
    manufacture_date_raw: str | None = None
    shelf_life_raw: str | None = None
    package_unit: str | None = None
    command_date: date | None = None
    open_end_date: date | None = None
    is_active: bool
    remark: str | None = None


class DrugRecallsResponse(BaseModel):
    item_seq: str
    has_active_recall: bool
    total: int
    items: list[DrugRecallItem]


from yak.api.schemas.common import PaginationMeta, ResponseMeta


class RecallListResponse(BaseModel):
    data: list[DrugRecallItem]
    pagination: PaginationMeta
    meta: ResponseMeta
