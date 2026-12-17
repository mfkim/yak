from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy.engine import Connection

from yak.api.core.cache import CacheClient, get_cache
from yak.api.core.database import get_db_conn
from yak.api.schemas.common import ResponseMeta
from yak.api.schemas.supply_admin import (
    AdminDispositionListResponse,
    SupplyShortageListResponse,
)
from yak.api.services import supply_admin_service

router = APIRouter(tags=["safety-center"])


def _build_meta(request: Request, response: Response, *, cached: bool) -> ResponseMeta:
    if request.app.state.settings.is_dev:
        response.headers["X-Cache"] = "HIT" if cached else "MISS"
    return ResponseMeta(
        request_id=str(getattr(request.state, "request_id", "unknown")),
        cached=cached,
    )


@router.get(
    "/supply-shortages",
    response_model=SupplyShortageListResponse,
    summary="식약처 의약품 공급부족 보고 목록 조회",
)
def list_supply_shortages(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    recent_only: Annotated[
        bool, Query(description="최근 1년 이내 보고 건만 조회")
    ] = True,
    q: Annotated[
        str | None,
        Query(max_length=80, description="품목명·업체명·품목코드·표준코드 검색"),
    ] = None,
    page: Annotated[int, Query(ge=1, le=200)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> SupplyShortageListResponse:
    items, pagination, cached = supply_admin_service.list_supply_shortages(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        recent_only=recent_only,
        q=q,
        page=page,
        size=size,
    )
    return SupplyShortageListResponse(
        data=items,
        pagination=pagination,
        meta=_build_meta(request, response, cached=cached),
    )


@router.get(
    "/admin-dispositions",
    response_model=AdminDispositionListResponse,
    summary="식약처 의약품 등 행정처분 목록 조회",
)
def list_admin_dispositions(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    active_only: Annotated[
        bool, Query(description="현재 공개 진행 중인 처분만 조회")
    ] = True,
    drugs_only: Annotated[
        bool, Query(description="허가 의약품(mfds_drugs)이 매핑된 처분만 조회")
    ] = False,
    q: Annotated[
        str | None,
        Query(max_length=80, description="업체명·품목명·처분내용·위반법령 검색"),
    ] = None,
    page: Annotated[int, Query(ge=1, le=200)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> AdminDispositionListResponse:
    items, pagination, cached = supply_admin_service.list_admin_dispositions(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        active_only=active_only,
        drugs_only=drugs_only,
        q=q,
        page=page,
        size=size,
    )
    return AdminDispositionListResponse(
        data=items,
        pagination=pagination,
        meta=_build_meta(request, response, cached=cached),
    )
