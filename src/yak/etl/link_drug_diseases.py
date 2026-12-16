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
_HYPHEN_DOT_RE = re.compile(r"[-‐‑–—·ㆍ・]+")
_PAREN_RE = re.compile(r"\([^)]*\)")
_BRACKET_RE = re.compile(r"\[([^\]]+)\]")
_SPLIT_SEMI_RE = re.compile(r";+")
_VIRUS_CLAUSE_PREFIX_RE = re.compile(r"(?:바이러스가\s*)?확인(?:된|되지\s*않은)$")
_TRAILING_NOISE_RE = re.compile(r"\s*(?:NOS|NEC|등)$", re.IGNORECASE)
_UNSPECIFIED_PREFIX_RE = re.compile(r"^상세불명의\s+")
_GENERIC_PREFIX_RE = re.compile(r"^(기타|상세불명|달리\s*분류|특정|일반|명시되지)")

# 유효균종(세균명) 및 복합어/부정 접두어/제외 문맥 오매칭 차단 패턴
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
_EXCLUSION_RIGHT_RE = re.compile(
    r"^\s*(?:환자(?:의\s*치료)?|의\s*치료)?(?:에는|에게는|은|는)?\s*"
    r"(?:(?:투여|사용)하지\s*(?:않|말)|제외(?:한|함|한다)|적응증이\s*아닌)"
)

_EXCLUDED_PREFIXES = ("V", "W", "X", "Y", "Z")
_MAX_CODES_PER_TERM = 2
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
        "좌상",
        "건염",
        "완선",
        "간질",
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
        "외상",
        "동통",
        "종창",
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
        "골격근장애",
        "수술후",
        "발치후",
        "외상후",
        "급성기",
        "만성기",
        "예방",
        "완화",
        "개선",
        "보조",
        "보조요법",
        "환자",
    }
)

# 식약처 허가 효능·효과 관용어(구 의학용어·한자어·띄어쓰기) <-> KCD 대표 상병코드 브리지
_CLINICAL_ALIAS_MAP: dict[str, tuple[str, ...]] = {
    # 대사 · 내분비
    "E10": ("제1형 당뇨병", "인슐린의존성 당뇨병"),
    "E11": ("제2형 당뇨병", "인슐린비의존성 당뇨병", "성인형 당뇨병"),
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
    "E785": ("고지혈증", "이상지질혈증", "고지질혈증"),
    "E03": ("갑상선기능저하증",),
    "E05": ("갑상선기능항진증",),
    # 심혈관 · 뇌혈관
    "I10": ("본태성 고혈압", "일차성 고혈압", "고혈압"),
    "I20": ("노작성 협심증", "안정형 협심증"),
    "I200": ("불안정형 협심증", "불안정 협심증"),
    "I201": ("이형 협심증", "변이형 협심증"),
    "I21": ("급성 심근경색", "심근경색증"),
    "I48": ("심방세동", "심방조동"),
    "I50": ("만성 심부전", "심부전증"),
    "I500": ("울혈성 심부전",),
    "I63": ("허혈성 뇌졸중", "뇌경색"),
    "I64": ("뇌졸중",),
    # 근골격계 · 결합조직 · 통증 (NSAIDs 핵심 주효능)
    "M06": (
        "류마티양 관절염",
        "류마티스성 관절염",
        "류마티스 관절염",
        "만성 다발성 관절염",
    ),
    "M10": ("급성통풍", "급성 통풍", "통풍발작", "통풍성 관절염", "급성 통풍성 관절염"),
    "M17": ("퇴행성 슬관절염", "무릎 골관절염"),
    "M19": (
        "골관절염",
        "퇴행성 관절질환",
        "퇴행성 관절염",
        "퇴행성관절증",
        "변형성 관절증",
    ),
    "M45": ("강직성 척추염", "강직성척추염"),
    "M47": ("변형성 척추증", "퇴행성 척추염"),
    "M531": ("경견완증후군", "경견완 증후군"),
    "M542": ("경부통", "목통증"),
    "M545": ("요천통", "요배통", "요통증", "급성 요통", "만성 요통"),
    "M65": ("건초염", "힘줄윤활막염"),
    "M71": ("활액낭염", "점액낭염", "윤활낭염"),
    "M750": ("견관절주위염", "오십견", "유착성 관절낭염"),
    "M77": ("건염", "힘줄염", "건주위염", "골부착부염"),
    "M770": ("골프엘보", "내측 상과염"),
    "M771": ("테니스엘보", "외측 상과염"),
    "M791": ("근막통증증후군",),
    "M81": ("골다공증", "폐경후 골다공증"),
    "T140": ("좌상", "타박상"),
    "T143": ("염좌",),
    # 소화기계
    "K21": ("위식도 역류질환", "위식도역류질환"),
    "K210": ("역류성 식도염", "미란성 식도염"),
    "K25": ("위궤양",),
    "K26": ("십이지장궤양",),
    "K27": ("소화성 궤양", "위·십이지장궤양"),
    "K29": ("급만성 위염", "미란성 위염"),
    "K30": ("소화불량증", "기능성 소화불량증"),
    "K58": ("과민성 대장증후군", "과민성 장증후군"),
    # 호흡기 · 이비인후 · 알레르기
    "J00": ("감기", "코감기", "급성 비인두염"),
    "J01": ("급성 부비동염",),
    "J02": ("인후염", "급성 인두염", "인후두염"),
    "J03": ("편도선염", "급성 편도염", "편도염"),
    "J06": ("급성 상기도감염", "상기도감염증", "상기도염"),
    "J20": ("급성 기관지염",),
    "J30": ("알레르기성 비염", "알레르기 비염"),
    "J301": ("화분증", "계절성 알레르기 비염"),
    "J303": ("통년성 알레르기 비염",),
    "J32": ("만성 부비동염", "축농증"),
    "J44": ("만성 폐쇄성 폐질환",),
    "J45": ("기관지천식", "기관지 천식"),
    # 비뇨생식기계
    "N40": ("전립선비대증", "양성 전립선비대증", "전립선 비대증"),
    "N944": ("원발성 월경곤란증", "일차성 월경곤란증"),
    "N946": ("월경곤란증", "생리통", "월경통"),
    # 피부 · 안과 · 감염 · 신경정신
    "B02": ("대상포진",),
    "B351": ("조갑백선", "손발톱무좀"),
    "B353": ("족부백선", "무좀"),
    "B354": ("체부백선",),
    "B356": ("고부백선", "완선"),
    "B373": ("질칸디다증", "칸디다성 질염"),
    "L20": ("아토피 피부염", "아토피성 피부염"),
    "L21": ("지루성 피부염",),
    "L23": ("접촉성 피부염", "알레르기성 접촉피부염"),
    "L50": ("두드러기", "담마진"),
    "L70": ("심상성 여드름", "여드름"),
    "H101": ("알레르기성 결막염", "알레르기 결막염"),
    "F20": ("조현병", "정신분열병"),
    "F31": ("양극성 장애", "조울증"),
    "F32": ("주요우울장애", "우울증"),
    "F410": ("공황장애",),
    "F411": ("범불안장애",),
    "G20": ("파킨슨병",),
    "G30": ("알츠하이머형 치매", "알츠하이머병"),
    "G40": ("뇌전증", "간질"),
    "G470": ("불면증",),
}


@dataclass(frozen=True)
class DiseaseTerm:
    disease_code: str
    display_term: str
    match_source: str  # 'PRIMARY' | 'SYNONYM'
    base_score: int


def clean_display_term(raw: str) -> str:
    """화면 표시용 매칭어에서 NOS/NEC 등 분류 약어 노이즈를 제거."""
    s = _TRAILING_NOISE_RE.sub("", raw.strip())
    return _SPACE_RE.sub(" ", s).strip() or raw.strip()


def normalize_term(raw: str) -> str:
    s = _BRACKET_RE.sub(r"\1", raw)
    s = _PAREN_RE.sub(" ", s)
    s = _HYPHEN_DOT_RE.sub(" ", s)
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
    """세균명·합성어·부정 접두어 및 '~에는 투여하지 않는다' 제외 문맥 오매칭 차단."""
    after = norm_text[end:]
    if _PATHOGEN_FOLLOW_RE.match(after):
        return False
    if _COMPOUND_RIGHT_BLOCK_RE.match(after):
        return False
    if _EXCLUSION_RIGHT_RE.match(after[:48]):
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


def _extract_candidate_terms(raw: str) -> list[tuple[str, bool]]:
    """원문 상병명에서 (정규화 후보어, 정확표제어_여부) 목록 추출."""
    candidates: list[tuple[str, bool]] = []
    seen: set[str] = set()

    def _add(term: str, is_exact_head: bool) -> None:
        if term and term not in seen and _is_valid_norm_term(term):
            seen.add(term)
            candidates.append((term, is_exact_head))
            compact = term.replace(" ", "")
            if " " in term and len(compact) >= 4 and compact not in seen:
                seen.add(compact)
                candidates.append((compact, is_exact_head))

    full = normalize_term(raw)
    _add(full, True)
    stripped = _UNSPECIFIED_PREFIX_RE.sub("", full).strip()
    if stripped != full:
        _add(stripped, False)

    for seg in _SPLIT_SEMI_RE.split(raw):
        seg_norm = normalize_term(seg)
        _add(seg_norm, seg_norm == full)
        comma_parts = [part.strip() for part in seg.split(",") if part.strip()]
        if len(comma_parts) == 2:
            left_norm = normalize_term(comma_parts[0])
            right_norm = normalize_term(comma_parts[1])
            if _VIRUS_CLAUSE_PREFIX_RE.search(left_norm):
                _add(right_norm, False)

    return candidates


def build_disease_trie(
    disease_rows: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    """KCD 상병명/동의어/임상관용어 기반 최장일치 Trie 구축 (동일 키워드 내 상위-하위 중복 제거)."""
    term_map: dict[str, list[DiseaseTerm]] = defaultdict(list)

    for row in disease_rows:
        code = clean_str(row.get("disease_code"))
        kor_name = clean_str(row.get("disease_kor_name"))
        if not code or not kor_name or code.upper().startswith(_EXCLUDED_PREFIXES):
            continue

        is_complete = clean_str(row.get("complete_flag")) != "N"
        complete_bonus = 4 if is_complete else 0
        clean_kor = clean_display_term(kor_name)

        for cand, is_exact_head in _extract_candidate_terms(kor_name):
            head_bonus = 20 if is_exact_head else 6
            score = min(
                len(cand.replace(" ", "")) * 10 + head_bonus + complete_bonus, 30000
            )
            term_map[cand].append(
                DiseaseTerm(
                    disease_code=code,
                    display_term=clean_kor,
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
                disp_syn = clean_display_term(syn_clean)
                for cand, is_exact_head in _extract_candidate_terms(syn_clean):
                    syn_bonus = 4 if is_exact_head else 0
                    score = min(
                        len(cand.replace(" ", "")) * 10 + syn_bonus + complete_bonus,
                        30000,
                    )
                    term_map[cand].append(
                        DiseaseTerm(
                            disease_code=code,
                            display_term=disp_syn,
                            match_source="SYNONYM",
                            base_score=score,
                        )
                    )

        for alias in _CLINICAL_ALIAS_MAP.get(code, ()):
            disp_alias = clean_display_term(alias)
            for cand, _ in _extract_candidate_terms(alias):
                score = min(
                    len(cand.replace(" ", "")) * 10 + 18 + complete_bonus, 30000
                )
                term_map[cand].append(
                    DiseaseTerm(
                        disease_code=code,
                        display_term=disp_alias,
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

        # 동일 키워드에 대표 상위코드(G43)와 하위 세부코드(G439 상세불명의 편두통)가 함께 걸리면 대표 상위코드만 유지
        all_codes = sorted(best_by_code.keys(), key=len)
        filtered_entries: list[DiseaseTerm] = []
        for entry in best_by_code.values():
            c = entry.disease_code
            has_ancestor_in_same_term = any(
                len(p) >= 3 and p != c and c.startswith(p) for p in all_codes
            )
            if not has_ancestor_in_same_term:
                filtered_entries.append(entry)

        ranked = sorted(
            filtered_entries,
            key=lambda e: (-e.base_score, len(e.disease_code), e.disease_code),
        )
        if not ranked:
            continue

        lead_score = ranked[0].base_score
        top_entries = [
            e for e in ranked[:_MAX_CODES_PER_TERM] if lead_score - e.base_score < 10
        ]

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

    norm_text = _HYPHEN_DOT_RE.sub(" ", cleaned)
    norm_text = _SPACE_RE.sub(" ", norm_text).strip().lower()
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
        for code, (score, term, src) in sorted(best_matches.items())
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
        description="효능·효과 기반 상병코드 자동 매핑 ETL"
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
