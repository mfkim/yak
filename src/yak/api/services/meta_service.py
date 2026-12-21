from __future__ import annotations

from sqlalchemy.engine import Connection

from yak.api.core.cache import CacheClient
from yak.api.core.config import ApiSettings
from yak.api.repositories.meta_repo import fetch_filter_meta
from yak.api.schemas.meta import FilterMetaResponse


def get_filter_meta(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
) -> tuple[FilterMetaResponse, bool]:
    key = cache.build_key("meta", "filters_v2")
    cached_payload = cache.get_json(key)
    if cached_payload is not None:
        return FilterMetaResponse.model_validate(cached_payload), True

    raw = fetch_filter_meta(conn)
    model = FilterMetaResponse.model_validate(raw)
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_meta)
    return model, False
