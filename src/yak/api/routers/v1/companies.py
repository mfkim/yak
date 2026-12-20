from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request, Response
from sqlalchemy.engine import Connection

from yak.api.core.cache import CacheClient, get_cache
from yak.api.core.database import get_db_conn
from yak.api.schemas.common import ApiResponse, ResponseMeta
from yak.api.schemas.companies import (
    CompanyDetailResponse,
    CompanyDrugScope,
    CompanyDrugSort,
    CompanyDrugsResponse,
    CompanyListResponse,
    CompanySortOption,
)
from yak.api.services import companies_service

router = APIRouter(prefix="/companies", tags=["companies"])


def _build_meta(request: Request, response: Response, *, cached: bool) -> ResponseMeta:
    if request.app.state.settings.is_dev:
        response.headers["X-Cache"] = "HIT" if cached else "MISS"
    return ResponseMeta(
        request_id=str(getattr(request.state, "request_id", "unknown")),
        cached=cached,
    )


@router.get(
    "",
    response_model=CompanyListResponse,
    summary="제약사 · 수탁제조소(CMO) 디렉터리 검색 및 포트폴리오 규모별 랭킹",
)
def list_companies(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    q: Annotated[
        str | None,
        Query(max_length=80, description="제약사명(국/영문) 또는 사업자등록번호 검색"),
    ] = None,
    sort: Annotated[
        CompanySortOption,
        Query(
            description="정렬 기준 (정상허가순·신약/대조약순·CMO수탁순·최근허가순·이름순)"
        ),
    ] = "active_desc",
    has_cmo: Annotated[
        bool | None, Query(description="타사 위탁 수탁생산(CMO) 품목 보유 업체만 보기")
    ] = None,
    has_new_or_comp: Annotated[
        bool | None, Query(description="신약 또는 대조약 보유 업체만 보기")
    ] = None,
    page: Annotated[int, Query(ge=1, le=200)] = 1,
    size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> CompanyListResponse:
    summary, items, pagination, cached = companies_service.list_companies(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        q=q,
        sort=sort,
        has_cmo=has_cmo,
        has_new_or_comp=has_new_or_comp,
        page=page,
        size=size,
    )
    return CompanyListResponse(
        summary=summary,
        data=items,
        pagination=pagination,
        meta=_build_meta(request, response, cached=cached),
    )


@router.get(
    "/{identifier}",
    response_model=ApiResponse[CompanyDetailResponse],
    summary="제약사 종합 포트폴리오 · CMO 수탁 현황 · 인허가 추세 · 규제/수급 리포트",
)
def get_company_detail(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    identifier: Annotated[
        str,
        Path(
            min_length=1,
            max_length=100,
            description="사업자등록번호, 원문 업체명 또는 정규화 업체명",
        ),
    ],
) -> ApiResponse[CompanyDetailResponse]:
    data, cached = companies_service.get_company_detail(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        identifier=identifier,
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.get(
    "/{identifier}/drugs",
    response_model=CompanyDrugsResponse,
    summary="제약사 보유 파이프라인(정상·신약/대조약·취하) 및 타사 수탁생산(CMO) 품목 목록",
)
def get_company_drugs(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    identifier: Annotated[
        str,
        Path(
            min_length=1,
            max_length=100,
            description="사업자등록번호, 원문 업체명 또는 정규화 업체명",
        ),
    ],
    scope: Annotated[
        CompanyDrugScope,
        Query(
            description="own=자사정상, flagship=신약·대조약·독점권, cmo=타사수탁생산, inactive=취하"
        ),
    ] = "own",
    etc_otc: Annotated[
        str | None, Query(description="전문의약품/일반의약품 (축약: 전문/일반)")
    ] = None,
    q: Annotated[
        str | None,
        Query(max_length=80, description="품목명·성분명·위탁사·약효군·보험코드 검색"),
    ] = None,
    sort: Annotated[CompanyDrugSort, Query(description="정렬 기준")] = "default",
    page: Annotated[int, Query(ge=1, le=200)] = 1,
    size: Annotated[int, Query(ge=1, le=50)] = 15,
) -> CompanyDrugsResponse:
    company_key, items, pagination, cached = companies_service.get_company_drugs(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        identifier=identifier,
        scope=scope,
        etc_otc=etc_otc,
        q=q,
        sort=sort,
        page=page,
        size=size,
    )
    return CompanyDrugsResponse(
        company_key=company_key,
        scope=scope,
        data=items,
        pagination=pagination,
        meta=_build_meta(request, response, cached=cached),
    )
