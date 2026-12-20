from __future__ import annotations

import re
from typing import Any

from sqlalchemy.engine import Connection

from yak.api.core.cache import NOT_FOUND_SENTINEL, CacheClient
from yak.api.core.config import ApiSettings
from yak.api.core.exceptions import DrugNotFoundError, InvalidParameterError
from yak.api.repositories import drug_repo
from yak.api.schemas.common import PaginationMeta
from yak.api.schemas.drug import (
    CautionAdditiveAlert,
    DrugAutocompleteItem,
    DrugByCodeMatch,
    DrugByCodePackage,
    DrugByCodeResponse,
    DrugCompareItem,
    DrugCompareResponse,
    DrugDetailResponse,
    DrugEasyGuideResponse,
    DrugIdentResponse,
    DrugIngredientsResponse,
    DrugResolveCodesResponse,
    DrugSafetyBrief,
    DrugSearchFacets,
    DrugSearchItem,
    DrugSpecialFlags,
    DrugTabCounts,
    MainIngrItem,
    MaterialItem,
    ParsedIngredientItem,
    ResolvedCodeDrugItem,
)
from yak.api.services.additive_radar import (
    codes_to_labels,
    detect_additive_caution_codes,
    summarize_caution_additives,
)
from yak.api.services.dispense_logic import (
    evaluate_dispense_signal,
    expand_code_candidates,
    parse_code_tokens,
)
from yak.utils import clean_easy_guide_text, normalize_mfds_doc_url

_INGR_SPLIT_RE = re.compile(r"[|;/]+")


def _pay_type_label(raw: str | None) -> str:
    if raw is None or not raw.strip():
        return "비급여"
    return raw.strip()


def _summarize_efficacy(raw: str | None, max_len: int = 220) -> str | None:
    if not raw:
        return None
    s = re.sub(r"\s+", " ", raw).strip()
    s = re.sub(r"^(?:\[?효능\s*[·ㆍ]?\s*효과\]?\s*:?\s*)", "", s).strip()
    if not s:
        return None
    if len(s) <= max_len:
        return s
    cut = s[:max_len].rsplit(" ", 1)[0]
    return (cut if len(cut) >= max_len // 2 else s[:max_len]).rstrip(".,;· ") + "…"


def _build_main_ingr_summary(row: dict[str, Any]) -> str | None:
    """검색·비교 카드에 표시할 대표 주성분 요약."""
    hira = (row.get("hira_ingr_summary") or "").strip()
    if hira:
        return hira
    raw = (row.get("main_ingr_eng") or row.get("main_ingr_kor") or "").strip()
    if not raw:
        return None
    parts = [p.strip() for p in _INGR_SPLIT_RE.split(raw) if p.strip()]
    if not parts:
        return raw
    if len(parts) == 1:
        return parts[0]
    return f"{parts[0]} 외 {len(parts) - 1}개"


def _to_search_item(row: dict[str, Any]) -> DrugSearchItem:
    return DrugSearchItem(
        item_seq=str(row["item_seq"]),
        item_name=str(row["item_name"]),
        item_eng_name=row.get("item_eng_name"),
        entp_name=row.get("entp_name"),
        etc_otc_name=row.get("etc_otc_name"),
        cancel_status=row.get("cancel_status"),
        is_active_permit=bool(row.get("is_active_permit")),
        permit_date=row.get("permit_date"),
        main_ingr_summary=_build_main_ingr_summary(row),
        main_ingr_kor=row.get("main_ingr_kor"),
        main_ingr_eng=row.get("main_ingr_eng"),
        main_ingr_count=row.get("main_ingr_count"),
        edi_code=row.get("edi_code"),
        pay_type=row.get("pay_type"),
        pay_type_label=_pay_type_label(row.get("pay_type")),
        max_price=row.get("max_price"),
        hira_spec=row.get("hira_spec"),
        hira_unit=row.get("hira_unit"),
        class_name=row.get("class_name"),
        route=row.get("route"),
        form_name=row.get("form_name"),
        atc_code=row.get("atc_code"),
        atc_lvl4=row.get("atc_lvl4"),
        item_image=row.get("item_image"),
        has_pill_ident=bool(row.get("has_pill_ident")),
        has_easy_guide=bool(row.get("has_easy_guide")),
        is_bioeq=bool(row.get("is_bioeq")),
        is_comp_drug=bool(row.get("is_comp_drug")),
        is_rare_drug=bool(row.get("is_rare_drug")),
        is_narcotic=bool(row.get("is_narcotic")),
        has_dur_pregnancy=bool(row.get("has_dur_pregnancy")),
        has_active_recall=bool(row.get("has_active_recall")),
        has_renal_info=bool(row.get("has_renal_info")),
        has_hepatic_info=bool(row.get("has_hepatic_info")),
        has_monograph=bool(row.get("has_monograph")),
        is_safety_otc=bool(row.get("is_safety_otc")),
        dur_rule_count=int(row.get("dur_rule_count") or 0),
        dur_combo_count=int(row.get("dur_combo_count") or 0),
        bundle_count=int(row.get("bundle_count") or 0),
        patent_count=int(row.get("patent_count") or 0),
        reval_count=int(row.get("reval_count") or 0),
        safety_letter_count=int(row.get("safety_letter_count") or 0),
        supply_shortage_count=int(row.get("supply_shortage_count") or 0),
        has_recent_supply_shortage=bool(row.get("has_recent_supply_shortage")),
        is_supply_report_target=bool(row.get("is_supply_report_target")),
        admin_disposition_count=int(row.get("admin_disposition_count") or 0),
        has_active_admin_disposition=bool(row.get("has_active_admin_disposition")),
    )


def _extract_special_flags(row: dict[str, Any]) -> DrugSpecialFlags:
    return DrugSpecialFlags(
        is_safety_otc=bool(row.get("is_safety_otc")),
        is_special_drug=bool(row.get("is_special_drug")),
        is_rare_drug=bool(row.get("is_rare_drug")),
        is_narcotic=bool(row.get("is_narcotic")),
        narcotic_kind=row.get("narcotic_kind"),
        is_new_drug=bool(row.get("is_new_drug")),
        new_drug_class=row.get("new_drug_class"),
        is_bioeq=bool(row.get("is_bioeq")),
        bioeq_notice_date=row.get("bioeq_notice_date"),
        is_comp_drug=bool(row.get("is_comp_drug")),
        comp_drug_type=row.get("comp_drug_type"),
        comp_notice_date=row.get("comp_notice_date"),
        is_imported=bool(row.get("is_imported")),
        subst_possible_type=row.get("subst_possible_type"),
        low_price_ess_type=row.get("low_price_ess_type"),
        low_price_ess_add_price=row.get("low_price_ess_add_price"),
        reexam_target=row.get("reexam_target"),
        reexam_period=row.get("reexam_period"),
        data_protect_start_date=row.get("data_protect_start_date"),
        data_protect_end_date=row.get("data_protect_end_date"),
        is_supply_report_target=bool(row.get("is_supply_report_target")),
        supply_report_year=row.get("supply_report_year"),
    )


def _extract_safety_brief(row: dict[str, Any]) -> DrugSafetyBrief:
    return DrugSafetyBrief(
        has_active_recall=bool(row.get("has_active_recall")),
        recall_count=int(row.get("recall_count") or 0),
        latest_recall_date=row.get("latest_recall_date"),
        safety_letter_count=int(row.get("safety_letter_count") or 0),
        supply_shortage_count=int(row.get("supply_shortage_count") or 0),
        has_recent_supply_shortage=bool(row.get("has_recent_supply_shortage")),
        latest_supply_shortage_date=row.get("latest_supply_shortage_date"),
        admin_disposition_count=int(row.get("admin_disposition_count") or 0),
        has_active_admin_disposition=bool(row.get("has_active_admin_disposition")),
        dur_rule_count=int(row.get("dur_rule_count") or 0),
        dur_combo_count=int(row.get("dur_combo_count") or 0),
        dur_type_codes=[str(x) for x in (row.get("dur_type_codes") or [])],
        dur_type_names=[str(x) for x in (row.get("dur_type_names") or [])],
        has_renal_info=bool(row.get("has_renal_info")),
        has_hepatic_info=bool(row.get("has_hepatic_info")),
        has_monograph=bool(row.get("has_monograph")),
    )


def search_drugs(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    q: str | None,
    mode: str,
    etc_otc: str | None,
    is_active_permit: bool | None,
    pay_type: str | None,
    has_dur_pregnancy: bool | None,
    has_active_recall: bool | None,
    atc_lvl4: str | None,
    ingr_code: str | None = None,
    is_bioeq: bool | None,
    is_narcotic: bool | None,
    is_rare_drug: bool | None,
    has_monograph: bool | None,
    is_safety_otc: bool | None = None,
    has_bundle: bool | None = None,
    has_patent: bool | None = None,
    has_safety_letter: bool | None = None,
    has_supply_shortage: bool | None = None,
    is_supply_report_target: bool | None = None,
    sort: str,
    page: int,
    size: int,
) -> tuple[list[DrugSearchItem], DrugSearchFacets, PaginationMeta, bool]:
    cache_params = {
        "q": q.strip() if q else None,
        "mode": mode,
        "etc_otc": etc_otc.strip() if etc_otc else None,
        "is_active_permit": is_active_permit,
        "pay_type": pay_type.strip() if pay_type else None,
        "has_dur_pregnancy": has_dur_pregnancy,
        "has_active_recall": has_active_recall,
        "atc_lvl4": atc_lvl4.strip().upper() if atc_lvl4 else None,
        "ingr_code": ingr_code.strip().upper() if ingr_code else None,
        "is_bioeq": is_bioeq,
        "is_narcotic": is_narcotic,
        "is_rare_drug": is_rare_drug,
        "has_monograph": has_monograph,
        "is_safety_otc": is_safety_otc,
        "has_bundle": has_bundle,
        "has_patent": has_patent,
        "has_safety_letter": has_safety_letter,
        "has_supply_shortage": has_supply_shortage,
        "is_supply_report_target": is_supply_report_target,
        "sort": sort,
        "page": page,
        "size": size,
    }
    key = cache.build_key("drug:search", cache_params)
    cached_payload = cache.get_json(key)
    if cached_payload is not None:
        items = [DrugSearchItem.model_validate(x) for x in cached_payload["items"]]
        facets = DrugSearchFacets.model_validate(cached_payload["facets"])
        pagination = PaginationMeta.model_validate(cached_payload["pagination"])
        return items, facets, pagination, True

    rows, facets_raw = drug_repo.search_drugs(
        conn,
        q=q,
        mode=mode,
        etc_otc=etc_otc,
        is_active_permit=is_active_permit,
        pay_type=pay_type,
        has_dur_pregnancy=has_dur_pregnancy,
        has_active_recall=has_active_recall,
        atc_lvl4=atc_lvl4,
        ingr_code=ingr_code,
        is_bioeq=is_bioeq,
        is_narcotic=is_narcotic,
        is_rare_drug=is_rare_drug,
        has_monograph=has_monograph,
        is_safety_otc=is_safety_otc,
        has_bundle=has_bundle,
        has_patent=has_patent,
        has_safety_letter=has_safety_letter,
        has_supply_shortage=has_supply_shortage,
        is_supply_report_target=is_supply_report_target,
        sort=sort,
        page=page,
        size=size,
    )
    items = [_to_search_item(r) for r in rows]
    facets = DrugSearchFacets.model_validate(facets_raw)
    target_total = (
        facets.active_permit
        if is_active_permit is True
        else facets.inactive_permit
        if is_active_permit is False
        else facets.total
    )
    pagination = PaginationMeta.from_total(page=page, size=size, total=target_total)
    cache.set_json(
        key,
        {
            "items": [i.model_dump(mode="json") for i in items],
            "facets": facets.model_dump(mode="json"),
            "pagination": pagination.model_dump(mode="json"),
        },
        ttl=settings.ttl_search,
    )
    return items, facets, pagination, False


def autocomplete_drugs(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    q: str,
    limit: int,
    active_only: bool,
) -> tuple[list[DrugAutocompleteItem], bool]:
    key = cache.build_key(
        "drug:autocomplete",
        {"q": q.strip(), "limit": limit, "active_only": active_only},
    )
    cached_payload = cache.get_json(key)
    if cached_payload is not None:
        return [DrugAutocompleteItem.model_validate(x) for x in cached_payload], True

    q_clean = q.strip()
    _, raw_cands, _ = expand_code_candidates(q_clean)
    code_cands = [
        c
        for c in raw_cands
        if len(c) >= 5 and c.isascii() and any(ch.isdigit() for ch in c)
    ]
    rows = drug_repo.autocomplete_drugs(
        conn,
        q=q_clean,
        limit=limit,
        active_only=active_only,
        code_candidates=code_cands,
    )
    items = [
        DrugAutocompleteItem(
            item_seq=str(r["item_seq"]),
            item_name=str(r["item_name"]),
            entp_name=r.get("entp_name"),
            etc_otc_name=r.get("etc_otc_name"),
            is_active_permit=bool(r.get("is_active_permit")),
            pay_type=r.get("pay_type"),
            pay_type_label=_pay_type_label(r.get("pay_type")),
            edi_code=r.get("edi_code"),
            item_image=r.get("item_image"),
        )
        for r in rows
    ]
    cache.set_json(
        key, [i.model_dump(mode="json") for i in items], ttl=settings.ttl_search
    )
    return items, False


def get_drugs_by_code(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    code: str,
) -> tuple[DrugByCodeResponse, bool]:
    clean_code = code.strip()
    if not clean_code:
        raise InvalidParameterError("조회할 코드가 비어 있습니다.")

    key = cache.build_key("drug:code", clean_code)
    cached_payload = cache.get_json(key)
    if cached_payload == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(clean_code)
    if cached_payload is not None:
        return DrugByCodeResponse.model_validate(cached_payload), True

    matched_by, drug_rows, pkg_by_seq = drug_repo.find_drugs_by_code(
        conn, code=clean_code
    )
    if not matched_by or not drug_rows:
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(clean_code)

    matches = [
        DrugByCodeMatch(
            drug=_to_search_item(row),
            matched_packages=[
                DrugByCodePackage.model_validate(p)
                for p in pkg_by_seq.get(str(row["item_seq"]), [])
            ],
        )
        for row in drug_rows
    ]
    model = DrugByCodeResponse(
        code=clean_code,
        matched_by=matched_by,  # type: ignore[arg-type]
        items=matches,
    )
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_code)
    return model, False


def compare_drugs(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seqs: list[str],
) -> tuple[DrugCompareResponse, bool]:
    deduped = list(dict.fromkeys(s.strip() for s in item_seqs if s and s.strip()))
    if len(deduped) < 2 or len(deduped) > 5:
        raise InvalidParameterError(
            "비교할 품목기준코드는 중복 제외 2개 이상 5개 이하로 입력해 주세요."
        )

    key = cache.build_key("drug:compare", {"seqs": deduped})
    cached_payload = cache.get_json(key)
    if cached_payload is not None:
        return DrugCompareResponse.model_validate(cached_payload), True

    row_map = drug_repo.get_drugs_for_compare(conn, deduped)
    if not row_map:
        raise DrugNotFoundError(", ".join(deduped))
    disp_masters, disp_splits = drug_repo.fetch_dispense_inputs(
        conn, list(row_map.keys())
    )

    items: list[DrugCompareItem] = []
    missing: list[str] = []
    for seq in deduped:
        row = row_map.get(seq)
        if row is None:
            missing.append(seq)
            continue
        items.append(
            DrugCompareItem(
                item_seq=str(row["item_seq"]),
                item_name=str(row["item_name"]),
                entp_name=row.get("entp_name"),
                etc_otc_name=row.get("etc_otc_name"),
                is_active_permit=bool(row.get("is_active_permit")),
                permit_date=row.get("permit_date"),
                consign_manufacturer=row.get("consign_manufacturer"),
                item_image=row.get("item_image"),
                main_ingr_summary=_build_main_ingr_summary(row),
                main_ingr_kor=row.get("main_ingr_kor"),
                main_ingr_eng=row.get("main_ingr_eng"),
                ingr_base_code=row.get("ingr_base_code"),
                edi_code=row.get("edi_code"),
                pay_type=row.get("pay_type"),
                pay_type_label=_pay_type_label(row.get("pay_type")),
                max_price=row.get("max_price"),
                hira_spec=row.get("hira_spec"),
                hira_unit=row.get("hira_unit"),
                route=row.get("route"),
                form_name=row.get("form_name"),
                atc_code=row.get("atc_code"),
                atc_name=row.get("atc_name"),
                bundle_count=int(row.get("bundle_count") or 0),
                bundle_trust_seq=row.get("bundle_trust_seq"),
                bundle_role=row.get("bundle_role"),
                bundle_manuf_name=row.get("bundle_manuf_name"),
                patent_count=int(row.get("patent_count") or 0),
                active_patent_count=int(row.get("active_patent_count") or 0),
                latest_patent_end_date=row.get("latest_patent_end_date"),
                reval_count=int(row.get("reval_count") or 0),
                safety_letter_count=int(row.get("safety_letter_count") or 0),
                supply_shortage_count=int(row.get("supply_shortage_count") or 0),
                has_recent_supply_shortage=bool(row.get("has_recent_supply_shortage")),
                is_supply_report_target=bool(row.get("is_supply_report_target")),
                admin_disposition_count=int(row.get("admin_disposition_count") or 0),
                has_active_admin_disposition=bool(
                    row.get("has_active_admin_disposition")
                ),
                has_additive_data=int(row.get("additive_count") or 0) > 0,
                caution_additive_labels=codes_to_labels(
                    list(row.get("caution_additive_codes") or [])
                ),
                dispense_signal=evaluate_dispense_signal(
                    item_name=row.get("item_name"),
                    route=row.get("route"),
                    form_name=row.get("form_name"),
                    appearance=row.get("appearance"),
                    line_front=(disp_masters.get(seq) or {}).get("line_front"),
                    line_back=(disp_masters.get(seq) or {}).get("line_back"),
                    has_dur_split=bool(
                        (disp_masters.get(seq) or {}).get("has_dur_split")
                    ),
                    dur_split_rows=disp_splits.get(seq),
                ),
                special_flags=_extract_special_flags(row),
                safety_brief=_extract_safety_brief(row),
            )
        )

    model = DrugCompareResponse(items=items, missing_item_seqs=missing)
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_detail)
    return model, False


def get_drug_detail(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
) -> tuple[DrugDetailResponse, bool]:
    key = cache.build_key("drug:detail", item_seq)
    cached_payload = cache.get_json(key)
    if cached_payload == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached_payload is not None:
        return DrugDetailResponse.model_validate(cached_payload), True

    row = drug_repo.get_drug_detail(conn, item_seq)
    if row is None:
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)
    disp_masters, disp_splits = drug_repo.fetch_dispense_inputs(conn, [item_seq])
    dm = disp_masters.get(item_seq) or {}

    model = DrugDetailResponse(
        item_seq=str(row["item_seq"]),
        item_name=str(row["item_name"]),
        item_eng_name=row.get("item_eng_name"),
        entp_name=row.get("entp_name"),
        entp_eng_name=row.get("entp_eng_name"),
        entp_no=row.get("entp_no"),
        biz_reg_no=row.get("biz_reg_no"),
        permit_no=row.get("permit_no"),
        consign_manufacturer=row.get("consign_manufacturer"),
        etc_otc_name=row.get("etc_otc_name"),
        permit_kind_name=row.get("permit_kind_name"),
        product_category=row.get("product_category"),
        industry_type=row.get("industry_type"),
        cancel_status=row.get("cancel_status"),
        is_active_permit=bool(row.get("is_active_permit")),
        permit_date=row.get("permit_date"),
        cancel_date=row.get("cancel_date"),
        change_date=row.get("change_date"),
        appearance=row.get("appearance"),
        efficacy_summary=_summarize_efficacy(row.get("efficacy_raw")),
        efficacy_source=row.get("efficacy_source"),
        total_content=row.get("total_content"),
        package_unit=row.get("package_unit"),
        storage_method=row.get("storage_method"),
        validity_period=row.get("validity_period"),
        change_history=row.get("change_history"),
        main_ingr_kor=row.get("main_ingr_kor"),
        main_ingr_eng=row.get("main_ingr_eng"),
        hira_ingr_summary=row.get("hira_ingr_summary"),
        ingr_code=row.get("ingr_code"),
        ingr_base_code=row.get("ingr_base_code"),
        edi_code=row.get("edi_code"),
        pay_type=row.get("pay_type"),
        pay_type_label=_pay_type_label(row.get("pay_type")),
        max_price=row.get("max_price"),
        price_apply_date=row.get("price_apply_date"),
        hira_spec=row.get("hira_spec"),
        hira_unit=row.get("hira_unit"),
        sell_expect_date=row.get("sell_expect_date"),
        opt_compound_type=row.get("opt_compound_type"),
        kfdc_class_no=row.get("kfdc_class_no"),
        meft_div_no=row.get("meft_div_no"),
        class_name=row.get("class_name"),
        route=row.get("route"),
        form_name=row.get("form_name"),
        atc_code=row.get("atc_code"),
        atc_lvl4=row.get("atc_lvl4"),
        atc_name=row.get("atc_name"),
        item_image=row.get("item_image"),
        big_image_url=row.get("big_image_url"),
        has_pill_ident=bool(row.get("has_pill_ident")),
        has_easy_guide=bool(row.get("has_easy_guide")),
        has_pn_doc=bool(row.get("has_pn_doc")),
        ee_doc_url=normalize_mfds_doc_url(row.get("ee_doc_url")),
        ud_doc_url=normalize_mfds_doc_url(row.get("ud_doc_url")),
        nb_doc_url=normalize_mfds_doc_url(row.get("nb_doc_url")),
        insert_file_url=normalize_mfds_doc_url(row.get("insert_file_url")),
        dispense_signal=evaluate_dispense_signal(
            item_name=row.get("item_name"),
            route=row.get("route"),
            form_name=row.get("form_name"),
            appearance=row.get("appearance"),
            line_front=dm.get("line_front"),
            line_back=dm.get("line_back"),
            has_dur_split=bool(dm.get("has_dur_split")),
            dur_split_rows=disp_splits.get(item_seq),
        ),
        special_flags=_extract_special_flags(row),
        safety_brief=_extract_safety_brief(row),
        tab_counts=DrugTabCounts(
            edi_count=int(row.get("edi_count") or 0),
            barcode_count=int(row.get("barcode_count") or 0),
            main_ingr_count=int(row.get("main_ingr_count") or 0),
            parsed_main_ingr_count=int(row.get("parsed_main_ingr_count") or 0),
            additive_count=int(row.get("additive_count") or 0),
            dur_rule_count=int(row.get("dur_rule_count") or 0),
            dur_combo_count=int(row.get("dur_combo_count") or 0),
            disease_link_count=int(row.get("disease_link_count") or 0),
            recall_count=int(row.get("recall_count") or 0),
            monograph_count=int(row.get("monograph_count") or 0),
            bundle_count=int(row.get("bundle_count") or 0),
            patent_count=int(row.get("patent_count") or 0),
            reval_count=int(row.get("reval_count") or 0),
            safety_letter_count=int(row.get("safety_letter_count") or 0),
            supply_shortage_count=int(row.get("supply_shortage_count") or 0),
            admin_disposition_count=int(row.get("admin_disposition_count") or 0),
        ),
    )
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_detail)
    return model, False


def get_drug_ident(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
) -> tuple[DrugIdentResponse | None, bool]:
    key = cache.build_key("drug:ident", item_seq)
    cached_payload = cache.get_json(key)
    if cached_payload == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached_payload is not None:
        raw = cached_payload.get("item")
        return (DrugIdentResponse.model_validate(raw) if raw else None), True

    row = drug_repo.get_drug_ident(conn, item_seq)
    if row is None:
        if not drug_repo.drug_exists(conn, item_seq):
            cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
            raise DrugNotFoundError(item_seq)
        cache.set_json(key, {"item": None}, ttl=settings.ttl_detail)
        return None, False

    model = DrugIdentResponse.model_validate(row)
    cache.set_json(
        key, {"item": model.model_dump(mode="json")}, ttl=settings.ttl_detail
    )
    return model, False


def get_drug_easy_guide(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
) -> tuple[DrugEasyGuideResponse | None, bool]:
    key = cache.build_key("drug:easy_guide", item_seq)
    cached_payload = cache.get_json(key)
    if cached_payload == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached_payload is not None:
        raw = cached_payload.get("item")
        return (DrugEasyGuideResponse.model_validate(raw) if raw else None), True

    row = drug_repo.get_drug_easy_guide(conn, item_seq)
    if row is None:
        if not drug_repo.drug_exists(conn, item_seq):
            cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
            raise DrugNotFoundError(item_seq)
        cache.set_json(key, {"item": None}, ttl=settings.ttl_detail)
        return None, False

    for fld in (
        "efficacy_text",
        "usage_text",
        "warning_text",
        "precaution_text",
        "interaction_text",
        "side_effect_text",
        "storage_text",
    ):
        row[fld] = clean_easy_guide_text(row.get(fld))
    model = DrugEasyGuideResponse.model_validate(row)
    cache.set_json(
        key, {"item": model.model_dump(mode="json")}, ttl=settings.ttl_detail
    )
    return model, False


def get_drug_ingredients(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
) -> tuple[DrugIngredientsResponse, bool]:
    key = cache.build_key("drug:ingredients", item_seq)
    cached_payload = cache.get_json(key)
    if cached_payload == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached_payload is not None:
        return DrugIngredientsResponse.model_validate(cached_payload), True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    raw = drug_repo.get_drug_ingredients(conn, item_seq)
    parsed_main: list[ParsedIngredientItem] = []
    additives: list[ParsedIngredientItem] = []
    additive_names: list[str] = []

    for r in raw["parsed"]:
        role = str(r.get("role") or "")
        ingr_name = r.get("ingr_name")
        c_codes = detect_additive_caution_codes(ingr_name) if role == "ADDITIVE" else []
        item_obj = ParsedIngredientItem(
            role=role,
            raw_code=r.get("raw_code"),
            ingr_name=ingr_name,
            display_order=r.get("display_order"),
            caution_codes=c_codes,
        )
        if role == "MAIN":
            parsed_main.append(item_obj)
        elif role == "ADDITIVE":
            additives.append(item_obj)
            if ingr_name:
                additive_names.append(str(ingr_name))

    caution_alerts = [
        CautionAdditiveAlert.model_validate(a)
        for a in summarize_caution_additives(additive_names)
    ]

    model = DrugIngredientsResponse(
        item_seq=item_seq,
        main_ingrs=[MainIngrItem.model_validate(r) for r in raw["main_ingrs"]],
        parsed_main_ingrs=parsed_main,
        additives=additives,
        has_additive_data=len(additives) > 0,
        caution_additives=caution_alerts,
        materials=[MaterialItem.model_validate(r) for r in raw["materials"]],
    )
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_detail)
    return model, False


def _format_pack_summary(pkg: dict[str, Any] | None) -> str | None:
    if not pkg:
        return None
    qty = pkg.get("pack_total_qty")
    unit = (pkg.get("hira_unit") or "").strip()
    pform = (pkg.get("pack_form") or "").strip()
    parts: list[str] = []
    if isinstance(qty, int) and qty > 0:
        parts.append(f"{qty:,}{unit or '단위'}")
    if pform:
        parts.append(pform)
    return " ".join(parts) if parts else None


def resolve_drug_codes(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    raw_text: str | None,
    codes: list[str] | None,
) -> tuple[DrugResolveCodesResponse, bool]:
    """다중 보험코드(EDI)·표준바코드(KD)·GS1-128·품목기준코드·구 보험코드를 일괄 해석."""
    tokens = parse_code_tokens(raw_text, codes)
    if not tokens:
        raise InvalidParameterError("조회할 보험코드 또는 바코드를 입력해 주세요.")
    if len(tokens) > 50:
        raise InvalidParameterError(
            "한 번에 최대 50개 코드까지 일괄 스캔·붙여넣기 할 수 있습니다."
        )

    key = cache.build_key("drug:resolve_codes", {"tokens": tokens})
    cached_payload = cache.get_json(key)
    if cached_payload is not None:
        return DrugResolveCodesResponse.model_validate(cached_payload), True

    token_plans: list[tuple[str, str, list[str], bool]] = []
    all_cands: list[str] = []
    for tok in tokens:
        norm, cands, is_barcode_like = expand_code_candidates(tok)
        token_plans.append((tok, norm, cands, is_barcode_like))
        for c in cands:
            if c and c not in all_cands:
                all_cands.append(c)

    batch = drug_repo.resolve_codes_batch_raw(conn, candidates=all_cands)
    pkg_by_barcode: dict[str, dict[str, Any]] = batch["pkg_by_barcode"]
    pkg_by_edi: dict[str, list[dict[str, Any]]] = batch["pkg_by_edi"]
    master_by_edi: dict[str, str] = batch["master_by_edi"]
    master_by_seq: dict[str, str] = batch["master_by_seq"]
    legacy_to_edi: dict[str, str] = batch["legacy_to_edi"]
    drugs_by_seq: dict[str, dict[str, Any]] = batch["drugs_by_seq"]

    _, split_map = drug_repo.fetch_dispense_inputs(conn, list(drugs_by_seq.keys()))

    def _pick_best_seq_from_pkgs(pkgs: list[dict[str, Any]]) -> str | None:
        best_seq: str | None = None
        best_key: tuple[int, float, str] = (-1, -1.0, "")
        for p in pkgs:
            seq = str(p["item_seq"])
            d = drugs_by_seq.get(seq)
            if not d:
                continue
            cand_key = (
                1 if d.get("is_active_permit") else 0,
                float(d.get("rank_score") or 0.0),
                seq,
            )
            if cand_key > best_key:
                best_key = cand_key
                best_seq = seq
        return best_seq

    resolved_items: list[ResolvedCodeDrugItem] = []
    unresolved_tokens: list[str] = []
    seen_seqs: set[str] = set()
    duplicate_skipped = 0

    for raw_tok, norm_code, cands, _is_barcode in token_plans:
        matched_seq: str | None = None
        matched_by: str | None = None
        matched_code = norm_code
        legacy_from: str | None = None
        pack_summary: str | None = None

        # 1순위: 13자리 표준바코드 (GS1 추출 후보 포함)
        for c in cands:
            pkg = pkg_by_barcode.get(c)
            if pkg and str(pkg["item_seq"]) in drugs_by_seq:
                matched_seq = str(pkg["item_seq"])
                matched_by = "barcode"
                matched_code = c
                pack_summary = _format_pack_summary(pkg)
                break

        # 2순위: 현행 보험코드 (EDI)
        if matched_seq is None:
            for c in cands:
                if c in master_by_edi and master_by_edi[c] in drugs_by_seq:
                    matched_seq = master_by_edi[c]
                    matched_by = "edi"
                    matched_code = c
                    break
                if c in pkg_by_edi:
                    best = _pick_best_seq_from_pkgs(pkg_by_edi[c])
                    if best:
                        matched_seq = best
                        matched_by = "edi"
                        matched_code = c
                        break

        # 3순위: 9자리 품목기준코드 (item_seq)
        if matched_seq is None:
            for c in cands:
                if c in master_by_seq and master_by_seq[c] in drugs_by_seq:
                    matched_seq = master_by_seq[c]
                    matched_by = "item_seq"
                    matched_code = c
                    break

        # 4순위: 구 보험코드 전환 (prev_edi_code -> 현행 EDI)
        if matched_seq is None:
            for c in cands:
                new_edi = legacy_to_edi.get(c)
                if new_edi and new_edi in master_by_edi:
                    cand_seq = master_by_edi[new_edi]
                    if cand_seq in drugs_by_seq:
                        matched_seq = cand_seq
                        matched_by = "legacy_edi"
                        matched_code = new_edi
                        legacy_from = c
                        break

        if matched_seq is None or matched_by is None:
            unresolved_tokens.append(raw_tok)
            continue

        if matched_seq in seen_seqs:
            duplicate_skipped += 1
            continue
        seen_seqs.add(matched_seq)

        d = drugs_by_seq[matched_seq]
        signal = evaluate_dispense_signal(
            item_name=d.get("item_name"),
            route=d.get("route"),
            form_name=d.get("form_name"),
            appearance=d.get("appearance"),
            line_front=d.get("line_front"),
            line_back=d.get("line_back"),
            has_dur_split=bool(d.get("has_dur_split")),
            dur_split_rows=split_map.get(matched_seq),
        )
        resolved_items.append(
            ResolvedCodeDrugItem(
                input_token=raw_tok,
                normalized_code=matched_code,
                matched_by=matched_by,  # type: ignore[arg-type]
                legacy_from_edi=legacy_from,
                matched_pack_summary=pack_summary,
                item_seq=matched_seq,
                item_name=str(d["item_name"]),
                entp_name=d.get("entp_name"),
                etc_otc_name=d.get("etc_otc_name"),
                is_active_permit=bool(d.get("is_active_permit")),
                cancel_status=d.get("cancel_status"),
                edi_code=d.get("edi_code"),
                pay_type_label=_pay_type_label(d.get("pay_type")),
                max_price=d.get("max_price"),
                item_image=d.get("item_image"),
                route=d.get("route"),
                form_name=d.get("form_name"),
                dispense_signal=signal,
            )
        )

    inactive_cnt = sum(1 for item in resolved_items if not item.is_active_permit)
    model = DrugResolveCodesResponse(
        total_input_tokens=len(tokens),
        resolved_unique_count=len(resolved_items),
        duplicate_skipped_count=duplicate_skipped,
        inactive_permit_count=inactive_cnt,
        resolved=resolved_items,
        unresolved=unresolved_tokens,
    )
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_code)
    return model, False
