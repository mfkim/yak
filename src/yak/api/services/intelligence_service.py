from __future__ import annotations

import re
from collections import Counter
from datetime import date
from statistics import median
from typing import Any

from sqlalchemy.engine import Connection

from yak.api.core.cache import NOT_FOUND_SENTINEL, CacheClient
from yak.api.core.config import ApiSettings
from yak.api.core.exceptions import DrugNotFoundError
from yak.api.repositories import intelligence_repo
from yak.api.schemas.intelligence import (
    CmoClusterItem,
    DrugExclusivityResponse,
    DrugMarketSpectrumResponse,
    ExclusivityBarrierItem,
)
from yak.api.services.manuf_normalizer import resolve_actual_manufacturer

_DATE_TOKEN_RE = re.compile(r"(20\d{2}|19\d{2})[-./년\s]+(\d{1,2})[-./월\s]+(\d{1,2})")


def _pay_label(raw: str | None) -> str:
    return raw.strip() if raw and raw.strip() else "비급여"


def _spec_key(row: dict[str, Any]) -> tuple[str, str]:
    s = str(row.get("hira_spec") or "1").strip() or "1"
    u = str(row.get("hira_unit") or "").strip()
    return s, u


def _format_spec_label(spec_pair: tuple[str, str]) -> str:
    s, u = spec_pair
    return f"{s}{u}" if u else s


def _format_d_day(target_date: date, today: date) -> tuple[int, str]:
    delta = (target_date - today).days
    if delta == 0:
        return 0, "오늘 만료 (D-Day)"
    if delta > 0:
        if delta >= 365:
            years = round(delta / 365.25, 1)
            return delta, f"D-{delta:,} (약 {years}년)"
        return delta, f"D-{delta:,}"
    return delta, "만료 경과"


def _extract_dates_from_text(raw: str | None) -> list[date]:
    if not raw or not raw.strip():
        return []
    found: list[date] = []
    for m in _DATE_TOKEN_RE.finditer(raw):
        try:
            d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            found.append(d)
        except ValueError:
            continue
    return found


def resolve_cmo_for_item_seqs(
    conn: Connection, item_seqs: list[str]
) -> dict[str, tuple[str, str]]:
    """품목 코드 목록에 대한 (cmo_key, cmo_label) 일괄 산출."""
    if not item_seqs:
        return {}
    masters = intelligence_repo.get_master_manuf_fields(conn, item_seqs)
    bundles = intelligence_repo.get_bundle_manuf_map(conn, item_seqs)
    out: dict[str, tuple[str, str]] = {}
    for seq in item_seqs:
        m = masters.get(seq)
        if not m:
            continue
        c_key, c_label, _, _ = resolve_actual_manufacturer(
            entp_name=m.get("entp_name"),
            bundle_manuf_name=bundles.get(seq),
            consign_manufacturer=m.get("consign_manufacturer"),
            is_imported=bool(m.get("is_imported")),
        )
        out[seq] = (c_key, c_label)
    return out


def get_matching_alt_seqs_for_cmo(
    conn: Connection, *, source_item_seq: str, cmo_key: str
) -> list[str]:
    target = cmo_key.strip().lower()
    if not target:
        return []
    cand_seqs = intelligence_repo.get_alternative_candidate_seqs(conn, source_item_seq)
    cmo_map = resolve_cmo_for_item_seqs(conn, cand_seqs)
    return [seq for seq, (k, _) in cmo_map.items() if k.lower() == target]


def get_drug_market_spectrum(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
) -> tuple[DrugMarketSpectrumResponse, bool]:
    key = cache.build_key("drug:market_spectrum", item_seq)
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        return DrugMarketSpectrumResponse.model_validate(cached), True

    anchor = intelligence_repo.get_drug_ingr_anchor(conn, item_seq)
    if anchor is None:
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    ingr_code = (anchor.get("ingr_code") or "").strip() or None
    ingr_summary = (
        (anchor.get("hira_ingr_summary") or "").strip()
        or (anchor.get("main_ingr_kor") or "").strip()
        or None
    )
    src_pay_label = _pay_label(anchor.get("pay_type"))
    src_price = (
        int(anchor["max_price"])
        if isinstance(anchor.get("max_price"), int) and anchor["max_price"] > 0
        else None
    )

    if not ingr_code:
        bundle_map = intelligence_repo.get_bundle_manuf_map(conn, [item_seq])
        s_key, s_label, s_plant, _ = resolve_actual_manufacturer(
            entp_name=anchor.get("entp_name"),
            bundle_manuf_name=bundle_map.get(item_seq),
            consign_manufacturer=anchor.get("consign_manufacturer"),
            is_imported=bool(anchor.get("is_imported")),
        )
        empty_model = DrugMarketSpectrumResponse(
            item_seq=item_seq,
            ingr_code=None,
            ingr_summary=ingr_summary,
            has_peer_market=False,
            active_drug_count=1 if anchor.get("is_active_permit") else 0,
            reimbursed_priced_count=0,
            source_max_price=src_price,
            source_pay_type_label=src_pay_label,
            source_cmo_key=s_key,
            source_cmo_label=s_label,
            source_cmo_plant_note=s_plant,
            cmo_clusters=[],
            singleton_self_or_import_count=0,
        )
        cache.set_json(
            key, empty_model.model_dump(mode="json"), ttl=settings.ttl_detail
        )
        return empty_model, False

    peers = intelligence_repo.get_active_peers_by_ingr_code(conn, ingr_code)
    peer_seqs = [str(p["item_seq"]) for p in peers]
    all_seqs = list(dict.fromkeys([*peer_seqs, item_seq]))
    bundle_map = intelligence_repo.get_bundle_manuf_map(conn, all_seqs)

    src_cmo_key, src_cmo_label, src_cmo_plant, _ = resolve_actual_manufacturer(
        entp_name=anchor.get("entp_name"),
        bundle_manuf_name=bundle_map.get(item_seq),
        consign_manufacturer=anchor.get("consign_manufacturer"),
        is_imported=bool(anchor.get("is_imported")),
    )

    active_total = len(peers)
    has_peer_market = (
        active_total >= 2 if anchor.get("is_active_permit") else active_total >= 1
    )

    # 1) 동일 단위 규격 기준 급여 상한가 스펙트럼 산출 (규격 혼재 왜곡 차단)
    reimb_all = [
        p
        for p in peers
        if p.get("pay_type") == "급여"
        and isinstance(p.get("max_price"), int)
        and p["max_price"] > 0
    ]
    spec_counts = Counter(_spec_key(p) for p in reimb_all)
    anchor_spec = _spec_key(anchor)

    ref_spec: tuple[str, str] | None = None
    if spec_counts:
        if (
            anchor.get("pay_type") == "급여"
            and src_price is not None
            and spec_counts[anchor_spec] >= 2
        ):
            ref_spec = anchor_spec
        else:
            ref_spec = spec_counts.most_common(1)[0][0]

    reimb_matched = (
        [p for p in reimb_all if _spec_key(p) == ref_spec] if ref_spec else []
    )
    excluded_spec_cnt = len(reimb_all) - len(reimb_matched)

    min_p: int | None = None
    med_p: int | None = None
    max_p: int | None = None
    cheapest_seq: str | None = None
    cheapest_name: str | None = None
    marker_pct: float | None = None
    pos_label: str | None = None

    if reimb_matched:
        prices = sorted(int(p["max_price"]) for p in reimb_matched)
        min_p = prices[0]
        max_p = prices[-1]
        med_p = round(float(median(prices)))

        non_recall_cheap = [
            p for p in reimb_matched if not bool(p.get("has_active_recall"))
        ]
        cheap_pool = non_recall_cheap if non_recall_cheap else reimb_matched
        cheapest_row = min(
            cheap_pool,
            key=lambda r: (
                int(r["max_price"]),
                0 if str(r["item_seq"]) != item_seq else 1,
                str(r.get("item_name") or ""),
            ),
        )
        cheapest_seq = str(cheapest_row["item_seq"])
        cheapest_name = str(cheapest_row["item_name"])

        if (
            anchor.get("pay_type") == "급여"
            and src_price is not None
            and ref_spec == anchor_spec
        ):
            if min_p == max_p:
                marker_pct = 50.0
                pos_label = "동일 상한가"
            else:
                raw_pct = ((src_price - min_p) / (max_p - min_p)) * 100.0
                marker_pct = round(min(100.0, max(0.0, raw_pct)), 1)
                if src_price <= min_p:
                    pos_label = "최저가"
                elif src_price >= max_p:
                    pos_label = "최고가"
                else:
                    higher_cnt = sum(1 for p in prices if p > src_price)
                    top_pct = max(1, round(((higher_cnt + 1) / len(prices)) * 100.0))
                    pos_label = f"상위 {top_pct}%"

    # 2) 실제 제조원(CMO) 클러스터 집계
    buckets: dict[str, dict[str, Any]] = {}
    for p in peers:
        seq = str(p["item_seq"])
        c_key, c_label, c_plant, is_consigned = resolve_actual_manufacturer(
            entp_name=p.get("entp_name"),
            bundle_manuf_name=bundle_map.get(seq),
            consign_manufacturer=p.get("consign_manufacturer"),
            is_imported=bool(p.get("is_imported")),
        )
        b = buckets.setdefault(
            c_key,
            {
                "label": c_label,
                "plant": c_plant,
                "count": 0,
                "has_consigned": False,
                "includes_source": False,
                "prices": [],
            },
        )
        b["count"] += 1
        if not b["plant"] and c_plant:
            b["plant"] = c_plant
        if len(c_label) < len(b["label"]) and not c_key.startswith("import:"):
            b["label"] = c_label
        if is_consigned:
            b["has_consigned"] = True
        if seq == item_seq:
            b["includes_source"] = True
        if (
            p.get("pay_type") == "급여"
            and isinstance(p.get("max_price"), int)
            and p["max_price"] > 0
            and (ref_spec is None or _spec_key(p) == ref_spec)
        ):
            b["prices"].append(int(p["max_price"]))

    major_clusters: list[CmoClusterItem] = []
    singleton_cnt = 0
    denom = max(active_total, 1)

    sorted_buckets = sorted(
        buckets.items(),
        key=lambda kv: (
            kv[1]["count"],
            1 if kv[1]["includes_source"] else 0,
            1 if kv[1]["has_consigned"] else 0,
        ),
        reverse=True,
    )

    for c_key, info in sorted_buckets:
        cnt = int(info["count"])
        # 2품목 이상 공동 제조원이거나 현재 조회 품목의 위수탁 제조원일 때 개별 칩 노출
        if cnt >= 2 or (info["includes_source"] and info["has_consigned"]):
            p_list: list[int] = info["prices"]
            major_clusters.append(
                CmoClusterItem(
                    cmo_key=c_key,
                    cmo_label=str(info["label"]),
                    plant_note=info["plant"],
                    drug_count=cnt,
                    share_pct=round((cnt / denom) * 100.0, 1),
                    includes_source_drug=bool(info["includes_source"]),
                    min_price=min(p_list) if p_list else None,
                    max_price=max(p_list) if p_list else None,
                )
            )
        else:
            singleton_cnt += cnt

    # 상위 8개 주요 제조소 클러스터까지만 깔끔하게 노출하고 나머지는 기타 단독/소규모로 합산
    if len(major_clusters) > 8:
        overflow_idx = 8
        keep = major_clusters[:overflow_idx]
        if not any(c.includes_source_drug for c in keep):
            src_cluster = next(
                (c for c in major_clusters[overflow_idx:] if c.includes_source_drug),
                None,
            )
            if src_cluster:
                singleton_cnt += keep[-1].drug_count
                keep = [*keep[:-1], src_cluster]
        for dropped in major_clusters[overflow_idx:]:
            if dropped not in keep:
                singleton_cnt += dropped.drug_count
        major_clusters = keep

    model = DrugMarketSpectrumResponse(
        item_seq=item_seq,
        ingr_code=ingr_code,
        ingr_summary=ingr_summary,
        has_peer_market=has_peer_market,
        active_drug_count=active_total,
        reimbursed_priced_count=len(reimb_matched),
        reference_spec_label=_format_spec_label(ref_spec) if ref_spec else None,
        excluded_diff_spec_count=excluded_spec_cnt,
        min_price=min_p,
        median_price=med_p,
        max_price=max_p,
        cheapest_item_seq=cheapest_seq,
        cheapest_item_name=cheapest_name,
        source_max_price=src_price,
        source_pay_type_label=src_pay_label,
        source_marker_pct=marker_pct,
        source_position_label=pos_label,
        source_cmo_key=src_cmo_key,
        source_cmo_label=src_cmo_label,
        source_cmo_plant_note=src_cmo_plant,
        cmo_clusters=major_clusters,
        singleton_self_or_import_count=singleton_cnt,
    )
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_detail)
    return model, False


def get_drug_exclusivity(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
) -> tuple[DrugExclusivityResponse, bool]:
    key = cache.build_key("drug:exclusivity", item_seq)
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        return DrugExclusivityResponse.model_validate(cached), True

    raw = intelligence_repo.get_drug_exclusivity_raw(conn, item_seq)
    if raw is None:
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    d = raw["detail"]
    patents: list[dict[str, Any]] = raw["patents"]
    today = date.today()

    barriers: list[ExclusivityBarrierItem] = []
    active_end_dates: list[date] = []
    expired_end_dates: list[date] = []

    # 1) 의약품 자료보호기간
    dp_start: date | None = d.get("data_protect_start_date")
    dp_end: date | None = d.get("data_protect_end_date")
    if dp_start or dp_end:
        if dp_end:
            days, d_lbl = _format_d_day(dp_end, today)
            is_act = dp_end >= today
            if is_act:
                active_end_dates.append(dp_end)
            else:
                expired_end_dates.append(dp_end)
            barriers.append(
                ExclusivityBarrierItem(
                    kind="data_protection",
                    label="의약품 자료보호",
                    status="active" if is_act else "expired",
                    start_date=dp_start,
                    end_date=dp_end,
                    days_remaining=days,
                    d_day_label=d_lbl,
                    detail_note="식약처 임상시험 자료보호 지정 품목",
                )
            )
        else:
            barriers.append(
                ExclusivityBarrierItem(
                    kind="data_protection",
                    label="의약품 자료보호",
                    status="info_only",
                    start_date=dp_start,
                    detail_note="자료보호 시작일 등재 (만료일 미기재)",
                )
            )

    # 2) 신약·개량신약 재심사 (PMS)
    reexam_target = (str(d.get("reexam_target") or "")).strip() or None
    reexam_period = (str(d.get("reexam_period") or "")).strip() or None
    patent_pms_dates = [
        p["pms_end_date"] for p in patents if isinstance(p.get("pms_end_date"), date)
    ]
    parsed_reexam_dates = _extract_dates_from_text(reexam_period)

    pms_start: date | None = (
        min(parsed_reexam_dates) if len(parsed_reexam_dates) >= 2 else None
    )
    pms_end: date | None = (
        max(parsed_reexam_dates)
        if parsed_reexam_dates
        else (max(patent_pms_dates) if patent_pms_dates else None)
    )

    if reexam_target or reexam_period or pms_end:
        note_parts = [x for x in (reexam_target, reexam_period) if x]
        note_str = " · ".join(note_parts) if note_parts else "식약처 재심사(PMS) 이력"
        if pms_end:
            days, d_lbl = _format_d_day(pms_end, today)
            is_act = pms_end >= today
            if is_act:
                active_end_dates.append(pms_end)
            else:
                expired_end_dates.append(pms_end)
            barriers.append(
                ExclusivityBarrierItem(
                    kind="pms_reexam",
                    label="재심사 (PMS)",
                    status="active" if is_act else "expired",
                    start_date=pms_start,
                    end_date=pms_end,
                    days_remaining=days,
                    d_day_label=d_lbl,
                    detail_note=note_str,
                )
            )
        else:
            barriers.append(
                ExclusivityBarrierItem(
                    kind="pms_reexam",
                    label="재심사 (PMS)",
                    status="info_only",
                    detail_note=note_str,
                )
            )

    # 3) 식약처 등재특허 존속기간 (1차 만료일 ~ 최장 만료일 병렬 표시)
    total_patents = len(patents)
    active_patents = [
        p
        for p in patents
        if bool(p.get("is_active_patent"))
        and (p.get("patent_end_date") is None or p["patent_end_date"] >= today)
    ]
    active_pat_dates = sorted(
        p["patent_end_date"]
        for p in active_patents
        if isinstance(p.get("patent_end_date"), date)
    )
    all_pat_dates = sorted(
        p["patent_end_date"]
        for p in patents
        if isinstance(p.get("patent_end_date"), date)
    )

    if total_patents > 0:
        if active_pat_dates:
            first_end = active_pat_dates[0]
            last_end = active_pat_dates[-1]
            active_end_dates.extend([first_end, last_end])
            days, d_lbl = _format_d_day(last_end, today)
            barriers.append(
                ExclusivityBarrierItem(
                    kind="patent",
                    label="등재특허 존속기간",
                    status="active",
                    end_date=first_end,
                    secondary_end_date=(last_end if last_end != first_end else None),
                    days_remaining=days,
                    d_day_label=d_lbl,
                    detail_note=(
                        f"존속 {len(active_patents)}건 / 전체 {total_patents}건"
                        + (
                            " (1차·후속 특허 만료일 상이)"
                            if last_end != first_end
                            else ""
                        )
                    ),
                )
            )
        elif active_patents:
            barriers.append(
                ExclusivityBarrierItem(
                    kind="patent",
                    label="등재특허 존속기간",
                    status="active",
                    detail_note=f"존속 {len(active_patents)}건 (만료일 미기재)",
                )
            )
        else:
            last_exp = all_pat_dates[-1] if all_pat_dates else None
            if last_exp:
                expired_end_dates.append(last_exp)
            days_e, lbl_e = (
                _format_d_day(last_exp, today) if last_exp else (None, "만료")
            )
            barriers.append(
                ExclusivityBarrierItem(
                    kind="patent",
                    label="등재특허 존속기간",
                    status="expired",
                    end_date=last_exp,
                    days_remaining=days_e,
                    d_day_label=lbl_e,
                    detail_note=f"등재 {total_patents}건 모두 만료·종료",
                )
            )

    has_any = len(barriers) > 0
    if active_end_dates or any(b.status == "active" for b in barriers):
        overall: Any = "protected"
        eff_end = max(active_end_dates) if active_end_dates else None
        first_mile = min(active_end_dates) if active_end_dates else None
        eff_lbl = _format_d_day(eff_end, today)[1] if eff_end else "보호 중"
    elif has_any:
        overall = "expired"
        eff_end = max(expired_end_dates) if expired_end_dates else None
        first_mile = None
        eff_lbl = "독점기간 만료" if expired_end_dates else "기간 확인"
    else:
        overall = "untracked"
        eff_end = None
        first_mile = None
        eff_lbl = None

    model = DrugExclusivityResponse(
        item_seq=item_seq,
        has_any_exclusivity=has_any,
        overall_status=overall,
        effective_end_date=eff_end,
        earliest_milestone_date=first_mile,
        effective_d_day_label=eff_lbl,
        is_comp_drug=bool(d.get("is_comp_drug")),
        comp_drug_type=d.get("comp_drug_type"),
        is_new_drug=bool(d.get("is_new_drug")),
        new_drug_class=d.get("new_drug_class"),
        active_patent_count=len(active_patents),
        total_patent_count=total_patents,
        same_ingr_exact_peers=int(raw["exact_peers"]),
        same_ingr_base_peers=int(raw["base_peers"]),
        barriers=barriers,
    )
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_detail)
    return model, False
