from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.engine import Connection

from yak.api.core.cache import CacheClient, get_cache
from yak.api.core.database import get_db_conn
from yak.api.schemas.common import ResponseMeta
from yak.api.schemas.watchlist import (
    WatchlistSafetyRequest,
    WatchlistSafetyResponse,
    WatchlistUpdatesRequest,
    WatchlistUpdatesResponse,
)
from yak.api.services import watchlist_service

router = APIRouter(prefix="/watchlist", tags=["watchlist"])


def _build_meta(request: Request, response: Response, *, cached: bool) -> ResponseMeta:
    if request.app.state.settings.is_dev:
        response.headers["X-Cache"] = "HIT" if cached else "MISS"
    return ResponseMeta(
        request_id=str(getattr(request.state, "request_id", "unknown")),
        cached=cached,
    )


@router.post(
    "/updates",
    response_model=WatchlistUpdatesResponse,
    summary="관심 목록(품목·성분·제약사) 기반 허가·변경·약가·독점권 변동 필터링",
)
def filter_watchlist_updates(
    payload: WatchlistUpdatesRequest,
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
) -> WatchlistUpdatesResponse:
    result, cached = watchlist_service.query_watchlist_updates(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        req=payload,
    )
    return WatchlistUpdatesResponse(
        **result,  # type: ignore[arg-type]
        meta=_build_meta(request, response, cached=cached),
    )


@router.post(
    "/safety",
    response_model=WatchlistSafetyResponse,
    summary="관심 목록(품목·성분·제약사) 기반 회수·공급부족·행정처분·안전성 서한 필터링",
)
def filter_watchlist_safety(
    payload: WatchlistSafetyRequest,
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
) -> WatchlistSafetyResponse:
    result, cached = watchlist_service.query_watchlist_safety(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        req=payload,
    )
    return WatchlistSafetyResponse(
        **result,  # type: ignore[arg-type]
        meta=_build_meta(request, response, cached=cached),
    )
