from __future__ import annotations

import re
from typing import Any

from yak.api.schemas.dispense import DrugDispenseSignal

_GS1_SYMBOLOGY_PREFIX_RE = re.compile(r"^\][A-Za-z0-9]{2}")
_CTRL_CHARS_RE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]+")
_GS1_PAREN_SPACE_RE = re.compile(r"\(01\)\s*(\d{14})")
_GS1_PAREN_TOKEN_RE = re.compile(
    r"\(01\)\s*\d{14}(?:\s*\((?!01\))\d{2,4}\)\s*[A-Za-z0-9\-_./]+)*"
)
_GS1_RAW_LINE_RE = re.compile(
    r"^(?:\][A-Za-z0-9]{2})?01(\d{14})(?:17\d{6}|10[A-Za-z0-9]|21[A-Za-z0-9]|\d{2,})[A-Za-z0-9\-_./]*$"
)
_CODE_TOKEN_SHAPE_RE = re.compile(r"^[A-Za-z0-9()\-]{6,64}$")
# 주의: 식약처 낱알식별에서 "-"는 '일자 분할선' 기호이므로 공란 마커에 절대 포함하지 않음
_EMPTY_LINE_MARKERS = {"", "--", "없음", "(없음)", "무", "無", "none", "null"}

_NON_ORAL_FORM_RE = re.compile(
    r"주사|수액|프리필드|바이알|앰플|펜주|키트주|점적|정주|근주|동결건조|"
    r"점안|점비|점이|안연고|안약|흡입|분무|스프레이|에어로솔|네뷸|"
    r"패취|패치|카타플라스마|첩부|플라스타|경피흡수|"
    r"크림|연고|겔제|젤리|로션|외용|좌제|질정|질좌제|질캡슐|가글|관장|관류|이식"
)
# 품목명 기반 비경구 판별 (route 미기재 시 사용):
# - 도네페질정·세프프로질정·마스질정·뉴돈피질정 등 경구 정제의 '질정' 오탐 방지
# - 반젤리스정 등 경구 정제의 '젤리' 오탐 방지
_NON_ORAL_NAME_RE = re.compile(
    r"주사|수액|프리필드|바이알|앰플|펜주|키트주|점적|정주|근주|동결건조|"
    r"점안|점비|점이|안연고|안약|흡입|분무|스프레이|에어로솔|네뷸|"
    r"패취|패치|카타플라스마|첩부|플라스타|경피흡수|"
    r"크림|연고|로션|외용|좌제|(?<![페피])(?<!프로)(?<!마스)질정|질좌제|질캡슐|가글|관장|관류|이식"
)
_INJECTION_NAME_RE = re.compile(
    r"(?:주사액|주사제|프리필드시린지|펜주|바이알|앰플|주\d|주$|주\(|\d+밀리그램주)"
)
_SOLID_PILL_FORM_RE = re.compile(r"정제|나정|필름코팅정|당의정|서방정|장용정|저작정|발포정|설하정|구강붕해정|캡슐|캅셀|트로키|환제|필름")
_SOLID_PILL_NAME_RE = re.compile(
    r"(?:정|캡슐|캅셀|트로키|필름|환)(?:$|\d|제|\s|밀리|마이크로|mg|mcg|g|%)",
    re.IGNORECASE,
)
_POWDER_LIQUID_FORM_RE = re.compile(
    r"산제|과립|세립|시럽|현탁|엘릭서|드링크|내용액|액제|내복액|겔제|젤리"
)
_POWDER_LIQUID_NAME_RE = re.compile(
    r"(?:산제|과립제?|세립제?|분말|시럽제?|현탁액|현탁용분말|현탁용산|내복액|내용액|액제|겔액|젤리|엘릭서|드링크|엑스산|혼합산|[가-힣]산|[가-힣]액)(?:$|\d|\s|밀리|마이크로|mg|mcg|mL|ml|g|%)"
)
_HIRA_SUSPENSION_GROUP_RE = re.compile(r"현탁액용정제")
_SUSTAINED_KOR_RE = re.compile(
    r"서방|(?:이알|엑스알|씨알|에스알|오로스|엘에이|엠알)(?:정|캡슐|캅셀|과립)"
)
_SUSTAINED_ENG_RE = re.compile(
    r"(?:^|[^A-Za-z])(?:ER|XR|CR|SR|XL|LA|MR|OROS)(?:$|[^A-Za-z])"
)
_ENTERIC_RE = re.compile(r"장용")
_SOFT_CAP_RE = re.compile(r"연질\s*(?:캡슐|캅셀)|연질캡슐|연질캅셀")
_HARD_CAP_RE = re.compile(r"캡슐|캅셀")
_SUBLINGUAL_RE = re.compile(r"설하|볼점막|구강점막")
_EFFERVESCENT_RE = re.compile(r"발포")
_TROCHE_RE = re.compile(r"트로키")
_ODT_RE = re.compile(r"구강붕해|구강용해|오디정")
_CHEWABLE_NAME_RE = re.compile(r"저작정|츄어블|츄정")


def compute_ean13_check_digit(twelve_digits: str) -> str:
    """12자리 본문으로부터 EAN-13 검증번호(13번째 자리)를 계산."""
    total = sum(
        int(ch) * (1 if idx % 2 == 0 else 3)
        for idx, ch in enumerate(twelve_digits[:12])
    )
    return str((10 - (total % 10)) % 10)


def _is_code_like_token(tok: str) -> bool:
    s = _GS1_SYMBOLOGY_PREFIX_RE.sub("", tok.strip())
    if _GS1_PAREN_SPACE_RE.search(s) or _GS1_RAW_LINE_RE.match(s):
        return True
    if not _CODE_TOKEN_SHAPE_RE.match(s):
        return False
    digit_cnt = sum(ch.isdigit() for ch in s)
    return digit_cnt >= 5


def parse_code_tokens(
    raw_text: str | None,
    codes: list[str] | None = None,
) -> list[str]:
    """다중 줄 붙여넣기(PM+20/EMR 탭 복사 포함) 및 바코드 스캐너 문자열에서 코드 토큰 추출."""
    lines: list[str] = []
    if raw_text:
        lines.extend(re.split(r"[\r\n]+", raw_text))
    if codes:
        for c in codes:
            if c:
                lines.extend(re.split(r"[\r\n]+", c))

    tokens: list[str] = []
    for raw_line in lines:
        cleaned_line = _CTRL_CHARS_RE.sub(" ", raw_line).strip()
        if not cleaned_line:
            continue

        gs1_matches = [
            re.sub(r"\s+", "", m.group(0))
            for m in _GS1_PAREN_TOKEN_RE.finditer(cleaned_line)
        ]
        if gs1_matches:
            tokens.extend(gs1_matches)
            continue

        compact_nospace = cleaned_line.strip("\"'`[]<> ")
        if _GS1_RAW_LINE_RE.match(compact_nospace):
            tokens.append(compact_nospace)
            continue

        parts = [
            p.strip("\"'`[]<>,;| ")
            for p in re.split(r"[\s,;|]+", cleaned_line)
            if p.strip("\"'`[]<>,;| ")
        ]
        if not parts:
            continue

        code_parts = [p for p in parts if _is_code_like_token(p)]
        if code_parts:
            tokens.extend(code_parts)
        else:
            tokens.extend(parts)

    return tokens


def expand_code_candidates(token: str) -> tuple[str, list[str], bool]:
    """입력 토큰 1개를 정규화하고 매칭 후보 코드 목록(GS1 GTIN-14 -> 13자리 표준바코드 포함)을 생성."""
    s = _CTRL_CHARS_RE.sub("", token.strip()).strip("\"'`[]<> ")
    s = _GS1_SYMBOLOGY_PREFIX_RE.sub("", s)
    s = _GS1_PAREN_SPACE_RE.sub(r"(01)\1", s)

    m_paren = _GS1_PAREN_SPACE_RE.search(s)
    gtin14: str | None = m_paren.group(1) if m_paren else None
    if gtin14 is None:
        m_raw = _GS1_RAW_LINE_RE.match(s)
        if m_raw:
            gtin14 = m_raw.group(1)

    if gtin14 is None:
        dehyphen = s.replace("-", "")
        if dehyphen.isdigit() and len(dehyphen) in {8, 9, 13, 14}:
            s = dehyphen
        if s.isdigit() and len(s) == 14:
            gtin14 = s

    if gtin14 is not None:
        direct_13 = gtin14[1:]
        recalc_13 = gtin14[1:13] + compute_ean13_check_digit(gtin14[1:13])
        cands = list(dict.fromkeys([direct_13, recalc_13]))
        return direct_13, cands, True

    if s.isdigit() and len(s) == 13:
        return s, [s], True

    norm = s.upper()
    return norm, [norm], False


def _normalize_score_line(
    line_front: str | None, line_back: str | None
) -> tuple[bool, str | None, str | None]:
    def _clean(val: str | None) -> str | None:
        if val is None:
            return None
        v = val.strip()
        return None if v.lower() in _EMPTY_LINE_MARKERS else v

    lf = _clean(line_front)
    lb = _clean(line_back)
    if not lf and not lb:
        return False, None, None

    marks = [x for x in (lf, lb) if x]
    if "+" in marks:
        sym = "+"
    elif "-" in marks:
        sym = "-"
    else:
        sym = marks[0]

    side_desc = f"앞 {lf or '없음'} / 뒤 {lb or '없음'}"
    label = f"분할선 ({sym})"
    return True, label, side_desc


def evaluate_dispense_signal(
    *,
    item_name: str | None,
    route: str | None,
    form_name: str | None,
    appearance: str | None = None,
    line_front: str | None = None,
    line_back: str | None = None,
    has_dur_split: bool = False,
    dur_split_rows: list[dict[str, Any]] | None = None,
) -> DrugDispenseSignal:
    """식약처 DUR 분할주의 · 제형(서방/장용/연질/설하) · 낱알 분할선을 결합해 분할/분쇄를 분리 판정."""
    name = (item_name or "").strip()
    base_name = name.split("(")[0].strip()
    r = (route or "").strip()
    f = (form_name or "").strip()
    app = (appearance or "").strip()
    split_rows = dur_split_rows or []

    has_line, line_label, line_side_desc = _normalize_score_line(line_front, line_back)

    # 1) 비경구(주사·외용·점안·흡입·패취·좌제 등) 제외
    #    단, 투여경로가 명시적으로 내복/경구인 품목(도네페질정·반젤리스정·경구젤리 등)은 비경구로 오분류하지 않음
    is_explicit_oral = r in {"내복", "경구"}
    is_non_oral = r in {"주사", "외용"} or (
        not is_explicit_oral
        and (
            bool(_NON_ORAL_FORM_RE.search(f))
            or bool(_NON_ORAL_NAME_RE.search(base_name))
            or bool(_INJECTION_NAME_RE.search(name))
        )
    )
    if is_non_oral:
        return DrugDispenseSignal(
            is_oral_solid=False,
            has_score_line=False,
            score_line_label=None,
            split_status="na",
            split_label="비경구",
            crush_status="na",
            crush_label="비경구",
            reasons=[],
        )

    dur_split_texts = " ".join(
        f"{row.get('prohibit_content') or ''} {row.get('remark') or ''} {row.get('form_name') or ''}"
        for row in split_rows
    ).strip()
    has_dur_allow_half = any(
        "분할가능" in str(row.get("prohibit_content") or "") for row in split_rows
    )
    has_dur_ban = any(
        "분할불가" in str(row.get("prohibit_content") or "") for row in split_rows
    ) or (bool(has_dur_split) and not has_dur_allow_half)

    cue_all = f"{f} {base_name} {app} {dur_split_texts}"
    is_enteric = bool(_ENTERIC_RE.search(cue_all))
    is_sustained = bool(
        _SUSTAINED_KOR_RE.search(cue_all) or _SUSTAINED_ENG_RE.search(base_name)
    )
    is_soft_cap = bool(_SOFT_CAP_RE.search(cue_all))
    is_sublingual = bool(_SUBLINGUAL_RE.search(f"{f} {base_name}"))
    is_effervescent = bool(_EFFERVESCENT_RE.search(f"{f} {base_name}"))
    is_troche = bool(_TROCHE_RE.search(f"{f} {base_name}"))
    is_odt = bool(_ODT_RE.search(f"{f} {base_name} {app}"))
    # 심평원 표준 제형명 "정제, 저작정" 오분류 방지를 위해 품목명·성상에서만 저작정 감지
    is_chewable = bool(_CHEWABLE_NAME_RE.search(f"{base_name} {app}"))

    # 심평원 묶음 제형명("현탁액제,현탁액용정제,현탁액용산제")의 '현탁액용정제'가
    # 현탁액·현탁용분말 품목을 일반 정제로 오분류하지 않도록 품목명 기준 우선 판별
    cleaned_form_for_solid = _HIRA_SUSPENSION_GROUP_RE.sub("", f)
    name_is_solid_pill = bool(_SOLID_PILL_NAME_RE.search(base_name))
    name_is_powder_liquid = not name_is_solid_pill and bool(
        _POWDER_LIQUID_NAME_RE.search(base_name)
    )
    form_is_solid_pill = bool(_SOLID_PILL_FORM_RE.search(cleaned_form_for_solid))
    form_is_powder_liquid = bool(_POWDER_LIQUID_FORM_RE.search(f))

    is_powder_or_liquid = name_is_powder_liquid or (
        not name_is_solid_pill and not form_is_solid_pill and form_is_powder_liquid
    )

    # 2) 원제형이 산제·과립·시럽·액제인 경우 (단, 장용·서방 과립은 막자 분쇄 금지!)
    if is_powder_or_liquid:
        if is_enteric or is_sustained or has_dur_ban:
            tag = (
                "장용과립" if is_enteric else "서방과립" if is_sustained else "특수과립"
            )
            return DrugDispenseSignal(
                is_oral_solid=True,
                has_score_line=False,
                score_line_label=None,
                split_status="na",
                split_label="과립·현탁",
                crush_status="prohibit",
                crush_label=f"분쇄 불가 ({tag})",
                reasons=[
                    f"{tag} 제제 — 코팅 과립을 막자사발로 추가 분쇄하거나 씹으면 방출 제어 피막이 파손됩니다."
                ],
            )
        return DrugDispenseSignal(
            is_oral_solid=False,
            has_score_line=False,
            score_line_label=None,
            split_status="na",
            split_label="액제·산제",
            crush_status="already_powder_liquid",
            crush_label="원제형 산제·액제",
            reasons=["원제형이 산제·과립 또는 액제입니다."],
        )

    is_hard_cap = not is_soft_cap and bool(_HARD_CAP_RE.search(f"{f} {base_name}"))
    reasons: list[str] = []

    if has_dur_ban:
        reasons.append("식약처 DUR 분할주의 지정 품목 (분할·분쇄 불가)")
    elif has_dur_allow_half:
        remarks = [
            str(row.get("remark") or "").strip()
            for row in split_rows
            if str(row.get("remark") or "").strip()
        ]
        suffix = f" ({remarks[0]})" if remarks else ""
        reasons.append(
            f"식약처 DUR 분할주의: 분할 복용은 가능하나 분쇄·저작 금지{suffix}"
        )

    # 3) 중대 제형 금기 (장용 · 서방 · 연질캡슐 · 설하정 · DUR 분할주의)
    if (
        is_enteric
        or is_sustained
        or is_soft_cap
        or is_sublingual
        or has_dur_ban
        or has_dur_allow_half
    ):
        if is_enteric:
            reason_tag = "장용"
            reasons.append(
                "장용성 제제 — 분쇄·분할 시 장용 피막이 손상되어 위장관 자극 또는 약효 소실 우려"
            )
        elif is_sustained:
            reason_tag = "서방"
            reasons.append(
                "서방성 제제 — 가루로 분쇄 시 유효성분이 일시에 방출(Dose dumping)되어 과량투여 부작용 위험"
            )
        elif is_soft_cap:
            reason_tag = "연질캡슐"
            reasons.append("액상 충전 연질캡슐 — 절단·분쇄 조제 불가")
        elif is_sublingual:
            reason_tag = "설하정"
            reasons.append("설하·구강점막 흡수 제제 — 분쇄 또는 경관투여 시 약효 소실")
        else:
            reason_tag = "DUR 분할주의"

        crush_label = f"분쇄 불가 ({reason_tag})"

        if has_dur_allow_half or (
            is_sustained
            and has_line
            and not has_dur_ban
            and not is_enteric
            and not is_soft_cap
        ):
            split_status = "caution"
            split_label = "반알만 가능 (분쇄금기)"
            if line_side_desc:
                reasons.append(
                    f"분할선({line_side_desc}) 기준 반알 분할만 허용, 분쇄·씹기 금지"
                )
        else:
            split_status = "prohibit"
            split_label = "분할 불가"

        return DrugDispenseSignal(
            is_oral_solid=True,
            has_score_line=has_line,
            score_line_label=line_label or "분할선 없음",
            split_status=split_status,
            split_label=split_label,
            crush_status="prohibit",
            crush_label=crush_label,
            reasons=reasons,
        )

    # 4) 발포정 · 트로키 · 구강붕해정 · 경질캡슐 · 저작정 주의 분기
    if is_effervescent:
        return DrugDispenseSignal(
            is_oral_solid=True,
            has_score_line=has_line,
            score_line_label=line_label or "분할선 없음",
            split_status="scored" if has_line else "prohibit",
            split_label=line_label
            if (has_line and line_label)
            else "분할 불가 (발포정)",
            crush_status="prohibit",
            crush_label="분쇄 불가 (발포정)",
            reasons=[
                "발포정 — 일반 산제 혼합 분쇄 금지, 투여 직전 물에 완전 용해하여 복용"
            ],
        )

    if is_troche:
        return DrugDispenseSignal(
            is_oral_solid=True,
            has_score_line=has_line,
            score_line_label=line_label or "분할선 없음",
            split_status="prohibit",
            split_label="분할 부적합 (트로키)",
            crush_status="prohibit",
            crush_label="분쇄 불가 (트로키)",
            reasons=[
                "트로키제 — 구강 내 서서히 녹여 국소 작용하는 제형으로 산제 분쇄 부적합"
            ],
        )

    if is_hard_cap:
        return DrugDispenseSignal(
            is_oral_solid=True,
            has_score_line=False,
            score_line_label=None,
            split_status="prohibit",
            split_label="캡슐 분할불가",
            crush_status="caution",
            crush_label="캡슐 개봉주의",
            reasons=[
                "경질캡슐 — 반알 분할 불가, 탈캡슐 산제 조제 시 내용물 자극성·흡습성 및 허가사항 확인 필요"
            ],
        )

    if is_odt:
        is_odf = "필름" in f"{f} {base_name}"
        odt_title = "구강붕해필름" if is_odf else "구강붕해정"
        return DrugDispenseSignal(
            is_oral_solid=True,
            has_score_line=has_line,
            score_line_label=line_label or "분할선 없음",
            split_status="scored" if has_line else "unscored",
            split_label=line_label if (has_line and line_label) else "분할선 없음",
            crush_status="caution",
            crush_label="분쇄 주의 (구강붕해)",
            reasons=[
                f"{odt_title} — 습기에 매우 취약하여 일반 산제 포장과 혼합 분쇄 시 변질 주의 (소량 물 붕해 현탁은 허가사항 확인)"
            ],
        )

    if is_chewable:
        reasons.append("저작정 — 분할·조제 시 흡습성 및 허가사항 복용법 확인")

    # 5) 일반 경구 정제 (DUR·제형상 명시적 분쇄금기 신호 없음)
    if has_line and line_label:
        if line_side_desc:
            reasons.append(f"낱알 식별 분할선 등록 ({line_side_desc})")
        return DrugDispenseSignal(
            is_oral_solid=True,
            has_score_line=True,
            score_line_label=line_label,
            split_status="scored",
            split_label=line_label,
            crush_status="none_flagged",
            crush_label="분쇄금기 신호 없음",
            reasons=reasons,
        )

    return DrugDispenseSignal(
        is_oral_solid=True,
        has_score_line=False,
        score_line_label="분할선 없음",
        split_status="unscored",
        split_label="분할선 없음",
        crush_status="none_flagged",
        crush_label="분쇄금기 신호 없음",
        reasons=reasons,
    )
