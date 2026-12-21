from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Literal


@dataclass(frozen=True)
class CautionAdditiveSpec:
    code: str
    label: str
    severity: Literal["high", "caution"]
    clinical_note: str
    pattern: re.Pattern[str]


# sql/06_gold_serving.sql (mv_drug_flags.caution_additive_codes) 와 1:1 동기화된 식약처 주의 첨가제 8종 규칙
CAUTION_ADDITIVE_SPECS: tuple[CautionAdditiveSpec, ...] = (
    CautionAdditiveSpec(
        code="lactose",
        label="유당",
        severity="caution",
        clinical_note="유당불내증 · 갈락토오스 불내증 · Lapp 유당분해효소 결핍증 환자 복용 주의",
        pattern=re.compile(
            r"유당|(?:^|[^가-힣])(?:셀)?락토(?:오[스즈]|스)|(?:^|[^A-Za-z])(?:cellactose|lactose)(?:$|[^A-Za-z])",
            re.IGNORECASE,
        ),
    ),
    CautionAdditiveSpec(
        code="aspartame",
        label="아스파탐",
        severity="high",
        clinical_note="체내에서 페닐알라닌으로 대사됨 — 페닐케톤뇨증(PKU) 환자 투여 제한·주의",
        pattern=re.compile(r"아스파탐|aspartame", re.IGNORECASE),
    ),
    CautionAdditiveSpec(
        code="tar_color",
        label="타르색소",
        severity="caution",
        clinical_note="합성 타르색소 함유 — 알레르기 병력 또는 아스피린 천식 환자 과민반응 주의",
        pattern=re.compile(
            r"(?:적색|황색|청색|녹색|등색|자색|갈색|흑색)\s*[0-9]+\s*호|타르\s*[색섹]소|타르트라진|tartrazine|"
            r"선셋\s*옐로|sunset\s*yellow|알루라\s*레드|allura\s*red|브릴리안트\s*블루|brilliant\s*blue|"
            r"인디고\s*카민|indigo\s*carmine|에리스로신|erythrosine|퀴놀린\s*옐로|quinoline\s*yellow|"
            r"아마란스|폰소\s*4R|ponceau\s*4r",
            re.IGNORECASE,
        ),
    ),
    CautionAdditiveSpec(
        code="benzoate_paraben",
        label="벤조산·파라벤",
        severity="caution",
        clinical_note="보존제 — 피부·점막 과민반응 가능성 및 신생아 투여 시 황달 위험 증가 주의",
        pattern=re.compile(
            r"파라벤|paraben|파라하이드록시\s*벤조에이트|parahydroxybenzoate|"
            r"파[라리]옥시\s*(?:벤조산|안식향산)|(?:^|[^A-Za-z])p-?\s*(?:옥시\s*)?(?:벤조산|안식향산)|"
            r"(?:^|[^가-힣])(?:벤조산|안식향산)|(?:과|배산)(?:벤조산|안식향산)|벤질\s*벤조에이트|소듐\s*벤조에이트|"
            r"(?:sodium|potassium|benzyl)\s*benzoate|benzoic\s*acid",
            re.IGNORECASE,
        ),
    ),
    CautionAdditiveSpec(
        code="sulfite",
        label="아황산류",
        severity="high",
        clinical_note="항산화제 — 천식·알레르기 환자에서 기관지경련·아나필락시스형 과민반응 유발 가능",
        pattern=re.compile(
            r"아황산|중아황산|메타중아황산|피로아황산|차아황산|"
            r"(?:bi|meta|pyro|hydro)?sulfite|metabisulfite|bisulphite|metabisulphite",
            re.IGNORECASE,
        ),
    ),
    CautionAdditiveSpec(
        code="benzalkonium",
        label="벤잘코늄",
        severity="caution",
        clinical_note="보존제 — 점안 시 소프트 콘택트렌즈 흡착·변색 주의(제거 후 투여, 15분 뒤 착용) 및 점막 자극 주의",
        pattern=re.compile(r"벤잘코늄|benzalkonium", re.IGNORECASE),
    ),
    CautionAdditiveSpec(
        code="benzyl_alcohol",
        label="벤질알코올",
        severity="high",
        clinical_note="보존제 — 신생아·미숙아에게 주사제 투여 금기(중증 대사성 산증·호흡곤란 위험) 및 영유아 주의",
        pattern=re.compile(
            r"벤질\s*알코올|벤질\s*알콜|benzyl\s*alcohol",
            re.IGNORECASE,
        ),
    ),
    CautionAdditiveSpec(
        code="sorbitol_fructose",
        label="소르비톨·과당",
        severity="caution",
        clinical_note="당알코올·과당 함유 — 유전성 과당 불내증 환자 주의 및 다량 복용 시 복통·설사 가능",
        pattern=re.compile(
            r"소르비톨|소르비틀|솔비톨|sorbitol|(?:^|[^가-힣])(?:고|액상|결정)?과당(?:[0-9%\s]|$|[^가-힣])|fructose",
            re.IGNORECASE,
        ),
    ),
)

CAUTION_SPEC_BY_CODE: dict[str, CautionAdditiveSpec] = {
    spec.code: spec for spec in CAUTION_ADDITIVE_SPECS
}


def detect_additive_caution_codes(ingr_name: str | None) -> list[str]:
    if not ingr_name or not ingr_name.strip():
        return []
    text = ingr_name.strip()
    return [spec.code for spec in CAUTION_ADDITIVE_SPECS if spec.pattern.search(text)]


def codes_to_labels(codes: list[str] | None) -> list[str]:
    if not codes:
        return []
    labels: list[str] = []
    for c in codes:
        spec = CAUTION_SPEC_BY_CODE.get(c)
        lbl = spec.label if spec else c
        if lbl not in labels:
            labels.append(lbl)
    return labels


def parse_exclude_additive_codes(raw_csv: str | None) -> list[str]:
    """쉼표 구분 제외 필터 파라미터 정규화 및 유효 코드 검증."""
    if not raw_csv or not raw_csv.strip():
        return []
    codes: list[str] = []
    for tok in re.split(r"[,;\s]+", raw_csv.strip()):
        clean = tok.strip().lower()
        if not clean:
            continue
        if clean not in CAUTION_SPEC_BY_CODE:
            raise ValueError(clean)
        if clean not in codes:
            codes.append(clean)
    return codes


def summarize_caution_additives(
    additive_names: list[str],
) -> list[dict[str, Any]]:
    matched_by_code: dict[str, list[str]] = {}
    for raw_name in additive_names:
        name = raw_name.strip()
        if not name:
            continue
        for code in detect_additive_caution_codes(name):
            bucket = matched_by_code.setdefault(code, [])
            if name not in bucket:
                bucket.append(name)

    alerts: list[dict[str, Any]] = []
    for spec in CAUTION_ADDITIVE_SPECS:
        matched = matched_by_code.get(spec.code)
        if matched:
            alerts.append(
                {
                    "code": spec.code,
                    "label": spec.label,
                    "severity": spec.severity,
                    "clinical_note": spec.clinical_note,
                    "matched_additives": matched,
                }
            )
    return alerts
