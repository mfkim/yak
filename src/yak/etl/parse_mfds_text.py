from __future__ import annotations

import html
import re
import time

import pandas as pd
from sqlalchemy import text

from yak.db import get_engine, upsert_dataframe

TAG_RE = re.compile(r"<[^>]+>")
HEADING_RE = re.compile(r"^\s*(\d{1,2})\.\s*(.+?)\s*$")
RAW_CODE_RE = re.compile(r"^\[([^\]]+)\]\s*(.+)$")

RENAL_RE = re.compile(
    r"(신장애|신부전|신기능\s*장애|신기능\s*저하|신장\s*질환|"
    r"크레아티닌|CrCl|eGFR|사구체\s*여과율|혈액\s*투석|복막\s*투석|신투석)",
    re.IGNORECASE,
)
HEPATIC_RE = re.compile(
    r"(간장애|간부전|간기능\s*장애|간기능\s*저하|간경변|간질환|Child-Pugh|차일드-?퓨)",
    re.IGNORECASE,
)

# 순서가 중요함 (더 구체적인 패턴을 위쪽에 배치)
SECTION_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("WARNING", re.compile(r"(^경고$|경고|박스\s*경고)")),
    (
        "CONTRAINDICATION",
        re.compile(r"(투여하지\s*말|복용하지\s*말|사용하지\s*말|금기)"),
    ),
    (
        "CAUTION_PATIENT",
        re.compile(r"(신중히\s*투여|신중\s*투여|상의할\s*것|미리\s*상의)"),
    ),
    (
        "ADVERSE_REACTION",
        re.compile(r"(이상반응|부작용|즉시\s*중지|복용을\s*즉각\s*중지)"),
    ),
    ("INTERACTION", re.compile(r"(상호작용|병용|다음의\s*약물|함께\s*복용)")),
    ("PREGNANCY_LACTATION", re.compile(r"(임부|수유부|임신|가임여성|생식능)")),
    ("PEDIATRIC", re.compile(r"(소아|어린이)")),
    ("GERIATRIC", re.compile(r"(고령자|노인)")),
    ("LAB_EFFECT", re.compile(r"(임상검사치|검사치에의\s*영향)")),
    ("OVERDOSE", re.compile(r"(과량투여|과량\s*복용)")),
    ("ADMIN_PRECAUTION", re.compile(r"(적용상의\s*주의|투여\s*시\s*주의|조제\s*시)")),
    (
        "STORAGE_HANDLING",
        re.compile(r"(보관\s*및\s*취급|저장상의\s*주의|보관상의\s*주의)"),
    ),
    (
        "GENERAL_PRECAUTION",
        re.compile(r"(일반적\s*주의|복용\s*시\s*주의|사용\s*시\s*주의)"),
    ),
]

SUMMARY_CODES = {
    "INDICATION",
    "DOSAGE",
    "WARNING",
    "CONTRAINDICATION",
    "CAUTION_PATIENT",
    "PREGNANCY_LACTATION",
}

MATERIAL_KEY_MAP = {
    "총량": "total_qty",
    "성분명": "ingr_name",
    "분량": "amount",
    "단위": "unit",
    "규격": "standard",
    "성분정보": "ingr_info",
}


def sanitize_doc_text(raw: object) -> str:
    if not isinstance(raw, str):
        return ""
    cleaned = raw.strip()
    if not cleaned:
        return ""
    if "<" in cleaned and (cleaned.startswith("<") or "</" in cleaned):
        cleaned = html.unescape(TAG_RE.sub("\n", cleaned))
    cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def classify_nb_heading(title: str) -> str:
    for code, pattern in SECTION_RULES:
        if pattern.search(title):
            return code
    return "OTHER"


def _is_heading_candidate(num: int, title: str, prev_num: int) -> bool:
    if len(title) > 90 or title.endswith("다."):
        return False
    # 알려진 식약처 표준 소제목이면 번호 순서와 무관하게 허용
    if classify_nb_heading(title) != "OTHER":
        return True
    # 그 외에는 1..20 범위의 순차적 상위 번호(예: 14. 기타, 15. 전문가를 위한 정보)만 인정
    return prev_num < num <= prev_num + 2 and num <= 20 and len(title) <= 45


def extract_snippet(
    content: str, pattern: re.Pattern[str], max_chars: int = 1800
) -> str | None:
    matched_lines: list[str] = []
    seen: set[str] = set()
    total_len = 0

    for line in content.splitlines():
        stripped = line.strip()
        if not stripped or not pattern.search(stripped):
            continue
        if stripped in seen:
            continue
        seen.add(stripped)
        if total_len + len(stripped) + 1 > max_chars and matched_lines:
            break
        matched_lines.append(stripped)
        total_len += len(stripped) + 1

    return "\n".join(matched_lines) if matched_lines else None


def build_section_row(
    item_seq: str,
    doc_type: str,
    section_seq: int,
    section_code: str,
    section_title: str,
    content: str,
) -> dict[str, object]:
    check_organ = doc_type in ("UD", "NB")
    renal = extract_snippet(content, RENAL_RE) if check_organ else None
    hepatic = extract_snippet(content, HEPATIC_RE) if check_organ else None
    return {
        "item_seq": item_seq,
        "doc_type": doc_type,
        "section_seq": section_seq,
        "section_code": section_code,
        "section_group": "SUMMARY" if section_code in SUMMARY_CODES else "DETAIL",
        "section_title": section_title,
        "content": content,
        "has_renal_info": renal is not None,
        "has_hepatic_info": hepatic is not None,
        "renal_snippet": renal,
        "hepatic_snippet": hepatic,
    }


def parse_nb_sections(item_seq: str, raw_nb: str | None) -> list[dict[str, object]]:
    cleaned = sanitize_doc_text(raw_nb)
    if not cleaned:
        return []

    blocks: list[tuple[str, str, list[str]]] = []
    preamble: list[str] = []
    prev_num = 0

    for line in cleaned.splitlines():
        m = HEADING_RE.match(line)
        if m:
            num = int(m.group(1))
            title_body = m.group(2).strip()
            if _is_heading_candidate(num, title_body, prev_num):
                code = classify_nb_heading(title_body)
                blocks.append((code, f"{num}. {title_body}", []))
                prev_num = num
                continue
        if blocks:
            blocks[-1][2].append(line)
        else:
            preamble.append(line)

    rows: list[dict[str, object]] = []
    seq = 1

    pre_text = "\n".join(preamble).strip()
    if pre_text:
        pre_code = "WARNING" if "경고" in pre_text[:40] else "GENERAL_PRECAUTION"
        pre_title = "사용상의 주의사항" if not blocks else "개요 및 주요 주의사항"
        rows.append(
            build_section_row(item_seq, "NB", seq, pre_code, pre_title, pre_text)
        )
        seq += 1

    for code, title, body_lines in blocks:
        body = "\n".join(body_lines).strip() or title
        rows.append(build_section_row(item_seq, "NB", seq, code, title, body))
        seq += 1

    return rows


def parse_ingredient_field(
    item_seq: str,
    role: str,
    raw_value: object,
) -> list[dict[str, object]]:
    if not isinstance(raw_value, str) or not raw_value.strip():
        return []

    rows: list[dict[str, object]] = []
    seen: set[tuple[str, str]] = set()
    order = 1

    for token in raw_value.split("|"):
        part = token.strip()
        if not part:
            continue
        m = RAW_CODE_RE.match(part)
        if m:
            raw_code = m.group(1).strip()[:20]
            ingr_name = m.group(2).strip()
        else:
            raw_code = ""
            ingr_name = part

        if not ingr_name:
            continue
        key = (raw_code, ingr_name)
        if key in seen:
            continue
        seen.add(key)

        rows.append(
            {
                "item_seq": item_seq,
                "role": role,
                "raw_code": raw_code,
                "ingr_name": ingr_name,
                "display_order": order,
            }
        )
        order += 1

    return rows


def parse_material_field(item_seq: str, raw_value: object) -> list[dict[str, object]]:
    if not isinstance(raw_value, str) or not raw_value.strip():
        return []

    rows: list[dict[str, object]] = []
    seen: set[tuple[str | None, ...]] = set()
    seq = 1

    for chunk in raw_value.split(";"):
        chunk = chunk.strip()
        if not chunk:
            continue

        record: dict[str, str | None] = {col: None for col in MATERIAL_KEY_MAP.values()}
        for pair in chunk.split("|"):
            if ":" not in pair:
                continue
            k, v = pair.split(":", 1)
            col = MATERIAL_KEY_MAP.get(k.strip())
            if col:
                val = v.strip()
                record[col] = val if val else None

        if not record["ingr_name"]:
            continue

        dedup_key = (
            record["total_qty"],
            record["ingr_name"],
            record["amount"],
            record["unit"],
            record["standard"],
            record["ingr_info"],
        )
        if dedup_key in seen:
            continue
        seen.add(dedup_key)

        rows.append(
            {
                "item_seq": item_seq,
                "seq_no": seq,
                "total_qty": record["total_qty"],
                "ingr_name": record["ingr_name"],
                "amount": (record["amount"] or "")[:100] or None,
                "unit": (record["unit"] or "")[:100] or None,
                "standard": (record["standard"] or "")[:100] or None,
                "ingr_info": record["ingr_info"],
            }
        )
        seq += 1

    return rows


def run_parse_pipeline(batch_size: int = 2000) -> None:
    engine = get_engine()
    t0 = time.perf_counter()

    print("[허가 원문 · 성분 · 원료분량 파싱 시작]")
    with engine.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE TABLE mfds_drug_sections, mfds_drug_ingredients, mfds_drug_materials;"
            )
        )

    total_drugs = 0
    total_sections = 0
    total_ingredients = 0
    total_materials = 0
    last_item_seq = ""

    while True:
        with engine.connect() as conn:
            batch_rows = (
                conn.execute(
                    text("""
                         SELECT item_seq,
                                ee_doc_data,
                                ud_doc_data,
                                nb_doc_data,
                                main_item_ingr,
                                ingr_name,
                                material_name
                         FROM mfds_drugs
                         WHERE item_seq > :last_seq
                         ORDER BY item_seq
                         LIMIT :lim
                         """),
                    {"last_seq": last_item_seq, "lim": batch_size},
                )
                .mappings()
                .all()
            )

        if not batch_rows:
            break

        section_rows: list[dict[str, object]] = []
        ingr_rows: list[dict[str, object]] = []
        mat_rows: list[dict[str, object]] = []

        for row in batch_rows:
            item_seq = str(row["item_seq"])

            ee_text = sanitize_doc_text(row["ee_doc_data"])
            if ee_text:
                section_rows.append(
                    build_section_row(
                        item_seq, "EE", 1, "INDICATION", "효능·효과", ee_text
                    )
                )

            ud_text = sanitize_doc_text(row["ud_doc_data"])
            if ud_text:
                section_rows.append(
                    build_section_row(item_seq, "UD", 1, "DOSAGE", "용법·용량", ud_text)
                )

            section_rows.extend(parse_nb_sections(item_seq, row["nb_doc_data"]))
            ingr_rows.extend(
                parse_ingredient_field(item_seq, "MAIN", row["main_item_ingr"])
            )
            ingr_rows.extend(
                parse_ingredient_field(item_seq, "ADDITIVE", row["ingr_name"])
            )
            mat_rows.extend(parse_material_field(item_seq, row["material_name"]))

        if section_rows:
            total_sections += upsert_dataframe(
                pd.DataFrame(section_rows),
                table_name="mfds_drug_sections",
                pk_columns=["item_seq", "doc_type", "section_seq"],
                chunk_size=1000,
            )
        if ingr_rows:
            total_ingredients += upsert_dataframe(
                pd.DataFrame(ingr_rows),
                table_name="mfds_drug_ingredients",
                pk_columns=["item_seq", "role", "raw_code", "ingr_name"],
                chunk_size=2000,
            )
        if mat_rows:
            total_materials += upsert_dataframe(
                pd.DataFrame(mat_rows),
                table_name="mfds_drug_materials",
                pk_columns=["item_seq", "seq_no"],
                chunk_size=2000,
            )

        total_drugs += len(batch_rows)
        last_item_seq = str(batch_rows[-1]["item_seq"])
        print(
            f"  진행: {total_drugs:,}품목 처리 "
            f"(섹션 {total_sections:,} / 성분·첨가제 {total_ingredients:,} / 원료분량 {total_materials:,})"
        )

    elapsed = time.perf_counter() - t0
    print(f"[파싱 완료] 총 {total_drugs:,}품목 ({elapsed:.1f}s)")


def main() -> None:
    run_parse_pipeline()


if __name__ == "__main__":
    main()
