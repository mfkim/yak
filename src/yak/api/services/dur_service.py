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
from yak.utils import clean_dur_text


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

    for r in rule_rows:
        r["prohibit_content"] = clean_dur_text(r.get("prohibit_content"))
    for c in combo_rows:
        c["prohibit_content"] = clean_dur_text(c.get("prohibit_content"))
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
            prohibit_content=clean_dur_text(r.get("prohibit_content")),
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


from yak.api.core.exceptions import InvalidParameterError
from yak.api.schemas.dur import (
    DurCheckComboAlert,
    DurCheckDrugBrief,
    DurCheckEfficacyDupAlert,
    DurCheckIndividualAlert,
    DurCheckResponse,
    DurCheckSameIngrAlert,
    DurCheckSummary,
)


def check_multi_drug_dur(
    conn: Connection,
    *,
    cache: CacheClient,
    settings: ApiSettings,
    item_seqs: list[str],
) -> tuple[DurCheckResponse, bool]:
    """다제 처방(2~20개) 병용금기 · 효능군중복 · 동일성분 중복 · 개별 DUR 통합 점검."""
    deduped = list(dict.fromkeys(s.strip() for s in item_seqs if s and s.strip()))
    if len(deduped) < 2 or len(deduped) > 20:
        raise InvalidParameterError(
            "다제 DUR 점검 품목은 중복 제외 2개 이상 20개 이하로 입력해 주세요."
        )

    key = cache.build_key("dur:check", {"seqs": sorted(deduped)})
    cached = cache.get_json(key)
    if cached is not None:
        return DurCheckResponse.model_validate(cached), True

    drug_map = dur_repo.get_drugs_brief_for_dur(conn, deduped)
    if not drug_map:
        raise DrugNotFoundError(", ".join(deduped))

    drugs = [
        DurCheckDrugBrief.model_validate(drug_map[seq])
        for seq in deduped
        if seq in drug_map
    ]
    missing = [seq for seq in deduped if seq not in drug_map]
    valid_seqs = [d.item_seq for d in drugs]

    # 1) 병용금기 쌍 (A-B / B-A 중복 제거)
    combo_rows = dur_repo.get_combo_pairs_between_items(conn, valid_seqs)
    seen_pairs: set[tuple[str, str, str, str]] = set()
    combo_alerts: list[DurCheckComboAlert] = []
    for r in combo_rows:
        seq_a = str(r["source_item_seq"])
        seq_b = str(r["target_item_seq"])
        pair_key = (
            min(seq_a, seq_b),
            max(seq_a, seq_b),
            str(r["base_ingr_code"]),
            str(r["target_ingr_code"]),
        )
        rev_key = (
            min(seq_a, seq_b),
            max(seq_a, seq_b),
            str(r["target_ingr_code"]),
            str(r["base_ingr_code"]),
        )
        if pair_key in seen_pairs or rev_key in seen_pairs:
            continue
        seen_pairs.add(pair_key)
        combo_alerts.append(
            DurCheckComboAlert(
                item_seq_a=seq_a,
                item_name_a=str(drug_map[seq_a]["item_name"]),
                item_seq_b=seq_b,
                item_name_b=str(drug_map[seq_b]["item_name"]),
                base_ingr_code=str(r["base_ingr_code"]),
                base_ingr_kor_name=r.get("base_ingr_kor_name"),
                target_ingr_code=str(r["target_ingr_code"]),
                target_ingr_kor_name=r.get("target_ingr_kor_name"),
                prohibit_content=clean_dur_text(r.get("prohibit_content")),
                notice_date=r.get("notice_date"),
            )
        )

    # 2) 효능군중복 (서로 다른 2개 이상 품목이 동일 effect_group_name 보유)
    rule_rows = dur_repo.get_dur_rules_for_items(conn, valid_seqs)
    eff_groups: dict[str, dict[str, object]] = {}
    individual_alerts: list[DurCheckIndividualAlert] = []
    for r in rule_rows:
        seq = str(r["item_seq"])
        dtype = str(r["dur_type"])
        if dtype == "efficacy_dup" and r.get("effect_group_name"):
            grp = str(r["effect_group_name"])
            bucket = eff_groups.setdefault(
                grp, {"series_name": r.get("series_name"), "seqs": []}
            )
            seqs_list = bucket["seqs"]
            assert isinstance(seqs_list, list)
            if seq not in seqs_list:
                seqs_list.append(seq)
        else:
            individual_alerts.append(
                DurCheckIndividualAlert(
                    item_seq=seq,
                    item_name=str(drug_map[seq]["item_name"]),
                    dur_type=dtype,
                    type_name=r.get("type_name"),
                    ingr_name=r.get("ingr_name"),
                    preg_grade=r.get("preg_grade"),
                    max_qty=r.get("max_qty"),
                    max_dosage_term=r.get("max_dosage_term"),
                    age_base=r.get("age_base"),
                    prohibit_content=clean_dur_text(r.get("prohibit_content")),
                    remark=r.get("remark"),
                )
            )

    efficacy_dup_alerts = [
        DurCheckEfficacyDupAlert(
            effect_group_name=grp,
            series_name=str(meta["series_name"]) if meta["series_name"] else None,
            item_seqs=seqs_list,
            item_names=[str(drug_map[s]["item_name"]) for s in seqs_list],
        )
        for grp, meta in eff_groups.items()
        if isinstance((seqs_list := meta["seqs"]), list) and len(seqs_list) >= 2
    ]

    # 3) 동일 주성분(ingr_base_code) 중복
    by_base: dict[str, list[str]] = {}
    for d in drugs:
        if d.ingr_base_code:
            by_base.setdefault(d.ingr_base_code, []).append(d.item_seq)
    same_ingr_alerts = [
        DurCheckSameIngrAlert(
            ingr_base_code=base_code,
            item_seqs=seqs_list,
            item_names=[str(drug_map[s]["item_name"]) for s in seqs_list],
        )
        for base_code, seqs_list in by_base.items()
        if len(seqs_list) >= 2
    ]

    has_critical = bool(combo_alerts) or any(
        a.dur_type in {"pregnancy", "age"} for a in individual_alerts
    )
    model = DurCheckResponse(
        summary=DurCheckSummary(
            checked_count=len(drugs),
            combo_alert_count=len(combo_alerts),
            efficacy_dup_count=len(efficacy_dup_alerts),
            same_ingr_count=len(same_ingr_alerts),
            individual_alert_count=len(individual_alerts),
            has_critical_alert=has_critical,
        ),
        drugs=drugs,
        missing_item_seqs=missing,
        combo_alerts=combo_alerts,
        efficacy_dup_alerts=efficacy_dup_alerts,
        same_ingr_alerts=same_ingr_alerts,
        individual_alerts=individual_alerts,
    )
    cache.set_json(key, model.model_dump(mode="json"), ttl=settings.ttl_search)
    return model, False
