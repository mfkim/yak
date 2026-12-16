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
    """상병코드·상병명·동의어 계층 검색 (하위/상위 매핑 의약품이 존재하는 활성 상병 사전 조회)."""
    q_clean = q.strip()
    esc = _escape_like(q_clean)
    cte_sql = """
        WITH mapped_codes AS (
            SELECT disease_code,
                   disease_cat3,
                   COUNT(*)::INTEGER AS direct_cnt
            FROM gold.v_drug_diseases
            GROUP BY disease_code, disease_cat3
        ),
        matched_dm AS (
            SELECT dm.disease_code,
                   dm.disease_cat3,
                   dm.disease_kor_name,
                   dm.disease_eng_name,
                   (COALESCE(dm.complete_flag, 'Y') <> 'N') AS is_complete_code,
                   COALESCE(mc_exact.direct_cnt, 0) AS direct_cnt
            FROM gold.v_disease_master dm
            LEFT JOIN mapped_codes mc_exact
              ON mc_exact.disease_code = dm.disease_code
            WHERE (
                dm.disease_code ILIKE :q_prefix ESCAPE '\'
                OR dm.disease_kor_name ILIKE :q_like ESCAPE '\'
                OR dm.disease_eng_name ILIKE :q_like ESCAPE '\'
                OR dm.synonyms_kor ILIKE :q_like ESCAPE '\'
            )
              AND LENGTH(dm.disease_code) >= 3
              AND EXISTS (
                  SELECT 1
                  FROM mapped_codes mc
                  WHERE mc.disease_cat3 = dm.disease_cat3
                    AND (
                        mc.disease_code LIKE dm.disease_code || '%'
                        OR (LENGTH(mc.disease_code) >= 3 AND dm.disease_code LIKE mc.disease_code || '%')
                    )
              )
        )
    """
    params: dict[str, Any] = {
        "q_exact": q_clean.upper(),
        "q_prefix": f"{esc}%",
        "q_like": f"%{esc}%",
        "limit": size,
        "offset": (page - 1) * size,
    }

    total = int(
        conn.execute(
            text(cte_sql + "SELECT COUNT(*) FROM matched_dm"), params
        ).scalar_one()
    )
    if total == 0:
        return [], 0

    page_sql = (
        cte_sql
        + """
        , paged AS (
            SELECT *
            FROM matched_dm
            ORDER BY
                CASE
                    WHEN UPPER(disease_code) = :q_exact THEN 0
                    WHEN disease_code ILIKE :q_prefix ESCAPE '\' THEN 1
                    WHEN direct_cnt > 0 THEN 2
                    ELSE 3
                END ASC,
                (direct_cnt > 0) DESC,
                LENGTH(disease_code) ASC,
                direct_cnt DESC,
                disease_code ASC
            LIMIT :limit OFFSET :offset
        )
        SELECT p.disease_code,
               p.disease_cat3,
               p.disease_kor_name,
               p.disease_eng_name,
               p.is_complete_code,
               COUNT(DISTINCT d.item_seq)::INTEGER AS drug_count
        FROM paged p
        JOIN gold.v_drug_diseases d
          ON d.disease_cat3 = p.disease_cat3
         AND (
             d.disease_code LIKE p.disease_code || '%'
             OR (LENGTH(d.disease_code) >= 3 AND p.disease_code LIKE d.disease_code || '%')
         )
        GROUP BY p.disease_code, p.disease_cat3, p.disease_kor_name,
                 p.disease_eng_name, p.is_complete_code, p.direct_cnt
        ORDER BY
            CASE
                WHEN UPPER(p.disease_code) = :q_exact THEN 0
                WHEN p.disease_code ILIKE :q_prefix ESCAPE '\' THEN 1
                WHEN p.direct_cnt > 0 THEN 2
                ELSE 3
            END ASC,
            (p.direct_cnt > 0) DESC,
            LENGTH(p.disease_code) ASC,
            p.direct_cnt DESC,
            p.disease_code ASC
        """
    )
    rows = [dict(r) for r in conn.execute(text(page_sql), params).mappings().all()]
    return rows, total


def get_disease_info(conn: Connection, disease_code: str) -> dict[str, Any] | None:
    clean_code = disease_code.strip().upper()
    if len(clean_code) < 3:
        return None
    row = (
        conn.execute(
            text(
                """
                SELECT disease_code,
                       disease_kor_name,
                       disease_eng_name
                FROM gold.v_disease_master
                WHERE UPPER(disease_code) = :code
                LIMIT 1
                """
            ),
            {"code": clean_code},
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
    """특정 상병코드(하위 세부코드 및 상위 대표분류 양방향 계층 포함) 연관 의약품 역조회."""
    clean_code = disease_code.strip().upper()
    if len(clean_code) < 3:
        return [], 0

    active_clause = "AND m.is_active_permit " if active_only else ""
    cte_sql = f"""
        WITH matched_links AS (
            SELECT DISTINCT ON (m.item_seq)
                   m.item_seq,
                   m.item_name,
                   m.entp_name,
                   m.etc_otc_name,
                   m.is_active_permit,
                   m.pay_type,
                   m.max_price,
                   m.item_image,
                   m.main_ingr_kor,
                   m.main_ingr_eng,
                   m.rank_score,
                   d.disease_code AS matched_disease_code,
                   d.matched_term,
                   d.match_source,
                   d.match_score,
                   (UPPER(d.disease_code) = :code) AS is_direct_match,
                   CASE
                       WHEN UPPER(d.disease_code) = :code THEN 1
                       WHEN UPPER(d.disease_code) LIKE :code || '%' THEN 2
                       ELSE 3
                   END AS match_tier
            FROM gold.v_drug_diseases d
            JOIN gold.v_drug_master m ON m.item_seq = d.item_seq
            WHERE d.disease_cat3 = :cat3
              AND (
                  UPPER(d.disease_code) LIKE :code || '%'
                  OR (LENGTH(d.disease_code) >= 3 AND :code LIKE UPPER(d.disease_code) || '%')
              )
              {active_clause}
            ORDER BY m.item_seq,
                     CASE
                         WHEN UPPER(d.disease_code) = :code THEN 1
                         WHEN UPPER(d.disease_code) LIKE :code || '%' THEN 2
                         ELSE 3
                     END ASC,
                     LENGTH(d.disease_code) DESC
        )
    """
    params: dict[str, Any] = {
        "code": clean_code,
        "cat3": clean_code[:3],
        "limit": size,
        "offset": (page - 1) * size,
    }
    total = int(
        conn.execute(
            text(cte_sql + "SELECT COUNT(*) FROM matched_links"), params
        ).scalar_one()
    )
    if total == 0:
        return [], 0

    rows = [
        dict(r)
        for r in conn.execute(
            text(
                cte_sql
                + """
                SELECT item_seq, item_name, entp_name, etc_otc_name,
                       is_active_permit, pay_type, max_price, item_image,
                       main_ingr_kor, main_ingr_eng, matched_term, match_source,
                       match_score, matched_disease_code, is_direct_match
                FROM matched_links
                ORDER BY match_tier ASC, is_active_permit DESC, rank_score DESC, item_name ASC
                LIMIT :limit OFFSET :offset
                """
            ),
            params,
        )
        .mappings()
        .all()
    ]
    return rows, total
