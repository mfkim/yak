from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.engine import Connection

from yak.api.core.cache import CacheClient, get_cache
from yak.api.core.database import get_db_conn
from yak.api.schemas.common import ApiResponse, ResponseMeta
from yak.api.schemas.dur import DurCheckRequest, DurCheckResponse
from yak.api.services import dur_service

router = APIRouter(prefix="/dur", tags=["dur"])


def _build_meta(request: Request, response: Response, *, cached: bool) -> ResponseMeta:
    if request.app.state.settings.is_dev:
        response.headers["X-Cache"] = "HIT" if cached else "MISS"
    return ResponseMeta(
        request_id=str(getattr(request.state, "request_id", "unknown")),
        cached=cached,
    )


@router.post(
    "/check",
    response_model=ApiResponse[DurCheckResponse],
    summary="다제 처방 DUR 통합 점검 (2~20개: 병용금기 · 효능군중복 · 동일성분 · 개별 DUR)",
)
def check_multi_drug_dur(
    payload: DurCheckRequest,
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
) -> ApiResponse[DurCheckResponse]:
    data, cached = dur_service.check_multi_drug_dur(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        item_seqs=payload.item_seqs,
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))
