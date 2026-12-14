from __future__ import annotations

import re

from sqlalchemy.engine import Connection

from yak.api.core.cache import NOT_FOUND_SENTINEL, CacheClient
from yak.api.core.config import ApiSettings
from yak.api.core.exceptions import InvalidParameterError, NotFoundError
from yak.api.repositories import atc_repo
from yak.api.schemas.atc import AtcHierarchyResponse, AtcLevelNode

_ATC_CODE_RE = re.compile(r"^[A-Z](?:\d{2}(?:[A-Z](?:[A-Z](?:\d{2})?)?)?)?$")
_PREFIX_LENGTHS: tuple[int, ...] = (1, 3, 4, 5, 7)

_LEVEL_LABELS: dict[int, str] = {
    1: "해부학적 주군",
    2: "치료학적 부군",
    3: "약리학적 소군",
    4: "화학적 소군",
    5: "화학물질명",
}


def normalize_atc_code(raw_code: str) -> str:
    code = raw_code.strip().upper()
    if not _ATC_CODE_RE.match(code):
        raise InvalidParameterError(
            f"유효하지 않은 ATC 코드 형식입니다: '{raw_code}' (예: N, N02, N02B, N02BE, C10AA05)"
        )
    return code


def extract_atc_prefixes(code: str) -> list[str]:
    return [code[:n] for n in _PREFIX_LENGTHS if len(code) >= n]


def _not_found(raw_code: str) -> NotFoundError:
    return NotFoundError(
        f"ATC 코드 '{raw_code}'에 해당하는 분류 계층 정보가 없습니다.",
        code="ATC_NOT_FOUND",
        title="ATC 분류 코드를 찾을 수 없습니다",
    )


def get_atc_hierarchy(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    atc_code: str,
) -> tuple[AtcHierarchyResponse, bool]:
    norm_code = normalize_atc_code(atc_code)
    key = cache.build_key("atc:hierarchy", {"code": norm_code})
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise _not_found(atc_code)
    if cached is not None:
        return AtcHierarchyResponse.model_validate(cached), True

    prefixes = extract_atc_prefixes(norm_code)
    rows = atc_repo.fetch_atc_hierarchy(conn, prefixes)
    found_codes = {str(r["atc_code"]) for r in rows}

    exact_match = norm_code in found_codes
    has_lvl4_parent = len(norm_code) == 7 and norm_code[:5] in found_codes
    if not exact_match and not has_lvl4_parent:
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise _not_found(atc_code)

    levels = [
        AtcLevelNode(
            level=int(r["atc_level"]),
            level_label=_LEVEL_LABELS.get(int(r["atc_level"]), f"Level {r['atc_level']}"),
            atc_code=str(r["atc_code"]),
            parent_code=r.get("parent_code"),
            atc_name_en=r.get("atc_name_en"),
            atc_name_ko=r.get("atc_name_ko"),
            source_system=str(r["source_system"]),
            is_current=str(r["atc_code"]) == norm_code,
        )
        for r in rows
    ]

    exact_row = next((n for n in levels if n.is_current), None)
    model = AtcHierarchyResponse(
        atc_code=norm_code,
        atc_name_en=exact_row.atc_name_en if exact_row else None,
        atc_lvl4=norm_code[:5] if len(norm_code) >= 5 else None,
        exact_match=exact_match,
        levels=levels,
    )
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_meta)
    return model, False
