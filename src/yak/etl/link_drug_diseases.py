from __future__ import annotations

import re
import time
from dataclasses import dataclass

import pandas as pd
from sqlalchemy import text

from yak.db import get_engine, upsert_dataframe

SPACE_RE = re.compile(r"\s+")
PAREN_RE = re.compile(r"\([^)]*\)")
TRAILING_NOISE_RE = re.compile(r"\s*(NOS|NEC|달리\s*분류되지\s*않은)\s*$", re.IGNORECASE)
UNSPECIFIED_PREFIX_RE = re.compile(r"^상세불명의\s+")
GENERIC_PREFIX_RE = re.compile(r"^(기타|상세불명|달리\s*분류|특정|일반|명시되지)")

# 2글자 질환명 중 실제 효능·효과에 빈출하는 고정밀 의학 용어만 허용
ALLOWED_TWO_CHAR_TERMS = {
    "두통", "치통", "복통", "요통", "통풍", "천식", "빈혈", "비만",
    "무좀", "습진", "수두", "홍역", "풍진", "결핵", "매독", "임질",
    "치질", "설사", "변비", "구토", "현훈", "폐렴", "위염", "장염",
    "간염", "신염", "비염", "간질", "뇌염", "탈모", "화상", "동상",
    "건선", "백반", "사마귀", "중이염", "결막염", "방광염", "질염",
    "편두통", "협심증", "고혈압", "당뇨병", "골다공증",
}

# 오탐 방지를 위한 일반 서술어 제외 목록
STOP_TERMS = {
    "기타", "감염", "장애", "질환", "질병", "증상", "증후군", "출혈",
    "부종", "발진", "통증", "동통", "중독", "손상", "골절", "외상",
    "종양", "결핍", "과다", "저하", "이상", "수술", "검사", "치료",
    "예방", "관리", "상담", "관찰", "발열", "쇼크", "경련", "마비",
    "궤양", "염증", "괴사", "위축", "비대", "협착", "폐쇄", "천공",
    "감염증", "알레르기", "과민증", "불내성", "합병증", "후유증",
}

EXCLUDED_PREFIXES = ("V", "W", "X", "Y", "Z")


@dataclass(slots=True)
class DiseaseTerm:
    sick_cd: str
    raw_term: str
    norm_term: str
    match_source: str  # 'PRIMARY' | 'SYNONYM'
    priority: int  # 높을수록 우선


def normalize_term(raw: str) -> str:
    cleaned = TRAILING_NOISE_RE.sub("", raw.strip())
    return SPACE_RE.sub("", cleaned)


def _extract_candidate_terms(raw: str) -> list[tuple[str, int]]:
    """(후보 용어, 접두사 제거 페널티) 리스트를 반환한다."""
    base = TRAILING_NOISE_RE.sub("", raw.strip())
    if not base:
        return []

    penalty = 0
    if UNSPECIFIED_PREFIX_RE.match(base):
        base = UNSPECIFIED_PREFIX_RE.sub("", base).strip()
        penalty = -40  # 일반 명시 코드가 있으면 그것이 우선하도록 페널티 부여

    if not base or GENERIC_PREFIX_RE.match(base):
        return []

    candidates = [(base, penalty)]
    # 괄호 제거 버전도 함께 등록 (예: "본태성(원발성) 고혈압" -> "본태성 고혈압")
    no_paren = SPACE_RE.sub(" ", PAREN_RE.sub("", base)).strip()
    if no_paren and no_paren != base:
        candidates.append((no_paren, penalty))
    return candidates


def _is_valid_norm_term(norm: str) -> bool:
    if norm in STOP_TERMS:
        return False
    if len(norm) < 2 or len(norm) > 25:
        return False
    if len(norm) == 2 and norm not in ALLOWED_TWO_CHAR_TERMS:
        return False
    # 한글이 최소 2글자 이상 포함된 용어만 허용
    return not len(re.findall(r"[가-힣]", norm)) < 2


def build_disease_trie() -> dict[str, object]:
    engine = get_engine()
    with engine.connect() as conn:
        rows = (
            conn.execute(
                text("""
                     SELECT sick_cd, sick_kor_name, synonyms_kor, complete_yn, med_type
                     FROM hira_disease_master
                     WHERE COALESCE(med_type, '') <> '한방'
                     """)
            )
            .mappings()
            .all()
        )

    # 동일 정규화 용어가 여러 상병코드에 걸칠 때 대표 1개 코드 선정
    best_by_norm: dict[str, DiseaseTerm] = {}

    for row in rows:
        sick_cd = str(row["sick_cd"])
        if not sick_cd or sick_cd[0] in EXCLUDED_PREFIXES:
            continue

        is_complete = row["complete_yn"] != "N"
        code_len = len(sick_cd)

        # (원문, 출처, 기본 가중치)
        sources: list[tuple[str, str, int]] = [(str(row["sick_kor_name"]), "PRIMARY", 200)]
        if isinstance(row["synonyms_kor"], str) and row["synonyms_kor"].strip():
            for syn in row["synonyms_kor"].split(" | "):
                syn = syn.strip()
                if syn:
                    sources.append((syn, "SYNONYM", 100))

        for raw_text, src, base_prio in sources:
            for cand, penalty in _extract_candidate_terms(raw_text):
                norm = normalize_term(cand)
                if not _is_valid_norm_term(norm):
                    continue

                # 우선순위: 대표명 > 완전코드 > 간결한 상위 코드(3~4자리) + 접두사 페널티
                prio = base_prio + penalty + (30 if is_complete else 0) + max(0, 10 - code_len)
                prev = best_by_norm.get(norm)
                if prev is None or prio > prev.priority or (
                        prio == prev.priority and sick_cd < prev.sick_cd
                ):
                    best_by_norm[norm] = DiseaseTerm(
                        sick_cd=sick_cd,
                        raw_term=cand,
                        norm_term=norm,
                        match_source=src,
                        priority=prio,
                    )

    trie: dict[str, object] = {}
    for norm, term in best_by_norm.items():
        node = trie
        for ch in norm:
            nxt = node.get(ch)
            if nxt is None:
                nxt = {}
                node[ch] = nxt
            node = nxt  # type: ignore[assignment]
        node["$"] = term

    print(f"  상병 매칭 사전 구축 완료: 유효 용어 {len(best_by_norm):,}개")
    return trie


def match_diseases_in_text(
        ee_text: str,
        trie: dict[str, object],
        max_links: int = 15,
) -> list[DiseaseTerm]:
    norm_text = SPACE_RE.sub("", ee_text)
    n = len(norm_text)
    if n < 2:
        return []

    raw_hits: list[tuple[int, int, DiseaseTerm]] = []
    for i in range(n):
        node = trie.get(norm_text[i])
        if node is None:
            continue
        j = i
        while True:
            term = node.get("$")  # type: ignore[union-attr]
            if term is not None:
                raw_hits.append((i, j + 1, term))  # type: ignore[arg-type]
            j += 1
            if j >= n:
                break
            node = node.get(norm_text[j])  # type: ignore[union-attr]
            if node is None:
                break

    if not raw_hits:
        return []

    # 최장 매칭 구간 우선 정렬 후 겹치는 짧은 하위 용어 제거
    raw_hits.sort(key=lambda h: (-(h[1] - h[0]), -h[2].priority, h[0]))
    occupied = bytearray(n)
    selected_by_code: dict[str, tuple[int, DiseaseTerm]] = {}

    for start, end, term in raw_hits:
        if any(occupied[start:end]):
            continue
        for k in range(start, end):
            occupied[k] = 1

        score = len(term.norm_term) * 10 + (50 if term.match_source == "PRIMARY" else 0)
        prev = selected_by_code.get(term.sick_cd)
        if prev is None or score > prev[0]:
            selected_by_code[term.sick_cd] = (score, term)

    ranked = sorted(
        selected_by_code.values(),
        key=lambda x: (-x[0], x[1].sick_cd),
    )[:max_links]
    return [t for _, t in ranked]


def run_disease_linking(batch_size: int = 4000) -> int:
    engine = get_engine()
    t0 = time.perf_counter()
    print("[약품 효능·효과 ↔ KCD 상병코드 자동 매핑 시작]")

    trie = build_disease_trie()

    with engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE drug_disease_links;"))

    total_drugs = 0
    matched_drugs = 0
    total_links = 0
    last_item_seq = ""

    while True:
        with engine.connect() as conn:
            batch_rows = (
                conn.execute(
                    text("""
                         SELECT item_seq, content
                         FROM mfds_drug_sections
                         WHERE doc_type = 'EE'
                           AND item_seq > :last_seq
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

        link_rows: list[dict[str, object]] = []
        for row in batch_rows:
            item_seq = str(row["item_seq"])
            content = row["content"]
            if not isinstance(content, str) or not content.strip():
                continue
            terms = match_diseases_in_text(content, trie)
            if terms:
                matched_drugs += 1
                for term in terms:
                    score = len(term.norm_term) * 10 + (
                        50 if term.match_source == "PRIMARY" else 0
                    )
                    link_rows.append(
                        {
                            "item_seq": item_seq,
                            "sick_cd": term.sick_cd,
                            "matched_term": term.raw_term,
                            "match_source": term.match_source,
                            "match_score": score,
                        }
                    )

        if link_rows:
            total_links += upsert_dataframe(
                pd.DataFrame(link_rows),
                table_name="drug_disease_links",
                pk_columns=["item_seq", "sick_cd"],
                chunk_size=3000,
            )

        total_drugs += len(batch_rows)
        last_item_seq = str(batch_rows[-1]["item_seq"])
        print(
            f"  진행: {total_drugs:,}품목 스캔 "
            f"(매칭 품목 {matched_drugs:,} / 누적 링크 {total_links:,})"
        )

    elapsed = time.perf_counter() - t0
    print(
        f"[상병 매핑 완료] {matched_drugs:,}/{total_drugs:,}품목 연결, "
        f"총 {total_links:,}건 ({elapsed:.1f}s)"
    )
    return total_links


def main() -> None:
    run_disease_linking()


if __name__ == "__main__":
    main()
