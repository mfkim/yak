from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection

_SAME_INGR_TYPES = ("SAME_INGR_EXACT", "SAME_INGR_BASE")
_SAME_EFFICACY_TYPES = ("SAME_INGR_ATC7", "SAME_EFFICACY_ATC4")

_MONO_META_COLS = (
    "display_order, raw_ingr_norm, monograph_key, unii, rxcui, canonical_name, "
    "synonyms, pharm_class_epc, pharm_class_moa, pharm_class_cs, "
    "fda_set_id, fda_effective_date, fda_product_type, fda_brand_name, "
    "fda_generic_name, fda_route, is_single_ingredient_label, section_score, "
    "boxed_warning, summary_kor, summary_model_name"
)

_MONO_CLINICAL_COLS = (
    "indications_and_usage, dosage_and_administration, contraindications, "
    "warnings_and_cautions, adverse_reactions, drug_interactions, "
    "use_in_specific_populations, pregnancy, pediatric_use, geriatric_use, "
    "overdosage, clinical_pharmacology, mechanism_of_action, pharmacodynamics, "
    "pharmacokinetics, description, nonclinical_toxicology, clinical_studies, "
    "recent_major_changes"
)


def _escape_like(raw: str) -> str:
    return raw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def get_drug_sections(
    conn: Connection,
    *,
    item_seq: str,
    doc_type: str | None,
    organ_only: bool,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    count_rows = conn.execute(
        text(
            """
            SELECT doc_type, COUNT(*) AS cnt
            FROM gold.v_drug_sections
            WHERE item_seq = :seq
            GROUP BY doc_type
            """
        ),
        {"seq": item_seq},
    ).all()
    counts_by_type = {str(r[0]): int(r[1]) for r in count_rows}

    clauses = ["item_seq = :seq"]
    params: dict[str, Any] = {"seq": item_seq}
    if doc_type:
        clauses.append("doc_type = :doc_type")
        params["doc_type"] = doc_type
    if organ_only:
        clauses.append("(has_renal_info OR has_hepatic_info)")

    where_sql = "WHERE " + " AND ".join(clauses)
    sql = (
        "SELECT doc_type, section_seq, section_code, section_group, "
        "       section_title, content, content_html, "
        "       COALESCE(has_renal_info, FALSE) AS has_renal_info, "
        "       COALESCE(has_hepatic_info, FALSE) AS has_hepatic_info "
        "FROM gold.v_drug_sections "
        f"{where_sql} "
        "ORDER BY CASE doc_type "
        "           WHEN 'EE' THEN 1 WHEN 'UD' THEN 2 WHEN 'NB' THEN 3 WHEN 'PN' THEN 4 ELSE 5 "
        "         END ASC, section_seq ASC NULLS LAST"
    )
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, counts_by_type


def get_drug_organ_dosing(
    conn: Connection, item_seq: str
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    rows = [
        dict(r)
        for r in conn.execute(
            text(
                """
                SELECT doc_type, section_seq, section_code, section_title,
                       COALESCE(has_renal_info, FALSE) AS has_renal_info,
                       renal_snippet,
                       COALESCE(has_hepatic_info, FALSE) AS has_hepatic_info,
                       hepatic_snippet
                FROM gold.v_drug_organ_dosing
                WHERE item_seq = :seq
                ORDER BY doc_type ASC, section_seq ASC NULLS LAST
                """
            ),
            {"seq": item_seq},
        )
        .mappings()
        .all()
    ]

    fda_refs = [
        dict(r)
        for r in conn.execute(
            text(
                """
                SELECT monograph_key, canonical_name, use_in_specific_populations
                FROM gold.v_drug_monographs
                WHERE item_seq = :seq
                  AND use_in_specific_populations IS NOT NULL
                  AND BTRIM(use_in_specific_populations) <> ''
                ORDER BY display_order ASC NULLS LAST, monograph_key ASC
                """
            ),
            {"seq": item_seq},
        )
        .mappings()
        .all()
    ]
    return rows, fda_refs


def get_drug_packages(conn: Connection, item_seq: str) -> list[dict[str, Any]]:
    rows = (
        conn.execute(
            text(
                """
            SELECT kd_barcode, rep_kd_barcode, edi_code, std_name, drug_spec,
                   pack_total_qty, pack_form,
                   hira_pay_type, hira_max_price, hira_spec, hira_unit,
                   subst_possible_type, sell_expect_date, low_price_ess_type,
                   special_mgmt_type,
                   COALESCE(is_safety_otc, FALSE) AS is_safety_otc,
                   COALESCE(is_special_drug, FALSE) AS is_special_drug,
                   apply_start_date, apply_end_date
            FROM gold.v_drug_code_packages
            WHERE item_seq = :seq
            ORDER BY apply_start_date DESC NULLS LAST, edi_code ASC NULLS LAST, kd_barcode ASC NULLS LAST
            """
            ),
            {"seq": item_seq},
        )
        .mappings()
        .all()
    )
    return [dict(r) for r in rows]


def get_drug_price_history(
    conn: Connection, *, item_seq: str, edi_code: str | None
) -> tuple[list[dict[str, Any]], list[str]]:
    edi_codes = [
        str(r[0])
        for r in conn.execute(
            text(
                """
                SELECT DISTINCT edi_code
                FROM gold.v_drug_price_history
                WHERE item_seq = :seq AND edi_code IS NOT NULL
                ORDER BY edi_code ASC
                """
            ),
            {"seq": item_seq},
        ).all()
    ]

    clauses = ["item_seq = :seq"]
    params: dict[str, Any] = {"seq": item_seq}
    if edi_code and edi_code.strip():
        clauses.append("edi_code = :edi_code")
        params["edi_code"] = edi_code.strip()

    where_sql = "WHERE " + " AND ".join(clauses)
    sql = (
        "SELECT edi_code, apply_start_date, pay_type, max_price, spec, unit, "
        "       etc_otc, subst_possible_type, prev_edi_code, next_edi_code, "
        "       hira_item_name, sell_expect_date, low_price_ess_type, low_price_ess_add_price, "
        "       COALESCE(is_legacy_code, FALSE) AS is_legacy_code "
        "FROM gold.v_drug_price_history "
        f"{where_sql} "
        "ORDER BY apply_start_date ASC NULLS LAST, is_legacy_code DESC, edi_code ASC NULLS LAST"
    )
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, edi_codes


_SAFE_SUBST_SQL = (
    "(alt_type = 'SAME_INGR_EXACT' "
    "AND alt_pay_type = '급여' "
    "AND (NULLIF(BTRIM(COALESCE(alt_subst_possible_type, '')), '') IS NOT NULL "
    "     OR COALESCE(alt_is_bioeq, FALSE) "
    "     OR COALESCE(alt_is_comp_drug, FALSE) "
    "     OR COALESCE(alt_is_same_bundle, FALSE)) "
    "AND NOT COALESCE(alt_has_active_recall, FALSE) "
    "AND NOT COALESCE(alt_has_recent_supply_shortage, FALSE))"
)


def get_drug_twin_brief_raw(
    conn: Connection, *, source_item_seq: str
) -> dict[str, Any] | None:
    """현재 품목이 속한 위수탁 묶음(쌍둥이약) 제조소 및 안심 대체 최저가 요약."""
    rows = [
        dict(r)
        for r in conn.execute(
            text(
                """
                WITH my_clusters AS (
                    SELECT DISTINCT cluster_trust_seq
                    FROM gold.v_drug_bundles
                    WHERE member_item_seq = :seq
                ),
                src AS (
                    SELECT max_price AS source_max_price
                    FROM gold.v_drug_master
                    WHERE item_seq = :seq
                )
                SELECT b.member_item_seq,
                       b.member_item_name,
                       b.manuf_name,
                       b.member_pay_type,
                       b.member_max_price,
                       b.member_is_active_permit,
                       b.member_has_active_recall,
                       b.member_has_recent_supply_shortage,
                       src.source_max_price
                FROM gold.v_drug_bundles b
                CROSS JOIN src
                WHERE b.cluster_trust_seq IN (SELECT cluster_trust_seq FROM my_clusters)
                """
            ),
            {"seq": source_item_seq},
        )
        .mappings()
        .all()
    ]
    if not rows:
        return None

    manuf_name = next(
        (str(r["manuf_name"]).strip() for r in rows if r.get("manuf_name")), None
    )
    source_price = rows[0].get("source_max_price")

    peers_by_seq: dict[str, dict[str, Any]] = {}
    for r in rows:
        m_seq = str(r["member_item_seq"])
        if m_seq == source_item_seq or not r.get("member_is_active_permit"):
            continue
        if m_seq not in peers_by_seq:
            peers_by_seq[m_seq] = r

    if not peers_by_seq:
        return None

    safe_peers = [
        p
        for p in peers_by_seq.values()
        if p.get("member_pay_type") == "급여"
        and not bool(p.get("member_has_active_recall"))
        and not bool(p.get("member_has_recent_supply_shortage"))
    ]

    priced_candidates = [
        p
        for p in (safe_peers if safe_peers else list(peers_by_seq.values()))
        if isinstance(p.get("member_max_price"), int) and p["member_max_price"] > 0
    ]
    cheapest = (
        min(
            priced_candidates,
            key=lambda x: (
                int(x["member_max_price"]),
                str(x.get("member_item_name") or ""),
            ),
        )
        if priced_candidates
        else None
    )
    c_price = int(cheapest["member_max_price"]) if cheapest else None
    c_diff = (
        c_price - int(source_price)
        if (c_price is not None and isinstance(source_price, int) and source_price > 0)
        else None
    )

    return {
        "manuf_name": manuf_name,
        "peer_total_count": len(peers_by_seq),
        "safe_peer_count": len(safe_peers),
        "cheapest_item_seq": str(cheapest["member_item_seq"]) if cheapest else None,
        "cheapest_item_name": cheapest.get("member_item_name") if cheapest else None,
        "cheapest_max_price": c_price,
        "cheapest_price_diff": c_diff,
    }


def get_drug_alternatives(
    conn: Connection,
    *,
    source_item_seq: str,
    group: str,
    sort: str,
    q: str | None = None,
    safe_subst_only: bool = False,
    exclude_additive_codes: list[str] | None = None,
    cmo_item_seqs: list[str] | None = None,
    page: int = 1,
    size: int = 20,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """4단계 상호배타 대체약 조회 (안심 대체조제 원클릭 필터 · 주의 첨가제 제외 필터 · 쌍둥이약 우선 정렬)."""
    search_clauses = ["source_item_seq = :seq"]
    base_params: dict[str, Any] = {"seq": source_item_seq}

    if q and q.strip():
        base_params["q_like"] = f"%{_escape_like(q.strip())}%"
        search_clauses.append(
            r"(alt_item_name ILIKE :q_like ESCAPE '\' "
            r"OR alt_entp_name ILIKE :q_like ESCAPE '\' "
            r"OR alt_edi_code ILIKE :q_like ESCAPE '\')"
        )

    excl_codes = [c for c in (exclude_additive_codes or []) if c]
    additive_filter_sql = "TRUE"
    if excl_codes:
        base_params["excl_codes"] = excl_codes
        # 원문 첨가제 미기재(additive_count = 0) 품목은 무첨가로 단정할 수 없으므로 제외 필터 시 함께 제외
        additive_filter_sql = (
            "(COALESCE(alt_additive_count, 0) > 0 "
            "AND NOT (COALESCE(alt_caution_additive_codes, '{}'::TEXT[]) && CAST(:excl_codes AS TEXT[])))"
        )

    cmo_filter_sql = "TRUE"
    if cmo_item_seqs is not None:
        base_params["cmo_seqs"] = cmo_item_seqs if cmo_item_seqs else ["__NONE__"]
        cmo_filter_sql = "(alt_item_seq = ANY(:cmo_seqs))"

    sub_filter_sql = f"({additive_filter_sql} AND {cmo_filter_sql})"
    active_filter_sql = (
        f"({_SAFE_SUBST_SQL} AND {sub_filter_sql})"
        if safe_subst_only
        else sub_filter_sql
    )

    search_where = "WHERE " + " AND ".join(search_clauses)
    agg_row = (
        conn.execute(
            text(
                f"""
                SELECT COUNT(*) FILTER (WHERE alt_type = 'SAME_INGR_EXACT' AND {active_filter_sql}) AS exact_cnt,
                       COUNT(*) FILTER (WHERE alt_type = 'SAME_INGR_BASE' AND {active_filter_sql}) AS base_cnt,
                       COUNT(*) FILTER (WHERE alt_type = 'SAME_INGR_ATC7' AND {active_filter_sql}) AS atc7_cnt,
                       COUNT(*) FILTER (WHERE alt_type = 'SAME_EFFICACY_ATC4' AND {active_filter_sql}) AS atc4_cnt,
                       COUNT(*) FILTER (WHERE {_SAFE_SUBST_SQL} AND {sub_filter_sql}) AS safe_subst_cnt,
                       COUNT(*) FILTER (
                           WHERE {_SAFE_SUBST_SQL}
                             AND COALESCE(alt_is_same_bundle, FALSE)
                             AND {sub_filter_sql}
                       ) AS twin_safe_cnt,
                       COUNT(*) FILTER (
                           WHERE alt_type IN ('SAME_INGR_EXACT', 'SAME_INGR_BASE')
                             AND COALESCE(alt_additive_count, 0) = 0
                       ) AS unlisted_same_ingr_cnt
                FROM gold.v_drug_alternatives
                {search_where}
                """
            ),
            base_params,
        )
        .mappings()
        .one()
    )

    exact_cnt = int(agg_row["exact_cnt"] or 0)
    base_cnt = int(agg_row["base_cnt"] or 0)
    atc7_cnt = int(agg_row["atc7_cnt"] or 0)
    atc4_cnt = int(agg_row["atc4_cnt"] or 0)
    counts = {
        "same_ingredient": exact_cnt + base_cnt,
        "same_efficacy": atc7_cnt + atc4_cnt,
        "exact_ingr": exact_cnt,
        "base_ingr": base_cnt,
        "atc7": atc7_cnt,
        "atc4": atc4_cnt,
        "total": exact_cnt + base_cnt + atc7_cnt + atc4_cnt,
        "safe_subst_total": int(agg_row["safe_subst_cnt"] or 0),
        "twin_safe_total": int(agg_row["twin_safe_cnt"] or 0),
        "unlisted_additive_excluded": (
            int(agg_row["unlisted_same_ingr_cnt"] or 0) if excl_codes else 0
        ),
    }

    target_total = (
        counts["same_ingredient"]
        if group == "same_ingredient"
        else counts["same_efficacy"]
        if group == "same_efficacy"
        else counts["total"]
    )
    if target_total == 0:
        return [], counts

    clauses = list(search_clauses)
    if safe_subst_only:
        clauses.append(_SAFE_SUBST_SQL)
    if excl_codes:
        clauses.append(additive_filter_sql)
    if cmo_item_seqs is not None:
        clauses.append(cmo_filter_sql)

    params: dict[str, Any] = {
        **base_params,
        "limit": size,
        "offset": (page - 1) * size,
    }
    if group == "same_ingredient":
        clauses.append("alt_type = ANY(:alt_types)")
        params["alt_types"] = list(_SAME_INGR_TYPES)
    elif group == "same_efficacy":
        clauses.append("alt_type = ANY(:alt_types)")
        params["alt_types"] = list(_SAME_EFFICACY_TYPES)

    tier_expr = (
        "CASE alt_type "
        "  WHEN 'SAME_INGR_EXACT' THEN 1 "
        "  WHEN 'SAME_INGR_BASE' THEN 2 "
        "  WHEN 'SAME_INGR_ATC7' THEN 3 "
        "  WHEN 'SAME_EFFICACY_ATC4' THEN 4 "
        "  ELSE 5 "
        "END"
    )
    if sort == "price_asc":
        order_by = (
            "COALESCE(alt_has_active_recall, FALSE) ASC, "
            "alt_max_price ASC NULLS LAST, "
            "COALESCE(alt_is_same_bundle, FALSE) DESC, "
            "alt_is_bioeq DESC, alt_item_name ASC"
        )
    elif sort == "price_desc":
        order_by = "alt_max_price DESC NULLS LAST, alt_item_name ASC"
    elif sort == "bioeq_first":
        order_by = (
            f"COALESCE(alt_is_same_bundle, FALSE) DESC, alt_is_comp_drug DESC, "
            f"alt_is_bioeq DESC, {tier_expr} ASC, "
            "alt_max_price ASC NULLS LAST, alt_item_name ASC"
        )
    elif sort == "name_asc":
        order_by = "alt_item_name ASC, alt_item_seq ASC"
    else:
        order_by = (
            f"{tier_expr} ASC, "
            "COALESCE(alt_has_active_recall, FALSE) ASC, "
            "COALESCE(alt_has_recent_supply_shortage, FALSE) ASC, "
            "COALESCE(alt_is_same_bundle, FALSE) DESC, "
            "alt_is_comp_drug DESC, alt_is_bioeq DESC, "
            "alt_rank_score DESC, alt_max_price ASC NULLS LAST, alt_item_name ASC"
        )

    where_sql = "WHERE " + " AND ".join(clauses)
    sql = (
        "SELECT alt_type, match_key, alt_item_seq, alt_item_name, alt_entp_name, "
        "       alt_etc_otc_name, alt_edi_code, alt_pay_type, alt_max_price, "
        "       alt_ingr_code, alt_atc_code, alt_item_image, "
        "       COALESCE(alt_is_bioeq, FALSE) AS alt_is_bioeq, "
        "       COALESCE(alt_is_comp_drug, FALSE) AS alt_is_comp_drug, "
        "       COALESCE(alt_is_same_bundle, FALSE) AS alt_is_same_bundle, "
        "       alt_subst_possible_type, "
        "       COALESCE(alt_has_active_recall, FALSE) AS alt_has_active_recall, "
        "       COALESCE(alt_has_recent_supply_shortage, FALSE) AS alt_has_recent_supply_shortage, "
        "       alt_latest_supply_shortage_date, "
        "       COALESCE(alt_additive_count, 0) AS alt_additive_count, "
        "       COALESCE(alt_caution_additive_codes, '{}'::TEXT[]) AS alt_caution_additive_codes, "
        f"      {_SAFE_SUBST_SQL} AS alt_is_safe_subst, "
        "       source_max_price, price_diff, alt_hira_ingr_summary "
        "FROM gold.v_drug_alternatives "
        f"{where_sql} "
        f"ORDER BY {order_by} "
        "LIMIT :limit OFFSET :offset"
    )
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, counts


def _enrich_disease_flags(row: dict[str, Any]) -> dict[str, Any]:
    c_flag = str(row.get("complete_flag") or "").strip().upper()
    m_flag = str(row.get("main_disease_flag") or "").strip().upper()
    row["is_complete_code"] = c_flag != "N"
    row["is_main_disease"] = m_flag != "N"
    row["subcode_count"] = int(row.get("subcode_count") or 0)
    row["is_subcode"] = bool(row.get("is_subcode", False))
    return row


def get_drug_diseases(
    conn: Connection,
    *,
    item_seq: str,
    q: str | None,
    parent_code: str | None = None,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], int, int]:
    """품목별 대표 상병코드 + 하위 세부코드 계층 펼침/통합 재검색 (코드 계층순 정렬)."""
    rep_rows = [
        dict(r)
        for r in conn.execute(
            text(
                """
                SELECT disease_code, disease_cat3, disease_kor_name, disease_eng_name,
                       matched_term, match_source, match_score, complete_flag,
                       main_disease_flag, infect_type
                FROM gold.v_drug_diseases
                WHERE item_seq = :seq
                ORDER BY disease_code ASC
                """
            ),
            {"seq": item_seq},
        )
        .mappings()
        .all()
    ]
    if not rep_rows:
        return [], 0, 0

    rep_by_code = {str(r["disease_code"]): r for r in rep_rows}
    rep_codes = [c for c in rep_by_code if len(c) >= 3]
    rep_cat3s = sorted({c[:3] for c in rep_codes})

    # 1) 특정 대표 상병의 하위 세부코드 인라인 펼침 조회 (parent_code 지정 시)
    if parent_code and parent_code.strip():
        p_clean = parent_code.strip().upper()
        matched_anc = next(
            (
                rc
                for rc in sorted(rep_codes, key=len, reverse=True)
                if p_clean.startswith(rc)
            ),
            None,
        )
        if matched_anc is None or len(p_clean) < 3:
            return [], 0, 0

        anc_term = rep_by_code[matched_anc].get("matched_term")
        sub_params: dict[str, Any] = {
            "cat3": p_clean[:3],
            "p_exact": p_clean,
            "p_like": f"{_escape_like(p_clean)}%",
        }
        total = int(
            conn.execute(
                text(
                    """
                    SELECT COUNT(*)
                    FROM gold.v_disease_master dm
                    WHERE dm.disease_cat3 = :cat3
                      AND dm.disease_code <> :p_exact
                      AND dm.disease_code LIKE :p_like ESCAPE '\'
                    """
                ),
                sub_params,
            ).scalar_one()
        )
        if total == 0:
            return [], 0, 0

        sub_params["limit"] = size
        sub_params["offset"] = (page - 1) * size
        sub_rows = [
            _enrich_disease_flags(
                {
                    **dict(r),
                    "matched_term": anc_term,
                    "match_source": "SUBCODE",
                    "match_score": None,
                    "subcode_count": 0,
                    "parent_code": p_clean,
                    "is_subcode": True,
                }
            )
            for r in conn.execute(
                text(
                    """
                    SELECT dm.disease_code, dm.disease_cat3, dm.disease_kor_name, dm.disease_eng_name,
                           dm.complete_flag, dm.main_disease_flag, dm.infect_type
                    FROM gold.v_disease_master dm
                    WHERE dm.disease_cat3 = :cat3
                      AND dm.disease_code <> :p_exact
                      AND dm.disease_code LIKE :p_like ESCAPE '\'
                    ORDER BY dm.disease_code ASC
                    LIMIT :limit OFFSET :offset
                    """
                ),
                sub_params,
            )
            .mappings()
            .all()
        ]
        return sub_rows, total, total

    # 같은 cat3 내 모든 활성 KCD 코드를 1회 조회하여 대표코드별 하위 세부코드 수 및 전체 포괄 건수 산출
    cat_codes = (
        [
            str(r[0])
            for r in conn.execute(
                text(
                    "SELECT disease_code FROM gold.v_disease_master "
                    "WHERE disease_cat3 = ANY(:cat3s)"
                ),
                {"cat3s": rep_cat3s},
            ).all()
        ]
        if rep_cat3s
        else []
    )
    sub_cnt_map: dict[str, int] = {rc: 0 for rc in rep_codes}
    covered_codes: set[str] = set(rep_by_code.keys())
    for cc in cat_codes:
        for rc in rep_codes:
            if cc.startswith(rc):
                covered_codes.add(cc)
                if cc != rc:
                    sub_cnt_map[rc] += 1
    total_with_subcodes = len(covered_codes)

    # 2) 기본 목록 (q 미입력): 노이즈 없는 대표 상병코드만 상병코드 오름차순(ASC) 반환
    if not q or not q.strip():
        total = len(rep_rows)
        sliced = rep_rows[(page - 1) * size : page * size]
        out = [
            _enrich_disease_flags(
                {
                    **r,
                    "subcode_count": sub_cnt_map.get(str(r["disease_code"]), 0),
                    "parent_code": None,
                    "is_subcode": False,
                }
            )
            for r in sliced
        ]
        return out, total, total_with_subcodes

    # 3) 결과 내 재검색 (q 입력): 대표 상병 + 하위 세부코드(동의어 포함) 통합 검색
    esc = _escape_like(q.strip())
    search_sql = """
        WITH rep AS (
            SELECT disease_code, disease_cat3, disease_kor_name, disease_eng_name,
                   matched_term, match_source, match_score, complete_flag,
                   main_disease_flag, infect_type
            FROM gold.v_drug_diseases
            WHERE item_seq = :seq
        ),
        expanded AS (
            SELECT r.disease_code, r.disease_cat3, r.disease_kor_name, r.disease_eng_name,
                   r.matched_term, r.match_source, r.match_score, r.complete_flag,
                   r.main_disease_flag, r.infect_type,
                   NULL::VARCHAR(20) AS parent_code,
                   FALSE AS is_subcode
            FROM rep r
            WHERE r.disease_code ILIKE :q_prefix ESCAPE '\'
               OR r.disease_kor_name ILIKE :q_like ESCAPE '\'
               OR r.disease_eng_name ILIKE :q_like ESCAPE '\'
               OR r.matched_term ILIKE :q_like ESCAPE '\'
            UNION ALL
            SELECT dm.disease_code, dm.disease_cat3, dm.disease_kor_name, dm.disease_eng_name,
                   r.matched_term, 'SUBCODE'::VARCHAR(10) AS match_source, NULL::SMALLINT AS match_score,
                   dm.complete_flag, dm.main_disease_flag, dm.infect_type,
                   r.disease_code AS parent_code,
                   TRUE AS is_subcode
            FROM rep r
            JOIN gold.v_disease_master dm
              ON dm.disease_cat3 = r.disease_cat3
             AND LENGTH(r.disease_code) >= 3
             AND dm.disease_code <> r.disease_code
             AND dm.disease_code LIKE r.disease_code || '%'
            WHERE dm.disease_code ILIKE :q_prefix ESCAPE '\'
               OR dm.disease_kor_name ILIKE :q_like ESCAPE '\'
               OR dm.disease_eng_name ILIKE :q_like ESCAPE '\'
               OR dm.synonyms_kor ILIKE :q_like ESCAPE '\'
               OR r.matched_term ILIKE :q_like ESCAPE '\'
        ),
        dedup AS (
            SELECT DISTINCT ON (disease_code)
                   disease_code, disease_cat3, disease_kor_name, disease_eng_name,
                   matched_term, match_source, match_score, complete_flag,
                   main_disease_flag, infect_type, parent_code, is_subcode
            FROM expanded
            ORDER BY disease_code ASC, is_subcode ASC, LENGTH(COALESCE(parent_code, '')) DESC
        )
    """
    q_params: dict[str, Any] = {
        "seq": item_seq,
        "q_prefix": f"{esc}%",
        "q_like": f"%{esc}%",
        "limit": size,
        "offset": (page - 1) * size,
    }
    total = int(
        conn.execute(
            text(search_sql + "SELECT COUNT(*) FROM dedup"), q_params
        ).scalar_one()
    )
    if total == 0:
        return [], 0, total_with_subcodes

    rows = [
        _enrich_disease_flags(
            {
                **dict(r),
                "subcode_count": (
                    0 if r["is_subcode"] else sub_cnt_map.get(str(r["disease_code"]), 0)
                ),
            }
        )
        for r in conn.execute(
            text(
                search_sql
                + "SELECT * FROM dedup ORDER BY is_subcode ASC, disease_code ASC LIMIT :limit OFFSET :offset"
            ),
            q_params,
        )
        .mappings()
        .all()
    ]
    return rows, total, total_with_subcodes


def get_drug_monographs(
    conn: Connection, *, item_seq: str, summary_only: bool
) -> list[dict[str, Any]]:
    cols = (
        _MONO_META_COLS if summary_only else f"{_MONO_META_COLS}, {_MONO_CLINICAL_COLS}"
    )
    sql = (
        f"SELECT {cols} "
        "FROM gold.v_drug_monographs "
        "WHERE item_seq = :seq "
        "ORDER BY display_order ASC NULLS LAST, monograph_key ASC"
    )
    rows = conn.execute(text(sql), {"seq": item_seq}).mappings().all()
    return [dict(r) for r in rows]


def get_drug_bundles(conn: Connection, item_seq: str) -> list[dict[str, Any]]:
    cluster_seqs = [
        str(r[0])
        for r in conn.execute(
            text(
                "SELECT DISTINCT cluster_trust_seq "
                "FROM gold.v_drug_bundles "
                "WHERE member_item_seq = :seq"
            ),
            {"seq": item_seq},
        ).all()
    ]
    if not cluster_seqs:
        return []
    rows = (
        conn.execute(
            text(
                "SELECT cluster_trust_seq, member_item_seq, member_role, manuf_name, "
                "       trust_main_ingr, member_item_name, member_entp_name, "
                "       member_etc_otc_name, member_edi_code, member_pay_type, "
                "       member_max_price, member_permit_date, member_cancel_status, "
                "       member_is_active_permit, member_is_bioeq, member_is_comp_drug, "
                "       member_item_image, member_subst_possible_type, "
                "       COALESCE(member_has_active_recall, FALSE) AS member_has_active_recall, "
                "       COALESCE(member_has_recent_supply_shortage, FALSE) AS member_has_recent_supply_shortage "
                "FROM gold.v_drug_bundles "
                "WHERE cluster_trust_seq = ANY(:clusters) "
                "ORDER BY (member_role = 'TRUST') DESC, "
                "         member_is_active_permit DESC, "
                "         member_max_price ASC NULLS LAST, "
                "         member_item_name ASC"
            ),
            {"clusters": cluster_seqs},
        )
        .mappings()
        .all()
    )
    return [dict(r) for r in rows]


def get_drug_patents(conn: Connection, item_seq: str) -> list[dict[str, Any]]:
    rows = (
        conn.execute(
            text(
                "SELECT record_key, patent_no, page_category, patent_type, "
                "       invention_title, patentee, patent_status, patent_reg_date, "
                "       patent_end_date, pms_end_date, is_active_patent "
                "FROM gold.v_drug_patents "
                "WHERE item_seq = :seq "
                "ORDER BY is_active_patent DESC, patent_end_date DESC NULLS LAST, "
                "         patent_reg_date DESC NULLS LAST, patent_no ASC NULLS LAST"
            ),
            {"seq": item_seq},
        )
        .mappings()
        .all()
    )
    return [dict(r) for r in rows]


def get_drug_revaluations(conn: Connection, item_seq: str) -> list[dict[str, Any]]:
    rows = (
        conn.execute(
            text(
                "SELECT reval_key, reeval_year, reeval_type, result_date, "
                "       class_name, item_name, entp_name, permit_date "
                "FROM gold.v_drug_revaluations "
                "WHERE item_seq = :seq "
                "ORDER BY result_date DESC NULLS LAST, reeval_year DESC NULLS LAST"
            ),
            {"seq": item_seq},
        )
        .mappings()
        .all()
    )
    return [dict(r) for r in rows]


def get_drug_safety_letters(conn: Connection, item_seq: str) -> list[dict[str, Any]]:
    rows = (
        conn.execute(
            text(
                "SELECT letter_no, matched_term, match_type, title, notice_no, "
                "       div_name, notice_date, summary, content, action_detail, "
                "       dept_name, attach_file_url "
                "FROM gold.v_drug_safety_letters "
                "WHERE item_seq = :seq "
                "ORDER BY (match_type = 'ITEM_NAME') DESC, "
                "         notice_date DESC NULLS LAST, letter_no DESC"
            ),
            {"seq": item_seq},
        )
        .mappings()
        .all()
    )
    return [dict(r) for r in rows]
