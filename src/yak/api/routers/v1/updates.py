from __future__ import annotations

from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy.engine import Connection

from yak.api.core.cache import CacheClient, get_cache
from yak.api.core.database import get_db_conn
from yak.api.schemas.common import ApiResponse, ResponseMeta
from yak.api.schemas.updates import (
    UpdatesChangesResponse,
    UpdatesExclusivityResponse,
    UpdatesPermitsResponse,
    UpdatesPricingResponse,
    UpdatesSummaryResponse,
)
from yak.api.services import updates_service

router = APIRouter(prefix="/updates", tags=["updates"])


def _build_meta(request: Request, response: Response, *, cached: bool) -> ResponseMeta:
    if request.app.state.settings.is_dev:
        response.headers["X-Cache"] = "HIT" if cached else "MISS"
    return ResponseMeta(
        request_id=str(getattr(request.state, "request_id", "unknown")),
        cached=cached,
    )


@router.get(
    "/summary",
    response_model=ApiResponse[UpdatesSummaryResponse],
    summary="허가 · 약가 · 특허 만료 변동 현황 핵심 지표 요약",
)
def get_updates_summary(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
) -> ApiResponse[UpdatesSummaryResponse]:
    data, cached = updates_service.get_updates_summary(
        conn, cache=cache, settings=request.app.state.settings
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.get(
    "/permits",
    response_model=UpdatesPermitsResponse,
    summary="신규 허가 · 취하/취소 품목 변동 목록",
)
def get_updates_permits(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    kind: Annotated[
        Literal["permit", "cancel", "all"],
        Query(description="permit=신규허가, cancel=취하·취소, all=전체"),
    ] = "permit",
    days: Annotated[
        int, Query(ge=0, le=3650, description="조회 기간 일수 (0=전체 최신순)")
    ] = 90,
    etc_otc: Annotated[
        str | None, Query(description="전문의약품/일반의약품 (축약: 전문/일반)")
    ] = None,
    only_new_or_comp: Annotated[bool, Query(description="신약·대조약만 보기")] = False,
    q: Annotated[
        str | None, Query(max_length=80, description="제품명·성분명·업체명 검색")
    ] = None,
    page: Annotated[int, Query(ge=1, le=200)] = 1,
    size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> UpdatesPermitsResponse:
    items, pagination, cached = updates_service.get_updates_permits(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        kind=kind,
        days=days,
        etc_otc=etc_otc,
        only_new_or_comp=only_new_or_comp,
        q=q,
        page=page,
        size=size,
    )
    return UpdatesPermitsResponse(
        data=items,
        pagination=pagination,
        meta=_build_meta(request, response, cached=cached),
    )


@router.get(
    "/changes",
    response_model=UpdatesChangesResponse,
    summary="허가사항 변경 현황 및 항목별 날짜 타임라인",
)
def get_updates_changes(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    days: Annotated[
        int, Query(ge=0, le=3650, description="조회 기간 일수 (0=전체 최신순)")
    ] = 30,
    category: Annotated[
        Literal["all", "efficacy", "dosage", "precaution", "other"],
        Query(description="최신 변경일 기준 변경 항목 필터"),
    ] = "all",
    active_only: Annotated[bool, Query(description="정상 유통 허가 품목만")] = True,
    q: Annotated[
        str | None, Query(max_length=80, description="제품명·성분명·업체명 검색")
    ] = None,
    page: Annotated[int, Query(ge=1, le=200)] = 1,
    size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> UpdatesChangesResponse:
    items, pagination, cached = updates_service.get_updates_changes(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        days=days,
        category=category,
        active_only=active_only,
        q=q,
        page=page,
        size=size,
    )
    return UpdatesChangesResponse(
        data=items,
        pagination=pagination,
        meta=_build_meta(request, response, cached=cached),
    )


@router.get(
    "/pricing",
    response_model=UpdatesPricingResponse,
    summary="심평원 약가 고시 적용일별 품목 및 상한가 변동 현황",
)
def get_updates_pricing(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    apply_date: Annotated[
        date | None, Query(description="특정 심평원 고시 적용일 필터 (YYYY-MM-DD)")
    ] = None,
    days: Annotated[
        int, Query(ge=0, le=3650, description="조회 기간 일수 (apply_date 미지정 시)")
    ] = 90,
    pay_type: Annotated[
        str | None, Query(max_length=20, description="급여구분 (급여/임의불가 등)")
    ] = None,
    q: Annotated[
        str | None, Query(max_length=80, description="제품명·성분명·업체명·EDI 검색")
    ] = None,
    page: Annotated[int, Query(ge=1, le=200)] = 1,
    size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> UpdatesPricingResponse:
    items, recent_dates, pagination, cached = updates_service.get_updates_pricing(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        apply_date=apply_date,
        days=days,
        pay_type=pay_type,
        q=q,
        page=page,
        size=size,
    )
    return UpdatesPricingResponse(
        data=items,
        recent_apply_dates=recent_dates,
        pagination=pagination,
        meta=_build_meta(request, response, cached=cached),
    )


@router.get(
    "/exclusivity",
    response_model=UpdatesExclusivityResponse,
    summary="특허 · 의약품 자료보호 만료 예정 품목 현황",
)
def get_updates_exclusivity(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    horizon_months: Annotated[
        int,
        Query(
            ge=0, le=240, description="만료 도래 범위 개월수 (12/36/60, 0=전체 존속)"
        ),
    ] = 36,
    barrier: Annotated[
        Literal["all", "patent", "data_protection"],
        Query(description="독점 장벽 유형 필터"),
    ] = "all",
    unentered_only: Annotated[
        bool, Query(description="동일성분·함량 미진입(경쟁 0품목) 단독 오리지널만 보기")
    ] = False,
    q: Annotated[
        str | None, Query(max_length=80, description="제품명·성분명·업체명 검색")
    ] = None,
    page: Annotated[int, Query(ge=1, le=200)] = 1,
    size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> UpdatesExclusivityResponse:
    items, pagination, cached = updates_service.get_updates_exclusivity(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        horizon_months=horizon_months,
        barrier=barrier,
        unentered_only=unentered_only,
        q=q,
        page=page,
        size=size,
    )
    return UpdatesExclusivityResponse(
        data=items,
        pagination=pagination,
        meta=_build_meta(request, response, cached=cached),
    )
