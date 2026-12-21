from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import HTMLResponse, PlainTextResponse
from sqlalchemy.engine import Connection

from yak.api.core.cache import CacheClient, get_cache
from yak.api.core.config import ApiSettings
from yak.api.core.database import get_db_conn
from yak.api.services.seo_service import (
    build_companies_sitemap_xml,
    build_drugs_sitemap_shard_xml,
    build_robots_txt,
    build_sitemap_index_xml,
    build_static_sitemap_xml,
    render_seo_page_html,
)

# 검색엔진 색인 · 메신저 OG 미리보기용 경량 라우터 (/api/v1 계약과 분리)
router = APIRouter(include_in_schema=False)


def _resolve_public_base_url(request: Request, settings: ApiSettings) -> str:
    if settings.public_base_url:
        return settings.public_base_url
    proto = (
        request.headers.get("x-forwarded-proto")
        or request.url.scheme
        or "http"
    ).split(",")[0].strip()
    host = (
        request.headers.get("x-forwarded-host")
        or request.headers.get("host")
        or request.url.netloc
        or "localhost:8080"
    ).split(",")[0].strip()
    return f"{proto}://{host}".rstrip("/")


@router.get("/robots.txt", response_class=PlainTextResponse)
def get_robots_txt(request: Request) -> PlainTextResponse:
    settings: ApiSettings = request.app.state.settings
    base_url = _resolve_public_base_url(request, settings)
    return PlainTextResponse(
        content=build_robots_txt(base_url),
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.get("/sitemap.xml")
def get_sitemap_index(
    request: Request,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
) -> Response:
    settings: ApiSettings = request.app.state.settings
    base_url = _resolve_public_base_url(request, settings)
    xml = build_sitemap_index_xml(
        conn, base_url=base_url, cache=cache, settings=settings
    )
    return Response(
        content=xml,
        media_type="application/xml; charset=utf-8",
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.get("/sitemap-static.xml")
def get_sitemap_static(request: Request) -> Response:
    settings: ApiSettings = request.app.state.settings
    base_url = _resolve_public_base_url(request, settings)
    return Response(
        content=build_static_sitemap_xml(base_url),
        media_type="application/xml; charset=utf-8",
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.get("/sitemap-companies.xml")
def get_sitemap_companies(
    request: Request,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
) -> Response:
    settings: ApiSettings = request.app.state.settings
    base_url = _resolve_public_base_url(request, settings)
    xml = build_companies_sitemap_xml(
        conn, base_url=base_url, cache=cache, settings=settings
    )
    return Response(
        content=xml,
        media_type="application/xml; charset=utf-8",
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.get("/sitemap-drugs-{page}.xml")
def get_sitemap_drugs_shard(
    page: int,
    request: Request,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
) -> Response:
    settings: ApiSettings = request.app.state.settings
    base_url = _resolve_public_base_url(request, settings)
    xml = build_drugs_sitemap_shard_xml(
        conn, page=page, base_url=base_url, cache=cache, settings=settings
    )
    if xml is None:
        raise HTTPException(status_code=404, detail="Sitemap shard not found")
    return Response(
        content=xml,
        media_type="application/xml; charset=utf-8",
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.get("/_seo/render", response_class=HTMLResponse)
def render_seo_html(
    request: Request,
    conn: Annotated[Connection, Depends(get_db_conn)],
    cache: Annotated[CacheClient, Depends(get_cache)],
    path: Annotated[str | None, Query(max_length=512)] = None,
) -> HTMLResponse:
    settings: ApiSettings = request.app.state.settings
    raw_target = path
    if not raw_target:
        orig_uri = request.headers.get("x-original-uri") or "/"
        raw_target = orig_uri.split("?", 1)[0]
    base_url = _resolve_public_base_url(request, settings)
    body, status_code = render_seo_page_html(
        conn, path=raw_target, base_url=base_url, cache=cache, settings=settings
    )
    return HTMLResponse(
        content=body,
        status_code=status_code,
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
    )
