from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection


def _escape_like(raw: str) -> str:
    return raw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def search_diseases(
    conn: Connection,
    *,
    q: str,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], int]:
    """KCD-8 상병코드·상병명 검색 (연관 의약품 수 집계 포함)."""
    q_clean = q.strip()
    esc = _escape_like(q_clean)
    params: dict[str, Any] = {
        "q_prefix": f"{esc}%",
        "q_like": f"%{esc}%",
    }
    where_sql = (
        "WHERE disease_code ILIKE :q_prefix ESCAPE '\\' "
        "   OR disease_kor_name ILIKE :q_like ESCAPE '\\' "
        "   OR disease_eng_name ILIKE :q_like ESCAPE '\\'"
    )

    total = int(
        conn.execute(
            text(
                f"SELECT COUNT(DISTINCT disease_code) "
                f"FROM gold.v_drug_diseases {where_sql}"
            ),
            params,
        ).scalar_one()
    )
    if total == 0:
        return [], 0

    params["limit"] = size
    params["offset"] = (page - 1) * size
    sql = (
        "SELECT disease_code, "
        "       MAX(disease_cat3) AS disease_cat3, "
        "       MAX(disease_kor_name) AS disease_kor_name, "
        "       MAX(disease_eng_name) AS disease_eng_name, "
        "       COUNT(DISTINCT item_seq) AS drug_count "
        "FROM gold.v_drug_diseases "
        f"{where_sql} "
        "GROUP BY disease_code "
        "ORDER BY CASE WHEN disease_code ILIKE :q_prefix ESCAPE '\\' THEN 0 ELSE 1 END ASC, "
        "         COUNT(DISTINCT item_seq) DESC, disease_code ASC "
        "LIMIT :limit OFFSET :offset"
    )
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, total


def get_disease_info(conn: Connection, disease_code: str) -> dict[str, Any] | None:
    row = (
        conn.execute(
            text(
                """
            SELECT disease_code,
                   MAX(disease_kor_name) AS disease_kor_name,
                   MAX(disease_eng_name) AS disease_eng_name
            FROM gold.v_drug_diseases
            WHERE UPPER(disease_code) = UPPER(:code)
            GROUP BY disease_code
            LIMIT 1
            """
            ),
            {"code": disease_code.strip()},
        )
        .mappings()
        .one_or_none()
    )
    return dict(row) if row is not None else None


def get_drugs_by_disease(
    conn: Connection,
    *,
    disease_code: str,
    active_only: bool,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], int]:
    """특정 KCD-8 상병코드에 연결된 의약품 역조회."""
    active_clause = "AND m.is_active_permit " if active_only else ""
    params: dict[str, Any] = {"code": disease_code.strip()}

    total = int(
        conn.execute(
            text(
                "SELECT COUNT(*) "
                "FROM gold.v_drug_diseases d "
                "JOIN gold.v_drug_master m ON m.item_seq = d.item_seq "
                f"WHERE UPPER(d.disease_code) = UPPER(:code) {active_clause}"
            ),
            params,
        ).scalar_one()
    )
    if total == 0:
        return [], 0

    params["limit"] = size
    params["offset"] = (page - 1) * size
    sql = (
        "SELECT m.item_seq, m.item_name, m.entp_name, m.etc_otc_name, "
        "       m.is_active_permit, m.pay_type, m.max_price, m.item_image, "
        "       m.main_ingr_kor, m.main_ingr_eng, "
        "       d.matched_term, d.match_source, d.match_score "
        "FROM gold.v_drug_diseases d "
        "JOIN gold.v_drug_master m ON m.item_seq = d.item_seq "
        f"WHERE UPPER(d.disease_code) = UPPER(:code) {active_clause}"
        "ORDER BY d.match_score DESC NULLS LAST, m.is_active_permit DESC, m.item_name ASC "
        "LIMIT :limit OFFSET :offset"
    )
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, total
