from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection


def _escape_like(raw: str) -> str:
    return raw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_safety_letters(
    conn: Connection,
    *,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], int]:
    clauses: list[str] = []
    params: dict[str, Any] = {}
    if q and q.strip():
        esc = _escape_like(q.strip())
        params["q_like"] = f"%{esc}%"
        clauses.append(
            "(title ILIKE :q_like ESCAPE '\\' "
            "OR summary ILIKE :q_like ESCAPE '\\' "
            "OR content ILIKE :q_like ESCAPE '\\')"
        )
    where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    total = int(
        conn.execute(
            text(f"SELECT COUNT(*) FROM gold.v_safety_letters {where_sql}"),
            params,
        ).scalar_one()
    )
    if total == 0:
        return [], 0

    params["limit"] = size
    params["offset"] = (page - 1) * size
    sql = (
        "SELECT letter_no, title, notice_no, div_name, notice_date, "
        "       open_start_date, summary, content, action_detail, "
        "       dept_name, attach_file_url "
        f"FROM gold.v_safety_letters {where_sql} "
        "ORDER BY notice_date DESC NULLS LAST, letter_no DESC "
        "LIMIT :limit OFFSET :offset"
    )
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, total
