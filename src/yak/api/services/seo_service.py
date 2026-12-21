from __future__ import annotations

import html
import json
import logging
import math
import re
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote

import httpx
from sqlalchemy.engine import Connection

from yak.api.core.cache import CacheClient
from yak.api.core.config import ApiSettings
from yak.api.repositories.seo_repo import (
    SITEMAP_DRUG_SHARD_SIZE,
    fetch_active_drug_count,
    fetch_seo_company,
    fetch_seo_drug,
    fetch_sitemap_companies,
    fetch_sitemap_drugs_shard,
)

logger = logging.getLogger("yak.api.seo")

_SEO_MARKER_START = "<!-- YAK_SEO_HEAD:START -->"
_SEO_MARKER_END = "<!-- YAK_SEO_HEAD:END -->"
_SEO_MARKER_RE = re.compile(
    r"<!-- YAK_SEO_HEAD:START -->.*?<!-- YAK_SEO_HEAD:END -->",
    re.DOTALL,
)
_NEDRUG_IMG_URL_RE = re.compile(
    r"^https?://nedrug\.mfds\.go\.kr/pbp/cmn/((?!pdf)[^\s#]+)$",
    re.IGNORECASE,
)
_DRUG_PATH_RE = re.compile(r"^/drugs/(\d{5,15})$")
_COMPANY_PATH_RE = re.compile(r"^/companies/([^/]+)$")

_FALLBACK_HTML_SHELL = f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  {_SEO_MARKER_START}
  <title>YAK · 의약품 정보 플랫폼</title>
  {_SEO_MARKER_END}
</head>
<body>
  <div id="root"></div>
</body>
</html>
"""

_PROJECT_ROOT = Path(__file__).resolve().parents[4]
_TEMPLATE_CACHE: dict[str, tuple[float, str]] = {}
_TEMPLATE_TTL_SEC = 60.0

STATIC_ROUTE_META: dict[str, tuple[str, str]] = {
    "/": (
        "YAK · 의약품 통합 검색 · 조제/DUR · 제약 시장 분석",
        "식약처·심평원·FDA 공식 공공데이터 기반 의약품 통합 검색, 다제 DUR 점검, 반알 분할·산제 분쇄 판정, 안심 대체조제, 약가·CMO·특허 변동 분석 플랫폼.",
    ),
    "/drugs": (
        "의약품 통합 검색 | YAK",
        "약품명·성분명·보험코드(EDI)·표준바코드(KD)로 국내 허가 의약품을 빠르게 검색하고 급여·DUR·대체조제 정보를 확인하세요.",
    ),
    "/drugs/advanced": (
        "의약품 상세 필터 검색 | YAK",
        "전문/일반, 급여 여부, 생동성·대조약, 마약류·희귀약, DUR·회수·공급부족 조건으로 의약품을 정밀 검색합니다.",
    ),
    "/ident": (
        "알약 낱알 식별 검색 | YAK",
        "알약 모양·색상·분할선·각인 문자로 정제와 캡슐 의약품을 즉시 식별합니다.",
    ),
    "/dur": (
        "다제 처방 DUR 점검 · 분할/분쇄 판정 | YAK",
        "EMR 다중 붙여넣기와 바코드 스캔으로 병용금기·효능군 중복·동일성분 중복·반알 분할 및 산제 분쇄 가능 여부를 일괄 점검합니다.",
    ),
    "/compare": (
        "의약품 비교 매트릭스 | YAK",
        "최대 5개 의약품의 주성분·상한가·동일 제조소·분할/분쇄 신호·주의 첨가제·특허·DUR 정보를 한눈에 비교합니다.",
    ),
    "/diseases": (
        "KCD-8 상병코드 의약품 역검색 | YAK",
        "통계청 KCD-8 상병코드와 질환명으로 연관 허가 의약품을 역조회합니다.",
    ),
    "/updates": (
        "허가 · 약가 · 특허 변동 현황 | YAK",
        "국내 의약품 신규 허가·취하, 허가사항 변경 타임라인, 심평원 약가 고시 등락, 특허·자료보호 만료 일정을 한곳에서 모니터링합니다.",
    ),
    "/companies": (
        "제약사 · CMO 수탁제조소 디렉터리 | YAK",
        "사업자등록번호 기준으로 통합된 국내 제약사·수탁제조소(CMO) 포트폴리오, 신약·대조약 및 규제 현황을 탐색합니다.",
    ),
    "/recalls": (
        "위해의약품 회수 · 판매중지 알림 | YAK",
        "식약처 공식 위해의약품 회수·판매중지 명령 최신 이력을 확인하고 관심 품목만 필터링할 수 있습니다.",
    ),
    "/supply-shortages": (
        "의약품 공급부족 보고 현황 | YAK",
        "식약처 의약품 공급부족 보고 이력과 동일성분 안심 대체 의약품을 빠르게 확인합니다.",
    ),
    "/admin-dispositions": (
        "의약품 행정처분 현황 | YAK",
        "식약처 의약품 등 행정처분 최신 내역과 연관 허가 의약품을 조회합니다.",
    ),
    "/safety-letters": (
        "의약품 안전성 서한 · 속보 | YAK",
        "식약처 공식 의약품 안전성 서한·속보 공지와 연관 품목 목록을 확인합니다.",
    ),
}

STATIC_SITEMAP_PATHS: tuple[str, ...] = tuple(STATIC_ROUTE_META.keys())


@dataclass(frozen=True, slots=True)
class SeoMeta:
    title: str
    description: str
    canonical_url: str
    og_type: str = "website"
    og_image: str | None = None
    robots: str = "index,follow"
    json_ld: dict[str, Any] | None = None
    status_code: int = 200


def _to_proxy_image_url(raw: str | None, base_url: str) -> str | None:
    if not raw or not raw.strip():
        return None
    trimmed = raw.strip()
    m = _NEDRUG_IMG_URL_RE.match(trimmed)
    if m:
        return f"{base_url}/mfds-img/{m.group(1)}"
    if trimmed.startswith("/"):
        return f"{base_url}{trimmed}"
    return None


def _format_price_krw(price: Any) -> str | None:
    if price is None:
        return None
    try:
        val = int(price)
    except (TypeError, ValueError):
        return None
    return f"{val:,}원" if val > 0 else None


def _truncate(text_val: str, limit: int = 155) -> str:
    clean = " ".join(text_val.split())
    if len(clean) <= limit:
        return clean
    return clean[: limit - 1].rstrip() + "…"


def _escape_json_ld(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return (
        raw.replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def load_spa_index_template(settings: ApiSettings) -> str:
    """실행 중인 Nginx의 빌드된 index.html(해시 에셋 포함)을 로드하고 60초 메모리 캐시."""
    cache_key = settings.spa_index_url
    now = time.monotonic()
    cached = _TEMPLATE_CACHE.get(cache_key)
    if cached and (now - cached[0]) < _TEMPLATE_TTL_SEC:
        return cached[1]

    html_text: str | None = None
    if cache_key.startswith(("http://", "https://")):
        try:
            resp = httpx.get(cache_key, timeout=1.5)
            if resp.status_code == 200 and "<html" in resp.text.lower():
                html_text = resp.text
        except Exception as exc:  # noqa: BLE001
            logger.debug("SPA index fetch from %s failed, using local fallback: %s", cache_key, exc)

    if html_text is None:
        for candidate in (
            _PROJECT_ROOT / "frontend" / "dist" / "index.html",
            _PROJECT_ROOT / "frontend" / "index.html",
        ):
            if candidate.is_file():
                html_text = candidate.read_text(encoding="utf-8")
                break

    if html_text is None:
        html_text = _FALLBACK_HTML_SHELL

    _TEMPLATE_CACHE[cache_key] = (now, html_text)
    return html_text


def build_head_tags(meta: SeoMeta) -> str:
    """SEO · Open Graph · Twitter Card · JSON-LD 헤드 블록 생성 (XSS 안전 이스케이프)."""
    t = html.escape(meta.title, quote=True)
    d = html.escape(meta.description, quote=True)
    u = html.escape(meta.canonical_url, quote=True)
    ot = html.escape(meta.og_type, quote=True)
    rb = html.escape(meta.robots, quote=True)

    lines = [
        _SEO_MARKER_START,
        f"    <title>{t}</title>",
        f'    <meta name="description" content="{d}" />',
        f'    <meta name="robots" content="{rb}" />',
        f'    <link rel="canonical" href="{u}" />',
        '    <meta property="og:site_name" content="YAK" />',
        '    <meta property="og:locale" content="ko_KR" />',
        f'    <meta property="og:type" content="{ot}" />',
        f'    <meta property="og:title" content="{t}" />',
        f'    <meta property="og:description" content="{d}" />',
        f'    <meta property="og:url" content="{u}" />',
        f'    <meta name="twitter:card" content="{"summary_large_image" if meta.og_image else "summary"}" />',
        f'    <meta name="twitter:title" content="{t}" />',
        f'    <meta name="twitter:description" content="{d}" />',
    ]
    if meta.og_image:
        img = html.escape(meta.og_image, quote=True)
        lines.append(f'    <meta property="og:image" content="{img}" />')
        lines.append(f'    <meta name="twitter:image" content="{img}" />')
    if meta.json_ld:
        lines.append(
            f'    <script type="application/ld+json">{_escape_json_ld(meta.json_ld)}</script>'
        )
    lines.append(f"    {_SEO_MARKER_END}")
    return "\n".join(lines)


def inject_seo_into_html(template_html: str, meta: SeoMeta) -> str:
    head_block = build_head_tags(meta)
    if _SEO_MARKER_RE.search(template_html):
        return _SEO_MARKER_RE.sub(lambda _: head_block, template_html, count=1)
    if "</head>" in template_html:
        return template_html.replace("</head>", f"{head_block}\n</head>", 1)
    return template_html


def _build_drug_seo_meta(
    conn: Connection,
    item_seq: str,
    *,
    base_url: str,
    cache: CacheClient,
    settings: ApiSettings,
) -> SeoMeta:
    cache_key = cache.build_key("seo", f"drug:{item_seq}")
    cached = cache.get_json(cache_key)
    if cached is not None:
        if cached.get("__not_found__"):
            return SeoMeta(
                title=f"품목코드 {item_seq} 의약품을 찾을 수 없습니다 | YAK",
                description="요청하신 품목기준코드에 해당하는 의약품 정보가 존재하지 않습니다.",
                canonical_url=f"{base_url}/drugs/{item_seq}",
                robots="noindex,nofollow",
                status_code=404,
            )
        row = cached
    else:
        row = fetch_seo_drug(conn, item_seq)
        if row is None:
            cache.set_json(cache_key, {"__not_found__": True}, ttl=settings.ttl_negative)
            return SeoMeta(
                title=f"품목코드 {item_seq} 의약품을 찾을 수 없습니다 | YAK",
                description="요청하신 품목기준코드에 해당하는 의약품 정보가 존재하지 않습니다.",
                canonical_url=f"{base_url}/drugs/{item_seq}",
                robots="noindex,nofollow",
                status_code=404,
            )
        serializable = {
            k: (v.isoformat() if isinstance(v, date) else v) for k, v in row.items()
        }
        cache.set_json(cache_key, serializable, ttl=settings.ttl_detail)
        row = serializable

    item_name = str(row.get("item_name") or item_seq)
    entp_name = str(row.get("entp_name") or "").strip()
    ingr = (
        row.get("hira_ingr_summary")
        or row.get("main_ingr_kor")
        or row.get("main_ingr_eng")
        or ""
    )
    pay_type = str(row.get("pay_type") or "").strip() or "비급여"
    price_str = _format_price_krw(row.get("max_price"))
    etc_otc = str(row.get("etc_otc_name") or "").strip()
    edi_code = str(row.get("edi_code") or "").strip()
    efficacy = str(row.get("efficacy_summary") or "").strip()

    title = f"{item_name} — 성분·약가·DUR·대체조제 | YAK"
    desc_parts = [
        entp_name or None,
        etc_otc or None,
        f"{pay_type} {price_str}" if price_str else pay_type,
        f"성분: {ingr}" if ingr else None,
        f"보험코드 {edi_code}" if edi_code else None,
        efficacy or None,
    ]
    description = _truncate(" · ".join(p for p in desc_parts if p), 160)
    canonical = f"{base_url}/drugs/{item_seq}"
    og_image = _to_proxy_image_url(
        row.get("big_image_url") or row.get("item_image"), base_url
    )

    drug_ld: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "Drug",
        "name": item_name,
        "url": canonical,
        "code": {
            "@type": "MedicalCode",
            "codeValue": item_seq,
            "codingSystem": "MFDS-ITEM-SEQ",
        },
    }
    if row.get("item_eng_name"):
        drug_ld["alternateName"] = str(row["item_eng_name"])
    if ingr:
        drug_ld["activeIngredient"] = str(ingr)
    if row.get("form_name"):
        drug_ld["dosageForm"] = str(row["form_name"])
    if row.get("route"):
        drug_ld["administrationRoute"] = str(row["route"])
    if entp_name:
        drug_ld["manufacturer"] = {"@type": "Organization", "name": entp_name}
    if og_image:
        drug_ld["image"] = og_image
    if etc_otc == "전문의약품":
        drug_ld["prescriptionStatus"] = "https://schema.org/PrescriptionOnly"
    elif etc_otc == "일반의약품":
        drug_ld["prescriptionStatus"] = "https://schema.org/OTC"
    if description:
        drug_ld["description"] = description

    return SeoMeta(
        title=title,
        description=description,
        canonical_url=canonical,
        og_type="article",
        og_image=og_image,
        robots="index,follow" if row.get("is_active_permit") else "noindex,follow",
        json_ld=drug_ld,
        status_code=200,
    )


def _build_company_seo_meta(
    conn: Connection,
    raw_identifier: str,
    *,
    base_url: str,
    cache: CacheClient,
    settings: ApiSettings,
) -> SeoMeta:
    identifier = unquote(raw_identifier).strip()
    cache_key = cache.build_key("seo", f"company:{identifier}")
    cached = cache.get_json(cache_key)
    if cached is not None:
        if cached.get("__not_found__"):
            return SeoMeta(
                title="제약사를 찾을 수 없습니다 | YAK",
                description="요청하신 제약사·제조소 정보를 찾을 수 없습니다.",
                canonical_url=f"{base_url}/companies/{quote(identifier, safe='')}",
                robots="noindex,nofollow",
                status_code=404,
            )
        row = cached
    else:
        row = fetch_seo_company(conn, identifier)
        if row is None:
            cache.set_json(cache_key, {"__not_found__": True}, ttl=settings.ttl_negative)
            return SeoMeta(
                title="제약사를 찾을 수 없습니다 | YAK",
                description="요청하신 제약사·제조소 정보를 찾을 수 없습니다.",
                canonical_url=f"{base_url}/companies/{quote(identifier, safe='')}",
                robots="noindex,nofollow",
                status_code=404,
            )
        serializable = {
            k: (v.isoformat() if isinstance(v, date) else v) for k, v in row.items()
        }
        cache.set_json(cache_key, serializable, ttl=settings.ttl_detail)
        row = serializable

    name = str(row["display_name"])
    canon_id = str(row.get("biz_reg_no") or name)
    canonical = f"{base_url}/companies/{quote(canon_id, safe='')}"
    active_cnt = int(row.get("active_drugs") or 0)
    total_cnt = int(row.get("total_drugs") or 0)
    title = f"{name} — 의약품 허가·CMO 수탁·규제 리포트 | YAK"
    description = _truncate(
        f"{name} 정상 허가 의약품 {active_cnt:,}품목(전체 {total_cnt:,}품목), 타사 수탁생산(CMO) 현황, 주력 약효군, 최근 4개년 인허가 추세 및 규제 리포트.",
        160,
    )
    org_ld = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": name,
        "url": canonical,
        "description": description,
    }
    return SeoMeta(
        title=title,
        description=description,
        canonical_url=canonical,
        og_type="profile",
        json_ld=org_ld,
        status_code=200,
    )


def resolve_seo_meta(
    conn: Connection,
    *,
    path: str,
    base_url: str,
    cache: CacheClient,
    settings: ApiSettings,
) -> SeoMeta:
    clean_path = "/" + path.strip().lstrip("/")
    if clean_path != "/" and clean_path.endswith("/"):
        clean_path = clean_path.rstrip("/")

    m_drug = _DRUG_PATH_RE.match(clean_path)
    if m_drug:
        return _build_drug_seo_meta(
            conn, m_drug.group(1), base_url=base_url, cache=cache, settings=settings
        )

    m_comp = _COMPANY_PATH_RE.match(clean_path)
    if m_comp:
        return _build_company_seo_meta(
            conn, m_comp.group(1), base_url=base_url, cache=cache, settings=settings
        )

    if clean_path in STATIC_ROUTE_META:
        title, description = STATIC_ROUTE_META[clean_path]
        canonical = f"{base_url}{'' if clean_path == '/' else clean_path}"
        website_ld = (
            {
                "@context": "https://schema.org",
                "@type": "WebSite",
                "name": "YAK",
                "url": base_url,
                "potentialAction": {
                    "@type": "SearchAction",
                    "target": f"{base_url}/drugs?q={{search_term_string}}",
                    "query-input": "required name=search_term_string",
                },
            }
            if clean_path == "/"
            else None
        )
        return SeoMeta(
            title=title,
            description=description,
            canonical_url=canonical,
            json_ld=website_ld,
            status_code=200,
        )

    default_title, default_desc = STATIC_ROUTE_META["/"]
    return SeoMeta(
        title=default_title,
        description=default_desc,
        canonical_url=f"{base_url}{clean_path}",
        status_code=200,
    )


def render_seo_page_html(
    conn: Connection,
    *,
    path: str,
    base_url: str,
    cache: CacheClient,
    settings: ApiSettings,
) -> tuple[str, int]:
    meta = resolve_seo_meta(
        conn, path=path, base_url=base_url, cache=cache, settings=settings
    )
    template = load_spa_index_template(settings)
    return inject_seo_into_html(template, meta), meta.status_code


def build_robots_txt(base_url: str) -> str:
    return (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /api/\n"
        "Disallow: /_seo/\n"
        "\n"
        f"Sitemap: {base_url}/sitemap.xml\n"
    )


def build_sitemap_index_xml(
    conn: Connection,
    *,
    base_url: str,
    cache: CacheClient,
    settings: ApiSettings,
) -> str:
    cache_key = cache.build_key("seo", f"sitemap-index:{base_url}")
    cached = cache.get_json(cache_key)
    if cached is not None and isinstance(cached.get("xml"), str):
        return cached["xml"]

    total_active = fetch_active_drug_count(conn)
    shard_count = max(1, math.ceil(total_active / SITEMAP_DRUG_SHARD_SIZE))

    locs = [
        f"{base_url}/sitemap-static.xml",
        f"{base_url}/sitemap-companies.xml",
        *[f"{base_url}/sitemap-drugs-{i}.xml" for i in range(1, shard_count + 1)],
    ]
    body = "\n".join(
        f"  <sitemap><loc>{html.escape(loc, quote=False)}</loc></sitemap>"
        for loc in locs
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{body}\n"
        "</sitemapindex>\n"
    )
    cache.set_json(cache_key, {"xml": xml}, ttl=settings.ttl_detail)
    return xml


def _render_urlset_xml(entries: list[tuple[str, date | None, str | None]]) -> str:
    chunks: list[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for loc, lastmod, changefreq in entries:
        parts = [f"<loc>{html.escape(loc, quote=False)}</loc>"]
        if lastmod is not None:
            parts.append(f"<lastmod>{lastmod.isoformat()}</lastmod>")
        if changefreq:
            parts.append(f"<changefreq>{changefreq}</changefreq>")
        chunks.append(f"  <url>{''.join(parts)}</url>")
    chunks.append("</urlset>\n")
    return "\n".join(chunks)


def build_static_sitemap_xml(base_url: str) -> str:
    entries: list[tuple[str, date | None, str | None]] = [
        (
            f"{base_url}{'' if p == '/' else p}",
            None,
            "daily" if p in {"/", "/updates", "/recalls"} else "weekly",
        )
        for p in STATIC_SITEMAP_PATHS
    ]
    return _render_urlset_xml(entries)


def build_companies_sitemap_xml(
    conn: Connection,
    *,
    base_url: str,
    cache: CacheClient,
    settings: ApiSettings,
) -> str:
    cache_key = cache.build_key("seo", f"sitemap-companies:{base_url}")
    cached = cache.get_json(cache_key)
    if cached is not None and isinstance(cached.get("xml"), str):
        return cached["xml"]

    rows = fetch_sitemap_companies(conn)
    entries = [
        (f"{base_url}/companies/{quote(key, safe='')}", lastmod, "weekly")
        for key, lastmod in rows
    ]
    xml = _render_urlset_xml(entries)
    cache.set_json(cache_key, {"xml": xml}, ttl=settings.ttl_detail)
    return xml


def build_drugs_sitemap_shard_xml(
    conn: Connection,
    *,
    page: int,
    base_url: str,
    cache: CacheClient,
    settings: ApiSettings,
) -> str | None:
    if page < 1:
        return None
    cache_key = cache.build_key("seo", f"sitemap-drugs-{page}:{base_url}")
    cached = cache.get_json(cache_key)
    if cached is not None:
        if cached.get("__empty__"):
            return None
        if isinstance(cached.get("xml"), str):
            return cached["xml"]

    rows = fetch_sitemap_drugs_shard(conn, page=page)
    if not rows:
        cache.set_json(cache_key, {"__empty__": True}, ttl=settings.ttl_negative)
        return None

    entries = [
        (f"{base_url}/drugs/{item_seq}", lastmod, "weekly")
        for item_seq, lastmod in rows
    ]
    xml = _render_urlset_xml(entries)
    cache.set_json(cache_key, {"xml": xml}, ttl=settings.ttl_detail)
    return xml
