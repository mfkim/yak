from collections import defaultdict
from typing import Any

from fastapi import APIRouter
from sqlalchemy import text

from yak.api.deps import DbConn
from yak.api.schemas import SafetyCheckRequest, SafetyCheckResponse, SafetySummary

router = APIRouter(prefix="/safety", tags=["Multi-Drug Safety"])


@router.post("/check", response_model=SafetyCheckResponse)
def check_multi_drug_safety(
    conn: DbConn,
    payload: SafetyCheckRequest,
) -> SafetyCheckResponse:
    unique_seqs = list(dict.fromkeys(s.strip() for s in payload.item_seqs if s.strip()))

    def _empty_response(missing_seqs: list[str]) -> SafetyCheckResponse:
        return SafetyCheckResponse(
            summary=SafetySummary(
                total_drugs=0,
                combo_count=0,
                dup_ingr_count=0,
                dup_atc4_count=0,
                dur_warning_count=0,
                active_recall_count=0,
                risk_level="LOW",
            ),
            drugs=[],
            missing_item_seqs=missing_seqs,
            combo_contraindications=[],
            duplicate_ingredients=[],
            duplicate_efficacy_groups=[],
            dur_warnings=[],
            active_recalls=[],
        )

    if not unique_seqs:
        return _empty_response([])

    drug_rows = (
        conn.execute(
            text(
                """
                SELECT
                    item_seq, item_name, entp_name, etc_otc_code, cancel_name,
                    ingr_code, ingr_base_code, hira_ingr_summary,
                    atc_code, atc_lvl4, atc_name,
                    dur_rule_count, dur_types,
                    has_active_recall, has_renal_info, has_hepatic_info
                FROM v_drug_master
                WHERE item_seq = ANY(:seqs)
                ORDER BY item_name
                """
            ),
            {"seqs": unique_seqs},
        )
        .mappings()
        .all()
    )
    drugs = [dict(r) for r in drug_rows]
    drug_by_seq = {str(d["item_seq"]): d for d in drugs}
    found_seqs = list(drug_by_seq.keys())
    missing = [s for s in unique_seqs if s not in drug_by_seq]

    if not found_seqs:
        return _empty_response(missing)

    # 1) 입력 약품 쌍 간 DUR 병용금기 검출
    combo_rows = (
        conn.execute(
            text(
                """
                SELECT DISTINCT
                    c.item_seq AS source_item_seq,
                    c.item_name AS source_item_name,
                    d.item_seq AS target_item_seq,
                    m.item_name AS target_item_name,
                    c.base_ingr_code,
                    c.base_ingr_kor_name,
                    c.target_ingr_code,
                    c.target_ingr_kor_name,
                    c.prohbt_content,
                    c.remark
                FROM mv_drug_dur_combo c
                JOIN mv_dur_ingr_drugs d ON d.dur_ingr_code = c.target_ingr_code
                JOIN mv_drug_master m ON m.item_seq = d.item_seq
                WHERE c.item_seq = ANY(:seqs)
                  AND d.item_seq = ANY(:seqs)
                  AND c.item_seq < d.item_seq
                ORDER BY c.item_seq, d.item_seq
                """
            ),
            {"seqs": found_seqs},
        )
        .mappings()
        .all()
    )
    combos = [dict(r) for r in combo_rows]

    # 2) 개별 약품 DUR 조회 (효능군중복은 다제 비교용으로 분리)
    dur_rows = (
        conn.execute(
            text(
                """
                SELECT
                    item_seq, dur_type, type_name, ingr_name,
                    effect_name, sers_name,
                    prohbt_content, remark, notification_date
                FROM v_drug_dur_details
                WHERE item_seq = ANY(:seqs)
                ORDER BY item_seq, dur_type
                """
            ),
            {"seqs": found_seqs},
        )
        .mappings()
        .all()
    )

    dur_warnings: list[dict[str, Any]] = []
    dur_eff_groups: dict[tuple[str, str], set[str]] = defaultdict(set)

    for row in dur_rows:
        item = dict(row)
        seq = str(item["item_seq"])
        item["item_name"] = drug_by_seq[seq]["item_name"]

        if item["dur_type"] == "efficacy_dup":
            eff = str(item.get("effect_name") or "").strip()
            sers = str(item.get("sers_name") or "").strip()
            if eff or sers:
                dur_eff_groups[(eff, sers)].add(seq)
        else:
            dur_warnings.append(item)

    # 3) 활성 회수·판매중지 경고
    recall_rows = (
        conn.execute(
            text("SELECT * FROM v_drug_recalls WHERE item_seq = ANY(:seqs)"),
            {"seqs": found_seqs},
        )
        .mappings()
        .all()
    )
    active_recalls = [dict(r) for r in recall_rows if r.get("is_active")]

    # 4) 동일 주성분 중복 분석 (식약처 MAIN 원료코드 기준 — 비급여·일반약·복합제 포함)
    ingr_rows = (
        conn.execute(
            text(
                """
                SELECT DISTINCT
                    item_seq,
                    COALESCE(NULLIF(TRIM(raw_code), ''), LOWER(TRIM(ingr_name))) AS ingr_key,
                    ingr_name
                FROM mfds_drug_ingredients
                WHERE item_seq = ANY(:seqs)
                  AND role = 'MAIN'
                """
            ),
            {"seqs": found_seqs},
        )
        .mappings()
        .all()
    )
    by_ingr: dict[str, dict[str, Any]] = {}
    for row in ingr_rows:
        key = str(row["ingr_key"])
        seq = str(row["item_seq"])
        bucket = by_ingr.setdefault(
            key, {"ingr_key": key, "ingr_name": str(row["ingr_name"]), "seqs": set()}
        )
        bucket["seqs"].add(seq)

    dup_ingredients = [
        {
            "ingr_key": info["ingr_key"],
            "ingr_name": info["ingr_name"],
            "drugs": [
                {
                    "item_seq": seq,
                    "item_name": drug_by_seq[seq]["item_name"],
                    "hira_ingr_summary": drug_by_seq[seq]["hira_ingr_summary"],
                }
                for seq in sorted(info["seqs"])
            ],
        }
        for info in by_ingr.values()
        if len(info["seqs"]) >= 2
    ]

    # 5) 동일 효능군 중복 분석 (식약처 DUR 효능군중복 + WHO ATC 4단계)
    dup_efficacy: list[dict[str, Any]] = []

    for (eff, sers), seqs in dur_eff_groups.items():
        if len(seqs) >= 2:
            dup_efficacy.append(
                {
                    "source": "MFDS_DUR",
                    "group_key": f"{eff} / {sers}".strip(" /"),
                    "drugs": [
                        {
                            "item_seq": seq,
                            "item_name": drug_by_seq[seq]["item_name"],
                            "atc_code": drug_by_seq[seq]["atc_code"],
                        }
                        for seq in sorted(seqs)
                    ],
                }
            )

    by_atc4: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for d in drugs:
        if d.get("atc_lvl4"):
            by_atc4[str(d["atc_lvl4"])].append(d)

    for code, grp in by_atc4.items():
        if len(grp) >= 2:
            dup_efficacy.append(
                {
                    "source": "WHO_ATC4",
                    "group_key": code,
                    "drugs": [
                        {
                            "item_seq": d["item_seq"],
                            "item_name": d["item_name"],
                            "atc_code": d["atc_code"],
                            "atc_name": d["atc_name"],
                        }
                        for d in grp
                    ],
                }
            )

    # 6) 최종 위험도 판정 (다제 충돌 vs 단일 약품 주의 분리)
    if combos or active_recalls:
        risk_level = "HIGH"
    elif dup_ingredients or dup_efficacy:
        risk_level = "MEDIUM"
    elif dur_warnings:
        risk_level = "CAUTION"
    else:
        risk_level = "LOW"

    summary = SafetySummary(
        total_drugs=len(drugs),
        combo_count=len(combos),
        dup_ingr_count=len(dup_ingredients),
        dup_atc4_count=len(dup_efficacy),
        dur_warning_count=len(dur_warnings),
        active_recall_count=len(active_recalls),
        risk_level=risk_level,
    )

    return SafetyCheckResponse(
        summary=summary,
        drugs=drugs,
        missing_item_seqs=missing,
        combo_contraindications=combos,
        duplicate_ingredients=dup_ingredients,
        duplicate_efficacy_groups=dup_efficacy,
        dur_warnings=dur_warnings,
        active_recalls=active_recalls,
    )
