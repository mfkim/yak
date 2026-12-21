from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection

_GROUP_KEY_SQL = (
    "COALESCE("
    "NULLIF(REGEXP_REPLACE(COALESCE(d.biz_reg_no, ''), '[^0-9A-Za-z]', '', 'g'), ''), "
    "'entp:' || BTRIM(d.entp_name)"
    ")"
)


def fetch_company_directory_agg(conn: Connection) -> list[dict[str, Any]]:
    """사업자등록번호(미기재 시 원문 업체명) 기준 전체 제약사 포트폴리오 집계."""
    rows = (
        conn.execute(
            text(
                f"""
                WITH base AS (
                    SELECT {_GROUP_KEY_SQL} AS raw_group_key,
                           NULLIF(REGEXP_REPLACE(COALESCE(d.biz_reg_no, ''), '[^0-9A-Za-z]', '', 'g'), '') AS biz_reg_no,
                           d.item_seq,
                           BTRIM(d.entp_name) AS entp_name,
                           NULLIF(BTRIM(d.entp_eng_name), '') AS entp_eng_name,
                           NULLIF(BTRIM(d.entp_no), '') AS entp_no,
                           d.is_active_permit,
                           d.etc_otc_name,
                           d.pay_type,
                           d.permit_date,
                           NULLIF(BTRIM(d.class_name), '') AS class_name,
                           COALESCE(d.is_new_drug, FALSE) AS is_new_drug,
                           COALESCE(d.is_comp_drug, FALSE) AS is_comp_drug,
                           COALESCE(d.has_active_recall, FALSE) AS has_active_recall
                    FROM gold.v_drug_master d
                    WHERE NULLIF(BTRIM(d.entp_name), '') IS NOT NULL
                ),
                class_ranked AS (
                    SELECT raw_group_key,
                           class_name,
                           ROW_NUMBER() OVER (
                               PARTITION BY raw_group_key
                               ORDER BY COUNT(*) DESC, class_name ASC
                           ) AS rn
                    FROM base
                    WHERE is_active_permit AND class_name IS NOT NULL
                    GROUP BY raw_group_key, class_name
                ),
                name_ranked AS (
                    SELECT raw_group_key,
                           entp_name,
                           ROW_NUMBER() OVER (
                               PARTITION BY raw_group_key
                               ORDER BY COUNT(*) FILTER (WHERE is_active_permit) DESC,
                                        COUNT(*) DESC,
                                        entp_name ASC
                           ) AS rn
                    FROM base
                    GROUP BY raw_group_key, entp_name
                )
                SELECT b.raw_group_key,
                       MAX(b.biz_reg_no) AS biz_reg_no,
                       nr.entp_name AS primary_entp_name,
                       ARRAY_AGG(DISTINCT b.entp_name ORDER BY b.entp_name) AS entp_names,
                       COALESCE(
                           MAX(b.entp_eng_name) FILTER (WHERE b.is_active_permit),
                           MAX(b.entp_eng_name)
                       ) AS entp_eng_name,
                       COUNT(DISTINCT b.entp_no)::INTEGER AS entp_no_count,
                       COUNT(*) FILTER (WHERE b.is_active_permit)::INTEGER AS active_permit_count,
                       COUNT(*) FILTER (WHERE NOT b.is_active_permit)::INTEGER AS inactive_permit_count,
                       COUNT(*) FILTER (
                           WHERE b.is_active_permit AND b.etc_otc_name = '전문의약품'
                       )::INTEGER AS etc_count,
                       COUNT(*) FILTER (
                           WHERE b.is_active_permit AND b.etc_otc_name = '일반의약품'
                       )::INTEGER AS otc_count,
                       COUNT(*) FILTER (
                           WHERE b.is_active_permit AND b.pay_type = '급여'
                       )::INTEGER AS reimbursed_count,
                       COUNT(*) FILTER (
                           WHERE b.is_active_permit AND b.is_new_drug
                       )::INTEGER AS new_drug_count,
                       COUNT(*) FILTER (
                           WHERE b.is_active_permit AND b.is_comp_drug
                       )::INTEGER AS comp_drug_count,
                       COUNT(*) FILTER (
                           WHERE b.is_active_permit
                             AND b.permit_date >= (CURRENT_DATE - INTERVAL '3 years')::DATE
                       )::INTEGER AS recent_3y_permit_count,
                       COALESCE(
                           BOOL_OR(b.is_active_permit AND b.has_active_recall),
                           FALSE
                       ) AS has_active_recall,
                       cr.class_name AS top_class_name
                FROM base b
                JOIN name_ranked nr
                  ON nr.raw_group_key = b.raw_group_key AND nr.rn = 1
                LEFT JOIN class_ranked cr
                  ON cr.raw_group_key = b.raw_group_key AND cr.rn = 1
                GROUP BY b.raw_group_key, nr.entp_name, cr.class_name
                """
            )
        )
        .mappings()
        .all()
    )
    return [dict(r) for r in rows]


def fetch_active_cmo_links_raw(conn: Connection) -> list[dict[str, Any]]:
    """정상 유통 품목 중 묶음의약품 제조소 또는 위탁제조원이 등록된 품목의 제조·소유 관계 조회."""
    rows = (
        conn.execute(
            text(
                f"""
                WITH active_owners AS (
                    SELECT d.item_seq,
                           {_GROUP_KEY_SQL} AS owner_raw_key,
                           BTRIM(d.entp_name) AS owner_entp_name,
                           d.consign_manufacturer
                    FROM gold.v_drug_master d
                    WHERE d.is_active_permit
                      AND NULLIF(BTRIM(d.entp_name), '') IS NOT NULL
                ),
                bundle_manufs AS (
                    SELECT DISTINCT ON (b.member_item_seq)
                           b.member_item_seq AS item_seq,
                           NULLIF(BTRIM(b.manuf_name), '') AS bundle_manuf_name,
                           b.cluster_trust_seq
                    FROM gold.v_drug_bundles b
                    WHERE b.member_is_active_permit
                      AND (
                          NULLIF(BTRIM(b.manuf_name), '') IS NOT NULL
                          OR b.cluster_trust_seq IS NOT NULL
                      )
                    ORDER BY b.member_item_seq,
                             (NULLIF(BTRIM(b.manuf_name), '') IS NOT NULL) DESC,
                             (b.member_role = 'TRUST') DESC,
                             b.cluster_trust_seq ASC
                )
                SELECT ao.item_seq,
                       ao.owner_raw_key,
                       ao.owner_entp_name,
                       ao.consign_manufacturer,
                       bm.bundle_manuf_name,
                       bm.cluster_trust_seq,
                       trust_ao.owner_raw_key AS trust_owner_raw_key
                FROM active_owners ao
                LEFT JOIN bundle_manufs bm ON bm.item_seq = ao.item_seq
                LEFT JOIN active_owners trust_ao
                  ON trust_ao.item_seq = bm.cluster_trust_seq
                WHERE NULLIF(BTRIM(ao.consign_manufacturer), '') IS NOT NULL
                   OR bm.item_seq IS NOT NULL
                """
            )
        )
        .mappings()
        .all()
    )
    return [dict(r) for r in rows]


def fetch_company_own_drugs(
    conn: Connection, *, entp_names: list[str]
) -> list[dict[str, Any]]:
    """특정 업체의 전체 보유 허가 품목(정상 + 취하) 상세 메타 조회 (LATERAL 조인 프루닝 유지)."""
    if not entp_names:
        return []
    rows = (
        conn.execute(
            text(
                f"""
                SELECT {_GROUP_KEY_SQL} AS raw_group_key,
                       d.item_seq,
                       d.item_name,
                       BTRIM(d.entp_name) AS entp_name,
                       d.etc_otc_name,
                       d.is_active_permit,
                       d.cancel_status,
                       d.permit_date,
                       d.cancel_date,
                       d.edi_code,
                       d.pay_type,
                       d.max_price,
                       NULLIF(BTRIM(d.kfdc_class_no), '') AS kfdc_class_no,
                       NULLIF(BTRIM(d.class_name), '') AS class_name,
                       d.hira_ingr_summary,
                       d.main_ingr_kor,
                       d.item_image,
                       d.route,
                       d.form_name,
                       d.consign_manufacturer,
                       COALESCE(d.is_imported, FALSE) AS is_imported,
                       COALESCE(d.is_new_drug, FALSE) AS is_new_drug,
                       COALESCE(d.is_comp_drug, FALSE) AS is_comp_drug,
                       COALESCE(d.is_bioeq, FALSE) AS is_bioeq,
                       COALESCE(d.patent_count, 0) AS patent_count,
                       d.data_protect_end_date,
                       COALESCE(d.recall_count, 0) AS recall_count,
                       COALESCE(d.has_active_recall, FALSE) AS has_active_recall,
                       d.latest_recall_date,
                       COALESCE(d.supply_shortage_count, 0) AS supply_shortage_count,
                       COALESCE(d.has_recent_supply_shortage, FALSE) AS has_recent_supply_shortage,
                       d.latest_supply_shortage_date,
                       COALESCE(d.is_supply_report_target, FALSE) AS is_supply_report_target,
                       COALESCE(d.admin_disposition_count, 0) AS admin_disposition_count,
                       COALESCE(d.has_active_admin_disposition, FALSE) AS has_active_admin_disposition,
                       COALESCE(d.rank_score, 0) AS rank_score
                FROM gold.v_drug_master d
                WHERE BTRIM(d.entp_name) = ANY(:entp_names)
                """
            ),
            {"entp_names": entp_names},
        )
        .mappings()
        .all()
    )
    return [dict(r) for r in rows]


def fetch_cmo_drugs_by_seqs(
    conn: Connection, *, item_seqs: list[str]
) -> list[dict[str, Any]]:
    """수탁(CMO) 생산 대상 타사 품목들의 카드·약효군·고객사 요약 정보 일괄 조회."""
    if not item_seqs:
        return []
    rows = (
        conn.execute(
            text(
                """
                WITH b_plant AS (
                    SELECT DISTINCT ON (b.member_item_seq)
                           b.member_item_seq AS item_seq,
                           NULLIF(BTRIM(b.manuf_name), '') AS manuf_name
                    FROM gold.v_drug_bundles b
                    WHERE b.member_item_seq = ANY(:seqs)
                      AND NULLIF(BTRIM(b.manuf_name), '') IS NOT NULL
                    ORDER BY b.member_item_seq, (b.member_role = 'TRUST') DESC
                )
                SELECT m.item_seq,
                       m.item_name,
                       BTRIM(m.entp_name) AS entp_name,
                       m.etc_otc_name,
                       m.is_active_permit,
                       m.cancel_status,
                       m.permit_date,
                       m.edi_code,
                       m.pay_type,
                       m.max_price,
                       NULLIF(BTRIM(m.kfdc_class_no), '') AS kfdc_class_no,
                       NULLIF(BTRIM(m.class_name), '') AS class_name,
                       m.hira_ingr_summary,
                       m.main_ingr_kor,
                       m.item_image,
                       m.route,
                       m.form_name,
                       COALESCE(m.is_new_drug, FALSE) AS is_new_drug,
                       COALESCE(m.is_comp_drug, FALSE) AS is_comp_drug,
                       COALESCE(m.is_bioeq, FALSE) AS is_bioeq,
                       COALESCE(m.has_active_recall, FALSE) AS has_active_recall,
                       COALESCE(m.has_recent_supply_shortage, FALSE) AS has_recent_supply_shortage,
                       COALESCE(m.rank_score, 0) AS rank_score,
                       bp.manuf_name AS bundle_manuf_name
                FROM gold.v_drug_master m
                LEFT JOIN b_plant bp ON bp.item_seq = m.item_seq
                WHERE m.item_seq = ANY(:seqs)
                """
            ),
            {"seqs": item_seqs},
        )
        .mappings()
        .all()
    )
    return [dict(r) for r in rows]
