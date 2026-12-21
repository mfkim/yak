from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection

SITEMAP_DRUG_SHARD_SIZE = 5000


def fetch_seo_drug(conn: Connection, item_seq: str) -> dict[str, Any] | None:
    """SEO 메타 · OG · JSON-LD(Drug) 생성용 품목 핵심 요약 조회 (gold 전용)."""
    row = (
        conn.execute(
            text(
                """
                SELECT d.item_seq,
                       d.item_name,
                       d.item_eng_name,
                       d.entp_name,
                       d.etc_otc_name,
                       d.cancel_status,
                       d.is_active_permit,
                       d.permit_date,
                       d.change_date,
                       d.edi_code,
                       d.pay_type,
                       d.max_price,
                       d.hira_spec,
                       d.hira_unit,
                       d.hira_ingr_summary,
                       d.main_ingr_kor,
                       d.main_ingr_eng,
                       d.form_name,
                       d.route,
                       d.class_name,
                       d.atc_code,
                       d.atc_name,
                       d.item_image,
                       d.big_image_url,
                       g.efficacy_text AS efficacy_summary
                FROM gold.v_drug_detail d
                LEFT JOIN gold.v_drug_easy_guide g ON g.item_seq = d.item_seq
                WHERE d.item_seq = :item_seq
                LIMIT 1
                """
            ),
            {"item_seq": item_seq},
        )
        .mappings()
        .first()
    )
    return dict(row) if row else None


def fetch_seo_company(conn: Connection, identifier: str) -> dict[str, Any] | None:
    """제약사 상세 SEO 메타용 법인·업체 요약 조회 (gold 전용)."""
    raw = identifier.strip()
    if not raw:
        return None
    digits = "".join(ch for ch in raw if ch.isdigit())
    is_biz = len(digits) == 10 and raw.replace("-", "").isdigit()

    if is_biz:
        where_sql = "REGEXP_REPLACE(COALESCE(biz_reg_no, ''), '[^0-9]', '', 'g') = :key"
        param = digits
    else:
        where_sql = "BTRIM(entp_name) = :key"
        param = raw

    row = (
        conn.execute(
            text(
                f"""
                SELECT MAX(NULLIF(REGEXP_REPLACE(COALESCE(biz_reg_no, ''), '[^0-9]', '', 'g'), '')) AS biz_reg_no,
                       MIN(BTRIM(entp_name)) FILTER (WHERE is_active_permit) AS active_entp_name,
                       MIN(BTRIM(entp_name)) AS any_entp_name,
                       COUNT(*)::INTEGER AS total_drugs,
                       COUNT(*) FILTER (WHERE is_active_permit)::INTEGER AS active_drugs,
                       MAX(GREATEST(change_date, permit_date)) AS lastmod
                FROM gold.v_drug_master
                WHERE {where_sql}
                """
            ),
            {"key": param},
        )
        .mappings()
        .first()
    )
    if not row or int(row["total_drugs"] or 0) == 0:
        return None
    return {
        "biz_reg_no": row["biz_reg_no"],
        "display_name": row["active_entp_name"] or row["any_entp_name"] or raw,
        "total_drugs": int(row["total_drugs"]),
        "active_drugs": int(row["active_drugs"]),
        "lastmod": row["lastmod"],
    }


def fetch_active_drug_count(conn: Connection) -> int:
    """사이트맵 분할 수 계산용 정상 유통 품목 총 건수."""
    return int(
        conn.execute(
            text("SELECT COUNT(*) FROM gold.v_drug_master WHERE is_active_permit")
        ).scalar_one()
    )


def fetch_sitemap_drugs_shard(
    conn: Connection,
    *,
    page: int,
    shard_size: int = SITEMAP_DRUG_SHARD_SIZE,
) -> list[tuple[str, date | None]]:
    """정상 유통 품목 사이트맵 분할 페이지 조회 (gold.v_drug_master)."""
    offset = (page - 1) * shard_size
    rows = conn.execute(
        text(
            """
            SELECT item_seq,
                   COALESCE(GREATEST(change_date, permit_date), permit_date) AS lastmod
            FROM gold.v_drug_master
            WHERE is_active_permit
            ORDER BY item_seq ASC
            LIMIT :limit OFFSET :offset
            """
        ),
        {"limit": shard_size, "offset": offset},
    ).all()
    return [(str(r[0]), r[1]) for r in rows]


def fetch_sitemap_companies(
    conn: Connection,
    *,
    limit: int = 5000,
) -> list[tuple[str, date | None]]:
    """정상 허가 품목을 보유한 제약사 식별자 목록 조회."""
    rows = conn.execute(
        text(
            """
            SELECT COALESCE(
                       NULLIF(REGEXP_REPLACE(COALESCE(biz_reg_no, ''), '[^0-9]', '', 'g'), ''),
                       BTRIM(entp_name)
                   ) AS company_key,
                   MAX(COALESCE(GREATEST(change_date, permit_date), permit_date)) AS lastmod
            FROM gold.v_drug_master
            WHERE is_active_permit
              AND NULLIF(BTRIM(entp_name), '') IS NOT NULL
            GROUP BY 1
            ORDER BY COUNT(*) DESC, 1 ASC
            LIMIT :limit
            """
        ),
        {"limit": limit},
    ).all()
    return [(str(r[0]), r[1]) for r in rows if r[0]]
