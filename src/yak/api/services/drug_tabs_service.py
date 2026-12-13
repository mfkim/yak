from __future__ import annotations

from typing import Any

from sqlalchemy.engine import Connection

from yak.api.core.cache import NOT_FOUND_SENTINEL, CacheClient
from yak.api.core.config import ApiSettings
from yak.api.core.exceptions import DrugNotFoundError
from yak.api.repositories import drug_repo, drug_tabs_repo
from yak.api.schemas.common import PaginationMeta
from yak.api.schemas.drug_tabs import (
    DrugAlternativeCounts,
    DrugAlternativeItem,
    DrugChangeHistoryItem,
    DrugDiseaseItem,
    DrugMonographItem,
    DrugMonographsResponse,
    DrugNedrugDocsResponse,
    DrugOrganDosingResponse,
    DrugPackageItem,
    DrugPackagesResponse,
    DrugPriceHistoryItem,
    DrugPriceHistoryResponse,
    DrugProductionItem,
    DrugProductionResponse,
    DrugSectionItem,
    DrugSectionsResponse,
    FdaSpecificPopulationRef,
    MonographAttribution,
    MonographMappingInfo,
    MonographSectionItem,
    OrganDosingItem,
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

# 프론트엔드 아코디언 표시 순서(구형 드러그인포 성분정보 구성 기반)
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
    key = cache.build_key(
        "drug:price_history",
        {"item_seq": item_seq, "edi_code": edi_code.strip() if edi_code else None},
    )
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        return DrugPriceHistoryResponse.model_validate(cached), True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    rows_asc, edi_codes = drug_tabs_repo.get_drug_price_history(
        conn, item_seq=item_seq, edi_code=edi_code
    )

    # 동일 보험코드(edi_code) 내 시간순 직전 약가 대비 증감액/증감률 계산
    prev_price_by_edi: dict[str, int] = {}
    enriched: list[DrugPriceHistoryItem] = []
    for r in rows_asc:
        code_key = str(r.get("edi_code") or "")
        cur_price = r.get("max_price")
        price_change: int | None = None
        price_change_pct: float | None = None
        if isinstance(cur_price, int) and cur_price > 0:
            prev_price = prev_price_by_edi.get(code_key)
            if prev_price is not None and prev_price > 0:
                price_change = cur_price - prev_price
                price_change_pct = round((price_change / prev_price) * 100.0, 1)
            prev_price_by_edi[code_key] = cur_price

        enriched.append(
            DrugPriceHistoryItem(
                **r,
                pay_type_label=_pay_label(r.get("pay_type")),
                price_change=price_change,
                price_change_pct=price_change_pct,
            )
        )

    # API 응답은 최신 적용일자 내림차순으로 반환
    enriched.reverse()
    model = DrugPriceHistoryResponse(
        item_seq=item_seq,
        edi_codes=edi_codes,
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
    page: int,
    size: int,
) -> tuple[list[DrugAlternativeItem], DrugAlternativeCounts, PaginationMeta, bool]:
    key = cache.build_key(
        "drug:alternatives",
        {
            "item_seq": item_seq,
            "group": group,
            "sort": sort,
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
        pagination = PaginationMeta.model_validate(cached["pagination"])
        return items, counts, pagination, True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    rows, counts_raw = drug_tabs_repo.get_drug_alternatives(
        conn,
        source_item_seq=item_seq,
        group=group,
        sort=sort,
        page=page,
        size=size,
    )
    counts = DrugAlternativeCounts.model_validate(counts_raw)
    target_total = (
        counts.same_ingredient
        if group == "same_ingredient"
        else counts.same_efficacy
        if group == "same_efficacy"
        else counts.total
    )

    items: list[DrugAlternativeItem] = []
    for r in rows:
        alt_type = str(r["alt_type"])
        tab_group = (
            "same_ingredient"
            if alt_type in {"SAME_INGR_EXACT", "SAME_INGR_BASE"}
            else "same_efficacy"
        )
        src_price = r.get("source_max_price")
        diff = r.get("price_diff")
        diff_pct: float | None = None
        save_1x: int | None = None
        save_3x: int | None = None
        if isinstance(diff, int) and isinstance(src_price, int) and src_price > 0:
            diff_pct = round((diff / src_price) * 100.0, 1)
            save_1x = max(0, -diff * 30)
            save_3x = max(0, -diff * 90)

        items.append(
            DrugAlternativeItem(
                **r,
                tab_group=tab_group,
                alt_pay_type_label=_pay_label(r.get("alt_pay_type")),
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
            "pagination": pagination.model_dump(mode="json"),
        },
        ttl=settings.ttl_detail,
    )
    return items, counts, pagination, False


def get_drug_diseases(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[DrugDiseaseItem], PaginationMeta, bool]:
    key = cache.build_key(
        "drug:diseases",
        {
            "item_seq": item_seq,
            "q": q.strip() if q else None,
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
        return items, pagination, True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    rows, total = drug_tabs_repo.get_drug_diseases(
        conn, item_seq=item_seq, q=q, page=page, size=size
    )
    items = [DrugDiseaseItem.model_validate(r) for r in rows]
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


def get_drug_nedrug_docs(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
) -> tuple[DrugNedrugDocsResponse | None, bool]:
    key = cache.build_key("drug:nedrug_docs", item_seq)
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        raw = cached.get("item")
        return (DrugNedrugDocsResponse.model_validate(raw) if raw else None), True

    row = drug_tabs_repo.get_drug_nedrug_docs(conn, item_seq)
    if row is None:
        if not drug_repo.drug_exists(conn, item_seq):
            cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
            raise DrugNotFoundError(item_seq)
        cache.set_json(key, {"item": None}, ttl=settings.ttl_detail)
        return None, False

    model = DrugNedrugDocsResponse.model_validate(row)
    cache.set_json(
        key, {"item": model.model_dump(mode="json")}, ttl=settings.ttl_detail
    )
    return model, False


def get_drug_production(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
) -> tuple[DrugProductionResponse, bool]:
    key = cache.build_key("drug:production", item_seq)
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        return DrugProductionResponse.model_validate(cached), True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    rows_asc = drug_tabs_repo.get_drug_production(conn, item_seq)
    enriched: list[DrugProductionItem] = []
    prev_amount: int | None = None
    for r in rows_asc:
        cur_amount = int(r["prod_amount_thousand"])
        yoy_pct: float | None = None
        if prev_amount is not None and prev_amount > 0:
            yoy_pct = round(((cur_amount - prev_amount) / prev_amount) * 100.0, 1)
        prev_amount = cur_amount
        enriched.append(
            DrugProductionItem(
                prod_year=int(r["prod_year"]),
                prod_amount_thousand=cur_amount,
                yoy_change_pct=yoy_pct,
                source_channel=str(r["source_channel"]),
            )
        )

    enriched.reverse()
    latest_year = enriched[0].prod_year if enriched else None
    latest_amount = enriched[0].prod_amount_thousand if enriched else None
    recent_3y = [i.prod_amount_thousand for i in enriched[:3]]
    avg_3y = round(sum(recent_3y) / len(recent_3y)) if recent_3y else None

    model = DrugProductionResponse(
        item_seq=item_seq,
        latest_prod_year=latest_year,
        latest_prod_amount=latest_amount,
        avg_3y_prod_amount=avg_3y,
        total=len(enriched),
        items=enriched,
    )
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_detail)
    return model, False


def get_drug_change_history(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seq: str,
    doc_scope: str | None,
    page: int,
    size: int,
) -> tuple[list[DrugChangeHistoryItem], dict[str, int], PaginationMeta, bool]:
    key = cache.build_key(
        "drug:change_history",
        {
            "item_seq": item_seq,
            "doc_scope": doc_scope,
            "page": page,
            "size": size,
        },
    )
    cached = cache.get_json(key)
    if cached == NOT_FOUND_SENTINEL:
        raise DrugNotFoundError(item_seq)
    if cached is not None:
        items = [DrugChangeHistoryItem.model_validate(x) for x in cached["items"]]
        counts = {str(k): int(v) for k, v in cached["counts"].items()}
        pagination = PaginationMeta.model_validate(cached["pagination"])
        return items, counts, pagination, True

    if not drug_repo.drug_exists(conn, item_seq):
        cache.set_json(key, NOT_FOUND_SENTINEL, ttl=settings.ttl_negative)
        raise DrugNotFoundError(item_seq)

    rows, counts, total = drug_tabs_repo.get_drug_change_history(
        conn, item_seq=item_seq, doc_scope=doc_scope, page=page, size=size
    )
    items = [DrugChangeHistoryItem.model_validate(r) for r in rows]
    pagination = PaginationMeta.from_total(page=page, size=size, total=total)
    cache.set_json(
        key,
        {
            "items": [i.model_dump(mode="json") for i in items],
            "counts": counts,
            "pagination": pagination.model_dump(mode="json"),
        },
        ttl=settings.ttl_detail,
    )
    return items, counts, pagination, False
