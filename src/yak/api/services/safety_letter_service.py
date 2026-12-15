from __future__ import annotations

from sqlalchemy.engine import Connection

from yak.api.core.cache import CacheClient
from yak.api.core.config import ApiSettings
from yak.api.repositories import safety_letter_repo
from yak.api.schemas.common import PaginationMeta
from yak.api.schemas.safety_letter import SafetyLetterItem


def list_safety_letters(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[SafetyLetterItem], PaginationMeta, bool]:
    key = cache.build_key(
        "safety_letters:list",
        {"q": q.strip() if q else None, "page": page, "size": size},
    )
    cached = cache.get_json(key)
    if cached is not None:
        items = [SafetyLetterItem.model_validate(x) for x in cached["items"]]
        pagination = PaginationMeta.model_validate(cached["pagination"])
        return items, pagination, True

    rows, total = safety_letter_repo.list_safety_letters(
        conn, q=q, page=page, size=size
    )
    items = [SafetyLetterItem.model_validate(r) for r in rows]
    pagination = PaginationMeta.from_total(page=page, size=size, total=total)
    cache.set_json(
        key,
        {
            "items": [i.model_dump(mode="json") for i in items],
            "pagination": pagination.model_dump(mode="json"),
        },
        ttl=settings.ttl_search,
    )
    return items, pagination, False
