from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection


def _escape_like(raw: str) -> str:
    return raw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def search_pill_ident(
    conn: Connection,
    *,
    shape: str | None,
    color: str | None,
    print_text: str | None,
    line: str | None,
    dosage_form: str | None,
    active_only: bool,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], int]:
    """낱알 외형(모양·색상·각인·분할선·제형) 기반 의약품 역검색."""
    clauses = ["m.has_pill_ident"]
    params: dict[str, Any] = {}

    if active_only:
        clauses.append("m.is_active_permit")

    if shape and shape.strip():
        clauses.append("m.drug_shape = :shape")
        params["shape"] = shape.strip()

    if color and color.strip():
        params["color_like"] = f"%{_escape_like(color.strip())}%"
        clauses.append(
            "(m.color_front ILIKE :color_like ESCAPE '\\' "
            "OR m.color_back ILIKE :color_like ESCAPE '\\')"
        )

    if print_text and print_text.strip():
        params["print_like"] = f"%{_escape_like(print_text.strip())}%"
        clauses.append(
            "(m.print_front ILIKE :print_like ESCAPE '\\' "
            "OR m.print_back ILIKE :print_like ESCAPE '\\')"
        )

    if line and line.strip():
        lv = line.strip()
        if lv in {"없음", "none", "NONE"}:
            clauses.append("(m.line_front IS NULL AND m.line_back IS NULL)")
        else:
            params["line_val"] = lv
            clauses.append("(m.line_front = :line_val OR m.line_back = :line_val)")

    if dosage_form and dosage_form.strip():
        params["form_like"] = f"%{_escape_like(dosage_form.strip())}%"
        clauses.append("m.form_name ILIKE :form_like ESCAPE '\\'")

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
    sql = (
        "SELECT m.item_seq, m.item_name, m.entp_name, m.etc_otc_name, "
        "       m.is_active_permit, m.pay_type, m.item_image, "
        "       m.drug_shape, m.color_front, m.color_back, "
        "       m.print_front, m.print_back, m.line_front, m.line_back, "
        "       m.length_long, m.length_short, m.thickness, "
        "       m.form_name, m.class_name "
        "FROM gold.v_drug_master m "
        f"{where_sql} "
        "ORDER BY m.is_active_permit DESC, m.item_name ASC, m.item_seq ASC "
        "LIMIT :limit OFFSET :offset"
    )
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, total
