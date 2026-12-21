from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection

from yak.api.repositories.updates_repo import _CHANGE_CATEGORY_REGEX


@dataclass(frozen=True, slots=True)
class NormalizedScope:
    item_seqs: tuple[str, ...]
    ingr_codes: tuple[str, ...]
    biz_nos: tuple[str, ...]
    entp_names: tuple[str, ...]

    @property
    def is_empty(self) -> bool:
        return not (
            self.item_seqs or self.ingr_codes or self.biz_nos or self.entp_names
        )


def _escape_like(raw: str) -> str:
    return raw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _build_master_scope_clause(
    alias: str, scope: NormalizedScope, params: dict[str, Any]
) -> str:
    parts: list[str] = []
    if scope.item_seqs:
        params["w_seqs"] = list(scope.item_seqs)
        parts.append(f"{alias}.item_seq = ANY(:w_seqs)")
    if scope.ingr_codes:
        params["w_ingrs"] = list(scope.ingr_codes)
        parts.append(f"{alias}.ingr_code = ANY(:w_ingrs)")
    if scope.biz_nos:
        params["w_bizs"] = list(scope.biz_nos)
        parts.append(
            f"REGEXP_REPLACE(COALESCE({alias}.biz_reg_no, ''), '[^0-9]', '', 'g') = ANY(:w_bizs)"
        )
    if scope.entp_names:
        params["w_entps"] = list(scope.entp_names)
        parts.append(f"BTRIM({alias}.entp_name) = ANY(:w_entps)")
    return "(" + " OR ".join(parts) + ")" if parts else "FALSE"


def resolve_scope_item_seqs(conn: Connection, scope: NormalizedScope) -> list[str]:
    """관심 품목·성분·제약사에 해당하는 전체 품목기준코드(item_seq) 집합 해석."""
    if scope.is_empty:
        return []
    params: dict[str, Any] = {}
    scope_sql = _build_master_scope_clause("m", scope, params)
    rows = conn.execute(
        text(f"SELECT m.item_seq FROM gold.v_drug_master m WHERE {scope_sql}"),
        params,
    ).all()
    resolved = {str(r[0]) for r in rows if r[0]}
    resolved.update(scope.item_seqs)
    return sorted(resolved)


def fetch_watchlist_updates_counts(
    conn: Connection, scope: NormalizedScope
) -> dict[str, int]:
    if scope.is_empty:
        return {
            "recent_permits_90d": 0,
            "recent_cancels_90d": 0,
            "recent_changes_30d": 0,
            "recent_pricing_120d": 0,
            "expiring_exclusivity_36m": 0,
        }
    params: dict[str, Any] = {}
    scope_sql = _build_master_scope_clause("m", scope, params)

    row = dict(
        conn.execute(
            text(
                f"""
                SELECT COUNT(*) FILTER (
                           WHERE m.is_active_permit
                             AND m.permit_date >= (CURRENT_DATE - INTERVAL '90 days')::DATE
                       )::INTEGER AS recent_permits_90d,
                       COUNT(*) FILTER (
                           WHERE NOT m.is_active_permit
                             AND m.cancel_date >= (CURRENT_DATE - INTERVAL '90 days')::DATE
                       )::INTEGER AS recent_cancels_90d,
                       COUNT(*) FILTER (
                           WHERE m.is_active_permit
                             AND m.change_date >= (CURRENT_DATE - INTERVAL '30 days')::DATE
                       )::INTEGER AS recent_changes_30d,
                       COUNT(*) FILTER (
                           WHERE m.is_active_permit
                             AND m.price_apply_date >= (CURRENT_DATE - INTERVAL '120 days')::DATE
                       )::INTEGER AS recent_pricing_120d
                FROM gold.v_drug_master m
                WHERE {scope_sql}
                """
            ),
            params,
        )
        .mappings()
        .one()
    )

    exp_params: dict[str, Any] = {}
    exp_scope_sql = _build_master_scope_clause("d", scope, exp_params)
    expiring_36m = int(
        conn.execute(
            text(
                f"""
                WITH pat AS (
                    SELECT item_seq, MIN(patent_end_date) AS min_pat_end
                    FROM gold.v_drug_patents
                    WHERE is_active_patent AND patent_end_date >= CURRENT_DATE
                    GROUP BY item_seq
                )
                SELECT COUNT(*)
                FROM gold.v_drug_master d
                LEFT JOIN pat p ON p.item_seq = d.item_seq
                WHERE d.is_active_permit
                  AND {exp_scope_sql}
                  AND LEAST(
                      CASE WHEN d.data_protect_end_date >= CURRENT_DATE THEN d.data_protect_end_date END,
                      p.min_pat_end
                  ) <= (CURRENT_DATE + INTERVAL '36 months')::DATE
                """
            ),
            exp_params,
        ).scalar_one()
    )

    return {
        **row,
        "expiring_exclusivity_36m": expiring_36m,
    }


def fetch_watchlist_permits(
    conn: Connection,
    *,
    scope: NormalizedScope,
    kind: str,
    days: int,
    etc_otc: str | None,
    only_new_or_comp: bool,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], int]:
    params: dict[str, Any] = {"days": days}
    clauses: list[str] = [_build_master_scope_clause("m", scope, params)]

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


def fetch_watchlist_changes(
    conn: Connection,
    *,
    scope: NormalizedScope,
    days: int,
    category: str,
    active_only: bool,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], int]:
    params: dict[str, Any] = {"days": days}
    clauses = [
        _build_master_scope_clause("d", scope, params),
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


def fetch_watchlist_pricing(
    conn: Connection,
    *,
    scope: NormalizedScope,
    apply_date: date | None,
    days: int,
    pay_type: str | None,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, int], int]:
    bucket_params: dict[str, Any] = {}
    bucket_scope_sql = _build_master_scope_clause("m", scope, bucket_params)
    recent_buckets = [
        dict(r)
        for r in conn.execute(
            text(
                f"""
                SELECT m.price_apply_date AS apply_start_date,
                       COUNT(*)::INTEGER AS drug_count
                FROM gold.v_drug_master m
                WHERE m.is_active_permit
                  AND m.price_apply_date IS NOT NULL
                  AND {bucket_scope_sql}
                GROUP BY m.price_apply_date
                ORDER BY m.price_apply_date DESC
                LIMIT 12
                """
            ),
            bucket_params,
        )
        .mappings()
        .all()
    ]

    params: dict[str, Any] = {"days": days}
    clauses = [
        _build_master_scope_clause("m", scope, params),
        "m.is_active_permit",
        "m.price_apply_date IS NOT NULL",
    ]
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


def fetch_watchlist_exclusivity(
    conn: Connection,
    *,
    scope: NormalizedScope,
    horizon_months: int,
    barrier: str,
    unentered_only: bool,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], int]:
    params: dict[str, Any] = {"months": horizon_months}
    scope_sql = _build_master_scope_clause("d", scope, params)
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

    cte_sql = f"""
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
            SELECT d.item_seq, d.item_name, d.entp_name, d.etc_otc_name,
                   d.hira_ingr_summary, d.main_ingr_kor, d.ingr_code,
                   d.pay_type, d.max_price,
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
                   d.item_image, d.route, d.form_name
            FROM gold.v_drug_master d
            LEFT JOIN pat_agg p ON p.item_seq = d.item_seq
            LEFT JOIN peer_agg pa ON pa.ingr_code = d.ingr_code
            WHERE d.is_active_permit
              AND {scope_sql}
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


def _recall_scope_clause(
    matched_seqs: list[str], scope: NormalizedScope, params: dict[str, Any]
) -> str:
    parts: list[str] = []
    if matched_seqs:
        params["m_seqs"] = matched_seqs
        parts.append("item_seq = ANY(:m_seqs)")
    if scope.entp_names:
        params["w_entps"] = list(scope.entp_names)
        parts.append("BTRIM(entp_name) = ANY(:w_entps)")
    return "(" + " OR ".join(parts) + ")" if parts else "FALSE"


def _shortage_scope_clause(
    matched_seqs: list[str], scope: NormalizedScope, params: dict[str, Any]
) -> str:
    parts: list[str] = []
    if matched_seqs:
        params["m_seqs"] = matched_seqs
        parts.append("item_seq = ANY(:m_seqs)")
    if scope.biz_nos:
        params["w_bizs"] = list(scope.biz_nos)
        parts.append(
            "REGEXP_REPLACE(COALESCE(biz_reg_no, ''), '[^0-9]', '', 'g') = ANY(:w_bizs)"
        )
    if scope.entp_names:
        params["w_entps"] = list(scope.entp_names)
        parts.append("BTRIM(entp_name) = ANY(:w_entps)")
    return "(" + " OR ".join(parts) + ")" if parts else "FALSE"


def _admin_disp_scope_clause(
    matched_seqs: list[str], scope: NormalizedScope, params: dict[str, Any]
) -> str:
    parts: list[str] = []
    if matched_seqs:
        params["m_seqs"] = matched_seqs
        parts.append(
            "EXISTS ("
            "SELECT 1 FROM gold.v_drug_admin_dispositions da "
            "WHERE da.adm_disps_seq = a.adm_disps_seq "
            "  AND da.item_seq = ANY(:m_seqs)"
            ")"
        )
    if scope.biz_nos:
        params["w_bizs"] = list(scope.biz_nos)
        parts.append(
            "REGEXP_REPLACE(COALESCE(a.biz_reg_no, ''), '[^0-9]', '', 'g') = ANY(:w_bizs)"
        )
    if scope.entp_names:
        params["w_entps"] = list(scope.entp_names)
        parts.append("BTRIM(a.entp_name) = ANY(:w_entps)")
    return "(" + " OR ".join(parts) + ")" if parts else "FALSE"


def fetch_watchlist_safety_counts(
    conn: Connection,
    *,
    matched_seqs: list[str],
    scope: NormalizedScope,
) -> dict[str, int]:
    r_params: dict[str, Any] = {}
    r_scope = _recall_scope_clause(matched_seqs, scope, r_params)
    recalls_cnt = int(
        conn.execute(
            text(
                f"SELECT COUNT(*) FROM gold.v_drug_recalls "
                f"WHERE COALESCE(is_active, FALSE) = TRUE AND {r_scope}"
            ),
            r_params,
        ).scalar_one()
    )

    s_params: dict[str, Any] = {}
    s_scope = _shortage_scope_clause(matched_seqs, scope, s_params)
    shortages_cnt = int(
        conn.execute(
            text(
                f"SELECT COUNT(*) FROM gold.v_drug_supply_shortages "
                f"WHERE COALESCE(is_recent, FALSE) = TRUE AND {s_scope}"
            ),
            s_params,
        ).scalar_one()
    )

    a_params: dict[str, Any] = {}
    a_scope = _admin_disp_scope_clause(matched_seqs, scope, a_params)
    admin_cnt = int(
        conn.execute(
            text(
                f"SELECT COUNT(*) FROM gold.v_admin_dispositions a "
                f"WHERE COALESCE(a.is_active, FALSE) = TRUE AND {a_scope}"
            ),
            a_params,
        ).scalar_one()
    )

    letters_cnt = 0
    if matched_seqs:
        letters_cnt = int(
            conn.execute(
                text(
                    "SELECT COUNT(DISTINCT letter_no) "
                    "FROM gold.v_drug_safety_letters "
                    "WHERE item_seq = ANY(:m_seqs)"
                ),
                {"m_seqs": matched_seqs},
            ).scalar_one()
        )

    return {
        "recalls": recalls_cnt,
        "supply_shortages": shortages_cnt,
        "admin_dispositions": admin_cnt,
        "safety_letters": letters_cnt,
    }


def fetch_watchlist_recalls(
    conn: Connection,
    *,
    matched_seqs: list[str],
    scope: NormalizedScope,
    active_only: bool,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], int]:
    params: dict[str, Any] = {}
    clauses = [_recall_scope_clause(matched_seqs, scope, params)]
    if active_only:
        clauses.append("COALESCE(is_active, FALSE) = TRUE")
    if q and q.strip():
        params["q_like"] = f"%{_escape_like(q.strip())}%"
        clauses.append(
            "(item_name ILIKE :q_like ESCAPE '\\' "
            "OR entp_name ILIKE :q_like ESCAPE '\\' "
            "OR recall_reason ILIKE :q_like ESCAPE '\\' "
            "OR lot_no ILIKE :q_like ESCAPE '\\')"
        )

    where_sql = "WHERE " + " AND ".join(clauses)
    total = int(
        conn.execute(
            text(f"SELECT COUNT(*) FROM gold.v_drug_recalls {where_sql}"),
            params,
        ).scalar_one()
    )
    if total == 0:
        return [], 0

    params["limit"] = size
    params["offset"] = (page - 1) * size
    sql = (
        "SELECT recall_key, item_seq, item_name, entp_name, recall_reason, "
        "       lot_no, manufacture_date_raw, shelf_life_raw, package_unit, "
        "       command_date, open_end_date, COALESCE(is_active, FALSE) AS is_active, "
        "       remark "
        f"FROM gold.v_drug_recalls {where_sql} "
        "ORDER BY is_active DESC, command_date DESC NULLS LAST, recall_key ASC "
        "LIMIT :limit OFFSET :offset"
    )
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, total


def fetch_watchlist_supply_shortages(
    conn: Connection,
    *,
    matched_seqs: list[str],
    scope: NormalizedScope,
    recent_only: bool,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], int]:
    params: dict[str, Any] = {}
    clauses = [_shortage_scope_clause(matched_seqs, scope, params)]
    if recent_only:
        clauses.append("COALESCE(is_recent, FALSE) = TRUE")
    if q and q.strip():
        params["q_like"] = f"%{_escape_like(q.strip())}%"
        clauses.append(
            "(item_name ILIKE :q_like ESCAPE '\\' "
            "OR entp_name ILIKE :q_like ESCAPE '\\' "
            "OR item_seq ILIKE :q_like ESCAPE '\\' "
            "OR std_codes_raw ILIKE :q_like ESCAPE '\\')"
        )

    where_sql = "WHERE " + " AND ".join(clauses)
    total = int(
        conn.execute(
            text(f"SELECT COUNT(*) FROM gold.v_drug_supply_shortages {where_sql}"),
            params,
        ).scalar_one()
    )
    if total == 0:
        return [], 0

    params["limit"] = size
    params["offset"] = (page - 1) * size
    sql = (
        "SELECT shortage_key, item_seq, item_name, entp_name, biz_reg_no, "
        "       std_codes_raw, report_date, "
        "       COALESCE(is_recent, FALSE) AS is_recent, "
        "       COALESCE(has_drug_detail, FALSE) AS has_drug_detail, "
        "       COALESCE(is_active_permit, FALSE) AS is_active_permit, "
        "       etc_otc_name, pay_type, max_price, "
        "       COALESCE(bundle_count, 0) AS bundle_count "
        f"FROM gold.v_drug_supply_shortages {where_sql} "
        "ORDER BY is_recent DESC, report_date DESC NULLS LAST, item_name ASC, shortage_key ASC "
        "LIMIT :limit OFFSET :offset"
    )
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, total


def fetch_watchlist_admin_dispositions(
    conn: Connection,
    *,
    matched_seqs: list[str],
    scope: NormalizedScope,
    active_only: bool,
    drugs_only: bool,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], int]:
    params: dict[str, Any] = {}
    clauses = [_admin_disp_scope_clause(matched_seqs, scope, params)]
    if active_only:
        clauses.append("COALESCE(a.is_active, FALSE) = TRUE")
    if drugs_only:
        clauses.append("COALESCE(a.linked_drug_count, 0) > 0")
    if q and q.strip():
        params["q_like"] = f"%{_escape_like(q.strip())}%"
        clauses.append(
            "(a.entp_name ILIKE :q_like ESCAPE '\\' "
            "OR a.item_name_raw ILIKE :q_like ESCAPE '\\' "
            "OR a.disposition_detail ILIKE :q_like ESCAPE '\\' "
            "OR a.violated_law ILIKE :q_like ESCAPE '\\')"
        )

    where_sql = "WHERE " + " AND ".join(clauses)
    total = int(
        conn.execute(
            text(f"SELECT COUNT(*) FROM gold.v_admin_dispositions a {where_sql}"),
            params,
        ).scalar_one()
    )
    if total == 0:
        return [], 0

    params["limit"] = size
    params["offset"] = (page - 1) * size
    sql = (
        "SELECT a.adm_disps_seq, a.entp_name, a.entp_addr, a.item_name_raw, "
        "       a.violated_law, a.disposition_detail, a.settle_date, a.open_end_date, "
        "       COALESCE(a.is_active, FALSE) AS is_active, "
        "       COALESCE(a.linked_drug_count, 0) AS linked_drug_count, "
        "       a.linked_drugs "
        f"FROM gold.v_admin_dispositions a {where_sql} "
        "ORDER BY a.is_active DESC, a.settle_date DESC NULLS LAST, a.adm_disps_seq DESC "
        "LIMIT :limit OFFSET :offset"
    )
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, total


def fetch_watchlist_safety_letters(
    conn: Connection,
    *,
    matched_seqs: list[str],
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], int]:
    if not matched_seqs:
        return [], 0
    params: dict[str, Any] = {"m_seqs": matched_seqs}
    clauses = [
        (
            "EXISTS ("
            "SELECT 1 FROM gold.v_drug_safety_letters sl "
            "WHERE sl.letter_no = l.letter_no "
            "  AND sl.item_seq = ANY(:m_seqs)"
            ")"
        )
    ]
    if q and q.strip():
        params["q_like"] = f"%{_escape_like(q.strip())}%"
        clauses.append(
            "(l.title ILIKE :q_like ESCAPE '\\' "
            "OR l.summary ILIKE :q_like ESCAPE '\\' "
            "OR l.content ILIKE :q_like ESCAPE '\\')"
        )

    where_sql = "WHERE " + " AND ".join(clauses)
    total = int(
        conn.execute(
            text(f"SELECT COUNT(*) FROM gold.v_safety_letters l {where_sql}"),
            params,
        ).scalar_one()
    )
    if total == 0:
        return [], 0

    params["limit"] = size
    params["offset"] = (page - 1) * size
    sql = (
        "SELECT l.letter_no, l.title, l.notice_no, l.div_name, l.notice_date, "
        "       l.open_start_date, l.summary, l.content, l.action_detail, "
        "       l.dept_name, l.attach_file_url "
        f"FROM gold.v_safety_letters l {where_sql} "
        "ORDER BY l.notice_date DESC NULLS LAST, l.letter_no DESC "
        "LIMIT :limit OFFSET :offset"
    )
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, total
