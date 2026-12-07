import math
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import text

from yak.api.deps import DbConn
from yak.api.schemas import (
    DrugDetailResponse,
    DrugSearchResponse,
    DrugSuggestItem,
    DrugSummary,
    PageMeta,
)

router = APIRouter(prefix="/drugs", tags=["Drugs"])


def _ensure_drug_exists(conn: DbConn, item_seq: str) -> None:
    exists = conn.execute(
        text("SELECT 1 FROM mv_drug_master WHERE item_seq = :item_seq"),
        {"item_seq": item_seq},
    ).scalar_one_or_none()
    if exists is None:
        raise HTTPException(status_code=404, detail=f"Drug not found: {item_seq}")


@router.get("/search", response_model=DrugSearchResponse)
def search_drugs(
    conn: DbConn,
    q: str | None = Query(None, description="품목명·영문명·성분·업체·코드 검색어"),
    cancel_name: str | None = Query(
        "정상", description="허가상태 필터 ('ALL' 입력 시 전체)"
    ),
    etc_otc: str | None = Query(None, description="전문의약품 / 일반의약품"),
    pay_type: str | None = Query(None, description="급여 / 비급여 등"),
    has_monograph: bool | None = Query(None, description="FDA 모노그래프 보유 여부"),
    exclude_additive: str | None = Query(
        None, description="제외할 첨가제명 (예: 유당, 타르색소)"
    ),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
) -> DrugSearchResponse:
    conditions: list[str] = []
    params: dict[str, Any] = {}

    if cancel_name and cancel_name.upper() != "ALL":
        conditions.append("m.cancel_name = :cancel_name")
        params["cancel_name"] = cancel_name

    if etc_otc:
        conditions.append("m.etc_otc_code = :etc_otc")
        params["etc_otc"] = etc_otc

    if pay_type:
        conditions.append("m.pay_type = :pay_type")
        params["pay_type"] = pay_type

    if has_monograph is not None:
        conditions.append("m.has_monograph = :has_monograph")
        params["has_monograph"] = has_monograph

    if exclude_additive and exclude_additive.strip():
        conditions.append(
            """
            NOT EXISTS (
                SELECT 1
                FROM mfds_drug_ingredients i
                WHERE i.item_seq = m.item_seq
                  AND i.role = 'ADDITIVE'
                  AND i.ingr_name ILIKE :excl_add
            )
            """
        )
        params["excl_add"] = f"%{exclude_additive.strip()}%"

    order_clause = "ORDER BY m.item_name ASC"
    if q and q.strip():
        kw = q.strip()
        params["kw_exact"] = kw
        params["kw_prefix"] = f"{kw}%"
        params["kw_like"] = f"%{kw}%"

        fuzzy_clause = ""
        if len(kw) >= 2:
            fuzzy_clause = """
                OR :kw_exact <% m.item_name
                OR m.item_name % :kw_exact
                OR :kw_exact <% m.item_eng_name
                OR :kw_exact <% m.main_ingr_eng
            """

        conditions.append(
            f"""
            (
                m.item_seq = :kw_exact
                OR m.edi_code = :kw_exact
                OR m.atc_code ILIKE :kw_prefix
                OR m.item_name ILIKE :kw_like
                OR m.item_eng_name ILIKE :kw_like
                OR m.entp_name ILIKE :kw_like
                OR m.main_item_ingr ILIKE :kw_like
                OR m.main_ingr_eng ILIKE :kw_like
                OR m.hira_ingr_summary ILIKE :kw_like
                {fuzzy_clause}
            )
            """
        )
        order_clause = """
            ORDER BY
                CASE
                    WHEN m.item_seq = :kw_exact OR m.edi_code = :kw_exact THEN 0
                    WHEN m.item_name ILIKE :kw_prefix THEN 1
                    WHEN m.item_name ILIKE :kw_like THEN 2
                    WHEN m.main_item_ingr ILIKE :kw_like
                      OR m.main_ingr_eng ILIKE :kw_like
                      OR m.hira_ingr_summary ILIKE :kw_like
                      OR m.item_eng_name ILIKE :kw_like
                      OR m.entp_name ILIKE :kw_like THEN 3
                    ELSE 4
                END,
                GREATEST(
                    COALESCE(word_similarity(:kw_exact, m.item_name), 0),
                    COALESCE(similarity(m.item_name, :kw_exact), 0),
                    COALESCE(word_similarity(:kw_exact, COALESCE(m.main_ingr_eng, '')), 0),
                    COALESCE(word_similarity(:kw_exact, COALESCE(m.item_eng_name, '')), 0)
                ) DESC,
                LENGTH(m.item_name) ASC,
                m.item_name ASC
        """

    where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    total = int(
        conn.execute(
            text(f"SELECT COUNT(*) FROM v_drug_master m {where_sql}"),
            params,
        ).scalar_one()
    )

    params["limit"] = size
    params["offset"] = (page - 1) * size
    rows = (
        conn.execute(
            text(
                f"""
                SELECT
                    m.item_seq, m.item_name, m.item_eng_name, m.entp_name,
                    m.etc_otc_code, m.cancel_name, m.edi_code, m.pay_type,
                    m.max_price, m.ingr_code, m.hira_ingr_summary, m.main_ingr_eng,
                    m.atc_code, m.item_image, m.is_bioeq, m.is_comp_drug,
                    m.bioeq_badges, m.dur_rule_count, m.dur_combo_count,
                    m.has_active_recall, m.has_monograph, m.disease_link_count
                FROM v_drug_master m
                {where_sql}
                {order_clause}
                LIMIT :limit OFFSET :offset
                """
            ),
            params,
        )
        .mappings()
        .all()
    )

    total_pages = math.ceil(total / size) if total > 0 else 0
    return DrugSearchResponse(
        meta=PageMeta(total=total, page=page, size=size, total_pages=total_pages),
        items=[DrugSummary.model_validate(dict(r)) for r in rows],
    )


@router.get("/suggest", response_model=list[DrugSuggestItem])
def suggest_drugs(
    conn: DbConn,
    q: str = Query(..., min_length=1, description="자동완성 검색어"),
    limit: int = Query(10, ge=1, le=30),
) -> list[DrugSuggestItem]:
    kw = q.strip()
    if not kw:
        return []

    fuzzy_sql = ""
    if len(kw) >= 2:
        fuzzy_sql = "OR :kw_exact <% item_name OR :kw_exact <% main_ingr_eng"

    rows = (
        conn.execute(
            text(
                f"""
                SELECT
                    item_seq, item_name, entp_name, etc_otc_code,
                    main_ingr_eng, item_image
                FROM v_drug_master
                WHERE cancel_name = '정상'
                  AND (
                      item_name ILIKE :kw_like
                      OR item_eng_name ILIKE :kw_like
                      OR main_ingr_eng ILIKE :kw_like
                      {fuzzy_sql}
                  )
                ORDER BY
                    CASE
                        WHEN item_name ILIKE :kw_prefix THEN 0
                        WHEN item_name ILIKE :kw_like THEN 1
                        ELSE 2
                    END,
                    GREATEST(
                        COALESCE(word_similarity(:kw_exact, item_name), 0),
                        COALESCE(similarity(item_name, :kw_exact), 0),
                        COALESCE(word_similarity(:kw_exact, COALESCE(main_ingr_eng, '')), 0)
                    ) DESC,
                    LENGTH(item_name) ASC,
                    item_name ASC
                LIMIT :limit
                """
            ),
            {
                "kw_exact": kw,
                "kw_like": f"%{kw}%",
                "kw_prefix": f"{kw}%",
                "limit": limit,
            },
        )
        .mappings()
        .all()
    )
    return [DrugSuggestItem.model_validate(dict(r)) for r in rows]


@router.get("/{item_seq}", response_model=DrugDetailResponse)
def get_drug_detail(conn: DbConn, item_seq: str) -> DrugDetailResponse:
    master = (
        conn.execute(
            text("SELECT * FROM v_drug_master WHERE item_seq = :item_seq"),
            {"item_seq": item_seq},
        )
        .mappings()
        .first()
    )
    if master is None:
        raise HTTPException(status_code=404, detail=f"Drug not found: {item_seq}")

    ingredients = (
        conn.execute(
            text(
                """
                SELECT *
                FROM v_drug_ingredients
                WHERE item_seq = :item_seq
                ORDER BY role, display_order
                """
            ),
            {"item_seq": item_seq},
        )
        .mappings()
        .all()
    )
    materials = (
        conn.execute(
            text(
                """
                SELECT *
                FROM v_drug_materials
                WHERE item_seq = :item_seq
                ORDER BY seq_no
                """
            ),
            {"item_seq": item_seq},
        )
        .mappings()
        .all()
    )
    packages = (
        conn.execute(
            text(
                """
                SELECT *
                FROM v_drug_code_packages
                WHERE item_seq = :item_seq
                ORDER BY apply_start_date DESC NULLS LAST, kd_barcode
                """
            ),
            {"item_seq": item_seq},
        )
        .mappings()
        .all()
    )
    dur_details = (
        conn.execute(
            text(
                """
                SELECT *
                FROM v_drug_dur_details
                WHERE item_seq = :item_seq
                ORDER BY dur_type, notification_date DESC NULLS LAST
                """
            ),
            {"item_seq": item_seq},
        )
        .mappings()
        .all()
    )
    recalls = (
        conn.execute(
            text("SELECT * FROM v_drug_recalls WHERE item_seq = :item_seq"),
            {"item_seq": item_seq},
        )
        .mappings()
        .all()
    )

    return DrugDetailResponse(
        master=dict(master),
        ingredients=[dict(r) for r in ingredients],
        materials=[dict(r) for r in materials],
        packages=[dict(r) for r in packages],
        dur_details=[dict(r) for r in dur_details],
        recalls=[dict(r) for r in recalls],
    )


@router.get("/{item_seq}/sections")
def get_drug_sections(
    conn: DbConn,
    item_seq: str,
    group: str | None = Query(None, description="SUMMARY 또는 DETAIL"),
) -> dict[str, Any]:
    _ensure_drug_exists(conn, item_seq)
    params: dict[str, Any] = {"item_seq": item_seq}
    group_sql = ""
    if group and group.upper() in ("SUMMARY", "DETAIL"):
        group_sql = "AND section_group = :group"
        params["group"] = group.upper()

    rows = (
        conn.execute(
            text(
                f"""
                SELECT * FROM v_drug_sections
                WHERE item_seq = :item_seq {group_sql}
                ORDER BY doc_type, section_seq
                """
            ),
            params,
        )
        .mappings()
        .all()
    )
    return {"item_seq": item_seq, "count": len(rows), "items": [dict(r) for r in rows]}


@router.get("/{item_seq}/organ-dosing")
def get_drug_organ_dosing(conn: DbConn, item_seq: str) -> dict[str, Any]:
    _ensure_drug_exists(conn, item_seq)
    rows = (
        conn.execute(
            text(
                """
                SELECT *
                FROM v_drug_organ_dosing
                WHERE item_seq = :item_seq
                ORDER BY doc_type, section_seq
                """
            ),
            {"item_seq": item_seq},
        )
        .mappings()
        .all()
    )
    return {"item_seq": item_seq, "count": len(rows), "items": [dict(r) for r in rows]}


@router.get("/{item_seq}/monographs")
def get_drug_monographs(conn: DbConn, item_seq: str) -> dict[str, Any]:
    _ensure_drug_exists(conn, item_seq)
    rows = (
        conn.execute(
            text(
                """
                SELECT *
                FROM v_drug_monographs
                WHERE item_seq = :item_seq
                ORDER BY display_order
                """
            ),
            {"item_seq": item_seq},
        )
        .mappings()
        .all()
    )
    return {"item_seq": item_seq, "count": len(rows), "items": [dict(r) for r in rows]}


@router.get("/{item_seq}/guide")
def get_drug_guide(conn: DbConn, item_seq: str) -> dict[str, Any]:
    _ensure_drug_exists(conn, item_seq)
    row = (
        conn.execute(
            text("SELECT * FROM mfds_drug_guides WHERE item_seq = :item_seq"),
            {"item_seq": item_seq},
        )
        .mappings()
        .first()
    )
    return {
        "item_seq": item_seq,
        "has_guide": row is not None,
        "guide": dict(row) if row is not None else None,
    }


@router.get("/{item_seq}/alternatives")
def get_drug_alternatives(
    conn: DbConn,
    item_seq: str,
    alt_type: str | None = Query(
        None,
        description="SAME_INGR_EXACT / SAME_INGR_BASE / SAME_INGR_ATC7 / SAME_EFFICACY_ATC4",
    ),
    limit: int = Query(50, ge=1, le=200),
) -> dict[str, Any]:
    _ensure_drug_exists(conn, item_seq)
    params: dict[str, Any] = {"item_seq": item_seq, "limit": limit}
    type_sql = ""
    if alt_type:
        type_sql = "AND alt_type = :alt_type"
        params["alt_type"] = alt_type.upper()

    rows = (
        conn.execute(
            text(
                f"""
                SELECT * FROM v_drug_alternatives
                WHERE source_item_seq = :item_seq {type_sql}
                ORDER BY
                    CASE alt_type
                        WHEN 'SAME_INGR_EXACT' THEN 1
                        WHEN 'SAME_INGR_BASE' THEN 2
                        WHEN 'SAME_INGR_ATC7' THEN 3
                        ELSE 4
                    END,
                    alt_max_price ASC NULLS LAST,
                    alt_item_name ASC
                LIMIT :limit
                """
            ),
            params,
        )
        .mappings()
        .all()
    )
    return {"item_seq": item_seq, "count": len(rows), "items": [dict(r) for r in rows]}


@router.get("/{item_seq}/price-history")
def get_drug_price_history(conn: DbConn, item_seq: str) -> dict[str, Any]:
    _ensure_drug_exists(conn, item_seq)
    rows = (
        conn.execute(
            text(
                """
                SELECT *
                FROM v_drug_price_history
                WHERE item_seq = :item_seq
                ORDER BY apply_start_date DESC, edi_code
                """
            ),
            {"item_seq": item_seq},
        )
        .mappings()
        .all()
    )
    return {"item_seq": item_seq, "count": len(rows), "items": [dict(r) for r in rows]}


@router.get("/{item_seq}/interactions")
def get_drug_interactions(
    conn: DbConn,
    item_seq: str,
    drug_limit: int = Query(100, ge=1, le=300),
) -> dict[str, Any]:
    _ensure_drug_exists(conn, item_seq)
    combo_ingredients = (
        conn.execute(
            text(
                """
                SELECT *
                FROM v_drug_dur_combo
                WHERE item_seq = :item_seq
                ORDER BY notification_date DESC NULLS LAST, target_ingr_kor_name
                """
            ),
            {"item_seq": item_seq},
        )
        .mappings()
        .all()
    )
    combo_drugs = (
        conn.execute(
            text(
                """
                SELECT *
                FROM v_drug_dur_combo_drugs
                WHERE source_item_seq = :item_seq
                LIMIT :limit
                """
            ),
            {"item_seq": item_seq, "limit": drug_limit},
        )
        .mappings()
        .all()
    )
    return {
        "item_seq": item_seq,
        "ingredient_count": len(combo_ingredients),
        "drug_count": len(combo_drugs),
        "combo_ingredients": [dict(r) for r in combo_ingredients],
        "combo_drugs": [dict(r) for r in combo_drugs],
    }


@router.get("/{item_seq}/diseases")
def get_drug_diseases(conn: DbConn, item_seq: str) -> dict[str, Any]:
    _ensure_drug_exists(conn, item_seq)
    rows = (
        conn.execute(
            text(
                """
                SELECT *
                FROM v_drug_diseases
                WHERE item_seq = :item_seq
                ORDER BY match_score DESC, sick_cd
                """
            ),
            {"item_seq": item_seq},
        )
        .mappings()
        .all()
    )
    return {"item_seq": item_seq, "count": len(rows), "items": [dict(r) for r in rows]}
