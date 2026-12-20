from __future__ import annotations

import hashlib
import re
from collections import Counter
from datetime import date
from typing import Any

from sqlalchemy.engine import Connection

from yak.api.core.cache import CacheClient
from yak.api.core.config import ApiSettings
from yak.api.core.exceptions import CompanyNotFoundError
from yak.api.repositories import companies_repo
from yak.api.schemas.common import PaginationMeta
from yak.api.schemas.companies import (
    CompanyClassShareItem,
    CompanyCmoClientItem,
    CompanyCmoSummary,
    CompanyDetailResponse,
    CompanyDirectorySummary,
    CompanyDrugItem,
    CompanyDrugScope,
    CompanyDrugSort,
    CompanyListItem,
    CompanyPortfolioSummary,
    CompanyProfile,
    CompanyRegulatoryDrugItem,
    CompanyRegulatorySummary,
    CompanySortOption,
    CompanyYearTrendItem,
)
from yak.api.services.manuf_normalizer import (
    clean_company_display_name,
    extract_core_consign_company,
    extract_plant_note,
    normalize_company_key,
)

_ETC_OTC_ALIASES = {
    "전문": "전문의약품",
    "일반": "일반의약품",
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


def _make_safe_company_key(biz_reg_no: str | None, primary_entp_name: str) -> str:
    if biz_reg_no:
        return biz_reg_no
    norm = normalize_company_key(primary_entp_name)
    if norm and re.fullmatch(r"[a-z0-9]+", norm):
        return f"entp-{norm}"
    digest = hashlib.md5(primary_entp_name.encode("utf-8")).hexdigest()[:10]
    return f"entp-{digest}"


def _load_company_index(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
) -> dict[str, Any]:
    """전체 제약사 포트폴리오 + CMO 위수탁 그래프를 1회 구축해 Redis에 캐싱."""
    cache_key = cache.build_key("companies:master_index", "v1")
    cached = cache.get_json(cache_key)
    if cached is not None:
        return cached

    agg_rows = companies_repo.fetch_company_directory_agg(conn)
    cmo_links = companies_repo.fetch_active_cmo_links_raw(conn)

    raw_to_company_key: dict[str, str] = {}
    norm_to_company_key: dict[str, str] = {}
    norm_best_score: dict[str, tuple[int, int]] = {}
    used_keys: set[str] = set()

    entries_by_key: dict[str, dict[str, Any]] = {}

    for row in agg_rows:
        raw_gk = str(row["raw_group_key"])
        biz = row.get("biz_reg_no")
        primary_name = str(row["primary_entp_name"])
        base_ck = _make_safe_company_key(biz, primary_name)
        ck = base_ck
        suffix = 2
        while ck in used_keys:
            ck = f"{base_ck}-{suffix}"
            suffix += 1
        used_keys.add(ck)

        raw_to_company_key[raw_gk] = ck
        disp_name = clean_company_display_name(primary_name)
        act_cnt = int(row["active_permit_count"] or 0)
        inact_cnt = int(row["inactive_permit_count"] or 0)
        score = (act_cnt, inact_cnt)

        entp_names_list = [str(n) for n in (row.get("entp_names") or [primary_name])]
        norm_keys: list[str] = []
        for nm in entp_names_list:
            nk = normalize_company_key(nm)
            if nk:
                if nk not in norm_keys:
                    norm_keys.append(nk)
                prev_best = norm_best_score.get(nk, (-1, -1))
                if score > prev_best:
                    norm_best_score[nk] = score
                    norm_to_company_key[nk] = ck

        entries_by_key[ck] = {
            "company_key": ck,
            "raw_group_key": raw_gk,
            "biz_reg_no": biz,
            "display_name": disp_name,
            "primary_entp_name": primary_name,
            "entp_names": entp_names_list,
            "norm_keys": norm_keys,
            "entp_eng_name": row.get("entp_eng_name"),
            "entp_no_count": int(row["entp_no_count"] or 0),
            "active_permit_count": act_cnt,
            "inactive_permit_count": inact_cnt,
            "etc_count": int(row["etc_count"] or 0),
            "otc_count": int(row["otc_count"] or 0),
            "reimbursed_count": int(row["reimbursed_count"] or 0),
            "new_drug_count": int(row["new_drug_count"] or 0),
            "comp_drug_count": int(row["comp_drug_count"] or 0),
            "recent_3y_permit_count": int(row["recent_3y_permit_count"] or 0),
            "has_active_recall": bool(row.get("has_active_recall")),
            "top_class_name": row.get("top_class_name"),
            "cmo_item_seqs": [],
            "cmo_clusters": [],
            "cmo_plants": [],
        }

    # 묶음의약품 제조소 + 전공정/제조 위탁제조원 기반 타사 수탁(CMO) 품목 매핑
    cmo_seqs_map: dict[str, set[str]] = {}
    cmo_clusters_map: dict[str, set[str]] = {}
    cmo_plants_map: dict[str, list[str]] = {}
    outsourced_item_seqs: set[str] = set()

    for link in cmo_links:
        item_seq = str(link["item_seq"])
        owner_ck = raw_to_company_key.get(str(link["owner_raw_key"]))
        b_manuf: str | None = link.get("bundle_manuf_name")
        cluster_seq: str | None = (
            str(link["cluster_trust_seq"]) if link.get("cluster_trust_seq") else None
        )
        trust_owner_ck = (
            raw_to_company_key.get(str(link["trust_owner_raw_key"]))
            if link.get("trust_owner_raw_key")
            else None
        )

        cmo_ck: str | None = None
        plant_note: str | None = None

        if b_manuf:
            b_nk = normalize_company_key(b_manuf)
            if b_nk:
                cmo_ck = norm_to_company_key.get(b_nk)
            plant_note = extract_plant_note(b_manuf)
        if cmo_ck is None and trust_owner_ck:
            cmo_ck = trust_owner_ck

        if cmo_ck is None:
            core_consign = extract_core_consign_company(
                link.get("consign_manufacturer")
            )
            if core_consign:
                c_nk = normalize_company_key(core_consign)
                if c_nk:
                    cmo_ck = norm_to_company_key.get(c_nk)
                if not plant_note:
                    plant_note = extract_plant_note(core_consign)

        if cmo_ck and plant_note:
            p_list = cmo_plants_map.setdefault(cmo_ck, [])
            if plant_note not in p_list:
                p_list.append(plant_note)

        if cmo_ck and cluster_seq:
            cmo_clusters_map.setdefault(cmo_ck, set()).add(cluster_seq)

        if cmo_ck and cmo_ck != owner_ck:
            cmo_seqs_map.setdefault(cmo_ck, set()).add(item_seq)
            outsourced_item_seqs.add(item_seq)

    for ck, entry in entries_by_key.items():
        seqs_sorted = sorted(cmo_seqs_map.get(ck, set()))
        entry["cmo_item_seqs"] = seqs_sorted
        entry["cmo_client_drug_count"] = len(seqs_sorted)
        entry["cmo_bundle_cluster_count"] = len(cmo_clusters_map.get(ck, set()))
        entry["cmo_plants"] = cmo_plants_map.get(ck, [])

    payload = {
        "entries_by_key": entries_by_key,
        "norm_to_company_key": norm_to_company_key,
        "outsourced_item_seqs": sorted(outsourced_item_seqs),
    }
    cache.set_json(cache_key, payload, ttl=settings.ttl_search)
    return payload


def _resolve_company_entry(
    index_data: dict[str, Any], identifier: str
) -> dict[str, Any] | None:
    raw = identifier.strip()
    if not raw:
        return None
    entries_by_key: dict[str, dict[str, Any]] = index_data["entries_by_key"]
    norm_map: dict[str, str] = index_data["norm_to_company_key"]

    # 1) company_key 직접 일치 또는 하이픈 포함 사업자번호 일치
    if raw in entries_by_key:
        return entries_by_key[raw]
    digits_only = re.sub(r"[^0-9A-Za-z]", "", raw)
    if digits_only in entries_by_key:
        return entries_by_key[digits_only]

    # 2) 원문 entp_name 또는 영문명 정확 일치 (정상 허가 많은 법인 우선)
    raw_lower = raw.lower()
    exact_matches = [
        e
        for e in entries_by_key.values()
        if raw in e["entp_names"]
        or e["display_name"].lower() == raw_lower
        or (e.get("entp_eng_name") and str(e["entp_eng_name"]).lower() == raw_lower)
    ]
    if exact_matches:
        return max(
            exact_matches,
            key=lambda x: (x["active_permit_count"], x["inactive_permit_count"]),
        )

    # 3) 정규화 법인명 키 일치 (예: '종근당', '주식회사제뉴원사이언스 세종 제 1공장')
    nk = normalize_company_key(raw)
    if nk and nk in norm_map:
        mapped_ck = norm_map[nk]
        if mapped_ck in entries_by_key:
            return entries_by_key[mapped_ck]

    return None


def list_companies(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    q: str | None,
    sort: CompanySortOption,
    has_cmo: bool | None,
    has_new_or_comp: bool | None,
    page: int,
    size: int,
) -> tuple[CompanyDirectorySummary, list[CompanyListItem], PaginationMeta, bool]:
    resp_key = cache.build_key(
        "companies:list",
        {
            "q": q.strip() if q else None,
            "sort": sort,
            "has_cmo": has_cmo,
            "has_new_comp": has_new_or_comp,
            "page": page,
            "size": size,
        },
    )
    cached = cache.get_json(resp_key)
    if cached is not None:
        return (
            CompanyDirectorySummary.model_validate(cached["summary"]),
            [CompanyListItem.model_validate(i) for i in cached["items"]],
            PaginationMeta.model_validate(cached["pagination"]),
            True,
        )

    idx = _load_company_index(conn, cache=cache, settings=settings)
    all_entries: list[dict[str, Any]] = list(idx["entries_by_key"].values())
    active_companies = [e for e in all_entries if e["active_permit_count"] > 0]

    summary = CompanyDirectorySummary(
        total_active_companies=len(active_companies),
        cmo_provider_companies=sum(
            1 for e in active_companies if e["cmo_client_drug_count"] > 0
        ),
        new_or_comp_companies=sum(
            1
            for e in active_companies
            if (e["new_drug_count"] + e["comp_drug_count"]) > 0
        ),
    )

    filtered = active_companies
    if has_cmo is True:
        filtered = [e for e in filtered if e["cmo_client_drug_count"] > 0]
    elif has_cmo is False:
        filtered = [e for e in filtered if e["cmo_client_drug_count"] == 0]

    if has_new_or_comp is True:
        filtered = [
            e for e in filtered if (e["new_drug_count"] + e["comp_drug_count"]) > 0
        ]
    elif has_new_or_comp is False:
        filtered = [
            e for e in filtered if (e["new_drug_count"] + e["comp_drug_count"]) == 0
        ]

    if q and q.strip():
        needle = q.strip().lower()
        needle_norm = normalize_company_key(q.strip()) or needle
        filtered = [
            e
            for e in filtered
            if needle in e["display_name"].lower()
            or needle in e["primary_entp_name"].lower()
            or (e.get("entp_eng_name") and needle in str(e["entp_eng_name"]).lower())
            or (e.get("biz_reg_no") and needle in str(e["biz_reg_no"]).lower())
            or any(needle_norm in nk for nk in e.get("norm_keys", []))
        ]

    if sort == "cmo_desc":
        filtered.sort(
            key=lambda e: (
                -e["cmo_client_drug_count"],
                -e["active_permit_count"],
                e["display_name"],
            )
        )
    elif sort == "new_comp_desc":
        filtered.sort(
            key=lambda e: (
                -(e["new_drug_count"] + e["comp_drug_count"]),
                -e["new_drug_count"],
                -e["active_permit_count"],
                e["display_name"],
            )
        )
    elif sort == "recent_permits_desc":
        filtered.sort(
            key=lambda e: (
                -e["recent_3y_permit_count"],
                -e["active_permit_count"],
                e["display_name"],
            )
        )
    elif sort == "name_asc":
        filtered.sort(key=lambda e: (e["display_name"], e["company_key"]))
    else:
        filtered.sort(
            key=lambda e: (
                -e["active_permit_count"],
                -e["cmo_client_drug_count"],
                e["display_name"],
            )
        )

    total = len(filtered)
    sliced = filtered[(page - 1) * size : page * size]
    items = [
        CompanyListItem(
            company_key=e["company_key"],
            display_name=e["display_name"],
            primary_entp_name=e["primary_entp_name"],
            entp_eng_name=e.get("entp_eng_name"),
            biz_reg_no=e.get("biz_reg_no"),
            active_permit_count=e["active_permit_count"],
            etc_count=e["etc_count"],
            otc_count=e["otc_count"],
            reimbursed_count=e["reimbursed_count"],
            new_drug_count=e["new_drug_count"],
            comp_drug_count=e["comp_drug_count"],
            cmo_client_drug_count=e["cmo_client_drug_count"],
            recent_3y_permit_count=e["recent_3y_permit_count"],
            top_class_name=e.get("top_class_name"),
            has_active_recall=e["has_active_recall"],
        )
        for e in sliced
    ]
    pagination = PaginationMeta.from_total(page=page, size=size, total=total)
    cache.set_json(
        resp_key,
        {
            "summary": summary.model_dump(mode="json"),
            "items": [i.model_dump(mode="json") for i in items],
            "pagination": pagination.model_dump(mode="json"),
        },
        ttl=settings.ttl_search,
    )
    return summary, items, pagination, False


def _to_company_drug_item(
    r: dict[str, Any], *, today: date, cmo_plant: str | None = None
) -> CompanyDrugItem:
    dp_end = r.get("data_protect_end_date")
    has_excl = int(r.get("patent_count") or 0) > 0 or (
        isinstance(dp_end, date) and dp_end >= today
    )
    return CompanyDrugItem(
        item_seq=str(r["item_seq"]),
        item_name=str(r["item_name"]),
        entp_name=r.get("entp_name"),
        etc_otc_name=r.get("etc_otc_name"),
        is_active_permit=bool(r.get("is_active_permit")),
        cancel_status=r.get("cancel_status"),
        permit_date=r.get("permit_date"),
        edi_code=r.get("edi_code"),
        pay_type_label=_pay_label(r.get("pay_type")),
        max_price=r.get("max_price"),
        main_ingr_summary=_ingr_summary(r),
        class_name=r.get("class_name"),
        is_new_drug=bool(r.get("is_new_drug")),
        is_comp_drug=bool(r.get("is_comp_drug")),
        is_bioeq=bool(r.get("is_bioeq")),
        has_active_exclusivity=has_excl,
        has_active_recall=bool(r.get("has_active_recall")),
        has_recent_supply_shortage=bool(r.get("has_recent_supply_shortage")),
        cmo_plant_name=cmo_plant,
        item_image=r.get("item_image"),
        route=r.get("route"),
        form_name=r.get("form_name"),
    )


def get_company_detail(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    identifier: str,
) -> tuple[CompanyDetailResponse, bool]:
    idx = _load_company_index(conn, cache=cache, settings=settings)
    entry = _resolve_company_entry(idx, identifier)
    if entry is None:
        raise CompanyNotFoundError(identifier)

    ck = str(entry["company_key"])
    detail_key = cache.build_key("companies:detail", ck)
    cached = cache.get_json(detail_key)
    if cached is not None:
        return CompanyDetailResponse.model_validate(cached), True

    raw_gk = str(entry["raw_group_key"])
    own_rows = [
        r
        for r in companies_repo.fetch_company_own_drugs(
            conn, entp_names=entry["entp_names"]
        )
        if str(r["raw_group_key"]) == raw_gk
    ]

    today = date.today()
    active_rows = [r for r in own_rows if r.get("is_active_permit")]
    inactive_rows = [r for r in own_rows if not r.get("is_active_permit")]

    outsourced_global = set(idx.get("outsourced_item_seqs") or [])
    own_norm_keys = set(entry.get("norm_keys") or [])

    imported_cnt = 0
    outsourced_cnt = 0
    self_manuf_cnt = 0
    bioeq_cnt = 0
    excl_cnt = 0
    class_counter: Counter[tuple[str | None, str]] = Counter()

    for r in active_rows:
        seq = str(r["item_seq"])
        if r.get("is_imported"):
            imported_cnt += 1
        else:
            core_c = extract_core_consign_company(r.get("consign_manufacturer"))
            c_nk = normalize_company_key(core_c) if core_c else None
            is_outsourced = seq in outsourced_global or (
                c_nk is not None and c_nk not in own_norm_keys
            )
            if is_outsourced:
                outsourced_cnt += 1
            else:
                self_manuf_cnt += 1

        if r.get("is_bioeq"):
            bioeq_cnt += 1
        dp_end = r.get("data_protect_end_date")
        if int(r.get("patent_count") or 0) > 0 or (
            isinstance(dp_end, date) and dp_end >= today
        ):
            excl_cnt += 1

        cls_name = r.get("class_name")
        if cls_name:
            class_counter[(r.get("kfdc_class_no"), str(cls_name))] += 1

    act_total = len(active_rows)
    etc_cnt = sum(1 for r in active_rows if r.get("etc_otc_name") == "전문의약품")
    otc_cnt = sum(1 for r in active_rows if r.get("etc_otc_name") == "일반의약품")
    reimb_cnt = sum(1 for r in active_rows if r.get("pay_type") == "급여")
    new_cnt = sum(1 for r in active_rows if r.get("is_new_drug"))
    comp_cnt = sum(1 for r in active_rows if r.get("is_comp_drug"))
    etc_ratio = round((etc_cnt / act_total) * 100.0, 1) if act_total > 0 else 0.0

    top_classes = [
        CompanyClassShareItem(
            kfdc_class_no=kfdc,
            class_name=cname,
            drug_count=cnt,
            share_pct=round((cnt / max(act_total, 1)) * 100.0, 1),
        )
        for (kfdc, cname), cnt in class_counter.most_common(6)
    ]

    # 대표 신약 · 대조약 · 자료보호 품목 상위 8건
    flagship_candidates = [
        r
        for r in active_rows
        if r.get("is_new_drug")
        or r.get("is_comp_drug")
        or (
            isinstance(r.get("data_protect_end_date"), date)
            and r["data_protect_end_date"] >= today
        )
        or int(r.get("patent_count") or 0) > 0
    ]
    flagship_candidates.sort(
        key=lambda r: (
            1 if r.get("is_new_drug") else 0,
            1 if r.get("is_comp_drug") else 0,
            1
            if (
                isinstance(r.get("data_protect_end_date"), date)
                and r["data_protect_end_date"] >= today
            )
            else 0,
            int(r.get("max_price") or 0),
            float(r.get("rank_score") or 0.0),
        ),
        reverse=True,
    )
    flagship_drugs = [
        _to_company_drug_item(r, today=today) for r in flagship_candidates[:8]
    ]

    # 수탁 생산(CMO) 상세 집계
    cmo_seqs: list[str] = list(entry.get("cmo_item_seqs") or [])
    cmo_rows = companies_repo.fetch_cmo_drugs_by_seqs(conn, item_seqs=cmo_seqs)
    client_counter: Counter[str] = Counter()
    cmo_class_counter: Counter[tuple[str | None, str]] = Counter()
    plants: list[str] = list(entry.get("cmo_plants") or [])

    for cr in cmo_rows:
        c_entp = (str(cr.get("entp_name") or "")).strip()
        if c_entp:
            client_counter[c_entp] += 1
        c_cls = cr.get("class_name")
        if c_cls:
            cmo_class_counter[(cr.get("kfdc_class_no"), str(c_cls))] += 1
        p_note = extract_plant_note(cr.get("bundle_manuf_name"))
        if p_note and p_note not in plants:
            plants.append(p_note)

    norm_map: dict[str, str] = idx["norm_to_company_key"]
    top_clients: list[CompanyCmoClientItem] = []
    for c_entp, cnt in client_counter.most_common(6):
        c_nk = normalize_company_key(c_entp)
        top_clients.append(
            CompanyCmoClientItem(
                company_key=norm_map.get(c_nk) if c_nk else None,
                display_name=clean_company_display_name(c_entp),
                entp_name=c_entp,
                drug_count=cnt,
            )
        )

    cmo_total = len(cmo_rows)
    top_cmo_classes = [
        CompanyClassShareItem(
            kfdc_class_no=kfdc,
            class_name=cname,
            drug_count=cnt,
            share_pct=round((cnt / max(cmo_total, 1)) * 100.0, 1),
        )
        for (kfdc, cname), cnt in cmo_class_counter.most_common(5)
    ]

    # 최근 4개 연도(당해 포함 최근 3년 추세) 신규 허가 · 취하 집계
    start_year = today.year - 3
    years = list(range(start_year, today.year + 1))
    perm_by_y: Counter[int] = Counter()
    canc_by_y: Counter[int] = Counter()
    new_comp_by_y: Counter[int] = Counter()

    for r in own_rows:
        p_dt = r.get("permit_date")
        if isinstance(p_dt, date) and p_dt.year >= start_year:
            perm_by_y[p_dt.year] += 1
            if r.get("is_new_drug") or r.get("is_comp_drug"):
                new_comp_by_y[p_dt.year] += 1
        c_dt = r.get("cancel_date")
        if (
            not r.get("is_active_permit")
            and isinstance(c_dt, date)
            and c_dt.year >= start_year
        ):
            canc_by_y[c_dt.year] += 1

    yearly_permits = [
        CompanyYearTrendItem(
            year=y,
            permit_count=perm_by_y[y],
            cancel_count=canc_by_y[y],
            new_or_comp_count=new_comp_by_y[y],
        )
        for y in years
    ]

    # 안전 · 규제 · 수급 이력 요약 (현재 활성 vs 과거 종료 분리)
    act_recall_drugs = sum(1 for r in active_rows if r.get("has_active_recall"))
    hist_recall_drugs = sum(
        1
        for r in own_rows
        if int(r.get("recall_count") or 0) > 0 and not r.get("has_active_recall")
    )
    tot_recall_events = sum(int(r.get("recall_count") or 0) for r in own_rows)

    rec_short_drugs = sum(1 for r in active_rows if r.get("has_recent_supply_shortage"))
    hist_short_drugs = sum(
        1
        for r in own_rows
        if int(r.get("supply_shortage_count") or 0) > 0
        and not r.get("has_recent_supply_shortage")
    )
    supply_target_drugs = sum(
        1 for r in active_rows if r.get("is_supply_report_target")
    )

    act_admin_drugs = sum(
        1 for r in active_rows if r.get("has_active_admin_disposition")
    )
    hist_admin_drugs = sum(
        1
        for r in own_rows
        if int(r.get("admin_disposition_count") or 0) > 0
        and not r.get("has_active_admin_disposition")
    )

    flagged_pool = [
        r
        for r in own_rows
        if r.get("has_active_recall")
        or r.get("has_recent_supply_shortage")
        or r.get("has_active_admin_disposition")
        or int(r.get("recall_count") or 0) > 0
        or int(r.get("supply_shortage_count") or 0) > 0
        or int(r.get("admin_disposition_count") or 0) > 0
    ]
    flagged_pool.sort(
        key=lambda r: (
            1 if r.get("has_active_recall") else 0,
            1 if r.get("has_active_admin_disposition") else 0,
            1 if r.get("has_recent_supply_shortage") else 0,
            str(
                r.get("latest_recall_date")
                or r.get("latest_supply_shortage_date")
                or ""
            ),
            1 if r.get("is_active_permit") else 0,
        ),
        reverse=True,
    )
    flagged_drugs = [
        CompanyRegulatoryDrugItem(
            item_seq=str(r["item_seq"]),
            item_name=str(r["item_name"]),
            is_active_permit=bool(r.get("is_active_permit")),
            has_active_recall=bool(r.get("has_active_recall")),
            recall_count=int(r.get("recall_count") or 0),
            latest_recall_date=r.get("latest_recall_date"),
            has_recent_supply_shortage=bool(r.get("has_recent_supply_shortage")),
            supply_shortage_count=int(r.get("supply_shortage_count") or 0),
            latest_supply_shortage_date=r.get("latest_supply_shortage_date"),
            has_active_admin_disposition=bool(r.get("has_active_admin_disposition")),
            admin_disposition_count=int(r.get("admin_disposition_count") or 0),
        )
        for r in flagged_pool[:10]
    ]

    model = CompanyDetailResponse(
        profile=CompanyProfile(
            company_key=ck,
            display_name=entry["display_name"],
            primary_entp_name=entry["primary_entp_name"],
            entp_names=entry["entp_names"],
            entp_eng_name=entry.get("entp_eng_name"),
            biz_reg_no=entry.get("biz_reg_no"),
            entp_no_count=entry["entp_no_count"],
        ),
        portfolio=CompanyPortfolioSummary(
            active_permit_count=act_total,
            inactive_permit_count=len(inactive_rows),
            etc_count=etc_cnt,
            otc_count=otc_cnt,
            etc_ratio_pct=etc_ratio,
            reimbursed_count=reimb_cnt,
            imported_count=imported_cnt,
            self_manufactured_count=self_manuf_cnt,
            outsourced_manufactured_count=outsourced_cnt,
            new_drug_count=new_cnt,
            comp_drug_count=comp_cnt,
            bioeq_drug_count=bioeq_cnt,
            active_exclusivity_count=excl_cnt,
            top_therapeutic_classes=top_classes,
        ),
        flagship_drugs=flagship_drugs,
        cmo_summary=CompanyCmoSummary(
            cmo_client_drug_count=cmo_total,
            client_company_count=len(client_counter),
            bundle_cluster_count=int(entry.get("cmo_bundle_cluster_count") or 0),
            plant_names=plants[:6],
            top_clients=top_clients,
            top_cmo_classes=top_cmo_classes,
        ),
        yearly_permits=yearly_permits,
        regulatory=CompanyRegulatorySummary(
            active_recall_drugs=act_recall_drugs,
            historical_recall_drugs=hist_recall_drugs,
            total_recall_events=tot_recall_events,
            recent_shortage_drugs=rec_short_drugs,
            historical_shortage_drugs=hist_short_drugs,
            supply_report_target_drugs=supply_target_drugs,
            active_admin_disp_drugs=act_admin_drugs,
            historical_admin_disp_drugs=hist_admin_drugs,
            flagged_drugs=flagged_drugs,
        ),
    )
    cache.set_json(detail_key, model.model_dump(mode="json"), ttl=settings.ttl_detail)
    return model, False


def get_company_drugs(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    identifier: str,
    scope: CompanyDrugScope,
    etc_otc: str | None,
    q: str | None,
    sort: CompanyDrugSort,
    page: int,
    size: int,
) -> tuple[str, list[CompanyDrugItem], PaginationMeta, bool]:
    idx = _load_company_index(conn, cache=cache, settings=settings)
    entry = _resolve_company_entry(idx, identifier)
    if entry is None:
        raise CompanyNotFoundError(identifier)

    ck = str(entry["company_key"])
    etc_norm = (
        _ETC_OTC_ALIASES.get(etc_otc.strip(), etc_otc.strip())
        if etc_otc and etc_otc.strip()
        else None
    )
    cache_key = cache.build_key(
        "companies:drugs",
        {
            "ck": ck,
            "scope": scope,
            "etc_otc": etc_norm,
            "q": q.strip() if q else None,
            "sort": sort,
            "page": page,
            "size": size,
        },
    )
    cached = cache.get_json(cache_key)
    if cached is not None:
        return (
            ck,
            [CompanyDrugItem.model_validate(i) for i in cached["items"]],
            PaginationMeta.model_validate(cached["pagination"]),
            True,
        )

    today = date.today()
    if scope == "cmo":
        cmo_seqs: list[str] = list(entry.get("cmo_item_seqs") or [])
        pool = companies_repo.fetch_cmo_drugs_by_seqs(conn, item_seqs=cmo_seqs)
    else:
        raw_gk = str(entry["raw_group_key"])
        own_all = [
            r
            for r in companies_repo.fetch_company_own_drugs(
                conn, entp_names=entry["entp_names"]
            )
            if str(r["raw_group_key"]) == raw_gk
        ]
        if scope == "inactive":
            pool = [r for r in own_all if not r.get("is_active_permit")]
        elif scope == "flagship":
            pool = [
                r
                for r in own_all
                if r.get("is_active_permit")
                and (
                    r.get("is_new_drug")
                    or r.get("is_comp_drug")
                    or int(r.get("patent_count") or 0) > 0
                    or (
                        isinstance(r.get("data_protect_end_date"), date)
                        and r["data_protect_end_date"] >= today
                    )
                )
            ]
        else:
            pool = [r for r in own_all if r.get("is_active_permit")]

    if etc_norm:
        pool = [r for r in pool if r.get("etc_otc_name") == etc_norm]

    if q and q.strip():
        needle = q.strip().lower()
        pool = [
            r
            for r in pool
            if needle in str(r.get("item_name") or "").lower()
            or needle in str(r.get("entp_name") or "").lower()
            or needle in str(r.get("hira_ingr_summary") or "").lower()
            or needle in str(r.get("main_ingr_kor") or "").lower()
            or needle in str(r.get("class_name") or "").lower()
            or needle in str(r.get("edi_code") or "").lower()
        ]

    if sort == "permit_desc":
        pool.sort(
            key=lambda r: (str(r.get("permit_date") or ""), str(r["item_seq"])),
            reverse=True,
        )
    elif sort == "price_desc":
        pool.sort(
            key=lambda r: (
                int(r.get("max_price") or -1),
                str(r.get("item_name") or ""),
            ),
            reverse=True,
        )
    elif sort == "price_asc":
        pool.sort(
            key=lambda r: (
                0 if int(r.get("max_price") or 0) > 0 else 1,
                int(r.get("max_price") or 0),
                str(r.get("item_name") or ""),
            )
        )
    elif sort == "name_asc":
        pool.sort(key=lambda r: (str(r.get("item_name") or ""), str(r["item_seq"])))
    else:
        pool.sort(
            key=lambda r: (
                1 if r.get("is_new_drug") else 0,
                1 if r.get("is_comp_drug") else 0,
                float(r.get("rank_score") or 0.0),
                str(r.get("permit_date") or ""),
            ),
            reverse=True,
        )

    total = len(pool)
    sliced = pool[(page - 1) * size : page * size]
    items = [
        _to_company_drug_item(
            r,
            today=today,
            cmo_plant=(
                extract_plant_note(r.get("bundle_manuf_name"))
                if scope == "cmo"
                else None
            ),
        )
        for r in sliced
    ]
    pagination = PaginationMeta.from_total(page=page, size=size, total=total)
    cache.set_json(
        cache_key,
        {
            "items": [i.model_dump(mode="json") for i in items],
            "pagination": pagination.model_dump(mode="json"),
        },
        ttl=settings.ttl_detail,
    )
    return ck, items, pagination, False
