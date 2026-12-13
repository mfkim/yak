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
        "       section_title, content, "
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
        ).mappings().all()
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
        ).mappings().all()
    ]
    return rows, fda_refs


def get_drug_packages(conn: Connection, item_seq: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        text(
            """
            SELECT kd_barcode, edi_code, std_name, pack_total_qty,
                   kpis_max_price, kpis_pay_type_code,
                   hira_pay_type, hira_max_price, hira_spec, hira_unit,
                   subst_possible_type, sell_expect_date, low_price_ess_type,
                   COALESCE(is_safety_otc, FALSE) AS is_safety_otc,
                   COALESCE(is_special_drug, FALSE) AS is_special_drug,
                   apply_start_date, apply_end_date
            FROM gold.v_drug_code_packages
            WHERE item_seq = :seq
            ORDER BY apply_start_date DESC NULLS LAST, edi_code ASC NULLS LAST, kd_barcode ASC NULLS LAST
            """
        ),
        {"seq": item_seq},
    ).mappings().all()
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
        "       hira_item_name, sell_expect_date, low_price_ess_type, low_price_ess_add_price "
        "FROM gold.v_drug_price_history "
        f"{where_sql} "
        "ORDER BY apply_start_date ASC NULLS LAST, edi_code ASC NULLS LAST"
    )
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, edi_codes


def get_drug_alternatives(
    conn: Connection,
    *,
    source_item_seq: str,
    group: str,
    sort: str,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """4단계 상호배타 대체약 조회 (source_item_seq 필수 + LIMIT 가드 + 2개 탭 건수)."""
    count_rows = conn.execute(
        text(
            """
            SELECT alt_type, COUNT(*) AS cnt
            FROM gold.v_drug_alternatives
            WHERE source_item_seq = :seq
            GROUP BY alt_type
            """
        ),
        {"seq": source_item_seq},
    ).all()
    by_type = {str(r[0]): int(r[1]) for r in count_rows}
    exact_cnt = by_type.get("SAME_INGR_EXACT", 0)
    base_cnt = by_type.get("SAME_INGR_BASE", 0)
    atc7_cnt = by_type.get("SAME_INGR_ATC7", 0)
    atc4_cnt = by_type.get("SAME_EFFICACY_ATC4", 0)
    counts = {
        "same_ingredient": exact_cnt + base_cnt,
        "same_efficacy": atc7_cnt + atc4_cnt,
        "exact_ingr": exact_cnt,
        "base_ingr": base_cnt,
        "atc7": atc7_cnt,
        "atc4": atc4_cnt,
        "total": exact_cnt + base_cnt + atc7_cnt + atc4_cnt,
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

    clauses = ["source_item_seq = :seq"]
    params: dict[str, Any] = {
        "seq": source_item_seq,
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
        order_by = "alt_max_price ASC NULLS LAST, alt_is_bioeq DESC, alt_item_name ASC"
    elif sort == "price_desc":
        order_by = "alt_max_price DESC NULLS LAST, alt_item_name ASC"
    elif sort == "bioeq_first":
        order_by = (
            f"alt_is_comp_drug DESC, alt_is_bioeq DESC, {tier_expr} ASC, "
            "alt_max_price ASC NULLS LAST, alt_item_name ASC"
        )
    elif sort == "name_asc":
        order_by = "alt_item_name ASC, alt_item_seq ASC"
    elif sort == "prod_desc":
        order_by = (
            "alt_latest_prod_amount DESC NULLS LAST, "
            "alt_is_comp_drug DESC, alt_is_bioeq DESC, alt_item_name ASC"
        )
    else:
        order_by = (
            f"{tier_expr} ASC, alt_is_comp_drug DESC, alt_is_bioeq DESC, "
            "alt_prod_rank_score DESC, alt_max_price ASC NULLS LAST, alt_item_name ASC"
        )

    where_sql = "WHERE " + " AND ".join(clauses)
    sql = (
        "SELECT alt_type, match_key, alt_item_seq, alt_item_name, alt_entp_name, "
        "       alt_etc_otc_name, alt_edi_code, alt_pay_type, alt_max_price, "
        "       alt_ingr_code, alt_atc_code, alt_item_image, "
        "       COALESCE(alt_is_bioeq, FALSE) AS alt_is_bioeq, "
        "       COALESCE(alt_is_comp_drug, FALSE) AS alt_is_comp_drug, "
        "       source_max_price, price_diff, alt_hira_ingr_summary, "
        "       alt_latest_prod_year, alt_latest_prod_amount "
        "FROM gold.v_drug_alternatives "
        f"{where_sql} "
        f"ORDER BY {order_by} "
        "LIMIT :limit OFFSET :offset"
    )
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, counts


def get_drug_diseases(
    conn: Connection,
    *,
    item_seq: str,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], int]:
    """품목별 KCD-8 연관 상병코드 (결과 내 재검색 + 페이징)."""
    clauses = ["item_seq = :seq"]
    params: dict[str, Any] = {"seq": item_seq}

    if q and q.strip():
        esc = _escape_like(q.strip())
        params["q_prefix"] = f"{esc}%"
        params["q_like"] = f"%{esc}%"
        clauses.append(
            "(disease_code ILIKE :q_prefix ESCAPE '\\' "
            "OR disease_kor_name ILIKE :q_like ESCAPE '\\' "
            "OR disease_eng_name ILIKE :q_like ESCAPE '\\' "
            "OR matched_term ILIKE :q_like ESCAPE '\\')"
        )

    where_sql = "WHERE " + " AND ".join(clauses)
    total = int(
        conn.execute(
            text(f"SELECT COUNT(*) FROM gold.v_drug_diseases {where_sql}"),
            params,
        ).scalar_one()
    )
    if total == 0:
        return [], 0

    params["limit"] = size
    params["offset"] = (page - 1) * size
    sql = (
        "SELECT disease_code, disease_cat3, disease_kor_name, disease_eng_name, "
        "       matched_term, match_source, match_score, complete_flag, "
        "       main_disease_flag, infect_type "
        "FROM gold.v_drug_diseases "
        f"{where_sql} "
        "ORDER BY match_score DESC NULLS LAST, disease_code ASC "
        "LIMIT :limit OFFSET :offset"
    )
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, total


def get_drug_monographs(
    conn: Connection, *, item_seq: str, summary_only: bool
) -> list[dict[str, Any]]:
    cols = (
        _MONO_META_COLS
        if summary_only
        else f"{_MONO_META_COLS}, {_MONO_CLINICAL_COLS}"
    )
    sql = (
        f"SELECT {cols} "
        "FROM gold.v_drug_monographs "
        "WHERE item_seq = :seq "
        "ORDER BY display_order ASC NULLS LAST, monograph_key ASC"
    )
    rows = conn.execute(text(sql), {"seq": item_seq}).mappings().all()
    return [dict(r) for r in rows]


def get_drug_nedrug_docs(conn: Connection, item_seq: str) -> dict[str, Any] | None:
    row = conn.execute(
        text(
            """
            SELECT item_seq, ee_html, ud_html, nb_html,
                   COALESCE(has_html_table, FALSE) AS has_html_table,
                   unit_weight_text, pack_detail_text, eguide_video_url,
                   insert_pdf_url, source_url, last_checked_at
            FROM gold.v_drug_nedrug_docs
            WHERE item_seq = :seq
            LIMIT 1
            """
        ),
        {"seq": item_seq},
    ).mappings().one_or_none()
    return dict(row) if row is not None else None


def get_drug_production(conn: Connection, item_seq: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        text(
            """
            SELECT prod_year, prod_amount_thousand, source_channel
            FROM gold.v_drug_production
            WHERE item_seq = :seq
            ORDER BY prod_year ASC
            """
        ),
        {"seq": item_seq},
    ).mappings().all()
    return [dict(r) for r in rows]


def get_drug_change_history(
    conn: Connection,
    *,
    item_seq: str,
    doc_scope: str | None,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], dict[str, int], int]:
    scope_rows = conn.execute(
        text(
            """
            SELECT doc_scope, COUNT(*) AS cnt
            FROM gold.v_drug_change_history
            WHERE item_seq = :seq
            GROUP BY doc_scope
            """
        ),
        {"seq": item_seq},
    ).all()
    counts_by_scope = {str(r[0]): int(r[1]) for r in scope_rows}
    total = (
        counts_by_scope.get(doc_scope, 0)
        if doc_scope
        else sum(counts_by_scope.values())
    )
    if total == 0:
        return [], counts_by_scope, 0

    clauses = ["item_seq = :seq"]
    params: dict[str, Any] = {
        "seq": item_seq,
        "limit": size,
        "offset": (page - 1) * size,
    }
    if doc_scope:
        clauses.append("doc_scope = :doc_scope")
        params["doc_scope"] = doc_scope

    where_sql = "WHERE " + " AND ".join(clauses)
    sql = (
        "SELECT change_key, doc_scope, change_date, change_date_raw, "
        "       change_type, change_summary, detail_url "
        "FROM gold.v_drug_change_history "
        f"{where_sql} "
        "ORDER BY change_date DESC NULLS LAST, change_key ASC "
        "LIMIT :limit OFFSET :offset"
    )
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, counts_by_scope, total
