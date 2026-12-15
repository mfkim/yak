from __future__ import annotations

import argparse
import datetime
import html
import re
import time
from collections.abc import Sequence
from typing import Any

from sqlalchemy import Connection, text

from yak.db import UpsertStats, get_engine, upsert_records
from yak.ops import etl_run
from yak.utils import (
    clean_html,
    clean_str,
    sanitize_mfds_table_html,
    table_html_to_text,
)

_HEADING_RE = re.compile(r"^\s*(\d{1,2})\.\s*(.+?)\s*$")
_RAW_CODE_RE = re.compile(r"^\[([^\]]+)\]\s*(.+)$")
_TABLE_BLOCK_RE = re.compile(r"(?is)(<table\b.*?</table>)")

_RENAL_RE = re.compile(
    r"(신장애|신부전|신기능\s*저하|신장\s*질환|신장\s*장애|신독성|"
    r"크레아티닌\s*청소율|CrCl|eGFR|GFR|혈액\s*투석|복막\s*투석|투석\s*환자)",
    re.IGNORECASE,
)
_HEPATIC_RE = re.compile(
    r"(간장애|간부전|간기능\s*저하|간기능\s*장애|간질환|간경변|간경화|"
    r"간독성|간염|황달|Child[- ]?Pugh|AST|ALT|트랜스아미나제)",
    re.IGNORECASE,
)

_SUMMARY_CODES = frozenset(
    {"EFFICACY", "DOSAGE", "WARNING", "CONTRAINDICATION", "INTERACTION"}
)

_NB_HEADING_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("WARNING", ("경고",)),
    ("CONTRAINDICATION", ("투여하지 말", "금기", "사용하지 말")),
    ("CAUTION", ("신중히 투여", "신중투여", "신중히 사용")),
    ("ADVERSE_REACTION", ("이상반응", "부작용")),
    ("GENERAL_PRECAUTION", ("일반적 주의",)),
    ("INTERACTION", ("상호작용", "병용")),
    ("PREGNANCY", ("임부", "수유부", "가임여성", "임산부")),
    ("PEDIATRIC", ("소아",)),
    ("ELDERLY", ("고령자", "노인")),
    ("LAB_EFFECT", ("임상검사치",)),
    ("OVERDOSE", ("과량투여",)),
    ("ADMINISTRATION", ("적용상의 주의", "적용상 주의")),
    ("STORAGE", ("보관 및 취급", "저장상의 주의")),
)

_MATERIAL_KEY_MAP = {
    "총량": "total_qty",
    "성분명": "ingr_name",
    "분량": "amount",
    "단위": "unit",
    "규격": "standard",
    "성분정보": "ingr_info",
}


def classify_nb_heading(title: str) -> str:
    compact = re.sub(r"\s+", " ", title).strip()
    for code, keywords in _NB_HEADING_RULES:
        if any(kw in compact for kw in keywords):
            return code
    return "OTHER"


def _is_heading_candidate(num: int, title: str, prev_num: int) -> bool:
    if num < 1 or num > 25 or len(title) > 90:
        return False
    if prev_num == 0:
        return num <= 3
    return prev_num < num <= prev_num + 3


def extract_snippet(
    content: str, pattern: re.Pattern[str], *, max_chars: int = 1500
) -> str | None:
    """본문에서 신·간장애 키워드가 포함된 문단/줄만 발췌 (없으면 반드시 None)."""
    matched: list[str] = []
    seen: set[str] = set()
    for line in content.splitlines():
        s = line.strip()
        if not s or s in seen:
            continue
        if pattern.search(s):
            matched.append(s)
            seen.add(s)
    if not matched:
        return None
    joined = "\n".join(matched).strip()
    if not joined:
        return None
    if len(joined) > max_chars:
        joined = joined[: max_chars - 3].rstrip() + "..."
    return joined or None


def _normalize_doc_lines(raw_text: str | None) -> list[str]:
    """문서를 줄 목록으로 정규화하되 살균된 <table>...</table> 블록은 단일 줄로 보존."""
    s = clean_str(raw_text)
    if not s:
        return []
    if "<table" not in s.lower():
        cleaned = clean_html(s)
        return (
            [ln.strip() for ln in cleaned.splitlines() if ln.strip()] if cleaned else []
        )

    lines: list[str] = []
    for chunk in _TABLE_BLOCK_RE.split(s):
        if not chunk or not chunk.strip():
            continue
        if _TABLE_BLOCK_RE.fullmatch(chunk):
            sanitized = sanitize_mfds_table_html(chunk)
            if sanitized:
                lines.append(sanitized)
            else:
                fallback = clean_html(chunk)
                if fallback:
                    lines.extend(
                        ln.strip() for ln in fallback.splitlines() if ln.strip()
                    )
        else:
            cleaned = clean_html(chunk)
            if cleaned:
                lines.extend(ln.strip() for ln in cleaned.splitlines() if ln.strip())
    return lines


def _render_lines_plain_and_html(lines: Sequence[str]) -> tuple[str, str | None]:
    has_table = any(ln.startswith("<table") for ln in lines)
    if not has_table:
        return "\n".join(lines).strip(), None

    plain_parts: list[str] = []
    html_parts: list[str] = []
    for ln in lines:
        if ln.startswith("<table"):
            sanitized = sanitize_mfds_table_html(ln)
            if sanitized:
                html_parts.append(sanitized)
                tbl_txt = table_html_to_text(sanitized)
                if tbl_txt:
                    plain_parts.append(tbl_txt)
        else:
            plain_parts.append(ln)
            html_parts.append(f"<p>{html.escape(ln)}</p>")

    plain_content = "\n".join(plain_parts).strip() or "(표 참조)"
    html_content = "\n".join(html_parts).strip() or None
    return plain_content, html_content


def build_section_row(
    *,
    item_seq: str,
    doc_type: str,
    section_seq: int,
    section_code: str,
    section_title: str,
    content: str,
    content_html: str | None = None,
) -> dict[str, Any]:
    renal_snippet = extract_snippet(content, _RENAL_RE)
    hepatic_snippet = extract_snippet(content, _HEPATIC_RE)
    return {
        "item_seq": item_seq,
        "doc_type": doc_type,
        "section_seq": section_seq,
        "section_code": section_code[:30],
        "section_group": "SUMMARY" if section_code in _SUMMARY_CODES else "DETAIL",
        "section_title": section_title,
        "content": content,
        "content_html": content_html,
        "has_renal_info": renal_snippet is not None,
        "has_hepatic_info": hepatic_snippet is not None,
        "renal_snippet": renal_snippet,
        "hepatic_snippet": hepatic_snippet,
    }


def parse_nb_sections(item_seq: str, raw_nb: str | None) -> list[dict[str, Any]]:
    norm_lines = _normalize_doc_lines(raw_nb)
    if not norm_lines:
        return []

    sections: list[tuple[str, list[str]]] = []
    current_title = "사용상의 주의사항"
    current_lines: list[str] = []
    prev_num = 0

    for stripped in norm_lines:
        if not stripped.startswith("<table"):
            m = _HEADING_RE.match(stripped)
            if m:
                num = int(m.group(1))
                title = m.group(2).strip()
                if _is_heading_candidate(num, title, prev_num):
                    if current_lines:
                        sections.append((current_title, current_lines))
                    current_title = title
                    current_lines = []
                    prev_num = num
                    continue
        current_lines.append(stripped)

    if current_lines:
        sections.append((current_title, current_lines))

    rows: list[dict[str, Any]] = []
    for idx, (title, lines) in enumerate(sections, start=1):
        if not lines:
            continue
        plain_body, html_body = _render_lines_plain_and_html(lines)
        if not plain_body:
            continue
        rows.append(
            build_section_row(
                item_seq=item_seq,
                doc_type="NB",
                section_seq=idx,
                section_code=classify_nb_heading(title),
                section_title=title,
                content=plain_body,
                content_html=html_body,
            )
        )
    return rows


def parse_all_doc_sections(drug_row: dict[str, Any]) -> list[dict[str, Any]]:
    item_seq = str(drug_row["item_seq"])
    rows: list[dict[str, Any]] = []

    single_docs = (
        ("EE", "EFFICACY", "효능·효과", drug_row.get("ee_doc_text")),
        ("UD", "DOSAGE", "용법·용량", drug_row.get("ud_doc_text")),
        ("PN", "EXPERT_INFO", "전문가용 정보", drug_row.get("pn_doc_text")),
    )
    for doc_type, code, title, raw_text in single_docs:
        lines = _normalize_doc_lines(raw_text)
        if lines:
            plain_body, html_body = _render_lines_plain_and_html(lines)
            if plain_body:
                rows.append(
                    build_section_row(
                        item_seq=item_seq,
                        doc_type=doc_type,
                        section_seq=1,
                        section_code=code,
                        section_title=title,
                        content=plain_body,
                        content_html=html_body,
                    )
                )

    rows.extend(parse_nb_sections(item_seq, drug_row.get("nb_doc_text")))
    return rows


def parse_ingredient_field(
    item_seq: str,
    raw_value: Any,
    *,
    role: str,
) -> list[dict[str, Any]]:
    s = clean_str(raw_value)
    if not s:
        return []

    rows: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    order = 0

    for token in s.split("|"):
        part = token.strip()
        if not part:
            continue
        m = _RAW_CODE_RE.match(part)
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
        order += 1
        rows.append(
            {
                "item_seq": item_seq,
                "role": role,
                "raw_code": raw_code,
                "ingr_name": ingr_name,
                "display_order": order,
            }
        )
    return rows


def parse_material_field(item_seq: str, raw_value: Any) -> list[dict[str, Any]]:
    s = clean_str(raw_value)
    if not s:
        return []

    rows: list[dict[str, Any]] = []
    seq_no = 0
    for block in s.split(";"):
        block = block.strip()
        if not block:
            continue
        item: dict[str, str | None] = {
            "total_qty": None,
            "ingr_name": None,
            "amount": None,
            "unit": None,
            "standard": None,
            "ingr_info": None,
        }
        for pair in block.split("|"):
            if ":" not in pair:
                continue
            k, v = pair.split(":", 1)
            mapped = _MATERIAL_KEY_MAP.get(k.strip())
            if mapped:
                item[mapped] = clean_str(v)

        if not item["ingr_name"]:
            continue
        seq_no += 1
        rows.append(
            {
                "item_seq": item_seq,
                "seq_no": seq_no,
                "total_qty": item["total_qty"],
                "ingr_name": item["ingr_name"],
                "amount": item["amount"][:100] if item["amount"] else None,
                "unit": item["unit"][:100] if item["unit"] else None,
                "standard": item["standard"][:100] if item["standard"] else None,
                "ingr_info": item["ingr_info"],
            }
        )
    return rows


def _prune_stale_core_rows(
    conn: Connection,
    table_name: str,
    pk_columns: Sequence[str],
    batch_item_seqs: Sequence[str],
    kept_records: Sequence[dict[str, Any]],
) -> int:
    """배치 대상 item_seq에서 더 이상 생성되지 않은 구 파생 행만 정밀 삭제."""
    if not batch_item_seqs:
        return 0
    if not kept_records:
        res = conn.execute(
            text(f"DELETE FROM core.{table_name} WHERE item_seq = ANY(:seqs)"),
            {"seqs": list(batch_item_seqs)},
        )
        return int(res.rowcount or 0)

    pks_sql = ", ".join(pk_columns)
    join_cond = " AND ".join(f"t.{c} = k.{c}" for c in pk_columns)
    placeholders = ", ".join(f":p{i}" for i in range(len(pk_columns)))

    conn.execute(text("DROP TABLE IF EXISTS pg_temp._yak_core_keep"))
    conn.execute(
        text(
            f"CREATE TEMP TABLE _yak_core_keep ON COMMIT DROP AS "
            f"SELECT {pks_sql} FROM core.{table_name} WHERE FALSE"
        )
    )
    ins_sql = text(
        f"INSERT INTO pg_temp._yak_core_keep ({pks_sql}) VALUES ({placeholders})"
    )
    for start in range(0, len(kept_records), 5000):
        chunk = [
            {f"p{i}": rec[c] for i, c in enumerate(pk_columns)}
            for rec in kept_records[start : start + 5000]
        ]
        conn.execute(ins_sql, chunk)

    res = conn.execute(
        text(
            f"DELETE FROM core.{table_name} AS t "
            f"WHERE t.item_seq = ANY(:seqs) "
            f"  AND NOT EXISTS (SELECT 1 FROM pg_temp._yak_core_keep AS k WHERE {join_cond})"
        ),
        {"seqs": list(batch_item_seqs)},
    )
    return int(res.rowcount or 0)


def sync_parsed_mfds_text(
    *,
    item_seqs: Sequence[str] | None = None,
    run_mode: str = "full",
    run_date: str | None = None,
    batch_size: int = 1000,
) -> UpsertStats:
    """src.mfds_drugs 원문을 파싱해 core 3종(sections/ingredients/materials)을 동기화."""
    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    started = time.perf_counter()
    engine = get_engine()

    with etl_run(
        "parse_mfds_text", schema_name="core", run_mode=run_mode, watermark_to=today
    ) as ctx:
        with engine.connect() as conn:
            if item_seqs is not None:
                target_seqs = sorted(set(item_seqs))
            else:
                target_seqs = [
                    r[0]
                    for r in conn.execute(
                        text(
                            "SELECT item_seq FROM src.mfds_drugs WHERE NOT is_deleted ORDER BY item_seq"
                        )
                    ).all()
                ]

        ctx.api_total_count = len(target_seqs)
        print(
            f"[parse_mfds_text] 파싱 시작 (대상 품목={len(target_seqs):,}, mode={run_mode})"
        )

        for start in range(0, len(target_seqs), batch_size):
            batch_seqs = target_seqs[start : start + batch_size]
            with engine.connect() as conn:
                drug_rows = (
                    conn.execute(
                        text(
                            "SELECT item_seq, ee_doc_text, ud_doc_text, nb_doc_text, pn_doc_text, "
                            "       main_ingr_kor, additives_raw, material_raw "
                            "FROM src.mfds_drugs "
                            "WHERE NOT is_deleted AND item_seq = ANY(:seqs)"
                        ),
                        {"seqs": batch_seqs},
                    )
                    .mappings()
                    .all()
                )

            sec_rows: list[dict[str, Any]] = []
            ingr_rows: list[dict[str, Any]] = []
            mat_rows: list[dict[str, Any]] = []

            for row in drug_rows:
                row_dict = dict(row)
                seq = str(row_dict["item_seq"])
                sec_rows.extend(parse_all_doc_sections(row_dict))
                ingr_rows.extend(
                    parse_ingredient_field(
                        seq, row_dict.get("main_ingr_kor"), role="MAIN"
                    )
                )
                ingr_rows.extend(
                    parse_ingredient_field(
                        seq, row_dict.get("additives_raw"), role="ADDITIVE"
                    )
                )
                mat_rows.extend(parse_material_field(seq, row_dict.get("material_raw")))

            with engine.begin() as conn:
                if sec_rows:
                    ctx.stats.add(
                        upsert_records(
                            "core",
                            "drug_sections",
                            sec_rows,
                            ["item_seq", "doc_type", "section_seq"],
                            chunk_size=1000,
                            conn=conn,
                        )
                    )
                ctx.stats.deleted += _prune_stale_core_rows(
                    conn,
                    "drug_sections",
                    ["item_seq", "doc_type", "section_seq"],
                    batch_seqs,
                    sec_rows,
                )

                if ingr_rows:
                    ctx.stats.add(
                        upsert_records(
                            "core",
                            "drug_ingredients",
                            ingr_rows,
                            ["item_seq", "role", "raw_code", "ingr_name"],
                            chunk_size=1500,
                            conn=conn,
                        )
                    )
                ctx.stats.deleted += _prune_stale_core_rows(
                    conn,
                    "drug_ingredients",
                    ["item_seq", "role", "raw_code", "ingr_name"],
                    batch_seqs,
                    ingr_rows,
                )

                if mat_rows:
                    ctx.stats.add(
                        upsert_records(
                            "core",
                            "drug_materials",
                            mat_rows,
                            ["item_seq", "seq_no"],
                            chunk_size=1500,
                            conn=conn,
                        )
                    )
                ctx.stats.deleted += _prune_stale_core_rows(
                    conn, "drug_materials", ["item_seq", "seq_no"], batch_seqs, mat_rows
                )

            done = min(start + batch_size, len(target_seqs))
            if done == len(target_seqs) or (start // batch_size + 1) % 5 == 0:
                print(
                    f"  [parse_mfds_text] {done:,}/{len(target_seqs):,} 품목 완료 "
                    f"({time.perf_counter() - started:.1f}s)"
                )

        if item_seqs is None:
            with engine.begin() as conn:
                for tbl in ("drug_sections", "drug_ingredients", "drug_materials"):
                    res = conn.execute(
                        text(
                            f"DELETE FROM core.{tbl} c "
                            f"WHERE NOT EXISTS ("
                            f"    SELECT 1 FROM src.mfds_drugs d "
                            f"    WHERE d.item_seq = c.item_seq AND NOT d.is_deleted"
                            f")"
                        )
                    )
                    ctx.stats.deleted += int(res.rowcount or 0)

        elapsed = time.perf_counter() - started
        print(
            f"[parse_mfds_text] 완료 ({elapsed:.1f}s) | "
            f"ins={ctx.stats.inserted:,}, upd={ctx.stats.updated:,}, "
            f"unchg={ctx.stats.unchanged:,}, del={ctx.stats.deleted:,}"
        )
        return ctx.stats


def main() -> None:
    parser = argparse.ArgumentParser(
        description="식약처 허가 원문 파싱 -> core 3종 ETL"
    )
    parser.add_argument("--mode", choices=["full", "daily", "weekly"], default="full")
    parser.add_argument("--run-date", default=None)
    parser.add_argument("--batch-size", type=int, default=1000)
    args = parser.parse_args()
    sync_parsed_mfds_text(
        run_mode=args.mode, run_date=args.run_date, batch_size=args.batch_size
    )


if __name__ == "__main__":
    main()
