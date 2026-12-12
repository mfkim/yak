from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy.engine import Connection

from yak.api.core.cache import NOT_FOUND_SENTINEL, CacheClient
from yak.api.core.config import ApiSettings
from yak.api.core.exceptions import DrugNotFoundError
from yak.api.repositories import drug_repo, recall_repo
from yak.api.schemas.recall import DrugRecallItem, DrugRecallsResponse

_KST = ZoneInfo("Asia/Seoul")


def get_drug_recalls(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
) -> tuple[DrugRecallsResponse, bool]:
    # 자정 CURRENT_DATE 전환을 즉시 반영하도록 날짜 스탬프를 캐시 키에 포함
    today = datetime.now(tz=_KST).strftime("%Y%m%d")
    key = cache.build_key("drug:recalls", f"{today}:{item_seq}")
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        return DrugRecallsResponse.model_validate(cached), True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    rows = recall_repo.get_drug_recalls(conn, item_seq)
    items = [DrugRecallItem.model_validate(r) for r in rows]
    model = DrugRecallsResponse(
        item_seq=item_seq,
        has_active_recall=any(i.is_active for i in items),
        total=len(items),
        items=items,
    )
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_recall)
    return model, False


from yak.api.schemas.common import PaginationMeta


def list_recalls(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    active_only: bool,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[DrugRecallItem], PaginationMeta, bool]:
    today = datetime.now(tz=_KST).strftime("%Y%m%d")
    key = cache.build_key(
        "recalls:list",
        {
            "today": today,
            "active_only": active_only,
            "q": q.strip() if q else None,
            "page": page,
            "size": size,
        },
    )
    cached = cache.get_json(key)
    if cached is not None:
        items = [DrugRecallItem.model_validate(x) for x in cached["items"]]
        pagination = PaginationMeta.model_validate(cached["pagination"])
        return items, pagination, True

    rows, total = recall_repo.list_recalls(
        conn, active_only=active_only, q=q, page=page, size=size
    )
    items = [DrugRecallItem.model_validate(r) for r in rows]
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
