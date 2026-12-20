from __future__ import annotations

from typing import Any

from sqlalchemy.engine import Connection

from yak.api.core.cache import NOT_FOUND_SENTINEL, CacheClient
from yak.api.core.config import ApiSettings
from yak.api.core.exceptions import DrugNotFoundError, InvalidParameterError
from yak.api.repositories import drug_repo, drug_tabs_repo
from yak.api.schemas.common import PaginationMeta
from yak.api.schemas.drug_tabs import (
    DrugAlternativeCounts,
    DrugAlternativeItem,
    DrugBundleMemberItem,
    DrugBundlesResponse,
    DrugCodeTransitionItem,
    DrugDiseaseItem,
    DrugMonographItem,
    DrugMonographsResponse,
    DrugOrganDosingResponse,
    DrugPackageItem,
    DrugPackagesResponse,
    DrugPatentItem,
    DrugPatentsResponse,
    DrugPriceHistoryItem,
    DrugPriceHistoryResponse,
    DrugRevaluationItem,
    DrugRevaluationsResponse,
    DrugSafetyLetterItem,
    DrugSafetyLettersResponse,
    DrugSectionItem,
    DrugSectionsResponse,
    DrugTwinBrief,
    FdaSpecificPopulationRef,
    MonographAttribution,
    MonographMappingInfo,
    MonographSectionItem,
    OrganDosingItem,
)
from yak.api.services import intelligence_service
from yak.api.services.additive_radar import (
    codes_to_labels,
    parse_exclude_additive_codes,
)

_NLM_ATTRIBUTION = (
    "This product uses publicly available data from the U.S. National Library of Medicine (NLM), "
    "National Institutes of Health, Department of Health and Human Services; "
    "NLM is not responsible for the product and does not endorse or recommend this or any other product."
)

_OPENFDA_ATTRIBUTION = (
    "Data provided by the U.S. Food and Drug Administration (FDA). "
    "Unless otherwise noted, openFDA content is public domain and made available under CC0 1.0. "
    "Label information is submitted to FDA by manufacturers and has not necessarily been verified by FDA. "
    "It may not reflect currently marketed products or identical approved labeling. "
    "Do not rely on this data to make medical care decisions."
)

# 프론트엔드 아코디언 표시 순서(드러그인포 성분정보 구성 기반)
_MONOGRAPH_SECTION_SPECS: tuple[tuple[str, str, str], ...] = (
    ("indications_and_usage", "적응증 및 임상용도", "Indications & Usage"),
    ("dosage_and_administration", "용법 및 용량", "Dosage & Administration"),
    ("contraindications", "금기", "Contraindications"),
    ("warnings_and_cautions", "경고 및 주의사항", "Warnings & Precautions"),
    ("adverse_reactions", "이상반응", "Adverse Reactions"),
    ("drug_interactions", "약물 상호작용", "Drug Interactions"),
    ("use_in_specific_populations", "특수 환자군 투여", "Use in Specific Populations"),
    ("pregnancy", "임부 투여", "Pregnancy"),
    ("pediatric_use", "소아 투여", "Pediatric Use"),
    ("geriatric_use", "고령자 투여", "Geriatric Use"),
    ("overdosage", "과량투여 및 독성", "Overdosage"),
    ("clinical_pharmacology", "임상약리", "Clinical Pharmacology"),
    ("mechanism_of_action", "작용기전", "Mechanism of Action"),
    ("pharmacodynamics", "약력학", "Pharmacodynamics"),
    ("pharmacokinetics", "약동학", "Pharmacokinetics"),
    ("description", "성상 및 화학적 특성", "Description"),
    ("nonclinical_toxicology", "비임상 독성", "Nonclinical Toxicology"),
    ("clinical_studies", "임상시험", "Clinical Studies"),
    ("recent_major_changes", "최근 주요 변경사항", "Recent Major Changes"),
)


_SUBST_POSSIBLE_LABELS: dict[str, str] = {
    "생동성시험": "가능 · 생동성 인정",
    "비교용출시험": "가능 · 비교용출 인정",
    "생동대조": "가능 · 생동 대조약",
    "생동+대조(생동)": "가능 · 생동 대조약",
    "동등대조": "가능 · 동등성 대조약",
    "동등+대조(동등)": "가능 · 동등성 대조약",
}


def _format_subst_label(raw: str | None) -> str | None:
    if not raw or not raw.strip():
        return None
    s = raw.strip()
    return _SUBST_POSSIBLE_LABELS.get(s, s)


def _pay_label(raw: str | None) -> str:
    return raw.strip() if raw and raw.strip() else "비급여"


def _str_list(raw: Any) -> list[str]:
    if not isinstance(raw, list):
        return []
    return [str(x).strip() for x in raw if x is not None and str(x).strip()]


def get_drug_sections(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
    doc_type: str | None,
    organ_only: bool,
) -> tuple[DrugSectionsResponse, bool]:
    key = cache.build_key(
        "drug:sections",
        {"item_seq": item_seq, "doc_type": doc_type, "organ_only": organ_only},
    )
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        return DrugSectionsResponse.model_validate(cached), True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    rows, counts = drug_tabs_repo.get_drug_sections(
        conn, item_seq=item_seq, doc_type=doc_type, organ_only=organ_only
    )
    items = [DrugSectionItem.model_validate(r) for r in rows]
    model = DrugSectionsResponse(
        item_seq=item_seq,
        counts_by_doc_type=counts,
        total=len(items),
        items=items,
    )
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_detail)
    return model, False


def get_drug_organ_dosing(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
) -> tuple[DrugOrganDosingResponse, bool]:
    key = cache.build_key("drug:organ_dosing", item_seq)
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        return DrugOrganDosingResponse.model_validate(cached), True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    rows, fda_rows = drug_tabs_repo.get_drug_organ_dosing(conn, item_seq)
    items = [OrganDosingItem.model_validate(r) for r in rows]
    fda_refs = [FdaSpecificPopulationRef.model_validate(r) for r in fda_rows]
    model = DrugOrganDosingResponse(
        item_seq=item_seq,
        has_renal_info=any(i.has_renal_info for i in items),
        has_hepatic_info=any(i.has_hepatic_info for i in items),
        items=items,
        fda_specific_populations=fda_refs,
    )
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_detail)
    return model, False


def get_drug_packages(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
) -> tuple[DrugPackagesResponse, bool]:
    key = cache.build_key("drug:packages", item_seq)
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        return DrugPackagesResponse.model_validate(cached), True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    rows = drug_tabs_repo.get_drug_packages(conn, item_seq)
    items = [
        DrugPackageItem(
            **r,
            hira_pay_type_label=_pay_label(r.get("hira_pay_type")),
        )
        for r in rows
    ]
    model = DrugPackagesResponse(item_seq=item_seq, total=len(items), items=items)
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_detail)
    return model, False


def get_drug_price_history(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
    edi_code: str | None,
) -> tuple[DrugPriceHistoryResponse, bool]:
    clean_filter_edi = edi_code.strip() if edi_code and edi_code.strip() else None
    key = cache.build_key(
        "drug:price_history",
        {"item_seq": item_seq, "edi_code": clean_filter_edi},
    )
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        return DrugPriceHistoryResponse.model_validate(cached), True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    rows_asc, _raw_edis = drug_tabs_repo.get_drug_price_history(
        conn, item_seq=item_seq, edi_code=clean_filter_edi
    )

    forward_code_map: dict[str, str] = {}
    for r in rows_asc:
        c_edi = str(r.get("edi_code") or "").strip()
        p_edi = str(r.get("prev_edi_code") or "").strip()
        if c_edi and p_edi and p_edi != c_edi:
            forward_code_map[p_edi] = c_edi

    legacy_deleted_dates: dict[str, Any] = {}
    for r in rows_asc:
        c_edi = str(r.get("edi_code") or "").strip()
        if (bool(r.get("is_legacy_code")) or c_edi in forward_code_map) and int(
            r.get("max_price") or 0
        ) <= 0:
            legacy_deleted_dates[c_edi] = r.get("apply_start_date")

    transitions: list[DrugCodeTransitionItem] = [
        DrugCodeTransitionItem(
            from_edi_code=old_c,
            to_edi_code=new_c,
            deleted_date=legacy_deleted_dates.get(old_c),
        )
        for old_c, new_c in sorted(forward_code_map.items())
    ]

    # 상한가 정보가 전혀 없는(0원·삭제) 구 코드 또는 현행 코드로 전환 완료된 0원 행은 전환 요약으로 분리
    def _is_superseded_zero_row(row: Any) -> bool:
        c_edi = str(row.get("edi_code") or "").strip()
        return (bool(row.get("is_legacy_code")) or c_edi in forward_code_map) and int(
            row.get("max_price") or 0
        ) <= 0

    has_active_rows = any(not _is_superseded_zero_row(r) for r in rows_asc)
    filtered_rows = (
        rows_asc
        if (clean_filter_edi is not None or not has_active_rows)
        else [r for r in rows_asc if not _is_superseded_zero_row(r)]
    )

    prev_price_by_edi: dict[str, int] = {}
    enriched: list[DrugPriceHistoryItem] = []
    for r in filtered_rows:
        row_data = dict(r)
        code_key = str(row_data.get("edi_code") or "").strip()
        prev_edi = str(row_data.get("prev_edi_code") or "").strip() or None
        next_edi = str(row_data.get("next_edi_code") or "").strip() or None
        if prev_edi == code_key:
            prev_edi = None
        if next_edi == code_key:
            next_edi = None
        if not next_edi and code_key in forward_code_map:
            next_edi = forward_code_map[code_key]
        row_data["prev_edi_code"] = prev_edi
        row_data["next_edi_code"] = next_edi

        cur_price = row_data.get("max_price")
        price_change: int | None = None
        price_change_pct: float | None = None
        if isinstance(cur_price, int) and cur_price > 0:
            prev_price = prev_price_by_edi.get(code_key)
            if prev_price is None and prev_edi:
                prev_price = prev_price_by_edi.get(prev_edi)
            if prev_price is not None and prev_price > 0:
                price_change = cur_price - prev_price
                price_change_pct = round((price_change / prev_price) * 100.0, 1)
            prev_price_by_edi[code_key] = cur_price

        enriched.append(
            DrugPriceHistoryItem(
                **row_data,
                pay_type_label=_pay_label(row_data.get("pay_type")),
                subst_possible_label=_format_subst_label(
                    row_data.get("subst_possible_type")
                ),
                price_change=price_change,
                price_change_pct=price_change_pct,
            )
        )

    enriched.reverse()
    visible_edi_codes = sorted({i.edi_code for i in enriched if i.edi_code is not None})
    latest = enriched[0] if enriched else None
    has_price_change = any(
        i.price_change is not None and i.price_change != 0 for i in enriched
    )

    model = DrugPriceHistoryResponse(
        item_seq=item_seq,
        edi_codes=visible_edi_codes,
        latest_edi_code=latest.edi_code if latest else None,
        latest_pay_type_label=latest.pay_type_label if latest else None,
        latest_max_price=latest.max_price if latest else None,
        latest_spec=latest.spec if latest else None,
        latest_unit=latest.unit if latest else None,
        latest_apply_date=latest.apply_start_date if latest else None,
        subst_possible_label=next(
            (i.subst_possible_label for i in enriched if i.subst_possible_label),
            None,
        ),
        has_price_change=has_price_change,
        code_transitions=transitions,
        total=len(enriched),
        items=enriched,
    )
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_detail)
    return model, False


def get_drug_alternatives(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
    group: str,
    sort: str,
    q: str | None = None,
    safe_subst_only: bool = False,
    exclude_additives: str | None = None,
    cmo_key: str | None = None,
    page: int = 1,
    size: int,
) -> tuple[
    list[DrugAlternativeItem],
    DrugAlternativeCounts,
    DrugTwinBrief | None,
    PaginationMeta,
    bool,
]:
    try:
        excl_codes = parse_exclude_additive_codes(exclude_additives)
    except ValueError as exc:
        raise InvalidParameterError(
            f"지원하지 않는 주의 첨가제 제외 코드입니다: {exc}"
        ) from exc

    key = cache.build_key(
        "drug:alternatives",
        {
            "item_seq": item_seq,
            "group": group,
            "sort": sort,
            "q": q.strip() if q else None,
            "safe_subst_only": safe_subst_only,
            "excl": excl_codes,
            "cmo_key": cmo_key.strip().lower() if cmo_key and cmo_key.strip() else None,
            "page": page,
            "size": size,
        },
    )
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        items = [DrugAlternativeItem.model_validate(x) for x in cached["items"]]
        counts = DrugAlternativeCounts.model_validate(cached["counts"])
        twin_raw = cached.get("twin_brief")
        twin_brief = DrugTwinBrief.model_validate(twin_raw) if twin_raw else None
        pagination = PaginationMeta.model_validate(cached["pagination"])
        return items, counts, twin_brief, pagination, True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    clean_cmo = cmo_key.strip().lower() if cmo_key and cmo_key.strip() else None
    cmo_seqs = (
        intelligence_service.get_matching_alt_seqs_for_cmo(
            conn, source_item_seq=item_seq, cmo_key=clean_cmo
        )
        if clean_cmo
        else None
    )
    rows, counts_raw = drug_tabs_repo.get_drug_alternatives(
        conn,
        source_item_seq=item_seq,
        group=group,
        sort=sort,
        q=q,
        safe_subst_only=safe_subst_only,
        exclude_additive_codes=excl_codes,
        cmo_item_seqs=cmo_seqs,
        page=page,
        size=size,
    )
    counts = DrugAlternativeCounts.model_validate(counts_raw)
    twin_raw_db = drug_tabs_repo.get_drug_twin_brief_raw(conn, source_item_seq=item_seq)
    twin_brief = DrugTwinBrief.model_validate(twin_raw_db) if twin_raw_db else None

    target_total = (
        counts.same_ingredient
        if group == "same_ingredient"
        else counts.same_efficacy
        if group == "same_efficacy"
        else counts.total
    )

    cmo_label_map = intelligence_service.resolve_cmo_for_item_seqs(
        conn, [str(r["alt_item_seq"]) for r in rows]
    )
    items: list[DrugAlternativeItem] = []
    for r in rows:
        row_data = dict(r)
        alt_type = str(row_data["alt_type"])
        tab_group = (
            "same_ingredient"
            if alt_type in {"SAME_INGR_EXACT", "SAME_INGR_BASE"}
            else "same_efficacy"
        )
        src_price = row_data.get("source_max_price")
        diff = row_data.get("price_diff")
        diff_pct: float | None = None
        save_1x: int | None = None
        save_3x: int | None = None
        if isinstance(diff, int) and isinstance(src_price, int) and src_price > 0:
            diff_pct = round((diff / src_price) * 100.0, 1)
            save_1x = max(0, -diff * 30)
            save_3x = max(0, -diff * 90)

        additive_cnt = int(row_data.pop("alt_additive_count", 0) or 0)
        c_codes = [str(c) for c in (row_data.get("alt_caution_additive_codes") or [])]
        row_data["alt_caution_additive_codes"] = c_codes

        items.append(
            DrugAlternativeItem(
                **row_data,
                tab_group=tab_group,
                alt_cmo_key=(
                    cmo_label_map.get(str(row_data["alt_item_seq"])) or (None, None)
                )[0],
                alt_cmo_label=(
                    cmo_label_map.get(str(row_data["alt_item_seq"])) or (None, None)
                )[1],
                alt_pay_type_label=_pay_label(row_data.get("alt_pay_type")),
                alt_subst_possible_label=_format_subst_label(
                    row_data.get("alt_subst_possible_type")
                ),
                alt_has_additive_data=additive_cnt > 0,
                alt_caution_additive_labels=codes_to_labels(c_codes),
                price_diff_pct=diff_pct,
                monthly_saving_1x=save_1x,
                monthly_saving_3x=save_3x,
            )
        )

    pagination = PaginationMeta.from_total(page=page, size=size, total=target_total)
    cache.set_json(
        key,
        {
            "items": [i.model_dump(mode="json") for i in items],
            "counts": counts.model_dump(mode="json"),
            "twin_brief": twin_brief.model_dump(mode="json") if twin_brief else None,
            "pagination": pagination.model_dump(mode="json"),
        },
        ttl=settings.ttl_detail,
    )
    return items, counts, twin_brief, pagination, False


def get_drug_diseases(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
    q: str | None,
    parent_code: str | None = None,
    page: int,
    size: int,
) -> tuple[list[DrugDiseaseItem], int, PaginationMeta, bool]:
    key = cache.build_key(
        "drug:diseases",
        {
            "item_seq": item_seq,
            "q": q.strip() if q else None,
            "parent_code": parent_code.strip().upper() if parent_code else None,
            "page": page,
            "size": size,
        },
    )
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        items = [DrugDiseaseItem.model_validate(x) for x in cached["items"]]
        pagination = PaginationMeta.model_validate(cached["pagination"])
        total_with_sub = int(cached.get("total_with_subcodes") or pagination.total)
        return items, total_with_sub, pagination, True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    rows, total, total_with_subcodes = drug_tabs_repo.get_drug_diseases(
        conn,
        item_seq=item_seq,
        q=q,
        parent_code=parent_code,
        page=page,
        size=size,
    )
    items = [DrugDiseaseItem.model_validate(r) for r in rows]
    pagination = PaginationMeta.from_total(page=page, size=size, total=total)
    cache.set_json(
        key,
        {
            "items": [i.model_dump(mode="json") for i in items],
            "total_with_subcodes": total_with_subcodes,
            "pagination": pagination.model_dump(mode="json"),
        },
        ttl=settings.ttl_detail,
    )
    return items, total_with_subcodes, pagination, False


def get_drug_monographs(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
    summary_only: bool,
) -> tuple[DrugMonographsResponse, bool]:
    key = cache.build_key(
        "drug:monographs",
        {"item_seq": item_seq, "summary_only": summary_only},
    )
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        return DrugMonographsResponse.model_validate(cached), True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    rows = drug_tabs_repo.get_drug_monographs(
        conn, item_seq=item_seq, summary_only=summary_only
    )
    items: list[DrugMonographItem] = []
    for r in rows:
        sections: list[MonographSectionItem] = []
        if not summary_only:
            for col_key, label_kor, label_eng in _MONOGRAPH_SECTION_SPECS:
                val = r.get(col_key)
                if isinstance(val, str) and val.strip():
                    sections.append(
                        MonographSectionItem(
                            key=col_key,
                            label_kor=label_kor,
                            label_eng=label_eng,
                            content=val.strip(),
                        )
                    )
        items.append(
            DrugMonographItem(
                mapping=MonographMappingInfo(
                    display_order=r.get("display_order"),
                    raw_ingr_norm=r.get("raw_ingr_norm"),
                ),
                monograph_key=str(r["monograph_key"]),
                unii=r.get("unii"),
                rxcui=r.get("rxcui"),
                canonical_name=r.get("canonical_name"),
                synonyms=_str_list(r.get("synonyms")),
                pharm_class_epc=_str_list(r.get("pharm_class_epc")),
                pharm_class_moa=_str_list(r.get("pharm_class_moa")),
                pharm_class_cs=_str_list(r.get("pharm_class_cs")),
                fda_set_id=r.get("fda_set_id"),
                fda_effective_date=r.get("fda_effective_date"),
                fda_product_type=r.get("fda_product_type"),
                fda_brand_name=r.get("fda_brand_name"),
                fda_generic_name=r.get("fda_generic_name"),
                fda_route=_str_list(r.get("fda_route")),
                is_single_ingredient_label=bool(r.get("is_single_ingredient_label")),
                section_score=r.get("section_score"),
                boxed_warning=r.get("boxed_warning"),
                summary_kor=r.get("summary_kor"),
                summary_model_name=r.get("summary_model_name"),
                sections=sections,
            )
        )

    model = DrugMonographsResponse(
        item_seq=item_seq,
        total=len(items),
        summary_only=summary_only,
        items=items,
        attribution=MonographAttribution(
            nlm=_NLM_ATTRIBUTION,
            openfda=_OPENFDA_ATTRIBUTION,
        ),
    )
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_detail)
    return model, False


def get_drug_bundles(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
) -> tuple[DrugBundlesResponse, bool]:
    key = cache.build_key("drug:bundles", item_seq)
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        return DrugBundlesResponse.model_validate(cached), True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    rows = drug_tabs_repo.get_drug_bundles(conn, item_seq)
    items = [
        DrugBundleMemberItem(
            **{k: v for k, v in r.items() if k != "member_subst_possible_type"},
            is_self=(str(r["member_item_seq"]) == item_seq),
            member_pay_type_label=_pay_label(r.get("member_pay_type")),
            member_subst_possible_label=_format_subst_label(
                r.get("member_subst_possible_type")
            ),
        )
        for r in rows
    ]
    cluster_seq = items[0].cluster_trust_seq if items else None
    manuf = next((i.manuf_name for i in items if i.manuf_name), None)
    model = DrugBundlesResponse(
        item_seq=item_seq,
        cluster_trust_seq=cluster_seq,
        manuf_name=manuf,
        total=len(items),
        items=items,
    )
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_detail)
    return model, False


def get_drug_patents(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
) -> tuple[DrugPatentsResponse, bool]:
    key = cache.build_key("drug:patents", item_seq)
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        return DrugPatentsResponse.model_validate(cached), True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    rows = drug_tabs_repo.get_drug_patents(conn, item_seq)
    items = [DrugPatentItem.model_validate(r) for r in rows]
    model = DrugPatentsResponse(
        item_seq=item_seq,
        total=len(items),
        active_count=sum(1 for i in items if i.is_active_patent),
        items=items,
    )
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_detail)
    return model, False


def get_drug_revaluations(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
) -> tuple[DrugRevaluationsResponse, bool]:
    key = cache.build_key("drug:revaluations", item_seq)
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        return DrugRevaluationsResponse.model_validate(cached), True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    rows = drug_tabs_repo.get_drug_revaluations(conn, item_seq)
    items = [DrugRevaluationItem.model_validate(r) for r in rows]
    model = DrugRevaluationsResponse(
        item_seq=item_seq,
        total=len(items),
        items=items,
    )
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_detail)
    return model, False


def get_drug_safety_letters(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
) -> tuple[DrugSafetyLettersResponse, bool]:
    key = cache.build_key("drug:safety_letters", item_seq)
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        return DrugSafetyLettersResponse.model_validate(cached), True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    rows = drug_tabs_repo.get_drug_safety_letters(conn, item_seq)
    items = [DrugSafetyLetterItem.model_validate(r) for r in rows]
    model = DrugSafetyLettersResponse(
        item_seq=item_seq,
        total=len(items),
        items=items,
    )
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_detail)
    return model, False
