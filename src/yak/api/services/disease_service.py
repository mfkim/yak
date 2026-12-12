from __future__ import annotations

from sqlalchemy.engine import Connection

from yak.api.core.cache import NOT_FOUND_SENTINEL, CacheClient
from yak.api.core.config import ApiSettings
from yak.api.core.exceptions import NotFoundError
from yak.api.repositories import disease_repo
from yak.api.schemas.common import PaginationMeta
from yak.api.schemas.disease import DiseaseDrugItem, DiseaseSearchItem


def _pay_label(raw: str | None) -> str:
    return raw.strip() if raw and raw.strip() else "비급여"


def search_diseases(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    q: str,
    page: int,
    size: int,
) -> tuple[list[DiseaseSearchItem], PaginationMeta, bool]:
    key = cache.build_key(
        "disease:search", {"q": q.strip(), "page": page, "size": size}
    )
    cached = cache.get_json(key)
    if cached is not None:
        items = [DiseaseSearchItem.model_validate(x) for x in cached["items"]]
        pagination = PaginationMeta.model_validate(cached["pagination"])
        return items, pagination, True

    rows, total = disease_repo.search_diseases(conn, q=q, page=page, size=size)
    items = [DiseaseSearchItem.model_validate(r) for r in rows]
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


def get_drugs_by_disease(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    disease_code: str,
    active_only: bool,
    page: int,
    size: int,
) -> tuple[dict[str, str | None], list[DiseaseDrugItem], PaginationMeta, bool]:
    norm_code = disease_code.strip().upper()
    key = cache.build_key(
        "disease:drugs",
        {"code": norm_code, "active_only": active_only, "page": page, "size": size},
    )
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise NotFoundError(
            f"상병코드 '{disease_code}'에 해당하는 질환 정보가 없습니다.",
            code="DISEASE_NOT_FOUND",
            title="상병코드를 찾을 수 없습니다",
        )
    if cached is not None:
        items = [DiseaseDrugItem.model_validate(x) for x in cached["items"]]
        pagination = PaginationMeta.model_validate(cached["pagination"])
        return cached["info"], items, pagination, True

    info = disease_repo.get_disease_info(conn, norm_code)
    if info is None:
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise NotFoundError(
            f"상병코드 '{disease_code}'에 해당하는 질환 정보가 없습니다.",
            code="DISEASE_NOT_FOUND",
            title="상병코드를 찾을 수 없습니다",
        )

    rows, total = disease_repo.get_drugs_by_disease(
        conn,
        disease_code=norm_code,
        active_only=active_only,
        page=page,
        size=size,
    )
    items = [
        DiseaseDrugItem(**r, pay_type_label=_pay_label(r.get("pay_type")))
        for r in rows
    ]
    pagination = PaginationMeta.from_total(page=page, size=size, total=total)
    info_out = {
        "disease_code": str(info["disease_code"]),
        "disease_kor_name": info.get("disease_kor_name"),
        "disease_eng_name": info.get("disease_eng_name"),
    }
    cache.set_json(
        key,
        {
            "info": info_out,
            "items": [i.model_dump(mode="json") for i in items],
            "pagination": pagination.model_dump(mode="json"),
        },
        ttl=settings.ttl_detail,
    )
    return info_out, items, pagination, False
