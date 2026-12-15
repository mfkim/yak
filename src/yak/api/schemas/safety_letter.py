from __future__ import annotations

from datetime import date

from pydantic import BaseModel

from yak.api.schemas.common import PaginationMeta, ResponseMeta


class SafetyLetterItem(BaseModel):
    letter_no: str
    title: str
    notice_no: str | None = None
    div_name: str | None = None
    notice_date: date | None = None
    open_start_date: date | None = None
    summary: str | None = None
    content: str | None = None
    action_detail: str | None = None
    dept_name: str | None = None
    attach_file_url: str | None = None


class SafetyLetterListResponse(BaseModel):
    data: list[SafetyLetterItem]
    pagination: PaginationMeta
    meta: ResponseMeta
