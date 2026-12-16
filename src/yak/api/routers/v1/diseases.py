from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request, Response
from sqlalchemy.engine import Connection

from yak.api.core.cache import CacheClient, get_cache
from yak.api.core.database import get_db_conn
from yak.api.schemas.common import ResponseMeta
from yak.api.schemas.disease import DiseaseDrugsResponse, DiseaseSearchResponse
from yak.api.services import disease_service

router = APIRouter(prefix="/diseases", tags=["diseases"])


def _build_meta(request: Request, response: Response, *, cached: bool) -> ResponseMeta:
    if request.app.state.settings.is_dev:
        response.headers["X-Cache"] = "HIT" if cached else "MISS"
    return ResponseMeta(
        request_id=str(getattr(request.state, "request_id", "unknown")),
        cached=cached,
    )


@router.get(
    "/search",
    response_model=DiseaseSearchResponse,
    summary="KCD-8 상병코드 · 상병명 검색",
)
def search_diseases(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    q: Annotated[
        str, Query(min_length=1, max_length=80, description="상병코드 또는 상병명")
    ],
    page: Annotated[int, Query(ge=1, le=200)] = 1,
    size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> DiseaseSearchResponse:
    items, pagination, cached = disease_service.search_diseases(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        q=q,
        page=page,
        size=size,
    )
    return DiseaseSearchResponse(
        data=items,
        pagination=pagination,
        meta=_build_meta(request, response, cached=cached),
    )


@router.get(
    "/{disease_code}/drugs",
    response_model=DiseaseDrugsResponse,
    summary="특정 KCD-8 상병코드의 연관 의약품 역조회",
)
def get_drugs_by_disease(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    disease_code: Annotated[
        str, Path(min_length=2, max_length=15, description="KCD-8 상병코드")
    ],
    active_only: Annotated[bool, Query(description="유통 중(정상 허가)만 조회")] = True,
    page: Annotated[int, Query(ge=1, le=200)] = 1,
    size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> DiseaseDrugsResponse:
    info, items, pagination, cached = disease_service.get_drugs_by_disease(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        disease_code=disease_code,
        active_only=active_only,
        page=page,
        size=size,
    )
    return DiseaseDrugsResponse(
        disease_code=str(info["disease_code"]),
        disease_kor_name=info.get("disease_kor_name"),
        disease_eng_name=info.get("disease_eng_name"),
        data=items,
        pagination=pagination,
        meta=_build_meta(request, response, cached=cached),
    )
