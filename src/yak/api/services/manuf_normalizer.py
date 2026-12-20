from __future__ import annotations

import re

_TAGGED_STEP_RE = re.compile(r"\[([^\]]+)\]\s*([^,\[\]/;]+)")
_SECONDARY_ONLY_STEPS = ("포장", "시험", "검사", "멸균", "보관", "품질")

_CORP_TOKEN_RE = re.compile(
    r"(?:주식회사|\(주\)|㈜|유한회사|\(유\)|유한책임회사|\(합\)|합자회사|재단법인|\(재\)|사단법인|\(사\))"
)
_EN_LEGAL_SUFFIX_RE = re.compile(
    r"\b(?:co\.?,?\s*ltd\.?|ltd\.?|inc\.?|corp\.?|gmbh|s\.?a\.?|llc|plc|b\.?v\.?|ag)\b\.?",
    re.IGNORECASE,
)
# 공장 위치·호수 접미사 분리 (예: "세종 제 1공장", "화성 제1공장", "향남공장", "제 2공장")
_PLANT_SUFFIX_RE = re.compile(
    r"\s+(?:(?:세종|화성|제천|충주|안성|진천|횡성|청원|안산|부산|용인|오송|오창|향남|익산|문경|천안|아산|평택|음성|김포|시흥|반월|성남|원주|춘천|달성|구미|양산|창원|강릉|전주|완주|군산|김해|밀양|포항|경산|칠곡|논산|금산|부여|공주|예산|당진|서산|홍성|보령|옥천|영동|증평|괴산|단양|정읍|남원|나주|순천|여수|목포|제주|판교|송도|남동|부평|시화|녹산|장유)\s*)?"
    r"(?:제\s*\d+\s*공장|\d+\s*공장|공장).*$"
)
_NON_KEY_CHARS_RE = re.compile(r"[^가-힣a-z0-9]+")


def extract_core_consign_company(raw: str | None) -> str | None:
    """위탁제조원 원문에서 단순 포장·시험 수탁사를 걸러내고 핵심 제조(전공정·제조) 수탁사를 추출."""
    if not raw or not raw.strip():
        return None
    text = raw.strip()

    tagged = list(_TAGGED_STEP_RE.finditer(text))
    if tagged:
        core_candidates: list[str] = []
        fallback_candidates: list[str] = []
        for m in tagged:
            step = m.group(1).strip()
            comp = m.group(2).strip(" ,;/")
            if not comp:
                continue
            fallback_candidates.append(comp)
            is_full = "전공정" in step or "반제품" in step
            has_manuf = "제조" in step
            is_secondary = any(tok in step for tok in _SECONDARY_ONLY_STEPS)
            if is_full or (has_manuf and not is_secondary):
                core_candidates.append(comp)
        if core_candidates:
            return core_candidates[0]
        return None

    parts = [p.strip() for p in re.split(r"[,;/]+", text) if p.strip()]
    return parts[0] if parts else None


def _dedup_repeated_prefix(text: str) -> str:
    """'(주)마더스제약 (주)마더스제약 제 1공장' 처럼 법인명이 연속 중복 기재된 원문을 정리."""
    tokens = text.split()
    if len(tokens) >= 2 and tokens[0] == tokens[1]:
        return " ".join([tokens[0], *tokens[2:]])
    return text


def clean_company_display_name(raw: str | None) -> str:
    """화면 칩·리포트 표시용 깔끔한 제조원·제약사명 (법인격 기호 및 공장 꼬리표 제거)."""
    if not raw or not raw.strip():
        return "미상"
    s = _dedup_repeated_prefix(re.sub(r"\s+", " ", raw.strip()))
    s = _PLANT_SUFFIX_RE.sub("", s).strip()
    if re.search(r"[가-힣]", s):
        stripped = _CORP_TOKEN_RE.sub("", s).strip(" ·,()-")
        if stripped:
            s = re.sub(r"\s+", " ", stripped)
    return s


def extract_plant_note(raw: str | None) -> str | None:
    """원문에 공장명이 포함된 경우 보조 위치 정보(예: '세종 제1공장')만 추출."""
    if not raw or not raw.strip():
        return None
    s = _dedup_repeated_prefix(re.sub(r"\s+", " ", raw.strip()))
    m = _PLANT_SUFFIX_RE.search(s)
    if not m:
        return None
    note = re.sub(r"제\s+(\d+)\s*공장", r"제\1공장", m.group(0).strip())
    return note or None


def normalize_company_key(raw: str | None) -> str | None:
    """동일 법인 클러스터링용 정규화 키 (예: '주식회사제뉴원사이언스 세종 제 1공장' -> '제뉴원사이언스')."""
    if not raw or not raw.strip():
        return None
    s = _dedup_repeated_prefix(raw.strip())
    s = _PLANT_SUFFIX_RE.sub("", s)
    s = _CORP_TOKEN_RE.sub("", s)
    if not re.search(r"[가-힣]", s):
        s = _EN_LEGAL_SUFFIX_RE.sub("", s)
    key = _NON_KEY_CHARS_RE.sub("", s.lower())
    return key or None


def resolve_actual_manufacturer(
    *,
    entp_name: str | None,
    bundle_manuf_name: str | None,
    consign_manufacturer: str | None,
    is_imported: bool,
) -> tuple[str, str, str | None, bool]:
    """품목의 실제 생산 제조원 (cmo_key, display_label, plant_note, is_consigned_or_bundled) 판정."""
    entp_key = normalize_company_key(entp_name)

    if bundle_manuf_name and bundle_manuf_name.strip():
        b_key = normalize_company_key(bundle_manuf_name)
        if b_key:
            return (
                b_key,
                clean_company_display_name(bundle_manuf_name),
                extract_plant_note(bundle_manuf_name),
                True,
            )

    core_consign = extract_core_consign_company(consign_manufacturer)
    if core_consign:
        c_key = normalize_company_key(core_consign)
        if c_key:
            return (
                c_key,
                clean_company_display_name(core_consign),
                extract_plant_note(core_consign),
                c_key != entp_key,
            )

    if is_imported:
        imp_key = f"import:{entp_key or 'unknown'}"
        imp_label = f"{clean_company_display_name(entp_name)} (수입)"
        return imp_key, imp_label, None, False

    self_key = entp_key or "unknown"
    self_label = clean_company_display_name(entp_name)
    return self_key, self_label, None, False
