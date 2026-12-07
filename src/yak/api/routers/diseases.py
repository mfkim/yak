import math
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import text

from yak.api.deps import DbConn
from yak.api.schemas import (
    DiseaseDrugItem,
    DiseaseDrugsResponse,
    DiseaseItem,
    DiseaseSearchResponse,
    PageMeta,
)

router = APIRouter(prefix="/diseases", tags=["Diseases (KCD)"])


@router.get("/search", response_model=DiseaseSearchResponse)
def search_diseases(
    conn: DbConn,
    q: str = Query(
        ..., min_length=1, description="상병코드(예: I10) 또는 상병명·동의어"
    ),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
) -> DiseaseSearchResponse:
    kw = q.strip()
    params: dict[str, Any] = {
        "kw_exact": kw.upper(),
        "kw_prefix": f"{kw}%",
        "kw_like": f"%{kw}%",
        "limit": size,
        "offset": (page - 1) * size,
    }
    where_sql = """
        WHERE sick_cd ILIKE :kw_prefix
           OR sick_kor_name ILIKE :kw_like
           OR sick_eng_name ILIKE :kw_like
           OR synonyms_kor ILIKE :kw_like
    """

    total = int(
        conn.execute(
            text(f"SELECT COUNT(*) FROM hira_disease_master {where_sql}"),
            params,
        ).scalar_one()
    )
    rows = (
        conn.execute(
            text(
                f"""
                SELECT
                    sick_cd, sick_cat3, sick_kor_name, sick_eng_name,
                    synonyms_kor, alias_count, complete_yn, med_type
                FROM hira_disease_master
                {where_sql}
                ORDER BY
                    CASE
                        WHEN UPPER(sick_cd) = :kw_exact THEN 0
                        WHEN sick_cd ILIKE :kw_prefix THEN 1
                        WHEN sick_kor_name ILIKE :kw_prefix THEN 2
                        ELSE 3
                    END,
                    sick_cd
                LIMIT :limit OFFSET :offset
                """
            ),
            params,
        )
        .mappings()
        .all()
    )

    total_pages = math.ceil(total / size) if total > 0 else 0
    return DiseaseSearchResponse(
        meta=PageMeta(total=total, page=page, size=size, total_pages=total_pages),
        items=[DiseaseItem.model_validate(dict(r)) for r in rows],
    )


@router.get("/{sick_cd}/drugs", response_model=DiseaseDrugsResponse)
def get_drugs_by_disease(
    conn: DbConn,
    sick_cd: str,
    cancel_name: str | None = Query(
        "정상", description="허가상태 필터 ('ALL' 시 전체)"
    ),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
) -> DiseaseDrugsResponse:
    code = sick_cd.strip().upper()
    disease_row = (
        conn.execute(
            text(
                """
                SELECT sick_cd,
                       sick_cat3,
                       sick_kor_name,
                       sick_eng_name,
                       synonyms_kor,
                       alias_count,
                       complete_yn,
                       med_type
                FROM hira_disease_master
                WHERE UPPER(sick_cd) = :code
                """
            ),
            {"code": code},
        )
        .mappings()
        .first()
    )
    if disease_row is None:
        raise HTTPException(status_code=404, detail=f"Disease code not found: {code}")

    params: dict[str, Any] = {
        "code": disease_row["sick_cd"],
        "limit": size,
        "offset": (page - 1) * size,
    }
    cancel_sql = ""
    if cancel_name and cancel_name.upper() != "ALL":
        cancel_sql = "AND m.cancel_name = :cancel_name"
        params["cancel_name"] = cancel_name

    total = int(
        conn.execute(
            text(
                f"""
                SELECT COUNT(*)
                FROM v_drug_diseases d
                JOIN v_drug_master m ON m.item_seq = d.item_seq
                WHERE d.sick_cd = :code {cancel_sql}
                """
            ),
            params,
        ).scalar_one()
    )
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
                    m.has_active_recall, m.has_monograph, m.disease_link_count,
                    m.item_permit_date,
                    d.matched_term, d.match_source, d.match_score
                FROM v_drug_diseases d
                JOIN v_drug_master m ON m.item_seq = d.item_seq
                WHERE d.sick_cd = :code {cancel_sql}
                ORDER BY d.match_score DESC, m.item_name ASC
                LIMIT :limit OFFSET :offset
                """
            ),
            params,
        )
        .mappings()
        .all()
    )

    total_pages = math.ceil(total / size) if total > 0 else 0
    return DiseaseDrugsResponse(
        disease=DiseaseItem.model_validate(dict(disease_row)),
        meta=PageMeta(total=total, page=page, size=size, total_pages=total_pages),
        items=[DiseaseDrugItem.model_validate(dict(r)) for r in rows],
    )
