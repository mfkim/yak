from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection


def _escape_like(raw: str) -> str:
    return raw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def get_drug_dur_details(conn: Connection, item_seq: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        text(
            """
            SELECT rule_key, dur_type, type_name, ingr_code, ingr_name, ingr_eng_name,
                   mix_type, mix_ingr, main_ingr, effect_group_name, series_name,
                   prohibit_content, remark, permit_date, notice_date, change_date
            FROM gold.v_drug_dur_details
            WHERE item_seq = :seq
            ORDER BY dur_type ASC, notice_date DESC NULLS LAST, rule_key ASC
            """
        ),
        {"seq": item_seq},
    ).mappings().all()
    return [dict(r) for r in rows]


def get_drug_dur_combos(conn: Connection, item_seq: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        text(
            """
            SELECT combo_key, base_ingr_code, base_ingr_kor_name,
                   target_ingr_code, target_ingr_kor_name, target_ingr_eng_name,
                   target_class, prohibit_content, remark, notice_date
            FROM gold.v_drug_dur_combo
            WHERE item_seq = :seq
            ORDER BY notice_date DESC NULLS LAST, target_ingr_kor_name ASC, combo_key ASC
            """
        ),
        {"seq": item_seq},
    ).mappings().all()
    return [dict(r) for r in rows]


def get_drug_dur_combo_drugs(
    conn: Connection,
    *,
    source_item_seq: str,
    target_ingr_code: str | None,
    q: str | None,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], int]:
    """병용금기 상대 성분의 실제 국내 의약품 조회 (source_item_seq 필수 + LIMIT 가드)."""
    clauses = ["source_item_seq = :seq"]
    params: dict[str, Any] = {"seq": source_item_seq}

    if target_ingr_code and target_ingr_code.strip():
        clauses.append("target_ingr_code = :target_ingr_code")
        params["target_ingr_code"] = target_ingr_code.strip()

    if q and q.strip():
        params["q_like"] = f"%{_escape_like(q.strip())}%"
        clauses.append(
            "(target_item_name ILIKE :q_like ESCAPE '\\' "
            "OR target_entp_name ILIKE :q_like ESCAPE '\\' "
            "OR target_ingr_kor_name ILIKE :q_like ESCAPE '\\' "
            "OR target_ingr_eng_name ILIKE :q_like ESCAPE '\\')"
        )

    where_sql = "WHERE " + " AND ".join(clauses)
    total = int(
        conn.execute(
            text(f"SELECT COUNT(*) FROM gold.v_drug_dur_combo_drugs {where_sql}"),
            params,
        ).scalar_one()
    )
    if total == 0:
        return [], 0

    params["limit"] = size
    params["offset"] = (page - 1) * size
    sql = (
        "SELECT target_item_seq, target_item_name, target_entp_name, target_etc_otc_name, "
        "       target_edi_code, target_pay_type, target_max_price, target_item_image, "
        "       base_ingr_code, base_ingr_kor_name, target_ingr_code, "
        "       target_ingr_kor_name, target_ingr_eng_name, target_class, "
        "       prohibit_content, notice_date "
        "FROM gold.v_drug_dur_combo_drugs "
        f"{where_sql} "
        "ORDER BY notice_date DESC NULLS LAST, target_item_name ASC, target_item_seq ASC "
        "LIMIT :limit OFFSET :offset"
    )
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, total
