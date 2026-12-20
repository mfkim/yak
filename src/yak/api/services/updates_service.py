from __future__ import annotations

import re
from datetime import date
from typing import Any

from sqlalchemy.engine import Connection

from yak.api.core.cache import CacheClient
from yak.api.core.config import ApiSettings
from yak.api.repositories import updates_repo
from yak.api.schemas.common import PaginationMeta
from yak.api.schemas.updates import (
    ChangeCategoryCode,
    ParsedChangeHistoryEvent,
    UpdatesApplyDateBucket,
    UpdatesChangeItem,
    UpdatesExclusivityItem,
    UpdatesPermitItem,
    UpdatesPricingItem,
    UpdatesSummaryResponse,
)

_DATED_SLASH_SPLIT_RE = re.compile(
    r"((?:19|20)\d{2}(?:[-./]\d{2}[-./]\d{2}|\d{4}))\s*/\s*"
)
_TRAILING_DATE_RE = re.compile(
    r"^(.*?)[,:\s]+((?:19|20)\d{2})[-./]?(\d{2})[-./]?(\d{2})\s*$"
)
_ETC_OTC_ALIASES = {
    "전문": "전문의약품",
    "일반": "일반의약품",
}
_SUBST_POSSIBLE_LABELS: dict[str, str] = {
    "생동성시험": "가능 · 생동성 인정",
    "비교용출시험": "가능 · 비교용출 인정",
    "생동대조": "가능 · 생동 대조약",
    "생동+대조(생동)": "가능 · 생동 대조약",
    "동등대조": "가능 · 동등성 대조약",
    "동등+대조(동등)": "가능 · 동등성 대조약",
}


def _pay_label(raw: str | None) -> str:
    return raw.strip() if raw and raw.strip() else "비급여"


def _ingr_summary(row: dict[str, Any]) -> str | None:
    hira = (str(row.get("hira_ingr_summary") or "")).strip()
    if hira:
        return hira
    kor = (str(row.get("main_ingr_kor") or "")).strip()
    if not kor:
        return None
    parts = [p.strip() for p in re.split(r"[|;/]+", kor) if p.strip()]
    if not parts:
        return None
    return parts[0] if len(parts) == 1 else f"{parts[0]} 외 {len(parts) - 1}종"


def _classify_change_label(raw_label: str) -> tuple[ChangeCategoryCode, str]:
    s = raw_label.strip()
    if "효능" in s:
        return "efficacy", "효능·효과"
    if "용법" in s or "용량" in s:
        return "dosage", "용법·용량"
    if any(k in s for k in ("주의", "부작용", "경고", "금기")):
        return (
            "precaution",
            "주의사항(부작용)" if "부작용" in s else "사용상의 주의사항",
        )
    if any(k in s for k in ("저장", "유효기간", "사용기간")):
        return "storage", "저장·유효기간"
    if "성상" in s:
        return "appearance", "성상"
    if "제품명" in s or "명칭" in s:
        return "name", "제품명"
    if any(k in s for k in ("제조원", "제조소", "위탁")):
        return "manufacturer", "제조원"
    if "포장" in s:
        return "package", "포장단위"
    if "원료" in s or "분량" in s:
        return "ingredient", "원료·분량"
    short = s[:18] + "…" if len(s) > 18 else (s or "기타 변경")
    return "other", short


def parse_change_history(
    raw: str | None, *, max_events: int = 8
) -> list[ParsedChangeHistoryEvent]:
    """식약처 change_history 문자열을 문장 내 '/' 파손 없이 날짜순 이벤트로 파싱."""
    if not raw or not raw.strip():
        return []
    chunks = _DATED_SLASH_SPLIT_RE.sub(r"\1\n", raw.strip()).splitlines()
    events: list[ParsedChangeHistoryEvent] = []

    for chunk in chunks:
        c = chunk.strip(" /")
        if not c:
            continue
        m = _TRAILING_DATE_RE.match(c)
        if m:
            lbl = m.group(1).strip(" ,:")
            try:
                dt: date | None = date(
                    int(m.group(2)), int(m.group(3)), int(m.group(4))
                )
            except ValueError:
                dt = None
        else:
            lbl = c
            dt = None

        if not lbl:
            continue
        cat_code, cat_label = _classify_change_label(lbl)
        events.append(
            ParsedChangeHistoryEvent(
                change_date=dt,
                category=cat_code,
                category_label=cat_label,
                raw_label=lbl,
            )
        )
        if len(events) >= max_events:
            break

    return events


def get_updates_summary(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
) -> tuple[UpdatesSummaryResponse, bool]:
    key = cache.build_key("updates:summary", "v1")
    cached = cache.get_json(key)
    if cached is not None:
        return UpdatesSummaryResponse.model_validate(cached), True

    raw = updates_repo.fetch_updates_summary(conn)
    model = UpdatesSummaryResponse.model_validate(raw)
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_search)
    return model, False


def get_updates_permits(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    kind: str,
    days: int,
    etc_otc: str | None,
    only_new_or_comp: bool,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[UpdatesPermitItem], PaginationMeta, bool]:
    etc_norm = (
        _ETC_OTC_ALIASES.get(etc_otc.strip(), etc_otc.strip())
        if etc_otc and etc_otc.strip()
        else None
    )
    key = cache.build_key(
        "updates:permits",
        {
            "kind": kind,
            "days": days,
            "etc_otc": etc_norm,
            "new_comp": only_new_or_comp,
            "q": q.strip() if q else None,
            "page": page,
            "size": size,
        },
    )
    cached = cache.get_json(key)
    if cached is not None:
        items = [UpdatesPermitItem.model_validate(x) for x in cached["items"]]
        pagination = PaginationMeta.model_validate(cached["pagination"])
        return items, pagination, True

    rows, total = updates_repo.fetch_updates_permits(
        conn,
        kind=kind,
        days=days,
        etc_otc=etc_norm,
        only_new_or_comp=only_new_or_comp,
        q=q,
        page=page,
        size=size,
    )
    items = [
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


def get_updates_changes(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    days: int,
    category: str,
    active_only: bool,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[UpdatesChangeItem], PaginationMeta, bool]:
    key = cache.build_key(
        "updates:changes",
        {
            "days": days,
            "category": category,
            "active_only": active_only,
            "q": q.strip() if q else None,
            "page": page,
            "size": size,
        },
    )
    cached = cache.get_json(key)
    if cached is not None:
        items = [UpdatesChangeItem.model_validate(x) for x in cached["items"]]
        pagination = PaginationMeta.model_validate(cached["pagination"])
        return items, pagination, True

    rows, total = updates_repo.fetch_updates_changes(
        conn,
        days=days,
        category=category,
        active_only=active_only,
        q=q,
        page=page,
        size=size,
    )
    items: list[UpdatesChangeItem] = []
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

        items.append(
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


def get_updates_pricing(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    apply_date: date | None,
    days: int,
    pay_type: str | None,
    q: str | None,
    page: int,
    size: int,
) -> tuple[
    list[UpdatesPricingItem], list[UpdatesApplyDateBucket], PaginationMeta, bool
]:
    key = cache.build_key(
        "updates:pricing",
        {
            "apply_date": str(apply_date) if apply_date else None,
            "days": days,
            "pay_type": pay_type.strip() if pay_type else None,
            "q": q.strip() if q else None,
            "page": page,
            "size": size,
        },
    )
    cached = cache.get_json(key)
    if cached is not None:
        items = [UpdatesPricingItem.model_validate(x) for x in cached["items"]]
        buckets = [
            UpdatesApplyDateBucket.model_validate(b)
            for b in cached["recent_apply_dates"]
        ]
        pagination = PaginationMeta.model_validate(cached["pagination"])
        return items, buckets, pagination, True

    rows, raw_buckets, prev_price_map, total = updates_repo.fetch_updates_pricing(
        conn,
        apply_date=apply_date,
        days=days,
        pay_type=pay_type,
        q=q,
        page=page,
        size=size,
    )
    buckets = [UpdatesApplyDateBucket.model_validate(b) for b in raw_buckets]

    items: list[UpdatesPricingItem] = []
    for r in rows:
        seq = str(r["item_seq"])
        cur_p = r.get("max_price")
        prev_p = prev_price_map.get(seq)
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

        items.append(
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

    pagination = PaginationMeta.from_total(page=page, size=size, total=total)
    cache.set_json(
        key,
        {
            "items": [i.model_dump(mode="json") for i in items],
            "recent_apply_dates": [b.model_dump(mode="json") for b in buckets],
            "pagination": pagination.model_dump(mode="json"),
        },
        ttl=settings.ttl_search,
    )
    return items, buckets, pagination, False


def _format_d_day_short(target: date, today: date) -> tuple[int, str]:
    delta = (target - today).days
    if delta <= 0:
        return 0, "D-Day"
    if delta >= 365:
        return delta, f"D-{delta:,} (약 {round(delta / 365.25, 1)}년)"
    return delta, f"D-{delta:,}"


def get_updates_exclusivity(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    horizon_months: int,
    barrier: str,
    unentered_only: bool,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[UpdatesExclusivityItem], PaginationMeta, bool]:
    key = cache.build_key(
        "updates:exclusivity",
        {
            "months": horizon_months,
            "barrier": barrier,
            "unentered": unentered_only,
            "q": q.strip() if q else None,
            "page": page,
            "size": size,
        },
    )
    cached = cache.get_json(key)
    if cached is not None:
        items = [UpdatesExclusivityItem.model_validate(x) for x in cached["items"]]
        pagination = PaginationMeta.model_validate(cached["pagination"])
        return items, pagination, True

    rows, total = updates_repo.fetch_updates_exclusivity(
        conn,
        horizon_months=horizon_months,
        barrier=barrier,
        unentered_only=unentered_only,
        q=q,
        page=page,
        size=size,
    )
    today = date.today()
    items: list[UpdatesExclusivityItem] = []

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

        items.append(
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
