from __future__ import annotations

from collections import Counter

from sqlalchemy.engine import Connection

from yak.api.core.cache import NOT_FOUND_SENTINEL, CacheClient
from yak.api.core.config import ApiSettings
from yak.api.core.exceptions import DrugNotFoundError
from yak.api.repositories import drug_repo, dur_repo
from yak.api.schemas.common import PaginationMeta
from yak.api.schemas.dur import (
    DrugDurComboDrugItem,
    DrugDurComboSummaryItem,
    DrugDurResponse,
    DrugDurRuleItem,
)


def _pay_label(raw: str | None) -> str:
    return raw.strip() if raw and raw.strip() else "비급여"


def get_drug_dur(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
) -> tuple[DrugDurResponse, bool]:
    key = cache.build_key("drug:dur", item_seq)
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        return DrugDurResponse.model_validate(cached), True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    rule_rows = dur_repo.get_drug_dur_details(conn, item_seq)
    combo_rows = dur_repo.get_drug_dur_combos(conn, item_seq)

    rules = [DrugDurRuleItem.model_validate(r) for r in rule_rows]
    combos = [DrugDurComboSummaryItem.model_validate(r) for r in combo_rows]
    counts_by_type = dict(Counter(r.dur_type for r in rules))

    model = DrugDurResponse(
        item_seq=item_seq,
        total_rules=len(rules),
        total_combos=len(combos),
        rule_counts_by_type=counts_by_type,
        rules=rules,
        combos=combos,
    )
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_detail)
    return model, False


def get_drug_dur_combo_drugs(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
    target_ingr_code: str | None,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[DrugDurComboDrugItem], PaginationMeta, bool]:
    key = cache.build_key(
        "drug:dur_combo_drugs",
        {
            "item_seq": item_seq,
            "target_ingr_code": target_ingr_code.strip() if target_ingr_code else None,
            "q": q.strip() if q else None,
            "page": page,
            "size": size,
        },
    )
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        items = [DrugDurComboDrugItem.model_validate(x) for x in cached["items"]]
        pagination = PaginationMeta.model_validate(cached["pagination"])
        return items, pagination, True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    rows, total = dur_repo.get_drug_dur_combo_drugs(
        conn,
        source_item_seq=item_seq,
        target_ingr_code=target_ingr_code,
        q=q,
        page=page,
        size=size,
    )
    items = [
        DrugDurComboDrugItem(
            target_item_seq=str(r["target_item_seq"]),
            target_item_name=str(r["target_item_name"]),
            target_entp_name=r.get("target_entp_name"),
            target_etc_otc_name=r.get("target_etc_otc_name"),
            target_edi_code=r.get("target_edi_code"),
            target_pay_type=r.get("target_pay_type"),
            target_pay_type_label=_pay_label(r.get("target_pay_type")),
            target_max_price=r.get("target_max_price"),
            target_item_image=r.get("target_item_image"),
            base_ingr_code=str(r["base_ingr_code"]),
            base_ingr_kor_name=r.get("base_ingr_kor_name"),
            target_ingr_code=str(r["target_ingr_code"]),
            target_ingr_kor_name=r.get("target_ingr_kor_name"),
            target_ingr_eng_name=r.get("target_ingr_eng_name"),
            target_class=r.get("target_class"),
            prohibit_content=r.get("prohibit_content"),
            notice_date=r.get("notice_date"),
        )
        for r in rows
    ]
    pagination = PaginationMeta.from_total(page=page, size=size, total=total)
    cache.set_json(
        key,
        {
            "items": [i.model_dump(mode="json") for i in items],
            "pagination": pagination.model_dump(mode="json"),
        },
        ttl=settings.ttl_detail,
    )
    return items, pagination, False
