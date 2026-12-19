from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Path, Query, Request, Response
from sqlalchemy.engine import Connection

from yak.api.core.cache import CacheClient, get_cache
from yak.api.core.database import get_db_conn
from yak.api.schemas.common import ApiResponse, ResponseMeta
from yak.api.schemas.drug import (
    DrugAutocompleteItem,
    DrugByCodeResponse,
    DrugCompareRequest,
    DrugCompareResponse,
    DrugDetailResponse,
    DrugEasyGuideResponse,
    DrugIdentResponse,
    DrugIngredientsResponse,
    DrugResolveCodesRequest,
    DrugResolveCodesResponse,
    DrugSearchResponse,
)
from yak.api.services import drug_service

router = APIRouter(prefix="/drugs", tags=["drugs"])

SortOption = Literal[
    "relevance",
    "name_asc",
    "name_desc",
    "price_asc",
    "price_desc",
    "permit_date_desc",
]


def _build_meta(request: Request, response: Response, *, cached: bool) -> ResponseMeta:
    if request.app.state.settings.is_dev:
        response.headers["X-Cache"] = "HIT" if cached else "MISS"
    return ResponseMeta(
        request_id=str(getattr(request.state, "request_id", "unknown")),
        cached=cached,
    )


@router.get(
    "",
    response_model=DrugSearchResponse,
    summary="의약품 통합 검색 (standard/smart) · 필터 · 유통 중/중지 Facet",
)
def search_drugs(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    q: Annotated[
        str | None,
        Query(max_length=100, description="품목명·성분명·업체명·코드·질환명"),
    ] = None,
    mode: Annotated[
        Literal["standard", "smart"],
        Query(description="standard=일반 검색, smart=효능군·KCD 상병 확장 검색"),
    ] = "standard",
    etc_otc: Annotated[
        str | None, Query(description="전문의약품/일반의약품 (축약: 전문/일반)")
    ] = None,
    is_active_permit: Annotated[
        bool | None,
        Query(description="유통 중(true) / 유통 중지(false) / 전체(미지정)"),
    ] = None,
    pay_type: Annotated[
        str | None, Query(description="급여구분 (급여/비급여/임의불가 등)")
    ] = None,
    has_dur_pregnancy: Annotated[
        bool | None, Query(description="임부금기 DUR 여부")
    ] = None,
    has_active_recall: Annotated[
        bool | None, Query(description="활성 회수·판매중지 여부")
    ] = None,
    atc_lvl4: Annotated[
        str | None,
        Query(max_length=10, description="ATC 분류코드 (1~5단계 코드 또는 접두사)"),
    ] = None,
    ingr_code: Annotated[
        str | None,
        Query(
            max_length=20,
            description="심평원 주성분코드(9자리·4자리) 또는 식약처 원료코드(M코드)",
        ),
    ] = None,
    is_bioeq: Annotated[
        bool | None, Query(description="생물학적동등성 인정 여부")
    ] = None,
    is_narcotic: Annotated[
        bool | None, Query(description="마약류·향정신성 여부")
    ] = None,
    is_rare_drug: Annotated[bool | None, Query(description="희귀의약품 여부")] = None,
    has_monograph: Annotated[
        bool | None, Query(description="해외 FDA 모노그래프 보유 여부")
    ] = None,
    is_safety_otc: Annotated[
        bool | None, Query(description="편의점 안전상비의약품 지정 여부")
    ] = None,
    has_bundle: Annotated[
        bool | None, Query(description="위수탁·동일 제조소 묶음 품목 보유 여부")
    ] = None,
    has_patent: Annotated[
        bool | None, Query(description="식약처 등재특허 보유 여부")
    ] = None,
    has_supply_shortage: Annotated[
        bool | None, Query(description="최근 1년 이내 식약처 공급부족 보고 품목 필터")
    ] = None,
    is_supply_report_target: Annotated[
        bool | None, Query(description="생산·수입·공급중단 보고대상 지정 의약품 필터")
    ] = None,
    has_safety_letter: Annotated[
        bool | None, Query(description="식약처 안전성 서한·속보 연관 여부")
    ] = None,
    sort: Annotated[SortOption, Query(description="정렬 기준")] = "relevance",
    page: Annotated[int, Query(ge=1, le=500, description="페이지 번호")] = 1,
    size: Annotated[
        int, Query(ge=1, le=100, description="페이지당 건수 (최대 100)")
    ] = 20,
) -> DrugSearchResponse:
    items, facets, pagination, cached = drug_service.search_drugs(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        q=q,
        mode=mode,
        etc_otc=etc_otc,
        is_active_permit=is_active_permit,
        pay_type=pay_type,
        has_dur_pregnancy=has_dur_pregnancy,
        has_active_recall=has_active_recall,
        atc_lvl4=atc_lvl4,
        ingr_code=ingr_code,
        is_bioeq=is_bioeq,
        is_narcotic=is_narcotic,
        is_rare_drug=is_rare_drug,
        has_monograph=has_monograph,
        is_safety_otc=is_safety_otc,
        has_bundle=has_bundle,
        has_patent=has_patent,
        has_safety_letter=has_safety_letter,
        has_supply_shortage=has_supply_shortage,
        is_supply_report_target=is_supply_report_target,
        sort=sort,
        page=page,
        size=size,
    )
    return DrugSearchResponse(
        data=items,
        facets=facets,
        pagination=pagination,
        meta=_build_meta(request, response, cached=cached),
    )


@router.get(
    "/autocomplete",
    response_model=ApiResponse[list[DrugAutocompleteItem]],
    summary="검색창 의약품 자동완성",
)
def autocomplete_drugs(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    q: Annotated[
        str, Query(min_length=2, max_length=60, description="검색어 (최소 2자)")
    ],
    limit: Annotated[int, Query(ge=1, le=15, description="반환 건수 (최대 15)")] = 10,
    active_only: Annotated[
        bool, Query(description="유통 중(정상 허가) 품목만 우선 반환")
    ] = True,
) -> ApiResponse[list[DrugAutocompleteItem]]:
    items, cached = drug_service.autocomplete_drugs(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        q=q,
        limit=limit,
        active_only=active_only,
    )
    return ApiResponse(data=items, meta=_build_meta(request, response, cached=cached))


@router.get(
    "/by-code/{code}",
    response_model=ApiResponse[DrugByCodeResponse],
    summary="13자리 표준바코드 / 9자리 보험코드 역조회",
)
def get_drug_by_code(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    code: Annotated[
        str, Path(min_length=5, max_length=30, description="표준바코드 또는 보험코드")
    ],
) -> ApiResponse[DrugByCodeResponse]:
    data, cached = drug_service.get_drugs_by_code(
        conn, cache=cache, settings=request.app.state.settings, code=code
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.post(
    "/resolve-codes",
    response_model=ApiResponse[DrugResolveCodesResponse],
    summary="처방전 다중 코드(EDI·표준바코드·GS1-128·품목코드) 일괄 해석",
)
def resolve_drug_codes(
    payload: DrugResolveCodesRequest,
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
) -> ApiResponse[DrugResolveCodesResponse]:
    data, cached = drug_service.resolve_drug_codes(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        raw_text=payload.raw_text,
        codes=payload.codes,
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.post(
    "/compare",
    response_model=ApiResponse[DrugCompareResponse],
    summary="다중 의약품 나란히 비교 (2~5개)",
)
def compare_drugs(
    payload: DrugCompareRequest,
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
) -> ApiResponse[DrugCompareResponse]:
    data, cached = drug_service.compare_drugs(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        item_seqs=payload.item_seqs,
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.get(
    "/{item_seq}",
    response_model=ApiResponse[DrugDetailResponse],
    summary="의약품 상세 히어로 · 특수의약품 · 안전 요약 · 탭 건수 조회",
)
def get_drug_detail(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
) -> ApiResponse[DrugDetailResponse]:
    data, cached = drug_service.get_drug_detail(
        conn, cache=cache, settings=request.app.state.settings, item_seq=item_seq
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.get(
    "/{item_seq}/ident",
    response_model=ApiResponse[DrugIdentResponse | None],
    summary="낱알식별 상세 정보 조회",
)
def get_drug_ident(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
) -> ApiResponse[DrugIdentResponse | None]:
    data, cached = drug_service.get_drug_ident(
        conn, cache=cache, settings=request.app.state.settings, item_seq=item_seq
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.get(
    "/{item_seq}/easy-guide",
    response_model=ApiResponse[DrugEasyGuideResponse | None],
    summary="e약은요 환자용 쉬운 복약안내 조회",
)
def get_drug_easy_guide(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
) -> ApiResponse[DrugEasyGuideResponse | None]:
    data, cached = drug_service.get_drug_easy_guide(
        conn, cache=cache, settings=request.app.state.settings, item_seq=item_seq
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.get(
    "/{item_seq}/ingredients",
    response_model=ApiResponse[DrugIngredientsResponse],
    summary="공식 주성분 · 파싱 성분/첨가제 · 원료약품 분량표 조회",
)
def get_drug_ingredients(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
) -> ApiResponse[DrugIngredientsResponse]:
    data, cached = drug_service.get_drug_ingredients(
        conn, cache=cache, settings=request.app.state.settings, item_seq=item_seq
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))
