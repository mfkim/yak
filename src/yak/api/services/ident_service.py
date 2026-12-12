from __future__ import annotations

from sqlalchemy.engine import Connection

from yak.api.core.cache import CacheClient
from yak.api.core.config import ApiSettings
from yak.api.repositories import ident_repo
from yak.api.schemas.common import PaginationMeta
from yak.api.schemas.ident import PillIdentSearchItem


def _pay_label(raw: str | None) -> str:
    return raw.strip() if raw and raw.strip() else "비급여"


def search_pill_ident(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    shape: str | None,
    color: str | None,
    print_text: str | None,
    line: str | None,
    dosage_form: str | None,
    active_only: bool,
    page: int,
    size: int,
) -> tuple[list[PillIdentSearchItem], PaginationMeta, bool]:
    key = cache.build_key(
        "ident:search",
        {
            "shape": shape.strip() if shape else None,
            "color": color.strip() if color else None,
            "print_text": print_text.strip() if print_text else None,
            "line": line.strip() if line else None,
            "dosage_form": dosage_form.strip() if dosage_form else None,
            "active_only": active_only,
            "page": page,
            "size": size,
        },
    )
    cached = cache.get_json(key)
    if cached is not None:
        items = [PillIdentSearchItem.model_validate(x) for x in cached["items"]]
        pagination = PaginationMeta.model_validate(cached["pagination"])
        return items, pagination, True

    rows, total = ident_repo.search_pill_ident(
        conn,
        shape=shape,
        color=color,
        print_text=print_text,
        line=line,
        dosage_form=dosage_form,
        active_only=active_only,
        page=page,
        size=size,
    )
    items = [
        PillIdentSearchItem(**r, pay_type_label=_pay_label(r.get("pay_type")))
        for r in rows
    ]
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
