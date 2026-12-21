from __future__ import annotations

import json
import logging
import re
from datetime import date

from sqlalchemy.engine import Connection

from yak.api.core.cache import CacheClient
from yak.api.core.config import ApiSettings
from yak.api.repositories import watchlist_repo
from yak.api.repositories.watchlist_repo import NormalizedScope
from yak.api.schemas.common import PaginationMeta
from yak.api.schemas.recall import DrugRecallItem
from yak.api.schemas.safety_letter import SafetyLetterItem
from yak.api.schemas.supply_admin import (
    AdminDispositionListItem,
    DrugSupplyShortageItem,
)
from yak.api.schemas.updates import (
    UpdatesApplyDateBucket,
    UpdatesChangeItem,
    UpdatesExclusivityItem,
    UpdatesPermitItem,
    UpdatesPricingItem,
)
from yak.api.schemas.watchlist import (
    WatchlistSafetyCounts,
    WatchlistSafetyRequest,
    WatchlistScope,
    WatchlistUpdatesCounts,
    WatchlistUpdatesRequest,
)
from yak.api.services.updates_service import (
    _ETC_OTC_ALIASES,
    _SUBST_POSSIBLE_LABELS,
    _format_d_day_short,
    _ingr_summary,
    _pay_label,
    parse_change_history,
)

logger = logging.getLogger("yak.api.watchlist")


def normalize_scope(raw: WatchlistScope) -> NormalizedScope:
    seqs = tuple(sorted({s.strip() for s in raw.item_seqs if s and s.strip()}))
    ingrs = tuple(
        sorted({c.strip().upper() for c in raw.ingr_codes if c and c.strip()})
    )
    biz_set: set[str] = set()
    for k in raw.company_keys:
        digits = re.sub(r"[^0-9]", "", k or "")
        if len(digits) >= 8:
            biz_set.add(digits)
    entps = tuple(sorted({e.strip() for e in raw.entp_names if e and e.strip()}))
    return NormalizedScope(
        item_seqs=seqs,
        ingr_codes=ingrs,
        biz_nos=tuple(sorted(biz_set)),
        entp_names=entps,
    )


def _scope_cache_dict(scope: NormalizedScope) -> dict[str, list[str]]:
    return {
        "seqs": list(scope.item_seqs),
        "ingrs": list(scope.ingr_codes),
        "bizs": list(scope.biz_nos),
        "entps": list(scope.entp_names),
    }


def query_watchlist_updates(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    req: WatchlistUpdatesRequest,
) -> tuple[dict[str, object], bool]:
    scope = normalize_scope(req.scope)
    if scope.is_empty:
        return (
            {
                "tab": req.tab,
                "counts": WatchlistUpdatesCounts(),
                "permits": [],
                "changes": [],
                "pricing": [],
                "recent_apply_dates": [],
                "exclusivity": [],
                "pagination": PaginationMeta.from_total(
                    page=req.page, size=req.size, total=0
                ),
            },
            False,
        )

    etc_norm = (
        _ETC_OTC_ALIASES.get(req.etc_otc.strip(), req.etc_otc.strip())
        if req.etc_otc and req.etc_otc.strip()
        else None
    )
    cache_key = cache.build_key(
        "watchlist:updates",
        {
            "scope": _scope_cache_dict(scope),
            "tab": req.tab,
            "kind": req.kind,
            "days": req.days,
            "etc_otc": etc_norm,
            "new_comp": req.only_new_or_comp,
            "category": req.category,
            "active_only": req.active_only,
            "apply_date": str(req.apply_date) if req.apply_date else None,
            "pay_type": req.pay_type.strip() if req.pay_type else None,
            "months": req.horizon_months,
            "barrier": req.barrier,
            "unentered": req.unentered_only,
            "q": req.q.strip() if req.q else None,
            "page": req.page,
            "size": req.size,
        },
    )
    cached = cache.get_json(cache_key)
    if cached is not None:
        return (
            {
                "tab": cached["tab"],
                "counts": WatchlistUpdatesCounts.model_validate(cached["counts"]),
                "permits": [
                    UpdatesPermitItem.model_validate(x) for x in cached["permits"]
                ],
                "changes": [
                    UpdatesChangeItem.model_validate(x) for x in cached["changes"]
                ],
                "pricing": [
                    UpdatesPricingItem.model_validate(x) for x in cached["pricing"]
                ],
                "recent_apply_dates": [
                    UpdatesApplyDateBucket.model_validate(b)
                    for b in cached["recent_apply_dates"]
                ],
                "exclusivity": [
                    UpdatesExclusivityItem.model_validate(x)
                    for x in cached["exclusivity"]
                ],
                "pagination": PaginationMeta.model_validate(cached["pagination"]),
            },
            True,
        )

    counts = WatchlistUpdatesCounts.model_validate(
        watchlist_repo.fetch_watchlist_updates_counts(conn, scope)
    )
    permits: list[UpdatesPermitItem] = []
    changes: list[UpdatesChangeItem] = []
    pricing: list[UpdatesPricingItem] = []
    buckets: list[UpdatesApplyDateBucket] = []
    exclusivity: list[UpdatesExclusivityItem] = []
    total = 0

    if req.tab == "permits":
        rows, total = watchlist_repo.fetch_watchlist_permits(
            conn,
            scope=scope,
            kind=req.kind,
            days=req.days,
            etc_otc=etc_norm,
            only_new_or_comp=req.only_new_or_comp,
            q=req.q,
            page=req.page,
            size=req.size,
        )
        permits = [
            UpdatesPermitItem(
                event_type=r["event_type"],
                event_date=r.get("event_date"),
                item_seq=str(r["item_seq"]),
                item_name=str(r["item_name"]),
                entp_name=r.get("entp_name"),
                etc_otc_name=r.get("etc_otc_name"),
                is_active_permit=bool(r.get("is_active_permit")),
                cancel_status=r.get("cancel_status"),
                main_ingr_summary=_ingr_summary(r),
                class_name=r.get("class_name"),
                edi_code=r.get("edi_code"),
                pay_type_label=_pay_label(r.get("pay_type")),
                max_price=r.get("max_price"),
                is_new_drug=bool(r.get("is_new_drug")),
                is_comp_drug=bool(r.get("is_comp_drug")),
                is_bioeq=bool(r.get("is_bioeq")),
                item_image=r.get("item_image"),
                route=r.get("route"),
                form_name=r.get("form_name"),
            )
            for r in rows
        ]
    elif req.tab == "changes":
        rows, total = watchlist_repo.fetch_watchlist_changes(
            conn,
            scope=scope,
            days=req.days,
            category=req.category,
            active_only=req.active_only,
            q=req.q,
            page=req.page,
            size=req.size,
        )
        for r in rows:
            chg_date: date | None = r.get("change_date")
            timeline = parse_change_history(r.get("change_history"), max_events=6)
            latest_cats: list[str] = []
            for ev in timeline:
                if (
                    chg_date
                    and ev.change_date == chg_date
                    and ev.category_label not in latest_cats
                ):
                    latest_cats.append(ev.category_label)
            if not latest_cats and timeline:
                latest_cats.append(timeline[0].category_label)
            changes.append(
                UpdatesChangeItem(
                    item_seq=str(r["item_seq"]),
                    item_name=str(r["item_name"]),
                    entp_name=r.get("entp_name"),
                    etc_otc_name=r.get("etc_otc_name"),
                    is_active_permit=bool(r.get("is_active_permit")),
                    change_date=chg_date,
                    latest_categories=latest_cats,
                    timeline=timeline,
                    main_ingr_summary=_ingr_summary(r),
                    item_image=r.get("item_image"),
                    route=r.get("route"),
                    form_name=r.get("form_name"),
                )
            )
    elif req.tab == "pricing":
        rows, raw_buckets, prev_map, total = watchlist_repo.fetch_watchlist_pricing(
            conn,
            scope=scope,
            apply_date=req.apply_date,
            days=req.days,
            pay_type=req.pay_type,
            q=req.q,
            page=req.page,
            size=req.size,
        )
        buckets = [UpdatesApplyDateBucket.model_validate(b) for b in raw_buckets]
        for r in rows:
            seq = str(r["item_seq"])
            cur_p = r.get("max_price")
            prev_p = prev_map.get(seq)
            p_diff: int | None = None
            p_pct: float | None = None
            if (
                isinstance(cur_p, int)
                and cur_p > 0
                and isinstance(prev_p, int)
                and prev_p > 0
            ):
                p_diff = cur_p - prev_p
                p_pct = round((p_diff / prev_p) * 100.0, 1)
            raw_subst = (str(r.get("subst_possible_type") or "")).strip()
            subst_lbl = (
                _SUBST_POSSIBLE_LABELS.get(raw_subst, raw_subst) if raw_subst else None
            )
            pricing.append(
                UpdatesPricingItem(
                    item_seq=seq,
                    item_name=str(r["item_name"]),
                    entp_name=r.get("entp_name"),
                    etc_otc_name=r.get("etc_otc_name"),
                    edi_code=r.get("edi_code"),
                    apply_start_date=r.get("apply_start_date"),
                    pay_type_label=_pay_label(r.get("pay_type")),
                    max_price=cur_p,
                    prev_max_price=prev_p,
                    price_change=p_diff,
                    price_change_pct=p_pct,
                    hira_spec=r.get("hira_spec"),
                    hira_unit=r.get("hira_unit"),
                    subst_possible_label=subst_lbl,
                    main_ingr_summary=_ingr_summary(r),
                    item_image=r.get("item_image"),
                    route=r.get("route"),
                    form_name=r.get("form_name"),
                )
            )
    else:
        rows, total = watchlist_repo.fetch_watchlist_exclusivity(
            conn,
            scope=scope,
            horizon_months=req.horizon_months,
            barrier=req.barrier,
            unentered_only=req.unentered_only,
            q=req.q,
            page=req.page,
            size=req.size,
        )
        today = date.today()
        for r in rows:
            next_exp: date = r["next_expiry_date"]
            final_exp: date = r["final_expiry_date"]
            days_rem, d_lbl = _format_d_day_short(next_exp, today)
            pat_cnt = int(r.get("active_patent_count") or 0)
            dp_end: date | None = r.get("active_dp_end")
            b_labels: list[str] = []
            if dp_end:
                b_labels.append("자료보호")
            if pat_cnt > 0:
                b_labels.append(f"특허 {pat_cnt}건")
            exclusivity.append(
                UpdatesExclusivityItem(
                    item_seq=str(r["item_seq"]),
                    item_name=str(r["item_name"]),
                    entp_name=r.get("entp_name"),
                    etc_otc_name=r.get("etc_otc_name"),
                    main_ingr_summary=_ingr_summary(r),
                    ingr_code=r.get("ingr_code"),
                    pay_type_label=_pay_label(r.get("pay_type")),
                    max_price=r.get("max_price"),
                    is_new_drug=bool(r.get("is_new_drug")),
                    is_comp_drug=bool(r.get("is_comp_drug")),
                    active_patent_count=pat_cnt,
                    earliest_patent_end=r.get("earliest_patent_end"),
                    latest_patent_end=r.get("latest_patent_end"),
                    data_protect_end_date=dp_end,
                    next_expiry_date=next_exp,
                    final_expiry_date=final_exp,
                    days_to_next_expiry=days_rem,
                    d_day_label=d_lbl,
                    barrier_labels=b_labels,
                    same_ingr_peer_count=int(r.get("same_ingr_peer_count") or 0),
                    item_image=r.get("item_image"),
                    route=r.get("route"),
                    form_name=r.get("form_name"),
                )
            )

    pagination = PaginationMeta.from_total(page=req.page, size=req.size, total=total)
    payload_out = {
        "tab": req.tab,
        "counts": counts,
        "permits": permits,
        "changes": changes,
        "pricing": pricing,
        "recent_apply_dates": buckets,
        "exclusivity": exclusivity,
        "pagination": pagination,
    }
    cache.set_json(
        cache_key,
        {
            "tab": req.tab,
            "counts": counts.model_dump(mode="json"),
            "permits": [i.model_dump(mode="json") for i in permits],
            "changes": [i.model_dump(mode="json") for i in changes],
            "pricing": [i.model_dump(mode="json") for i in pricing],
            "recent_apply_dates": [b.model_dump(mode="json") for b in buckets],
            "exclusivity": [i.model_dump(mode="json") for i in exclusivity],
            "pagination": pagination.model_dump(mode="json"),
        },
        ttl=settings.ttl_search,
    )
    logger.info(
        json.dumps(
            {
                "event": "watchlist_updates",
                "tab": req.tab,
                "scope_drugs": len(scope.item_seqs),
                "scope_ingrs": len(scope.ingr_codes),
                "scope_companies": len(scope.biz_nos) + len(scope.entp_names),
                "size": req.size,
                "total": total,
            },
            ensure_ascii=False,
        )
    )
    return payload_out, False


def query_watchlist_safety(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    req: WatchlistSafetyRequest,
) -> tuple[dict[str, object], bool]:
    scope = normalize_scope(req.scope)
    if scope.is_empty:
        return (
            {
                "tab": req.tab,
                "counts": WatchlistSafetyCounts(),
                "recalls": [],
                "supply_shortages": [],
                "admin_dispositions": [],
                "safety_letters": [],
                "pagination": PaginationMeta.from_total(
                    page=req.page, size=req.size, total=0
                ),
            },
            False,
        )

    cache_key = cache.build_key(
        "watchlist:safety",
        {
            "scope": _scope_cache_dict(scope),
            "tab": req.tab,
            "active_only": req.active_only,
            "recent_only": req.recent_only,
            "drugs_only": req.drugs_only,
            "q": req.q.strip() if req.q else None,
            "page": req.page,
            "size": req.size,
        },
    )
    cached = cache.get_json(cache_key)
    if cached is not None:
        return (
            {
                "tab": cached["tab"],
                "counts": WatchlistSafetyCounts.model_validate(cached["counts"]),
                "recalls": [DrugRecallItem.model_validate(x) for x in cached["recalls"]],
                "supply_shortages": [
                    DrugSupplyShortageItem.model_validate(x)
                    for x in cached["supply_shortages"]
                ],
                "admin_dispositions": [
                    AdminDispositionListItem.model_validate(x)
                    for x in cached["admin_dispositions"]
                ],
                "safety_letters": [
                    SafetyLetterItem.model_validate(x)
                    for x in cached["safety_letters"]
                ],
                "pagination": PaginationMeta.model_validate(cached["pagination"]),
            },
            True,
        )

    matched_seqs = watchlist_repo.resolve_scope_item_seqs(conn, scope)
    counts = WatchlistSafetyCounts.model_validate(
        watchlist_repo.fetch_watchlist_safety_counts(
            conn, matched_seqs=matched_seqs, scope=scope
        )
    )
    recalls: list[DrugRecallItem] = []
    shortages: list[DrugSupplyShortageItem] = []
    admin_disps: list[AdminDispositionListItem] = []
    letters: list[SafetyLetterItem] = []
    total = 0

    if req.tab == "recalls":
        rows, total = watchlist_repo.fetch_watchlist_recalls(
            conn,
            matched_seqs=matched_seqs,
            scope=scope,
            active_only=req.active_only,
            q=req.q,
            page=req.page,
            size=req.size,
        )
        recalls = [DrugRecallItem.model_validate(r) for r in rows]
    elif req.tab == "supply-shortages":
        rows, total = watchlist_repo.fetch_watchlist_supply_shortages(
            conn,
            matched_seqs=matched_seqs,
            scope=scope,
            recent_only=req.recent_only,
            q=req.q,
            page=req.page,
            size=req.size,
        )
        for r in rows:
            r["pay_type_label"] = _pay_label(r.get("pay_type"))
            shortages.append(DrugSupplyShortageItem.model_validate(r))
    elif req.tab == "admin-dispositions":
        rows, total = watchlist_repo.fetch_watchlist_admin_dispositions(
            conn,
            matched_seqs=matched_seqs,
            scope=scope,
            active_only=req.active_only,
            drugs_only=req.drugs_only,
            q=req.q,
            page=req.page,
            size=req.size,
        )
        admin_disps = [AdminDispositionListItem.model_validate(r) for r in rows]
    else:
        rows, total = watchlist_repo.fetch_watchlist_safety_letters(
            conn,
            matched_seqs=matched_seqs,
            q=req.q,
            page=req.page,
            size=req.size,
        )
        letters = [SafetyLetterItem.model_validate(r) for r in rows]

    pagination = PaginationMeta.from_total(page=req.page, size=req.size, total=total)
    payload_out = {
        "tab": req.tab,
        "counts": counts,
        "recalls": recalls,
        "supply_shortages": shortages,
        "admin_dispositions": admin_disps,
        "safety_letters": letters,
        "pagination": pagination,
    }
    cache.set_json(
        cache_key,
        {
            "tab": req.tab,
            "counts": counts.model_dump(mode="json"),
            "recalls": [i.model_dump(mode="json") for i in recalls],
            "supply_shortages": [i.model_dump(mode="json") for i in shortages],
            "admin_dispositions": [i.model_dump(mode="json") for i in admin_disps],
            "safety_letters": [i.model_dump(mode="json") for i in letters],
            "pagination": pagination.model_dump(mode="json"),
        },
        ttl=settings.ttl_recall,
    )
    logger.info(
        json.dumps(
            {
                "event": "watchlist_safety",
                "tab": req.tab,
                "scope_drugs": len(scope.item_seqs),
                "scope_ingrs": len(scope.ingr_codes),
                "scope_companies": len(scope.biz_nos) + len(scope.entp_names),
                "size": req.size,
                "total": total,
            },
            ensure_ascii=False,
        )
    )
    return payload_out, False
