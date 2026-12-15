from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy.engine import Connection

from yak.api.core.cache import CacheClient, get_cache
from yak.api.core.database import get_db_conn
from yak.api.schemas.common import ResponseMeta
from yak.api.schemas.safety_letter import SafetyLetterListResponse
from yak.api.services import safety_letter_service

router = APIRouter(prefix="/safety-letters", tags=["safety-letters"])


@router.get(
    "",
    response_model=SafetyLetterListResponse,
    summary="식약처 의약품 안전성 서한·속보 전체 목록 및 키워드 검색",
)
def list_safety_letters(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    q: Annotated[
        str | None, Query(max_length=100, description="제목·요약·본문 키워드 검색")
    ] = None,
    page: Annotated[int, Query(ge=1, le=200, description="페이지 번호")] = 1,
    size: Annotated[
        int, Query(ge=1, le=50, description="페이지당 건수 (최대 50)")
    ] = 20,
) -> SafetyLetterListResponse:
    items, pagination, cached = safety_letter_service.list_safety_letters(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        q=q,
        page=page,
        size=size,
    )
    if request.app.state.settings.is_dev:
        response.headers["X-Cache"] = "HIT" if cached else "MISS"
    meta = ResponseMeta(
        request_id=str(getattr(request.state, "request_id", "unknown")),
        cached=cached,
    )
    return SafetyLetterListResponse(data=items, pagination=pagination, meta=meta)
