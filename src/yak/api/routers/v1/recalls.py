from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy.engine import Connection

from yak.api.core.cache import CacheClient, get_cache
from yak.api.core.database import get_db_conn
from yak.api.schemas.common import ResponseMeta
from yak.api.schemas.recall import RecallListResponse
from yak.api.services import recall_service

router = APIRouter(prefix="/recalls", tags=["recalls"])


def _build_meta(request: Request, response: Response, *, cached: bool) -> ResponseMeta:
    if request.app.state.settings.is_dev:
        response.headers["X-Cache"] = "HIT" if cached else "MISS"
    return ResponseMeta(
        request_id=str(getattr(request.state, "request_id", "unknown")),
        cached=cached,
    )


@router.get(
    "",
    response_model=RecallListResponse,
    summary="전체 위해의약품 회수·판매중지 목록 조회",
)
def list_recalls(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    active_only: Annotated[bool, Query(description="현재 활성 회수 건만 조회")] = True,
    q: Annotated[
        str | None,
        Query(max_length=80, description="품목명·업체명·회수사유·제조번호 검색"),
    ] = None,
    page: Annotated[int, Query(ge=1, le=200)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> RecallListResponse:
    items, pagination, cached = recall_service.list_recalls(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        active_only=active_only,
        q=q,
        page=page,
        size=size,
    )
    return RecallListResponse(
        data=items,
        pagination=pagination,
        meta=_build_meta(request, response, cached=cached),
    )
