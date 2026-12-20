from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Path, Query, Request, Response
from sqlalchemy.engine import Connection

from yak.api.core.cache import CacheClient, get_cache
from yak.api.core.database import get_db_conn
from yak.api.schemas.common import ApiResponse, ResponseMeta
from yak.api.schemas.drug_tabs import (
    DrugAlternativesResponse,
    DrugBundlesResponse,
    DrugDiseasesResponse,
    DrugMonographsResponse,
    DrugOrganDosingResponse,
    DrugPackagesResponse,
    DrugPatentsResponse,
    DrugPriceHistoryResponse,
    DrugRevaluationsResponse,
    DrugSafetyLettersResponse,
    DrugSectionsResponse,
)
from yak.api.schemas.dur import DrugDurComboDrugsResponse, DrugDurResponse
from yak.api.schemas.intelligence import (
    DrugExclusivityResponse,
    DrugMarketSpectrumResponse,
)
from yak.api.schemas.recall import DrugRecallsResponse
from yak.api.schemas.supply_admin import (
    DrugAdminDispositionsResponse,
    DrugSupplyShortagesResponse,
)
from yak.api.services import (
    drug_tabs_service,
    dur_service,
    intelligence_service,
    recall_service,
    supply_admin_service,
)

router = APIRouter(prefix="/drugs", tags=["drugs"])


def _build_meta(request: Request, response: Response, *, cached: bool) -> ResponseMeta:
    if request.app.state.settings.is_dev:
        response.headers["X-Cache"] = "HIT" if cached else "MISS"
    return ResponseMeta(
        request_id=str(getattr(request.state, "request_id", "unknown")),
        cached=cached,
    )


@router.get(
    "/{item_seq}/sections",
    response_model=ApiResponse[DrugSectionsResponse],
    summary="허가 원문 구조화 문단 조회 (EE/UD/NB/PN)",
)
def get_drug_sections(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
    doc_type: Annotated[
        Literal["EE", "UD", "NB", "PN"] | None,
        Query(description="문서 유형 필터 (EE=효능, UD=용법, NB=주의, PN=전문가)"),
    ] = None,
    organ_only: Annotated[
        bool, Query(description="신장애·간장애 관련 문단만 필터")
    ] = False,
) -> ApiResponse[DrugSectionsResponse]:
    data, cached = drug_tabs_service.get_drug_sections(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        item_seq=item_seq,
        doc_type=doc_type,
        organ_only=organ_only,
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.get(
    "/{item_seq}/organ-dosing",
    response_model=ApiResponse[DrugOrganDosingResponse],
    summary="신장애·간장애 투여 주의 발췌 (+ FDA 특수환자군 참고)",
)
def get_drug_organ_dosing(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
) -> ApiResponse[DrugOrganDosingResponse]:
    data, cached = drug_tabs_service.get_drug_organ_dosing(
        conn, cache=cache, settings=request.app.state.settings, item_seq=item_seq
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.get(
    "/{item_seq}/packages",
    response_model=ApiResponse[DrugPackagesResponse],
    summary="포장별 표준바코드 · 보험코드 · 급여/약가 목록 조회",
)
def get_drug_packages(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
) -> ApiResponse[DrugPackagesResponse]:
    data, cached = drug_tabs_service.get_drug_packages(
        conn, cache=cache, settings=request.app.state.settings, item_seq=item_seq
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.get(
    "/{item_seq}/price-history",
    response_model=ApiResponse[DrugPriceHistoryResponse],
    summary="보험코드별 약가·급여 SCD Type 2 변동 시계열 (+ 직전 대비 증감)",
)
def get_drug_price_history(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
    edi_code: Annotated[
        str | None, Query(max_length=20, description="특정 보험코드 필터")
    ] = None,
) -> ApiResponse[DrugPriceHistoryResponse]:
    data, cached = drug_tabs_service.get_drug_price_history(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        item_seq=item_seq,
        edi_code=edi_code,
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.get(
    "/{item_seq}/alternatives",
    response_model=DrugAlternativesResponse,
    summary="대체가능 의약품 (동일성분 / 동일약효 2탭 · 절감액 · 페이징)",
)
def get_drug_alternatives(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
    group: Annotated[
        Literal["same_ingredient", "same_efficacy", "all"],
        Query(description="same_ingredient=동일성분, same_efficacy=동일약효, all=전체"),
    ] = "same_ingredient",
    sort: Annotated[
        Literal["default", "price_asc", "price_desc", "bioeq_first", "name_asc"],
        Query(description="정렬 기준"),
    ] = "default",
    q: Annotated[
        str | None,
        Query(max_length=80, description="대체약 품목명·제약사·보험코드 검색"),
    ] = None,
    safe_subst_only: Annotated[
        bool,
        Query(
            description="안심 대체조제 후보만 보기 (동일성분·함량 + 정상 급여 + 생동/대조/위수탁 + 활성 회수·최근 1년 공급부족 미보고)"
        ),
    ] = False,
    exclude_additives: Annotated[
        str | None,
        Query(
            max_length=160,
            description="제외할 주의 첨가제 코드 (쉼표 구분: lactose,tar_color,aspartame,benzoate_paraben,sulfite,benzalkonium,benzyl_alcohol,sorbitol_fructose)",
        ),
    ] = None,
    cmo_key: Annotated[
        str | None,
        Query(max_length=80, description="특정 실제 제조소(CMO) 클러스터 필터 키"),
    ] = None,
    page: Annotated[int, Query(ge=1, le=200, description="페이지 번호")] = 1,
    size: Annotated[
        int, Query(ge=1, le=50, description="페이지당 건수 (최대 50)")
    ] = 20,
) -> DrugAlternativesResponse:
    items, counts, twin_brief, pagination, cached = (
        drug_tabs_service.get_drug_alternatives(
            conn,
            cache=cache,
            settings=request.app.state.settings,
            item_seq=item_seq,
            group=group,
            sort=sort,
            q=q,
            safe_subst_only=safe_subst_only,
            exclude_additives=exclude_additives,
            cmo_key=cmo_key,
            page=page,
            size=size,
        )
    )
    return DrugAlternativesResponse(
        data=items,
        counts=counts,
        twin_brief=twin_brief,
        pagination=pagination,
        meta=_build_meta(request, response, cached=cached),
    )


@router.get(
    "/{item_seq}/dur",
    response_model=ApiResponse[DrugDurResponse],
    summary="품목 DUR 7종 상세 규칙 + 병용금기 상대 성분 요약",
)
def get_drug_dur(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
) -> ApiResponse[DrugDurResponse]:
    data, cached = dur_service.get_drug_dur(
        conn, cache=cache, settings=request.app.state.settings, item_seq=item_seq
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.get(
    "/{item_seq}/dur/combo-drugs",
    response_model=DrugDurComboDrugsResponse,
    summary="병용금기 상대 성분에 해당하는 실제 국내 의약품 목록",
)
def get_drug_dur_combo_drugs(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
    target_ingr_code: Annotated[
        str | None, Query(max_length=20, description="병용금기 상대 성분코드 필터")
    ] = None,
    q: Annotated[
        str | None,
        Query(max_length=80, description="결과 내 제품명·성분명·업체명 검색"),
    ] = None,
    page: Annotated[int, Query(ge=1, le=200, description="페이지 번호")] = 1,
    size: Annotated[
        int, Query(ge=1, le=50, description="페이지당 건수 (최대 50)")
    ] = 20,
) -> DrugDurComboDrugsResponse:
    items, pagination, cached = dur_service.get_drug_dur_combo_drugs(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        item_seq=item_seq,
        target_ingr_code=target_ingr_code,
        q=q,
        page=page,
        size=size,
    )
    return DrugDurComboDrugsResponse(
        data=items,
        pagination=pagination,
        meta=_build_meta(request, response, cached=cached),
    )


@router.get(
    "/{item_seq}/diseases",
    response_model=DrugDiseasesResponse,
    summary="연관 상병코드 (대표 상병 + 하위 세부코드 계층 펼침 · 재검색)",
)
def get_drug_diseases(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
    q: Annotated[
        str | None,
        Query(max_length=80, description="결과 내 재검색 (상병코드/상병명/하위부위명)"),
    ] = None,
    parent_code: Annotated[
        str | None,
        Query(
            max_length=20, description="특정 대표 상병코드의 하위 세부코드 펼침 조회"
        ),
    ] = None,
    page: Annotated[int, Query(ge=1, le=200, description="페이지 번호")] = 1,
    size: Annotated[
        int, Query(ge=1, le=100, description="페이지당 건수 (최대 100)")
    ] = 20,
) -> DrugDiseasesResponse:
    items, total_with_subcodes, pagination, cached = (
        drug_tabs_service.get_drug_diseases(
            conn,
            cache=cache,
            settings=request.app.state.settings,
            item_seq=item_seq,
            q=q,
            parent_code=parent_code,
            page=page,
            size=size,
        )
    )
    return DrugDiseasesResponse(
        data=items,
        total_with_subcodes=total_with_subcodes,
        pagination=pagination,
        meta=_build_meta(request, response, cached=cached),
    )


@router.get(
    "/{item_seq}/recalls",
    response_model=ApiResponse[DrugRecallsResponse],
    summary="품목별 위해의약품 회수·판매중지 이력 조회",
)
def get_drug_recalls(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
) -> ApiResponse[DrugRecallsResponse]:
    data, cached = recall_service.get_drug_recalls(
        conn, cache=cache, settings=request.app.state.settings, item_seq=item_seq
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.get(
    "/{item_seq}/monographs",
    response_model=ApiResponse[DrugMonographsResponse],
    summary="해외 FDA 19섹션 모노그래프 + 국문 요약 + 법적 출처 고지",
)
def get_drug_monographs(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
    summary_only: Annotated[
        bool, Query(description="true 시 국문 요약·핵심 메타만 경량 반환")
    ] = False,
) -> ApiResponse[DrugMonographsResponse]:
    data, cached = drug_tabs_service.get_drug_monographs(
        conn,
        cache=cache,
        settings=request.app.state.settings,
        item_seq=item_seq,
        summary_only=summary_only,
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.get(
    "/{item_seq}/bundles",
    response_model=ApiResponse[DrugBundlesResponse],
    summary="묶음의약품(위수탁·동일 제조소 대표 및 쌍둥이약 클러스터) 조회",
)
def get_drug_bundles(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
) -> ApiResponse[DrugBundlesResponse]:
    data, cached = drug_tabs_service.get_drug_bundles(
        conn, cache=cache, settings=request.app.state.settings, item_seq=item_seq
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.get(
    "/{item_seq}/patents",
    response_model=ApiResponse[DrugPatentsResponse],
    summary="식약처 등재특허 · 국내 특허현황 및 존속만료일 조회",
)
def get_drug_patents(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
) -> ApiResponse[DrugPatentsResponse]:
    data, cached = drug_tabs_service.get_drug_patents(
        conn, cache=cache, settings=request.app.state.settings, item_seq=item_seq
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.get(
    "/{item_seq}/revaluations",
    response_model=ApiResponse[DrugRevaluationsResponse],
    summary="식약처 의약품 재평가(문헌·생동·임상) 결과 이력 조회",
)
def get_drug_revaluations(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
) -> ApiResponse[DrugRevaluationsResponse]:
    data, cached = drug_tabs_service.get_drug_revaluations(
        conn, cache=cache, settings=request.app.state.settings, item_seq=item_seq
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.get(
    "/{item_seq}/safety-letters",
    response_model=ApiResponse[DrugSafetyLettersResponse],
    summary="품목 연관 식약처 의약품 안전성 서한·속보 조회",
)
def get_drug_safety_letters(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
) -> ApiResponse[DrugSafetyLettersResponse]:
    data, cached = drug_tabs_service.get_drug_safety_letters(
        conn, cache=cache, settings=request.app.state.settings, item_seq=item_seq
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.get(
    "/{item_seq}/supply-shortages",
    response_model=ApiResponse[DrugSupplyShortagesResponse],
    summary="품목별 식약처 의약품 공급부족 보고 이력 조회",
)
def get_drug_supply_shortages(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
) -> ApiResponse[DrugSupplyShortagesResponse]:
    data, cached = supply_admin_service.get_drug_supply_shortages(
        conn, cache=cache, settings=request.app.state.settings, item_seq=item_seq
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.get(
    "/{item_seq}/admin-dispositions",
    response_model=ApiResponse[DrugAdminDispositionsResponse],
    summary="품목별 식약처 의약품 행정처분 이력 조회",
)
def get_drug_admin_dispositions(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
) -> ApiResponse[DrugAdminDispositionsResponse]:
    data, cached = supply_admin_service.get_drug_admin_dispositions(
        conn, cache=cache, settings=request.app.state.settings, item_seq=item_seq
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.get(
    "/{item_seq}/market-spectrum",
    response_model=ApiResponse[DrugMarketSpectrumResponse],
    summary="동일 주성분·함량(ingr_code) 약가 분포 스펙트럼 및 실제 제조소(CMO) 클러스터 맵",
)
def get_drug_market_spectrum(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
) -> ApiResponse[DrugMarketSpectrumResponse]:
    data, cached = intelligence_service.get_drug_market_spectrum(
        conn, cache=cache, settings=request.app.state.settings, item_seq=item_seq
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))


@router.get(
    "/{item_seq}/exclusivity",
    response_model=ApiResponse[DrugExclusivityResponse],
    summary="독점권 보호·만료 통합 타임라인 (특허 · PMS 재심사 · 의약품 자료보호 · 경쟁 진입 현황)",
)
def get_drug_exclusivity(
    request: Request,
    response: Response,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    item_seq: Annotated[
        str, Path(min_length=4, max_length=20, description="품목기준코드")
    ],
) -> ApiResponse[DrugExclusivityResponse]:
    data, cached = intelligence_service.get_drug_exclusivity(
        conn, cache=cache, settings=request.app.state.settings, item_seq=item_seq
    )
    return ApiResponse(data=data, meta=_build_meta(request, response, cached=cached))
