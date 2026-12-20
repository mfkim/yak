from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection


def _escape_like(raw: str) -> str:
    return raw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def fetch_radar_summary(conn: Connection) -> dict[str, Any]:
    master_row = dict(
        conn.execute(
            text(
                """
                SELECT MAX(permit_date) AS latest_permit_date,
                       MAX(cancel_date) FILTER (WHERE NOT is_active_permit) AS latest_cancel_date,
                       MAX(change_date) AS latest_change_date,
                       MAX(price_apply_date) AS latest_price_apply_date,
                       COUNT(*) FILTER (
                           WHERE permit_date >= (CURRENT_DATE - INTERVAL '30 days')::DATE
                       )::INTEGER AS recent_permits_30d,
                       COUNT(*) FILTER (
                           WHERE permit_date >= (CURRENT_DATE - INTERVAL '90 days')::DATE
                       )::INTEGER AS recent_permits_90d,
                       COUNT(*) FILTER (
                           WHERE NOT is_active_permit
                             AND cancel_date >= (CURRENT_DATE - INTERVAL '90 days')::DATE
                       )::INTEGER AS recent_cancels_90d,
                       COUNT(*) FILTER (
                           WHERE change_date >= (CURRENT_DATE - INTERVAL '30 days')::DATE
                       )::INTEGER AS recent_changes_30d,
                       COUNT(*) FILTER (
                           WHERE is_active_permit AND has_active_recall
                       )::INTEGER AS active_recall_drugs,
                       COUNT(*) FILTER (
                           WHERE is_active_permit AND has_recent_supply_shortage
                       )::INTEGER AS recent_shortage_drugs
                FROM gold.v_drug_master
                """
            )
        )
        .mappings()
        .one()
    )

    latest_p_date = master_row.get("latest_price_apply_date")
    latest_price_cnt = 0
    if latest_p_date is not None:
        latest_price_cnt = int(
            conn.execute(
                text(
                    """
                    SELECT COUNT(*)
                    FROM gold.v_drug_master
                    WHERE is_active_permit AND price_apply_date = :dt
                    """
                ),
                {"dt": latest_p_date},
            ).scalar_one()
        )

    expiring_36m = int(
        conn.execute(
            text(
                """
                WITH pat AS (
                    SELECT item_seq,
                           MIN(patent_end_date) AS min_pat_end
                    FROM gold.v_drug_patents
                    WHERE is_active_patent AND patent_end_date >= CURRENT_DATE
                    GROUP BY item_seq
                )
                SELECT COUNT(*)
                FROM gold.v_drug_detail d
                LEFT JOIN pat p ON p.item_seq = d.item_seq
                WHERE d.is_active_permit
                  AND LEAST(
                      CASE WHEN d.data_protect_end_date >= CURRENT_DATE THEN d.data_protect_end_date END,
                      p.min_pat_end
                  ) <= (CURRENT_DATE + INTERVAL '36 months')::DATE
                """
            )
        ).scalar_one()
    )

    return {
        **master_row,
        "latest_price_notice_count": latest_price_cnt,
        "expiring_exclusivity_36m": expiring_36m,
    }


def fetch_radar_permits(
    conn: Connection,
    *,
    kind: str,
    days: int,
    etc_otc: str | None,
    only_new_or_comp: bool,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], int]:
    params: dict[str, Any] = {"days": days}
    clauses: list[str] = []

    if kind == "permit":
        clauses.append("m.is_active_permit")
        clauses.append("m.permit_date IS NOT NULL")
        if days > 0:
            clauses.append(
                "m.permit_date >= (CURRENT_DATE - make_interval(days => :days))::DATE"
            )
        event_type_expr = "'permit'::TEXT"
        event_date_expr = "m.permit_date"
    elif kind == "cancel":
        clauses.append("NOT m.is_active_permit")
        clauses.append("m.cancel_date IS NOT NULL")
        if days > 0:
            clauses.append(
                "m.cancel_date >= (CURRENT_DATE - make_interval(days => :days))::DATE"
            )
        event_type_expr = "'cancel'::TEXT"
        event_date_expr = "m.cancel_date"
    else:
        if days > 0:
            clauses.append(
                "("
                "(m.is_active_permit AND m.permit_date >= (CURRENT_DATE - make_interval(days => :days))::DATE) "
                "OR (NOT m.is_active_permit AND m.cancel_date >= (CURRENT_DATE - make_interval(days => :days))::DATE)"
                ")"
            )
        else:
            clauses.append("(m.permit_date IS NOT NULL OR m.cancel_date IS NOT NULL)")
        event_type_expr = "CASE WHEN m.is_active_permit THEN 'permit' ELSE 'cancel' END"
        event_date_expr = (
            "CASE WHEN m.is_active_permit THEN m.permit_date ELSE m.cancel_date END"
        )

    if etc_otc:
        clauses.append("m.etc_otc_name = :etc_otc")
        params["etc_otc"] = etc_otc

    if only_new_or_comp:
        clauses.append(
            "(COALESCE(m.is_new_drug, FALSE) OR COALESCE(m.is_comp_drug, FALSE))"
        )

    if q and q.strip():
        params["q_like"] = f"%{_escape_like(q.strip())}%"
        clauses.append(
            r"(m.item_name ILIKE :q_like ESCAPE '\' "
            r"OR m.entp_name ILIKE :q_like ESCAPE '\' "
            r"OR m.main_ingr_kor ILIKE :q_like ESCAPE '\' "
            r"OR m.hira_ingr_summary ILIKE :q_like ESCAPE '\')"
        )

    where_sql = "WHERE " + " AND ".join(clauses)
    total = int(
        conn.execute(
            text(f"SELECT COUNT(*) FROM gold.v_drug_master m {where_sql}"),
            params,
        ).scalar_one()
    )
    if total == 0:
        return [], 0

    params["limit"] = size
    params["offset"] = (page - 1) * size
    sql = f"""
        SELECT {event_type_expr} AS event_type,
               {event_date_expr} AS event_date,
               m.item_seq, m.item_name, m.entp_name, m.etc_otc_name,
               m.is_active_permit, m.cancel_status,
               m.hira_ingr_summary, m.main_ingr_kor, m.class_name,
               m.edi_code, m.pay_type, m.max_price,
               COALESCE(m.is_new_drug, FALSE) AS is_new_drug,
               COALESCE(m.is_comp_drug, FALSE) AS is_comp_drug,
               COALESCE(m.is_bioeq, FALSE) AS is_bioeq,
               m.item_image, m.route, m.form_name
        FROM gold.v_drug_master m
        {where_sql}
        ORDER BY {event_date_expr} DESC NULLS LAST, m.item_seq DESC
        LIMIT :limit OFFSET :offset
    """
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, total


_CHANGE_CATEGORY_REGEX: dict[str, str] = {
    "efficacy": r"효능[^/]*,\s*",
    "dosage": r"(?:용법|용량)[^/]*,\s*",
    "precaution": r"(?:주의|부작용|경고|금기)[^/]*,\s*",
    "other": r"(?:성상|저장|유효기간|사용기간|제품명|명칭|제조|포장|원료|분량)[^/]*,\s*",
}


def fetch_radar_changes(
    conn: Connection,
    *,
    days: int,
    category: str,
    active_only: bool,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], int]:
    params: dict[str, Any] = {"days": days}
    clauses = [
        "d.change_date IS NOT NULL",
        "NULLIF(BTRIM(d.change_history), '') IS NOT NULL",
    ]
    if active_only:
        clauses.append("d.is_active_permit")
    if days > 0:
        clauses.append(
            "d.change_date >= (CURRENT_DATE - make_interval(days => :days))::DATE"
        )

    cat_prefix = _CHANGE_CATEGORY_REGEX.get(category)
    if cat_prefix:
        params["cat_pat"] = cat_prefix
        clauses.append(
            "d.change_history ~ (:cat_pat || TO_CHAR(d.change_date, 'YYYY-MM-DD'))"
        )

    if q and q.strip():
        params["q_like"] = f"%{_escape_like(q.strip())}%"
        clauses.append(
            r"(d.item_name ILIKE :q_like ESCAPE '\' "
            r"OR d.entp_name ILIKE :q_like ESCAPE '\' "
            r"OR d.main_ingr_kor ILIKE :q_like ESCAPE '\' "
            r"OR d.hira_ingr_summary ILIKE :q_like ESCAPE '\')"
        )

    where_sql = "WHERE " + " AND ".join(clauses)
    total = int(
        conn.execute(
            text(f"SELECT COUNT(*) FROM gold.v_drug_detail d {where_sql}"),
            params,
        ).scalar_one()
    )
    if total == 0:
        return [], 0

    params["limit"] = size
    params["offset"] = (page - 1) * size
    # LATERAL 컬럼(permit_no, big_image_url, bioeq_notice_date, comp_drug_type)을 조회하지 않아 조인 프루닝 유지
    sql = f"""
        SELECT d.item_seq, d.item_name, d.entp_name, d.etc_otc_name,
               d.is_active_permit, d.change_date, d.change_history,
               d.hira_ingr_summary, d.main_ingr_kor,
               d.item_image, d.route, d.form_name
        FROM gold.v_drug_detail d
        {where_sql}
        ORDER BY d.change_date DESC NULLS LAST, d.is_active_permit DESC, d.item_seq DESC
        LIMIT :limit OFFSET :offset
    """
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, total


def fetch_radar_pricing(
    conn: Connection,
    *,
    apply_date: date | None,
    days: int,
    pay_type: str | None,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, int], int]:
    recent_buckets = [
        dict(r)
        for r in conn.execute(
            text(
                """
                SELECT price_apply_date AS apply_start_date,
                       COUNT(*)::INTEGER AS drug_count
                FROM gold.v_drug_master
                WHERE is_active_permit AND price_apply_date IS NOT NULL
                GROUP BY price_apply_date
                ORDER BY price_apply_date DESC
                LIMIT 12
                """
            )
        )
        .mappings()
        .all()
    ]

    params: dict[str, Any] = {"days": days}
    clauses = ["m.is_active_permit", "m.price_apply_date IS NOT NULL"]

    if apply_date is not None:
        clauses.append("m.price_apply_date = :apply_date")
        params["apply_date"] = apply_date
    elif days > 0:
        clauses.append(
            "m.price_apply_date >= (CURRENT_DATE - make_interval(days => :days))::DATE"
        )

    if pay_type and pay_type.strip():
        clauses.append("m.pay_type = :pay_type")
        params["pay_type"] = pay_type.strip()

    if q and q.strip():
        params["q_like"] = f"%{_escape_like(q.strip())}%"
        clauses.append(
            r"(m.item_name ILIKE :q_like ESCAPE '\' "
            r"OR m.entp_name ILIKE :q_like ESCAPE '\' "
            r"OR m.edi_code ILIKE :q_like ESCAPE '\' "
            r"OR m.hira_ingr_summary ILIKE :q_like ESCAPE '\' "
            r"OR m.main_ingr_kor ILIKE :q_like ESCAPE '\')"
        )

    where_sql = "WHERE " + " AND ".join(clauses)
    total = int(
        conn.execute(
            text(f"SELECT COUNT(*) FROM gold.v_drug_master m {where_sql}"),
            params,
        ).scalar_one()
    )
    if total == 0:
        return [], recent_buckets, {}, 0

    params["limit"] = size
    params["offset"] = (page - 1) * size
    sql = f"""
        SELECT m.item_seq, m.item_name, m.entp_name, m.etc_otc_name,
               m.edi_code, m.price_apply_date AS apply_start_date,
               m.pay_type, m.max_price, m.hira_spec, m.hira_unit,
               m.subst_possible_type, m.hira_ingr_summary, m.main_ingr_kor,
               m.item_image, m.route, m.form_name
        FROM gold.v_drug_master m
        {where_sql}
        ORDER BY m.price_apply_date DESC NULLS LAST,
                 m.max_price DESC NULLS LAST,
                 m.item_name ASC
        LIMIT :limit OFFSET :offset
    """
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]

    # 페이지 내 20개 품목에 대해서만 약가 시계열을 인덱스 푸시다운으로 조회하여 직전 약가 대비 증감 결합
    seqs = [str(r["item_seq"]) for r in rows]
    prev_price_map: dict[str, int] = {}
    if seqs:
        hist_rows = (
            conn.execute(
                text(
                    """
                    SELECT item_seq, edi_code, apply_start_date, max_price
                    FROM gold.v_drug_price_history
                    WHERE item_seq = ANY(:seqs)
                      AND NOT COALESCE(is_legacy_code, FALSE)
                      AND COALESCE(max_price, 0) > 0
                    ORDER BY item_seq ASC, apply_start_date DESC NULLS LAST
                    """
                ),
                {"seqs": seqs},
            )
            .mappings()
            .all()
        )
        by_seq_edi: dict[tuple[str, str], list[int]] = {}
        for hr in hist_rows:
            k = (str(hr["item_seq"]), str(hr.get("edi_code") or ""))
            p = int(hr["max_price"])
            lst = by_seq_edi.setdefault(k, [])
            if not lst or lst[-1] != p:
                lst.append(p)
        for r in rows:
            seq = str(r["item_seq"])
            edi = str(r.get("edi_code") or "")
            series = by_seq_edi.get((seq, edi), [])
            if len(series) >= 2:
                prev_price_map[seq] = series[1]

    return rows, recent_buckets, prev_price_map, total


def fetch_radar_exclusivity(
    conn: Connection,
    *,
    horizon_months: int,
    barrier: str,
    unentered_only: bool,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], int]:
    params: dict[str, Any] = {"months": horizon_months}
    extra_clauses: list[str] = []

    if horizon_months > 0:
        extra_clauses.append(
            "e.next_expiry_date <= (CURRENT_DATE + make_interval(months => :months))::DATE"
        )
    if barrier == "patent":
        extra_clauses.append("e.active_patent_count > 0")
    elif barrier == "data_protection":
        extra_clauses.append("e.active_dp_end IS NOT NULL")

    if unentered_only:
        extra_clauses.append("e.same_ingr_peer_count = 0")

    if q and q.strip():
        params["q_like"] = f"%{_escape_like(q.strip())}%"
        extra_clauses.append(
            r"(e.item_name ILIKE :q_like ESCAPE '\' "
            r"OR e.entp_name ILIKE :q_like ESCAPE '\' "
            r"OR e.main_ingr_kor ILIKE :q_like ESCAPE '\' "
            r"OR e.hira_ingr_summary ILIKE :q_like ESCAPE '\')"
        )

    outer_where = "WHERE e.next_expiry_date IS NOT NULL" + (
        " AND " + " AND ".join(extra_clauses) if extra_clauses else ""
    )

    cte_sql = """
        WITH pat_agg AS (
            SELECT item_seq,
                   COUNT(*)::INTEGER AS active_patent_count,
                   MIN(patent_end_date) AS earliest_patent_end,
                   MAX(patent_end_date) AS latest_patent_end
            FROM gold.v_drug_patents
            WHERE is_active_patent
              AND patent_end_date IS NOT NULL
              AND patent_end_date >= CURRENT_DATE
            GROUP BY item_seq
        ),
        peer_agg AS (
            SELECT ingr_code,
                   GREATEST(COUNT(*)::INTEGER - 1, 0) AS peer_cnt
            FROM gold.v_drug_master
            WHERE is_active_permit AND ingr_code IS NOT NULL
            GROUP BY ingr_code
        ),
        e AS (
            SELECT d.item_seq,
                   d.item_name,
                   d.entp_name,
                   d.etc_otc_name,
                   d.hira_ingr_summary,
                   d.main_ingr_kor,
                   d.ingr_code,
                   d.pay_type,
                   d.max_price,
                   COALESCE(d.is_new_drug, FALSE) AS is_new_drug,
                   COALESCE(d.is_comp_drug, FALSE) AS is_comp_drug,
                   COALESCE(p.active_patent_count, 0) AS active_patent_count,
                   p.earliest_patent_end,
                   p.latest_patent_end,
                   CASE
                       WHEN d.data_protect_end_date >= CURRENT_DATE
                       THEN d.data_protect_end_date
                   END AS active_dp_end,
                   LEAST(
                       CASE
                           WHEN d.data_protect_end_date >= CURRENT_DATE
                           THEN d.data_protect_end_date
                       END,
                       p.earliest_patent_end
                   ) AS next_expiry_date,
                   GREATEST(
                       CASE
                           WHEN d.data_protect_end_date >= CURRENT_DATE
                           THEN d.data_protect_end_date
                       END,
                       p.latest_patent_end
                   ) AS final_expiry_date,
                   COALESCE(pa.peer_cnt, 0) AS same_ingr_peer_count,
                   d.item_image,
                   d.route,
                   d.form_name
            FROM gold.v_drug_detail d
            LEFT JOIN pat_agg p ON p.item_seq = d.item_seq
            LEFT JOIN peer_agg pa ON pa.ingr_code = d.ingr_code
            WHERE d.is_active_permit
              AND (
                  p.active_patent_count > 0
                  OR d.data_protect_end_date >= CURRENT_DATE
              )
        )
    """

    total = int(
        conn.execute(
            text(f"{cte_sql} SELECT COUNT(*) FROM e {outer_where}"),
            params,
        ).scalar_one()
    )
    if total == 0:
        return [], 0

    params["limit"] = size
    params["offset"] = (page - 1) * size
    list_sql = f"""
        {cte_sql}
        SELECT *
        FROM e
        {outer_where}
        ORDER BY e.next_expiry_date ASC,
                 e.same_ingr_peer_count ASC,
                 e.is_comp_drug DESC,
                 e.item_name ASC
        LIMIT :limit OFFSET :offset
    """
    rows = [dict(r) for r in conn.execute(text(list_sql), params).mappings().all()]
    return rows, total
