from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection

SUGGESTED_QUERIES = [
    "리피토",
    "로수젯",
    "케이캡",
    "노바스크",
    "메트포르민",
    "아스피린",
    "타이레놀",
]


def fetch_filter_meta(conn: Connection) -> dict[str, Any]:
    """홈 화면 통계 · 최신 기준일 · 드롭다운 필터 옵션 일괄 조회."""
    counts_row = (
        conn.execute(
            text(
                """
            SELECT COUNT(*) AS total_drugs,
                   COUNT(*) FILTER (WHERE is_active_permit) AS active_permits,
                   COUNT(*) FILTER (WHERE NOT is_active_permit) AS inactive_permits,
                   COUNT(*) FILTER (WHERE has_pill_ident) AS with_pill_ident,
                   COUNT(*) FILTER (WHERE has_easy_guide) AS with_easy_guide,
                   COUNT(*) FILTER (WHERE has_monograph) AS with_monograph,
                   COUNT(*) FILTER (WHERE has_active_recall) AS with_active_recall,
                   MAX(permit_date) AS latest_permit_date,
                   MAX(change_date) AS latest_change_date,
                   MAX(price_apply_date) AS latest_price_apply_date
            FROM gold.v_drug_master
            """
            )
        )
        .mappings()
        .one()
    )

    safety_dates_row = (
        conn.execute(
            text(
                """
            SELECT (SELECT MAX(command_date) FROM gold.v_drug_recalls) AS latest_recall_date,
                   (SELECT MAX(report_date) FROM gold.v_drug_supply_shortages) AS latest_shortage_date,
                   (SELECT MAX(notice_date) FROM gold.v_safety_letters) AS latest_safety_letter_date
            """
            )
        )
        .mappings()
        .one()
    )

    etc_otc_names = [
        str(r[0])
        for r in conn.execute(
            text(
                """
                SELECT etc_otc_name
                FROM gold.v_drug_master
                WHERE etc_otc_name IS NOT NULL AND BTRIM(etc_otc_name) <> ''
                GROUP BY etc_otc_name
                ORDER BY COUNT(*) DESC
                LIMIT 20
                """
            )
        ).all()
    ]

    # DB에서 비급여 품목은 pay_type IS NULL로 저장되므로 COALESCE로 '비급여' 포함
    pay_types = [
        str(r[0])
        for r in conn.execute(
            text(
                """
                SELECT COALESCE(NULLIF(BTRIM(pay_type), ''), '비급여') AS pay_label
                FROM gold.v_drug_master
                GROUP BY 1
                ORDER BY COUNT(*) DESC
                LIMIT 20
                """
            )
        ).all()
    ]

    cancel_statuses = [
        str(r[0])
        for r in conn.execute(
            text(
                """
                SELECT cancel_status
                FROM gold.v_drug_master
                WHERE cancel_status IS NOT NULL AND BTRIM(cancel_status) <> ''
                GROUP BY cancel_status
                ORDER BY COUNT(*) DESC
                LIMIT 20
                """
            )
        ).all()
    ]

    # mv_drug_master의 has_pill_ident 부분 인덱스 활용
    drug_shapes = [
        str(r[0])
        for r in conn.execute(
            text(
                """
                SELECT drug_shape
                FROM gold.v_drug_master
                WHERE has_pill_ident
                  AND drug_shape IS NOT NULL
                  AND BTRIM(drug_shape) <> ''
                GROUP BY drug_shape
                ORDER BY COUNT(*) DESC
                LIMIT 30
                """
            )
        ).all()
    ]

    colors = [
        str(r[0])
        for r in conn.execute(
            text(
                """
                SELECT color_val
                FROM (
                    SELECT BTRIM(val) AS color_val
                    FROM gold.v_drug_master,
                         LATERAL regexp_split_to_table(COALESCE(color_front, ''), '[,\\s]+') AS val
                    WHERE has_pill_ident AND color_front IS NOT NULL
                ) t
                WHERE color_val <> ''
                GROUP BY color_val
                ORDER BY COUNT(*) DESC
                LIMIT 30
                """
            )
        ).all()
    ]

    dosage_forms = [
        str(r[0])
        for r in conn.execute(
            text(
                """
                SELECT dosage_form_name
                FROM gold.v_drug_ident
                WHERE dosage_form_name IS NOT NULL AND BTRIM(dosage_form_name) <> ''
                GROUP BY dosage_form_name
                ORDER BY COUNT(*) DESC
                LIMIT 30
                """
            )
        ).all()
    ]

    routes = [
        str(r[0])
        for r in conn.execute(
            text(
                """
                SELECT route
                FROM gold.v_drug_master
                WHERE route IS NOT NULL AND BTRIM(route) <> ''
                GROUP BY route
                ORDER BY COUNT(*) DESC
                LIMIT 20
                """
            )
        ).all()
    ]

    return {
        "counts": {
            "total_drugs": int(counts_row["total_drugs"]),
            "active_permits": int(counts_row["active_permits"]),
            "inactive_permits": int(counts_row["inactive_permits"]),
            "with_pill_ident": int(counts_row["with_pill_ident"]),
            "with_easy_guide": int(counts_row["with_easy_guide"]),
            "with_monograph": int(counts_row["with_monograph"]),
            "with_active_recall": int(counts_row["with_active_recall"]),
        },
        "options": {
            "etc_otc_names": etc_otc_names,
            "pay_types": pay_types,
            "cancel_statuses": cancel_statuses,
            "drug_shapes": drug_shapes,
            "colors": colors,
            "dosage_forms": dosage_forms,
            "routes": routes,
        },
        "suggested_queries": list(SUGGESTED_QUERIES),
        "latest_permit_date": counts_row["latest_permit_date"],
        "latest_change_date": counts_row["latest_change_date"],
        "latest_price_apply_date": counts_row["latest_price_apply_date"],
        "latest_recall_date": safety_dates_row["latest_recall_date"],
        "latest_shortage_date": safety_dates_row["latest_shortage_date"],
        "latest_safety_letter_date": safety_dates_row["latest_safety_letter_date"],
    }
