from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.engine import Connection

from yak.api.core.cache import CacheClient, get_cache
from yak.api.core.database import get_db_conn
from yak.api.schemas.common import ApiResponse, ResponseMeta
from yak.api.schemas.meta import FilterMetaResponse
from yak.api.services import meta_service

router = APIRouter(prefix="/meta", tags=["meta"])


def _build_meta(request: Request, response: Response, *, cached: bool) -> ResponseMeta:
    if request.app.state.settings.is_dev:
        response.headers["X-Cache"] = "HIT" if cached else "MISS"
    return ResponseMeta(
        request_id=str(getattr(request.state, "request_id", "unknown")),
        cached=cached,
    )


@router.get(
    "/filters",
    response_model=ApiResponse[FilterMetaResponse],
    summary="홈 통계 · 기준일 · 필터 드롭다운 옵션 조회",
)
def get_filters_meta(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
) -> ApiResponse[FilterMetaResponse]:
    data, cached = meta_service.get_filter_meta(
        conn, cache=cache, settings=request.app.state.settings
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))
