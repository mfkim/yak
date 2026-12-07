import math
from typing import Any

from fastapi import APIRouter, Query
from sqlalchemy import text

from yak.api.deps import DbConn
from yak.api.schemas import (
    PageMeta,
    PillIdentifyResponse,
    PillItem,
    PillOptionsResponse,
)

router = APIRouter(prefix="/pills", tags=["Pill Identification"])


@router.get("/options", response_model=PillOptionsResponse)
def get_pill_options(conn: DbConn) -> PillOptionsResponse:
    shapes = [
        str(r[0])
        for r in conn.execute(
            text(
                """
                SELECT DISTINCT drug_shape
                FROM mv_drug_master
                WHERE cancel_name = '정상'
                  AND drug_shape IS NOT NULL
                ORDER BY drug_shape
                """
            )
        ).all()
    ]
    colors = [
        str(r[0])
        for r in conn.execute(
            text(
                """
                SELECT DISTINCT col
                FROM (SELECT color_class1 AS col
                      FROM mv_drug_master
                      WHERE cancel_name = '정상'
                        AND color_class1 IS NOT NULL
                      UNION
                      SELECT color_class2 AS col
                      FROM mv_drug_master
                      WHERE cancel_name = '정상'
                        AND color_class2 IS NOT NULL) t
                ORDER BY col
                """
            )
        ).all()
    ]
    lines = [
        str(r[0])
        for r in conn.execute(
            text(
                """
                SELECT DISTINCT ln
                FROM (SELECT line_front AS ln
                      FROM mv_drug_master
                      WHERE cancel_name = '정상'
                        AND line_front IS NOT NULL
                      UNION
                      SELECT line_back AS ln
                      FROM mv_drug_master
                      WHERE cancel_name = '정상'
                        AND line_back IS NOT NULL) t
                ORDER BY ln
                """
            )
        ).all()
    ]
    return PillOptionsResponse(shapes=shapes, colors=colors, lines=lines)


@router.get("/identify", response_model=PillIdentifyResponse)
def identify_pills(
    conn: DbConn,
    shape: str | None = Query(None, description="모양 (예: 원형, 타원형, 장방형)"),
    color: str | None = Query(None, description="색상 (예: 하양, 노랑, 분홍)"),
    imprint: str | None = Query(None, description="앞/뒤 각인 문자"),
    line: str | None = Query(None, description="분할선 (+, - 등)"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
) -> PillIdentifyResponse:
    conditions = [
        "cancel_name = '정상'",
        "(drug_shape IS NOT NULL OR item_image IS NOT NULL)",
    ]
    params: dict[str, Any] = {}

    if shape and shape.strip():
        conditions.append("drug_shape = :shape")
        params["shape"] = shape.strip()

    if color and color.strip():
        conditions.append("(color_class1 = :color OR color_class2 = :color)")
        params["color"] = color.strip()

    if imprint and imprint.strip():
        conditions.append("(print_front ILIKE :imprint OR print_back ILIKE :imprint)")
        params["imprint"] = f"%{imprint.strip()}%"

    if line and line.strip():
        conditions.append("(line_front = :line OR line_back = :line)")
        params["line"] = line.strip()

    where_sql = f"WHERE {' AND '.join(conditions)}"
    total = int(
        conn.execute(
            text(f"SELECT COUNT(*) FROM mv_drug_master {where_sql}"),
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
                    item_seq, item_name, entp_name, etc_otc_code, item_image,
                    drug_shape, color_class1, color_class2,
                    print_front, print_back, line_front, line_back,
                    leng_long, leng_short, thick, class_name
                FROM mv_drug_master
                {where_sql}
                ORDER BY (item_image IS NOT NULL) DESC, item_name ASC
                LIMIT :limit OFFSET :offset
                """
            ),
            params,
        )
        .mappings()
        .all()
    )

    total_pages = math.ceil(total / size) if total > 0 else 0
    return PillIdentifyResponse(
        meta=PageMeta(total=total, page=page, size=size, total_pages=total_pages),
        items=[PillItem.model_validate(dict(r)) for r in rows],
    )
