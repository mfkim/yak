from __future__ import annotations

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy.engine import Connection

from yak.api.core.cache import NOT_FOUND_SENTINEL, CacheClient
from yak.api.core.config import ApiSettings
from yak.api.core.exceptions import DrugNotFoundError
from yak.api.repositories import drug_repo, supply_admin_repo
from yak.api.schemas.common import PaginationMeta
from yak.api.schemas.supply_admin import (
    AdminDispositionListItem,
    DrugAdminDispositionItem,
    DrugAdminDispositionsResponse,
    DrugSupplyShortageItem,
    DrugSupplyShortagesResponse,
)

_KST = ZoneInfo("Asia/Seoul")


def _pay_label(raw: Any) -> str:
    s = str(raw or "").strip()
    return s if s else "비급여"


def _to_shortage_item(r: dict[str, Any]) -> DrugSupplyShortageItem:
    return DrugSupplyShortageItem(
        shortage_key=str(r["shortage_key"]),
        item_seq=r.get("item_seq"),
        item_name=r.get("item_name"),
        entp_name=r.get("entp_name"),
        biz_reg_no=r.get("biz_reg_no"),
        std_codes_raw=r.get("std_codes_raw"),
        report_date=r.get("report_date"),
        is_recent=bool(r.get("is_recent")),
        has_drug_detail=bool(r.get("has_drug_detail")),
        is_active_permit=bool(r.get("is_active_permit")),
        etc_otc_name=r.get("etc_otc_name"),
        pay_type_label=_pay_label(r.get("pay_type")),
        max_price=r.get("max_price"),
        bundle_count=int(r.get("bundle_count") or 0),
    )


def get_drug_supply_shortages(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
) -> tuple[DrugSupplyShortagesResponse, bool]:
    today = datetime.now(tz=_KST).strftime("%Y%m%d")
    key = cache.build_key("drug:supply_shortages", f"{today}:{item_seq}")
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        return DrugSupplyShortagesResponse.model_validate(cached), True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    rows = supply_admin_repo.get_drug_supply_shortages(conn, item_seq)
    items = [_to_shortage_item(r) for r in rows]
    model = DrugSupplyShortagesResponse(
        item_seq=item_seq,
        has_recent_shortage=any(i.is_recent for i in items),
        total=len(items),
        items=items,
    )
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_recall)
    return model, False


def list_supply_shortages(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    recent_only: bool,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[DrugSupplyShortageItem], PaginationMeta, bool]:
    today = datetime.now(tz=_KST).strftime("%Y%m%d")
    key = cache.build_key(
        "supply_shortages:list",
        {
            "today": today,
            "recent_only": recent_only,
            "q": q.strip() if q else None,
            "page": page,
            "size": size,
        },
    )
    cached = cache.get_json(key)
    if cached is not None:
        items = [DrugSupplyShortageItem.model_validate(x) for x in cached["items"]]
        pagination = PaginationMeta.model_validate(cached["pagination"])
        return items, pagination, True

    rows, total = supply_admin_repo.list_supply_shortages(
        conn, recent_only=recent_only, q=q, page=page, size=size
    )
    items = [_to_shortage_item(r) for r in rows]
    pagination = PaginationMeta.from_total(page=page, size=size, total=total)
    cache.set_json(
        key,
        {
            "items": [i.model_dump(mode="json") for i in items],
            "pagination": pagination.model_dump(mode="json"),
        },
        ttl=settings.ttl_recall,
    )
    return items, pagination, False


def get_drug_admin_dispositions(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
) -> tuple[DrugAdminDispositionsResponse, bool]:
    today = datetime.now(tz=_KST).strftime("%Y%m%d")
    key = cache.build_key("drug:admin_dispositions", f"{today}:{item_seq}")
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        return DrugAdminDispositionsResponse.model_validate(cached), True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    rows = supply_admin_repo.get_drug_admin_dispositions(conn, item_seq)
    items = [DrugAdminDispositionItem.model_validate(r) for r in rows]
    model = DrugAdminDispositionsResponse(
        item_seq=item_seq,
        has_active_disposition=any(i.is_active for i in items),
        total=len(items),
        items=items,
    )
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_recall)
    return model, False


def list_admin_dispositions(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    active_only: bool,
    drugs_only: bool,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[AdminDispositionListItem], PaginationMeta, bool]:
    today = datetime.now(tz=_KST).strftime("%Y%m%d")
    key = cache.build_key(
        "admin_dispositions:list",
        {
            "today": today,
            "active_only": active_only,
            "drugs_only": drugs_only,
            "q": q.strip() if q else None,
            "page": page,
            "size": size,
        },
    )
    cached = cache.get_json(key)
    if cached is not None:
        items = [AdminDispositionListItem.model_validate(x) for x in cached["items"]]
        pagination = PaginationMeta.model_validate(cached["pagination"])
        return items, pagination, True

    rows, total = supply_admin_repo.list_admin_dispositions(
        conn,
        active_only=active_only,
        drugs_only=drugs_only,
        q=q,
        page=page,
        size=size,
    )
    items = [AdminDispositionListItem.model_validate(r) for r in rows]
    pagination = PaginationMeta.from_total(page=page, size=size, total=total)
    cache.set_json(
        key,
        {
            "items": [i.model_dump(mode="json") for i in items],
            "pagination": pagination.model_dump(mode="json"),
        },
        ttl=settings.ttl_recall,
    )
    return items, pagination, False
