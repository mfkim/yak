from __future__ import annotations

import re
from collections import Counter
from typing import Any

from sqlalchemy.engine import Connection

from yak.api.core.cache import NOT_FOUND_SENTINEL, CacheClient
from yak.api.core.config import ApiSettings
from yak.api.core.exceptions import DrugNotFoundError, InvalidParameterError
from yak.api.repositories import drug_repo, dur_repo
from yak.api.schemas.common import PaginationMeta
from yak.api.schemas.dur import (
    DrugDurComboDrugItem,
    DrugDurComboSummaryItem,
    DrugDurResponse,
    DrugDurRuleItem,
    DurCheckComboAlert,
    DurCheckDrugBrief,
    DurCheckEfficacyDupAlert,
    DurCheckIndividualAlert,
    DurCheckResponse,
    DurCheckSameIngrAlert,
    DurCheckSummary,
)
from yak.api.services.dispense_logic import evaluate_dispense_signal
from yak.utils import clean_dur_text, normalize_dur_units

_INGR_CODE_PREFIX_RE = re.compile(r"^\[[^\]]+\]\s*")
_BARE_FORM_TOKEN_RE = re.compile(
    r"^[가-힣A-Za-z0-9·\s]{1,14}(?:정|캡슐|캅셀|제|립|패취)$"
)


def _pay_label(raw: str | None) -> str:
    return raw.strip() if raw and raw.strip() else "비급여"


def _extract_ingr_from_main_ingr(main_ingr: str | None) -> str | None:
    if not main_ingr or not main_ingr.strip():
        return None
    names: list[str] = []
    for tok in re.split(r"[/,;]+", main_ingr):
        cleaned = _INGR_CODE_PREFIX_RE.sub("", tok.strip()).strip()
        if cleaned and cleaned not in names:
            names.append(cleaned)
    if not names:
        return None
    if len(names) <= 2:
        return " · ".join(names)
    return f"{names[0]} 외 {len(names) - 1}종"


def _enrich_dur_rule_fields(raw: dict[str, Any]) -> dict[str, Any]:
    """품목 DUR의 누락 성분명(분할주의 '-')과 빈 사유·단답형('분할불가', '장용정')을 표준 임상 안내문으로 보강."""
    r = dict(raw)
    dtype = str(r.get("dur_type") or "").strip()
    form_name = (str(r.get("form_name") or "")).strip() or None
    content = clean_dur_text(r.get("prohibit_content"))
    raw_mq = (str(r.get("max_qty") or "")).strip()
    r["max_qty"] = normalize_dur_units(raw_mq) if raw_mq else None

    ingr_name = (str(r.get("ingr_name") or "")).strip() or None
    if not ingr_name:
        ingr_name = _extract_ingr_from_main_ingr(r.get("main_ingr"))
    if not ingr_name and dtype == "split":
        ingr_name = form_name or "분할주의 제형"
    r["ingr_name"] = ingr_name

    if dtype == "split":
        is_bare_form = bool(content and _BARE_FORM_TOKEN_RE.match(content))
        is_short_stub = bool(content and len(content.strip()) <= 12)
        if content and "분할가능" in content:
            content = (
                "분할 복용 가능 (분쇄·저작 주의) — 분할선을 따라 분할 복용은 가능하나 "
                "으깨거나 씹어서 복용하지 않도록 주의"
            )
        elif not content or is_bare_form or is_short_stub:
            if not form_name and is_bare_form:
                r["form_name"] = content
                form_name = content
            cue = " ".join(
                x
                for x in (
                    form_name,
                    str(r.get("remark") or "").strip(),
                    content,
                )
                if x
            )
            verdict_prefix = (
                f"{content.strip()} · "
                if (content and not is_bare_form and "분할" in content)
                else ""
            )
            if "장용" in cue:
                content = (
                    f"{verdict_prefix}장용성 제제 — 분할·분쇄하거나 씹어서 복용할 경우 "
                    "장용 피막이 손상되어 약효 감소 또는 위장관 자극이 발생할 수 있으므로 원형 그대로 복용"
                )
            elif "서방" in cue:
                content = (
                    f"{verdict_prefix}서방성 제제 — 분할·분쇄하거나 씹어서 복용할 경우 "
                    "유효성분이 일시에 방출되어 과량투여 이상반응 위험이 있으므로 원형 그대로 복용"
                )
            else:
                base_label = (
                    content.strip()
                    if (content and content.strip() != (form_name or ""))
                    else (form_name or "분할주의 제제")
                )
                content = (
                    f"{base_label} — 제형 특성상 분할·분쇄하거나 씹어서 복용하는 것이 "
                    "권장되지 않으므로 원형 그대로 복용"
                )
    elif not content:
        if dtype == "efficacy_dup":
            grp = " · ".join(
                x
                for x in (
                    (str(r.get("effect_group_name") or "")).strip(),
                    (str(r.get("series_name") or "")).strip(),
                )
                if x
            )
            if grp:
                content = (
                    f"동일 효능군({grp}) 의약품과 중복 투여 시 약효 과다 또는 이상반응 위험이 "
                    "증가할 수 있으므로 병용 여부 확인 필요"
                )
            else:
                content = (
                    "동일 효능군 의약품과 중복 투여 시 이상반응 위험이 증가할 수 있으므로 "
                    "병용 여부 확인 필요"
                )
        elif dtype == "dosage":
            mq = (str(r.get("max_qty") or "")).strip()
            content = (
                f"1일 최대 투여량({mq})을 초과하여 투여하지 않도록 용량 확인 필요"
                if mq
                else "식약처 DUR 용량주의 지정 성분 — 허가사항의 1일 최대 투여량 기준 확인 필요"
            )
        elif dtype == "duration":
            mt = (str(r.get("max_dosage_term") or "")).strip()
            content = (
                f"최대 투여기간({mt})을 초과하여 장기 연속 투여하지 않도록 주의"
                if mt
                else "식약처 DUR 투여기간주의 지정 성분 — 허가사항의 최대 투여기간 기준 확인 필요"
            )
        elif dtype == "age":
            ab = (str(r.get("age_base") or "")).strip()
            content = (
                f"{ab} 환자 투여 금기 — 연령별 안전성 기준 확인 필요"
                if ab
                else "특정 연령대 투여 금기 지정 성분 — 허가사항의 연령 제한 기준 확인 필요"
            )
        elif dtype == "pregnancy":
            pg = (str(r.get("preg_grade") or "")).strip()
            if pg.startswith("1"):
                content = "임부금기 1등급 — 태아에 대한 위험성이 명확하여 원칙적으로 투여 금기"
            elif pg.startswith("2"):
                content = "임부금기 2등급 — 치료상의 유익성이 위험성을 상회하는 경우에만 신중 투여"
            else:
                content = "식약처 DUR 임부금기 지정 성분 — 임부 또는 임신 가능성이 있는 여성 투여 주의"
        elif dtype == "elderly":
            content = (
                "고령자 투여 시 생리기능 저하로 이상반응이 나타나기 쉬우므로 "
                "환자 상태를 관찰하며 신중 투여"
            )

    r["prohibit_content"] = content
    r["remark"] = clean_dur_text(r.get("remark"))
    return r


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

    rule_rows = [
        _enrich_dur_rule_fields(r)
        for r in dur_repo.get_drug_dur_details(conn, item_seq)
    ]
    combo_rows = dur_repo.get_drug_dur_combos(conn, item_seq)
    for c in combo_rows:
        c["prohibit_content"] = clean_dur_text(c.get("prohibit_content"))
        c["remark"] = clean_dur_text(c.get("remark"))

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
            target_route=r.get("target_route"),
            target_form_name=r.get("target_form_name"),
            base_ingr_code=str(r["base_ingr_code"]),
            base_ingr_kor_name=r.get("base_ingr_kor_name"),
            target_ingr_code=str(r["target_ingr_code"]),
            target_ingr_kor_name=r.get("target_ingr_kor_name"),
            target_ingr_eng_name=r.get("target_ingr_eng_name"),
            target_class=r.get("target_class"),
            prohibit_content=clean_dur_text(r.get("prohibit_content")),
            remark=clean_dur_text(r.get("remark")),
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

    missing = [seq for seq in deduped if seq not in drug_map]
    valid_seqs = [seq for seq in deduped if seq in drug_map]
    raw_rule_rows = dur_repo.get_dur_rules_for_items(conn, valid_seqs)
    raw_splits_by_seq: dict[str, list[dict[str, Any]]] = {}
    for rr in raw_rule_rows:
        if rr.get("dur_type") == "split":
            raw_splits_by_seq.setdefault(str(rr["item_seq"]), []).append(rr)

    drugs: list[DurCheckDrugBrief] = []
    for seq in valid_seqs:
        d_raw = dict(drug_map[seq])
        d_raw["dispense_signal"] = evaluate_dispense_signal(
            item_name=d_raw.get("item_name"),
            route=d_raw.get("route"),
            form_name=d_raw.get("form_name"),
            appearance=d_raw.get("appearance"),
            line_front=d_raw.get("line_front"),
            line_back=d_raw.get("line_back"),
            has_dur_split=bool(d_raw.get("has_dur_split")),
            dur_split_rows=raw_splits_by_seq.get(seq),
        )
        drugs.append(DurCheckDrugBrief.model_validate(d_raw))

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
                remark=clean_dur_text(r.get("remark")),
                notice_date=r.get("notice_date"),
            )
        )

    rule_rows = [_enrich_dur_rule_fields(raw) for raw in raw_rule_rows]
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
                    form_name=r.get("form_name"),
                    preg_grade=r.get("preg_grade"),
                    max_qty=r.get("max_qty"),
                    max_dosage_term=r.get("max_dosage_term"),
                    age_base=r.get("age_base"),
                    prohibit_content=r.get("prohibit_content"),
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
            crush_prohibit_count=sum(
                1 for d in drugs if d.dispense_signal.crush_status == "prohibit"
            ),
            split_caution_count=sum(
                1
                for d in drugs
                if d.dispense_signal.split_status in {"prohibit", "caution"}
            ),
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
