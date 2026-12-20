from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection


def get_drug_ingr_anchor(conn: Connection, item_seq: str) -> dict[str, Any] | None:
    row = (
        conn.execute(
            text(
                """
                SELECT item_seq, item_name, entp_name, ingr_code, hira_ingr_summary,
                       main_ingr_kor, pay_type, max_price, hira_spec, hira_unit,
                       consign_manufacturer, COALESCE(is_imported, FALSE) AS is_imported,
                       is_active_permit
                FROM gold.v_drug_master
                WHERE item_seq = :seq
                LIMIT 1
                """
            ),
            {"seq": item_seq},
        )
        .mappings()
        .one_or_none()
    )
    return dict(row) if row is not None else None


def get_active_peers_by_ingr_code(
    conn: Connection, ingr_code: str
) -> list[dict[str, Any]]:
    rows = (
        conn.execute(
            text(
                """
                SELECT item_seq, item_name, entp_name, pay_type, max_price,
                       hira_spec, hira_unit, consign_manufacturer,
                       COALESCE(is_imported, FALSE) AS is_imported,
                       COALESCE(is_comp_drug, FALSE) AS is_comp_drug,
                       COALESCE(is_bioeq, FALSE) AS is_bioeq,
                       COALESCE(has_active_recall, FALSE) AS has_active_recall
                FROM gold.v_drug_master
                WHERE ingr_code = :ingr_code
                  AND is_active_permit
                ORDER BY max_price ASC NULLS LAST, item_name ASC
                """
            ),
            {"ingr_code": ingr_code},
        )
        .mappings()
        .all()
    )
    return [dict(r) for r in rows]


def get_bundle_manuf_map(conn: Connection, item_seqs: list[str]) -> dict[str, str]:
    """품목 목록에 대한 식약처 묶음의약품 공식 제조소(manuf_name) 일괄 조회."""
    if not item_seqs:
        return {}
    rows = (
        conn.execute(
            text(
                """
                SELECT member_item_seq, manuf_name
                FROM gold.v_drug_bundles
                WHERE member_item_seq = ANY(:seqs)
                  AND NULLIF(BTRIM(manuf_name), '') IS NOT NULL
                ORDER BY member_item_seq,
                         (member_role = 'TRUST') DESC,
                         cluster_trust_seq ASC
                """
            ),
            {"seqs": item_seqs},
        )
        .mappings()
        .all()
    )
    out: dict[str, str] = {}
    for r in rows:
        seq = str(r["member_item_seq"])
        if seq not in out and r.get("manuf_name"):
            out[seq] = str(r["manuf_name"]).strip()
    return out


def get_master_manuf_fields(
    conn: Connection, item_seqs: list[str]
) -> dict[str, dict[str, Any]]:
    if not item_seqs:
        return {}
    rows = (
        conn.execute(
            text(
                """
                SELECT item_seq, entp_name, consign_manufacturer,
                       COALESCE(is_imported, FALSE) AS is_imported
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


def get_alternative_candidate_seqs(conn: Connection, source_item_seq: str) -> list[str]:
    rows = conn.execute(
        text(
            """
            SELECT DISTINCT alt_item_seq
            FROM gold.v_drug_alternatives
            WHERE source_item_seq = :seq
            """
        ),
        {"seq": source_item_seq},
    ).all()
    return [str(r[0]) for r in rows if r[0]]


def get_drug_exclusivity_raw(conn: Connection, item_seq: str) -> dict[str, Any] | None:
    detail = (
        conn.execute(
            text(
                """
                SELECT item_seq, item_name, permit_date,
                       is_comp_drug, comp_drug_type,
                       is_new_drug, new_drug_class,
                       reexam_target, reexam_period,
                       data_protect_start_date, data_protect_end_date,
                       ingr_code, ingr_base_code
                FROM gold.v_drug_detail
                WHERE item_seq = :seq
                LIMIT 1
                """
            ),
            {"seq": item_seq},
        )
        .mappings()
        .one_or_none()
    )
    if detail is None:
        return None

    patents = [
        dict(r)
        for r in conn.execute(
            text(
                """
                SELECT patent_no, patent_type, patent_status,
                       patent_reg_date, patent_end_date, pms_end_date,
                       COALESCE(is_active_patent, FALSE) AS is_active_patent
                FROM gold.v_drug_patents
                WHERE item_seq = :seq
                ORDER BY patent_end_date ASC NULLS LAST
                """
            ),
            {"seq": item_seq},
        )
        .mappings()
        .all()
    ]

    ingr_code = detail.get("ingr_code")
    ingr_base = detail.get("ingr_base_code")
    exact_peers = 0
    base_peers = 0

    if ingr_code:
        exact_peers = int(
            conn.execute(
                text(
                    """
                    SELECT COUNT(*)
                    FROM gold.v_drug_master
                    WHERE ingr_code = :ic AND is_active_permit AND item_seq <> :seq
                    """
                ),
                {"ic": ingr_code, "seq": item_seq},
            ).scalar_one()
        )
    if ingr_base:
        base_peers = int(
            conn.execute(
                text(
                    """
                    SELECT COUNT(*)
                    FROM gold.v_drug_master
                    WHERE ingr_base_code = :ib AND is_active_permit AND item_seq <> :seq
                    """
                ),
                {"ib": ingr_base, "seq": item_seq},
            ).scalar_one()
        )

    return {
        "detail": dict(detail),
        "patents": patents,
        "exact_peers": exact_peers,
        "base_peers": base_peers,
    }
