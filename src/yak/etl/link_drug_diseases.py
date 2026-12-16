from __future__ import annotations

import argparse
import datetime
import re
import time
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy import Connection, text

from yak.db import UpsertStats, get_engine, upsert_records
from yak.ops import etl_run
from yak.utils import clean_html, clean_str

_SPACE_RE = re.compile(r"\s+")
_PAREN_RE = re.compile(r"\([^)]*\)")
_BRACKET_RE = re.compile(r"\[([^\]]+)\]")
_SPLIT_SEMI_RE = re.compile(r";+")
_VIRUS_CLAUSE_PREFIX_RE = re.compile(r"(?:바이러스가\s*)?확인(?:된|되지\s*않은)$")
_TRAILING_NOISE_RE = re.compile(r"\s*(NOS|NEC|등)$", re.IGNORECASE)
_UNSPECIFIED_PREFIX_RE = re.compile(r"^상세불명의\s+")
_GENERIC_PREFIX_RE = re.compile(r"^(기타|상세불명|달리\s*분류|특정|일반|명시되지)")

# 유효균종(세균명) 및 복합어/부정 접두어 오매칭을 차단하는 앞·뒤 경계 패턴
_PATHOGEN_FOLLOW_RE = re.compile(
    r"^\s*(?:균|구균|간균|알균|쌍구균|연쇄구균|연쇄알균|포도구균|포도알균|막대균|간상균|바실루스)"
    r"|^\s*\(\s*h(?:aemophilus|\.)\s*influenzae",
    re.IGNORECASE,
)
_PATHOGEN_PREFIX_RE = re.compile(r"(?:헤모필루스\s*|haemophilus\s+)$", re.IGNORECASE)
_PARA_PREFIX_RE = re.compile(r"파라$")
_HANGUL_CHAR_RE = re.compile(r"[가-힣]")
_ANTI_PREFIX_RE = re.compile(r"항$")
_NON_PREFIX_TARGET_RE = re.compile(
    r"^(?:가족형|가족성|결핵|감염|세균|정형|특이|소세포|호지킨)"
)
_SHORT_ALLOWED_LEFT_MOD_RE = re.compile(
    r"(?:급성|만성|중증|경증|중등도|재발성|원발성|이차성|특발성|선천성|후천성|"
    r"알레르기|알러지|계절성|감염성|세균성|바이러스성|진균성)$"
)
_COMPOUND_RIGHT_BLOCK_RE = re.compile(
    r"^(?:세포|백신|독소|항원|항체|검사|요법|수술|처치|제제)"
)

_EXCLUDED_PREFIXES = ("V", "W", "X", "Y", "Z")
_MAX_CODES_PER_TERM = 3
_PRIO_WINDOW = 70

_ALLOWED_TWO_CHAR_TERMS = frozenset(
    {
        "감기",
        "두통",
        "발열",
        "기침",
        "천식",
        "빈혈",
        "변비",
        "설사",
        "치질",
        "습진",
        "화상",
        "탈모",
        "통풍",
        "결핵",
        "폐렴",
        "위염",
        "장염",
        "비염",
        "간염",
        "신염",
        "불면",
        "치매",
        "부종",
        "구토",
        "무좀",
        "백선",
        "건선",
        "염좌",
        "요통",
        "오심",
        "경련",
        "질염",
        "당뇨",
        "비만",
        "담석",
        "혈전",
        "자반",
        "종기",
        "수종",
        "창상",
        "오한",
        "흉통",
        "복통",
        "치통",
        "이통",
        "안염",
        "포진",
    }
)

_STOP_TERMS = frozenset(
    {
        "질환",
        "증상",
        "증후군",
        "장애",
        "이상",
        "감염",
        "감염증",
        "염증",
        "종양",
        "신생물",
        "손상",
        "중독",
        "합병증",
        "후유증",
        "병변",
        "궤양",
        "기타",
        "상세불명",
        "소견",
        "검사",
        "치료",
        "수술",
        "처치",
        "상담",
        "건강",
        "상태",
        "부위",
        "급성",
        "만성",
        "원발성",
        "이차성",
        "양성",
        "악성",
        "국소",
        "전신",
        "경증",
        "중등도",
        "중증",
        "재발성",
        "출혈",
        "통증",
        "발작",
        "쇼크",
        "과민증",
        "알레르기",
        "혼합형",
        "혼합성",
        "가족형",
        "가족성",
        "복합형",
        "폐쇄성",
        "개방성",
        "특발성",
        "선천성",
        "후천성",
        "중증의",
        "경증의",
        "중등도의",
        "양쪽",
        "한쪽",
        "부분",
    }
)

_CLINICAL_ALIAS_MAP: dict[str, tuple[str, ...]] = {
    "E780": ("원발성 고콜레스테롤혈증", "고콜레스테롤혈증"),
    "E7800": (
        "동형접합 가족형 고콜레스테롤혈증",
        "이형접합 가족형 고콜레스테롤혈증",
        "가족형 고콜레스테롤혈증",
    ),
    "E781": ("고트리글리세라이드혈증", "고중성지방혈증"),
    "E782": (
        "혼합형 이상지질혈증",
        "혼합형 고지혈증",
        "복합형 고지혈증",
        "복합형 이상지질혈증",
        "원발성 이상베타리포프로테인혈증",
        "이상베타리포프로테인혈증",
    ),
    "E785": ("고지혈증", "이상지질혈증"),
    "I64": ("뇌졸중",),
}


@dataclass(frozen=True)
class DiseaseTerm:
    disease_code: str
    display_term: str
    match_source: str  # 'PRIMARY' | 'SYNONYM'
    base_score: int


def normalize_term(raw: str) -> str:
    s = _BRACKET_RE.sub(r"\1", raw)
    s = _PAREN_RE.sub(" ", s)
    s = _TRAILING_NOISE_RE.sub("", s)
    s = _SPACE_RE.sub(" ", s).strip()
    return s.lower()


def _is_valid_norm_term(norm: str) -> bool:
    compact = norm.replace(" ", "")
    if not compact or compact in _STOP_TERMS or norm in _STOP_TERMS:
        return False
    if _GENERIC_PREFIX_RE.match(norm):
        return False
    if compact.isdigit():
        return False
    if compact.endswith(("균", "의")):
        return False
    if len(compact) < 2:
        return False
    if len(compact) == 2:
        return compact in _ALLOWED_TWO_CHAR_TERMS
    return True


def _has_valid_match_boundary(norm_text: str, start: int, end: int) -> bool:
    """세균명·합성어(비만세포/비만성/골수종/세포진)·부정 접두어(비결핵/항결핵/비가족형) 오매칭 차단."""
    after = norm_text[end:]
    if _PATHOGEN_FOLLOW_RE.match(after):
        return False
    if _COMPOUND_RIGHT_BLOCK_RE.match(after):
        return False

    before = norm_text[:start]
    if _PATHOGEN_PREFIX_RE.search(before):
        return False

    matched = norm_text[start:end]
    if matched.startswith("인플루엔자") and _PARA_PREFIX_RE.search(before):
        return False
    if matched == "비만" and after.startswith("성"):
        return False
    if after.startswith(("제", "약")) and _ANTI_PREFIX_RE.search(before):
        return False

    if start > 0 and _HANGUL_CHAR_RE.match(norm_text[start - 1]):
        if _ANTI_PREFIX_RE.search(before):
            return False
        if before.endswith("비") and _NON_PREFIX_TARGET_RE.match(matched):
            return False
        if len(matched.replace(" ", "")) == 2 and not _SHORT_ALLOWED_LEFT_MOD_RE.search(
            before
        ):
            return False

    return True


def _extract_candidate_terms(raw: str) -> list[str]:
    candidates: list[str] = []

    def _add(term: str) -> None:
        if term and term not in candidates and _is_valid_norm_term(term):
            candidates.append(term)

    full = normalize_term(raw)
    _add(full)
    stripped = _UNSPECIFIED_PREFIX_RE.sub("", full).strip()
    if stripped != full:
        _add(stripped)

    for seg in _SPLIT_SEMI_RE.split(raw):
        seg_norm = normalize_term(seg)
        _add(seg_norm)
        comma_parts = [part.strip() for part in seg.split(",") if part.strip()]
        if len(comma_parts) == 2:
            left_norm = normalize_term(comma_parts[0])
            right_norm = normalize_term(comma_parts[1])
            if _VIRUS_CLAUSE_PREFIX_RE.search(left_norm):
                _add(right_norm)

    return candidates


def build_disease_trie(
    disease_rows: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    """KCD 상병명/동의어 기반 최장일치 Trie 구축."""
    term_map: dict[str, list[DiseaseTerm]] = defaultdict(list)

    for row in disease_rows:
        code = clean_str(row.get("disease_code"))
        kor_name = clean_str(row.get("disease_kor_name"))
        if not code or not kor_name or code.upper().startswith(_EXCLUDED_PREFIXES):
            continue

        is_complete = clean_str(row.get("complete_flag")) != "N"
        complete_bonus = 5 if is_complete else 0

        for cand in _extract_candidate_terms(kor_name):
            score = min(len(cand.replace(" ", "")) * 10 + 15 + complete_bonus, 30000)
            term_map[cand].append(
                DiseaseTerm(
                    disease_code=code,
                    display_term=kor_name,
                    match_source="PRIMARY",
                    base_score=score,
                )
            )

        syn_raw = clean_str(row.get("synonyms_kor"))
        if syn_raw:
            for syn in syn_raw.split("|"):
                syn_clean = clean_str(syn)
                if not syn_clean:
                    continue
                for cand in _extract_candidate_terms(syn_clean):
                    score = min(len(cand.replace(" ", "")) * 10 + complete_bonus, 30000)
                    term_map[cand].append(
                        DiseaseTerm(
                            disease_code=code,
                            display_term=syn_clean,
                            match_source="SYNONYM",
                            base_score=score,
                        )
                    )

        for alias in _CLINICAL_ALIAS_MAP.get(code, ()):
            norm_alias = normalize_term(alias)
            if _is_valid_norm_term(norm_alias):
                score = min(
                    len(norm_alias.replace(" ", "")) * 10 + complete_bonus, 30000
                )
                term_map[norm_alias].append(
                    DiseaseTerm(
                        disease_code=code,
                        display_term=alias,
                        match_source="SYNONYM",
                        base_score=score,
                    )
                )

    trie: dict[str, Any] = {}
    for norm_term, entries in term_map.items():
        best_by_code: dict[str, DiseaseTerm] = {}
        for entry in entries:
            prev = best_by_code.get(entry.disease_code)
            if prev is None or entry.base_score > prev.base_score:
                best_by_code[entry.disease_code] = entry
        top_entries = sorted(
            best_by_code.values(),
            key=lambda e: (-e.base_score, len(e.disease_code), e.disease_code),
        )[:_MAX_CODES_PER_TERM]

        node = trie
        for ch in norm_term:
            node = node.setdefault(ch, {})
        node["$"] = top_entries

    return trie


def match_diseases_in_text(
    item_seq: str,
    ee_text: str | None,
    trie: dict[str, Any],
) -> list[dict[str, Any]]:
    cleaned = clean_html(ee_text)
    if not cleaned:
        return []

    norm_text = _SPACE_RE.sub(" ", cleaned).strip().lower()
    n = len(norm_text)
    best_matches: dict[str, tuple[int, str, str]] = {}

    i = 0
    while i < n:
        node = trie
        longest_entries: list[DiseaseTerm] | None = None
        longest_end = i
        j = i
        while j < n and norm_text[j] in node:
            node = node[norm_text[j]]
            j += 1
            if "$" in node and _has_valid_match_boundary(norm_text, i, j):
                longest_entries = node["$"]
                longest_end = j

        if longest_entries is not None:
            pos_bonus = 10 if i < _PRIO_WINDOW else 0
            for entry in longest_entries:
                score = min(entry.base_score + pos_bonus, 32000)
                prev = best_matches.get(entry.disease_code)
                if prev is None or score > prev[0]:
                    best_matches[entry.disease_code] = (
                        score,
                        entry.display_term,
                        entry.match_source,
                    )
            i = longest_end
        else:
            i += 1

    return [
        {
            "item_seq": item_seq,
            "disease_code": code,
            "matched_term": term,
            "match_source": src,
            "match_score": score,
        }
        for code, (score, term, src) in best_matches.items()
    ]


def _prune_stale_disease_links(
    conn: Connection,
    batch_seqs: Sequence[str],
    kept_records: Sequence[dict[str, Any]],
) -> int:
    if not batch_seqs:
        return 0
    if not kept_records:
        res = conn.execute(
            text("DELETE FROM core.drug_disease_links WHERE item_seq = ANY(:seqs)"),
            {"seqs": list(batch_seqs)},
        )
        return int(res.rowcount or 0)

    conn.execute(text("DROP TABLE IF EXISTS pg_temp._yak_disease_keep"))
    conn.execute(
        text(
            "CREATE TEMP TABLE _yak_disease_keep ON COMMIT DROP AS "
            "SELECT item_seq, disease_code FROM core.drug_disease_links WHERE FALSE"
        )
    )
    ins_sql = text(
        "INSERT INTO pg_temp._yak_disease_keep (item_seq, disease_code) VALUES (:i, :d)"
    )
    for start in range(0, len(kept_records), 5000):
        chunk = [
            {"i": r["item_seq"], "d": r["disease_code"]}
            for r in kept_records[start : start + 5000]
        ]
        conn.execute(ins_sql, chunk)

    res = conn.execute(
        text(
            "DELETE FROM core.drug_disease_links AS t "
            "WHERE t.item_seq = ANY(:seqs) "
            "  AND NOT EXISTS ("
            "      SELECT 1 FROM pg_temp._yak_disease_keep AS k "
            "      WHERE t.item_seq = k.item_seq AND t.disease_code = k.disease_code"
            "  )"
        ),
        {"seqs": list(batch_seqs)},
    )
    return int(res.rowcount or 0)


def sync_drug_disease_links(
    *,
    item_seqs: Sequence[str] | None = None,
    run_mode: str = "full",
    run_date: str | None = None,
    batch_size: int = 2000,
) -> UpsertStats:
    """src.mfds_drugs 효능·효과 본문과 src.hira_disease_master를 매칭해 core.drug_disease_links 구축."""
    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    started = time.perf_counter()
    engine = get_engine()

    with etl_run(
        "link_drug_diseases", schema_name="core", run_mode=run_mode, watermark_to=today
    ) as ctx:
        with engine.connect() as conn:
            disease_rows = [
                dict(r)
                for r in conn.execute(
                    text(
                        "SELECT disease_code, disease_kor_name, synonyms_kor, complete_flag "
                        "FROM src.hira_disease_master WHERE NOT is_deleted"
                    )
                )
                .mappings()
                .all()
            ]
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

        trie = build_disease_trie(disease_rows)
        ctx.api_total_count = len(target_seqs)
        print(
            f"[link_drug_diseases] 매핑 시작 "
            f"(상병 사전={len(disease_rows):,}, 대상 품목={len(target_seqs):,}, mode={run_mode})"
        )

        for start in range(0, len(target_seqs), batch_size):
            batch_seqs = target_seqs[start : start + batch_size]
            with engine.connect() as conn:
                drug_rows = (
                    conn.execute(
                        text(
                            "SELECT item_seq, ee_doc_text FROM src.mfds_drugs "
                            "WHERE NOT is_deleted AND item_seq = ANY(:seqs)"
                        ),
                        {"seqs": batch_seqs},
                    )
                    .mappings()
                    .all()
                )

            links: list[dict[str, Any]] = []
            for row in drug_rows:
                links.extend(
                    match_diseases_in_text(
                        str(row["item_seq"]), row["ee_doc_text"], trie
                    )
                )

            with engine.begin() as conn:
                if links:
                    ctx.stats.add(
                        upsert_records(
                            "core",
                            "drug_disease_links",
                            links,
                            ["item_seq", "disease_code"],
                            chunk_size=1500,
                            conn=conn,
                        )
                    )
                ctx.stats.deleted += _prune_stale_disease_links(conn, batch_seqs, links)

            done = min(start + batch_size, len(target_seqs))
            if done == len(target_seqs) or (start // batch_size + 1) % 5 == 0:
                print(
                    f"  [link_drug_diseases] {done:,}/{len(target_seqs):,} 품목 완료 "
                    f"({time.perf_counter() - started:.1f}s)"
                )

        if item_seqs is None:
            with engine.begin() as conn:
                res = conn.execute(
                    text(
                        "DELETE FROM core.drug_disease_links c "
                        "WHERE NOT EXISTS ("
                        "    SELECT 1 FROM src.mfds_drugs d "
                        "    WHERE d.item_seq = c.item_seq AND NOT d.is_deleted"
                        ")"
                    )
                )
                ctx.stats.deleted += int(res.rowcount or 0)

        elapsed = time.perf_counter() - started
        print(
            f"[link_drug_diseases] 완료 ({elapsed:.1f}s) | "
            f"ins={ctx.stats.inserted:,}, upd={ctx.stats.updated:,}, "
            f"unchg={ctx.stats.unchanged:,}, del={ctx.stats.deleted:,}"
        )
        return ctx.stats


def main() -> None:
    parser = argparse.ArgumentParser(
        description="효능·효과 기반 KCD 상병코드 자동 매핑 ETL"
    )
    parser.add_argument("--mode", choices=["full", "daily", "weekly"], default="full")
    parser.add_argument("--run-date", default=None)
    parser.add_argument("--batch-size", type=int, default=2000)
    args = parser.parse_args()
    sync_drug_disease_links(
        run_mode=args.mode, run_date=args.run_date, batch_size=args.batch_size
    )


if __name__ == "__main__":
    main()
