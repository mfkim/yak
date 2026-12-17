from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection


def _escape_like(raw: str) -> str:
    return raw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def get_drug_supply_shortages(conn: Connection, item_seq: str) -> list[dict[str, Any]]:
    rows = (
        conn.execute(
            text(
                """
                SELECT shortage_key, item_seq, item_name, entp_name, biz_reg_no,
                       std_codes_raw, report_date,
                       COALESCE(is_recent, FALSE) AS is_recent,
                       COALESCE(has_drug_detail, TRUE) AS has_drug_detail,
                       COALESCE(is_active_permit, FALSE) AS is_active_permit,
                       etc_otc_name, pay_type, max_price,
                       COALESCE(bundle_count, 0) AS bundle_count
                FROM gold.v_drug_supply_shortages
                WHERE item_seq = :seq
                ORDER BY is_recent DESC, report_date DESC NULLS LAST, shortage_key ASC
                """
            ),
            {"seq": item_seq},
        )
        .mappings()
        .all()
    )
    return [dict(r) for r in rows]


def list_supply_shortages(
    conn: Connection,
    *,
    recent_only: bool,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], int]:
    clauses: list[str] = []
    params: dict[str, Any] = {}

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

    where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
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
        "FROM gold.v_drug_supply_shortages "
        f"{where_sql} "
        "ORDER BY is_recent DESC, report_date DESC NULLS LAST, item_name ASC, shortage_key ASC "
        "LIMIT :limit OFFSET :offset"
    )
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, total


def get_drug_admin_dispositions(
    conn: Connection, item_seq: str
) -> list[dict[str, Any]]:
    rows = (
        conn.execute(
            text(
                """
                SELECT adm_disps_seq, match_type, entp_name, entp_addr, item_name_raw,
                       violated_law, disposition_detail, settle_date, open_end_date,
                       COALESCE(is_active, FALSE) AS is_active
                FROM gold.v_drug_admin_dispositions
                WHERE item_seq = :seq
                ORDER BY is_active DESC, settle_date DESC NULLS LAST, adm_disps_seq DESC
                """
            ),
            {"seq": item_seq},
        )
        .mappings()
        .all()
    )
    return [dict(r) for r in rows]


def list_admin_dispositions(
    conn: Connection,
    *,
    active_only: bool,
    drugs_only: bool,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], int]:
    clauses: list[str] = []
    params: dict[str, Any] = {}

    if active_only:
        clauses.append("COALESCE(is_active, FALSE) = TRUE")
    if drugs_only:
        clauses.append("COALESCE(linked_drug_count, 0) > 0")

    if q and q.strip():
        params["q_like"] = f"%{_escape_like(q.strip())}%"
        clauses.append(
            "(entp_name ILIKE :q_like ESCAPE '\\' "
            "OR item_name_raw ILIKE :q_like ESCAPE '\\' "
            "OR disposition_detail ILIKE :q_like ESCAPE '\\' "
            "OR violated_law ILIKE :q_like ESCAPE '\\')"
        )

    where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    total = int(
        conn.execute(
            text(f"SELECT COUNT(*) FROM gold.v_admin_dispositions {where_sql}"),
            params,
        ).scalar_one()
    )
    if total == 0:
        return [], 0

    params["limit"] = size
    params["offset"] = (page - 1) * size
    sql = (
        "SELECT adm_disps_seq, entp_name, entp_addr, item_name_raw, "
        "       violated_law, disposition_detail, settle_date, open_end_date, "
        "       COALESCE(is_active, FALSE) AS is_active, "
        "       COALESCE(linked_drug_count, 0) AS linked_drug_count, "
        "       linked_drugs "
        "FROM gold.v_admin_dispositions "
        f"{where_sql} "
        "ORDER BY is_active DESC, settle_date DESC NULLS LAST, adm_disps_seq DESC "
        "LIMIT :limit OFFSET :offset"
    )
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, total
