from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection


def get_drug_recalls(conn: Connection, item_seq: str) -> list[dict[str, Any]]:
    rows = conn.execute(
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
    ).mappings().all()
    return [dict(r) for r in rows]
