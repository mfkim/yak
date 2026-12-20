from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection


def _escape_like(raw: str) -> str:
    return raw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def get_drug_dur_details(conn: Connection, item_seq: str) -> list[dict[str, Any]]:
    rows = (
        conn.execute(
            text(
                """
            SELECT rule_key, dur_type, type_name, ingr_code, ingr_name, ingr_eng_name,
                   form_name, preg_grade, max_qty, max_dosage_term, age_base,
                   mix_type, mix_ingr, main_ingr, effect_group_name, series_name,
                   prohibit_content, remark, permit_date, notice_date, change_date
            FROM gold.v_drug_dur_details
            WHERE item_seq = :seq
            ORDER BY CASE dur_type
                       WHEN 'pregnancy' THEN 1
                       WHEN 'age' THEN 2
                       WHEN 'dosage' THEN 3
                       WHEN 'duration' THEN 4
                       WHEN 'elderly' THEN 5
                       WHEN 'efficacy_dup' THEN 6
                       WHEN 'split' THEN 7
                       ELSE 8
                     END ASC,
                     notice_date DESC NULLS LAST,
                     rule_key ASC
            """
            ),
            {"seq": item_seq},
        )
        .mappings()
        .all()
    )
    return [dict(r) for r in rows]


def get_drug_dur_combos(conn: Connection, item_seq: str) -> list[dict[str, Any]]:
    rows = (
        conn.execute(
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
        )
        .mappings()
        .all()
    )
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
    """병용금기 상대 성분의 실제 국내 의약품 조회 (중복 제거 + 내수 급여·임상 랭킹 우선 정렬)."""
    clauses = ["source_item_seq = :seq"]
    params: dict[str, Any] = {"seq": source_item_seq}

    if target_ingr_code and target_ingr_code.strip():
        clauses.append("target_ingr_code = :target_ingr_code")
        params["target_ingr_code"] = target_ingr_code.strip()

    if q and q.strip():
        params["q_like"] = f"%{_escape_like(q.strip())}%"
        clauses.append(
            r"(target_item_name ILIKE :q_like ESCAPE '\' "
            r"OR target_entp_name ILIKE :q_like ESCAPE '\' "
            r"OR target_ingr_kor_name ILIKE :q_like ESCAPE '\' "
            r"OR target_ingr_eng_name ILIKE :q_like ESCAPE '\')"
        )

    where_sql = "WHERE " + " AND ".join(clauses)
    total = int(
        conn.execute(
            text(
                f"SELECT COUNT(DISTINCT target_item_seq) "
                f"FROM gold.v_drug_dur_combo_drugs {where_sql}"
            ),
            params,
        ).scalar_one()
    )
    if total == 0:
        return [], 0

    params["limit"] = size
    params["offset"] = (page - 1) * size
    sql = rf"""
        WITH dedup_targets AS (
            SELECT DISTINCT ON (target_item_seq)
                   target_item_seq, target_item_name, target_entp_name, target_etc_otc_name,
                   target_edi_code, target_pay_type, target_max_price, target_item_image,
                   target_route, target_form_name, target_rank_score,
                   base_ingr_code, base_ingr_kor_name, target_ingr_code,
                   target_ingr_kor_name, target_ingr_eng_name, target_class,
                   prohibit_content, remark, notice_date
            FROM gold.v_drug_dur_combo_drugs
            {where_sql}
            ORDER BY target_item_seq,
                     (COALESCE(prohibit_content, '') !~ '\s[가-힣]$') DESC,
                     notice_date DESC NULLS LAST,
                     LENGTH(COALESCE(prohibit_content, '')) DESC,
                     target_ingr_code ASC
        )
        SELECT *
        FROM dedup_targets
        ORDER BY (COALESCE(target_item_name, '') LIKE '%수출용%') ASC,
                 (target_pay_type = '급여') DESC NULLS LAST,
                 COALESCE(target_rank_score, 0) DESC,
                 (target_route = '내복') DESC NULLS LAST,
                 target_item_name ASC,
                 target_item_seq ASC
        LIMIT :limit OFFSET :offset
    """
    rows = [dict(r) for r in conn.execute(text(sql), params).mappings().all()]
    return rows, total


def get_drugs_brief_for_dur(
    conn: Connection, item_seqs: list[str]
) -> dict[str, dict[str, Any]]:
    rows = (
        conn.execute(
            text(
                """
            SELECT item_seq, item_name, entp_name, etc_otc_name,
                   is_active_permit, edi_code, route, form_name, item_image,
                   appearance, line_front, line_back,
                   COALESCE(has_dur_split, FALSE) AS has_dur_split,
                   ingr_code, ingr_base_code, main_ingr_kor
            FROM gold.v_drug_master
            WHERE item_seq = ANY(:seqs)
            """
            ),
            {"seqs": item_seqs},
        )
        .mappings()
        .all()
    )
    return {str(r["item_seq"]): dict(r) for r in rows}


def get_combo_pairs_between_items(
    conn: Connection, item_seqs: list[str]
) -> list[dict[str, Any]]:
    """입력 품목 집합 내부의 병용금기 쌍만 정확히 조회."""
    rows = (
        conn.execute(
            text(
                """
            SELECT source_item_seq, target_item_seq, target_item_name,
                   base_ingr_code, base_ingr_kor_name,
                   target_ingr_code, target_ingr_kor_name,
                   prohibit_content, remark, notice_date
            FROM gold.v_drug_dur_combo_drugs
            WHERE source_item_seq = ANY(:seqs)
              AND target_item_seq = ANY(:seqs)
              AND source_item_seq <> target_item_seq
            ORDER BY source_item_seq ASC, target_item_seq ASC
            """
            ),
            {"seqs": item_seqs},
        )
        .mappings()
        .all()
    )
    return [dict(r) for r in rows]


def get_dur_rules_for_items(
    conn: Connection, item_seqs: list[str]
) -> list[dict[str, Any]]:
    rows = (
        conn.execute(
            text(
                """
            SELECT item_seq, dur_type, type_name, ingr_name,
                   form_name, main_ingr,
                   preg_grade, max_qty, max_dosage_term, age_base,
                   effect_group_name, series_name, prohibit_content, remark
            FROM gold.v_drug_dur_details
            WHERE item_seq = ANY(:seqs)
            ORDER BY item_seq ASC, dur_type ASC
            """
            ),
            {"seqs": item_seqs},
        )
        .mappings()
        .all()
    )
    return [dict(r) for r in rows]
