from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy.engine import Connection

from yak.api.core.cache import CacheClient, get_cache
from yak.api.core.database import get_db_conn
from yak.api.schemas.common import ResponseMeta
from yak.api.schemas.ident import PillIdentSearchResponse
from yak.api.services import ident_service

router = APIRouter(prefix="/ident", tags=["ident"])


def _build_meta(request: Request, response: Response, *, cached: bool) -> ResponseMeta:
    if request.app.state.settings.is_dev:
        response.headers["X-Cache"] = "HIT" if cached else "MISS"
    return ResponseMeta(
        request_id=str(getattr(request.state, "request_id", "unknown")),
        cached=cached,
    )


@router.get(
    "/search",
    response_model=PillIdentSearchResponse,
    summary="알약 외형(모양·색상·분할선·각인·제형) 역검색",
)
def search_pill_ident(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    shape: Annotated[
        str | None, Query(description="모양 (원형/타원형/장방형 등)")
    ] = None,
    color: Annotated[str | None, Query(description="색상 (하양/노랑/분홍 등)")] = None,
    print_text: Annotated[
        str | None, Query(max_length=50, description="앞·뒷면 각인 문자")
    ] = None,
    line: Annotated[str | None, Query(description="분할선 (-, +, 없음 등)")] = None,
    dosage_form: Annotated[str | None, Query(description="제형 (정제/캡슐 등)")] = None,
    active_only: Annotated[bool, Query(description="유통 중(정상 허가)만 검색")] = True,
    page: Annotated[int, Query(ge=1, le=200)] = 1,
    size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> PillIdentSearchResponse:
    items, pagination, cached = ident_service.search_pill_ident(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        shape=shape,
        color=color,
        print_text=print_text,
        line=line,
        dosage_form=dosage_form,
        active_only=active_only,
        page=page,
        size=size,
    )
    return PillIdentSearchResponse(
        data=items,
        pagination=pagination,
        meta=_build_meta(request, response, cached=cached),
    )
