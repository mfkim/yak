from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection


def get_drug_recalls(conn: Connection, item_seq: str) -> list[dict[str, Any]]:
    rows = (
        conn.execute(
            text(
                """
            SELECT recall_key, item_seq, item_name, entp_name, recall_reason,
                   lot_no, manufacture_date_raw, shelf_life_raw, package_unit,
                   command_date, open_end_date, COALESCE(is_active, FALSE) AS is_active,
                   remark
            FROM gold.v_drug_recalls
            WHERE item_seq = :seq
            ORDER BY is_active DESC, command_date DESC NULLS LAST, recall_key ASC
            """
            ),
            {"seq": item_seq},
        )
        .mappings()
        .all()
    )
    return [dict(r) for r in rows]


def _escape_like_recall(raw: str) -> str:
    return raw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_recalls(
    conn: Connection,
    *,
    active_only: bool,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], int]:
    clauses: list[str] = []
    params: dict[str, Any] = {}

    if active_only:
        clauses.append("COALESCE(is_active, FALSE) = TRUE")

    if q and q.strip():
        params["q_like"] = f"%{_escape_like_recall(q.strip())}%"
        clauses.append(
            "(item_name ILIKE :q_like ESCAPE '\\' "
            "OR entp_name ILIKE :q_like ESCAPE '\\' "
            "OR recall_reason ILIKE :q_like ESCAPE '\\' "
            "OR lot_no ILIKE :q_like ESCAPE '\\')"
        )

    where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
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
        "FROM gold.v_drug_recalls "
        f"{where_sql} "
        "ORDER BY is_active DESC, command_date DESC NULLS LAST, recall_key ASC "
        "LIMIT :limit OFFSET :offset"
    )
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, total
