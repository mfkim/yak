from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.engine import Connection

from yak.api.core.cache import CacheClient, get_cache
from yak.api.core.database import get_db_conn
from yak.api.schemas.atc import AtcHierarchyResponse
from yak.api.schemas.common import ApiResponse, ResponseMeta
from yak.api.services import atc_service

router = APIRouter(prefix="/atc", tags=["atc"])


def _build_meta(request: Request, response: Response, *, cached: bool) -> ResponseMeta:
    if request.app.state.settings.is_dev:
        response.headers["X-Cache"] = "HIT" if cached else "MISS"
    return ResponseMeta(
        request_id=str(getattr(request.state, "request_id", "unknown")),
        cached=cached,
    )


@router.get(
    "/{atc_code}/hierarchy",
    response_model=ApiResponse[AtcHierarchyResponse],
    summary="WHO ATC 코드 1~5단계 계층 구조 조회",
)
def get_atc_hierarchy(
    atc_code: str,
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
) -> ApiResponse[AtcHierarchyResponse]:
    data, cached = atc_service.get_atc_hierarchy(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        atc_code=atc_code,
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))
