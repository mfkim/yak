from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection

_SQL_ATC_HIERARCHY = text(
    """
    SELECT
        atc_level,
        atc_code,
        parent_code,
        atc_name_en,
        atc_name_ko,
        source_system
    FROM gold.v_atc_hierarchy
    WHERE atc_code = ANY(:codes)
    ORDER BY atc_level ASC
    """
)


def fetch_atc_hierarchy(conn: Connection, prefixes: list[str]) -> list[dict[str, Any]]:
    rows = conn.execute(_SQL_ATC_HIERARCHY, {"codes": prefixes}).mappings().all()
    return [dict(r) for r in rows]
