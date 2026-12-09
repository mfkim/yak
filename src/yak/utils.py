from __future__ import annotations

import datetime
import hashlib
import html
import json
import re
import xml.etree.ElementTree as ET
from decimal import Decimal
from typing import Any

_DATE_RE = re.compile(r"^(\d{4})[-./]?(\d{2})[-./]?(\d{2})")
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_MULTI_SPACE_RE = re.compile(r"[ \t]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")


def clean_str(val: Any) -> str | None:
    """앞뒤 공백을 제거하고 빈 문자열·널 표기('None'/'nan'/'null')를 None으로 통일."""
    if val is None:
        return None
    s = str(val).strip()
    if not s or s.lower() in {"none", "nan", "null"}:
        return None
    return s


def parse_date(val: Any) -> datetime.date | None:
    """YYYYMMDD, YYYYMMDDHHMMSS, YYYY-MM-DD, YYYY-MM-DD HH:MM:SS 등 다양한 날짜 포맷을 date로 변환."""
    if isinstance(val, datetime.datetime):
        return val.date()
    if isinstance(val, datetime.date):
        return val
    s = clean_str(val)
    if not s:
        return None
    m = _DATE_RE.match(s)
    if not m:
        return None
    try:
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def parse_bool_yn(val: Any) -> bool | None:
    """'Y'/'N' 또는 불리언 문자열을 bool | None으로 변환."""
    if isinstance(val, bool):
        return val
    s = clean_str(val)
    if not s:
        return None
    upper = s.upper()
    if upper in {"Y", "YES", "TRUE", "1"}:
        return True
    if upper in {"N", "NO", "FALSE", "0"}:
        return False
    return None


def parse_int(val: Any) -> int | None:
    """쉼표·공백이 섞인 정수 문자열을 int | None으로 안전 변환."""
    if isinstance(val, bool):
        return None
    if isinstance(val, int):
        return val
    s = clean_str(val)
    if not s:
        return None
    s = s.replace(",", "")
    try:
        return int(s)
    except ValueError:
        try:
            f = float(s)
            return int(f) if f.is_integer() else None
        except ValueError:
            return None


def clean_html(val: Any) -> str | None:
    """e약은요 등 HTML 태그가 포함된 문서를 줄바꿈 보존 평문으로 정제."""
    s = clean_str(val)
    if not s:
        return None
    s = re.sub(r"(?i)<br\s*/?>", "\n", s)
    s = re.sub(r"(?i)</(p|div|li|tr|h[1-6])>", "\n", s)
    s = _HTML_TAG_RE.sub("", s)
    s = html.unescape(s)
    lines = [_MULTI_SPACE_RE.sub(" ", line).strip() for line in s.splitlines()]
    text = "\n".join(line for line in lines if line)
    return _MULTI_NEWLINE_RE.sub("\n\n", text).strip() or None


def clean_mfds_xml(val: Any) -> str | None:
    """식약처 EE/UD/NB/PN XML 문서를 소제목·문단 구조를 살린 평문으로 정제."""
    s = clean_str(val)
    if not s:
        return None
    if not s.lstrip().startswith("<"):
        return clean_html(s)
    try:
        root = ET.fromstring(s)
    except ET.ParseError:
        return clean_html(s)

    parts: list[str] = []
    for elem in root.iter():
        tag = elem.tag.upper()
        title = clean_str(elem.attrib.get("title"))
        if tag in {"SECTION", "ARTICLE"} and title:
            parts.append(title)
        if tag == "PARAGRAPH":
            raw_p = "".join(elem.itertext())
            cleaned_p = clean_html(raw_p)
            if cleaned_p:
                parts.append(cleaned_p)

    if not parts:
        return clean_html("".join(root.itertext()))
    return "\n".join(parts).strip() or None


def sha256_key(*parts: Any) -> str:
    """결정적 32자리 소문자 hex 합성키 생성 (DB CHECK: ^[0-9a-f]{32}$)."""
    normalized = "\x1f".join("" if p is None else str(p).strip() for p in parts)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:32]


def _json_default(obj: Any) -> Any:
    if isinstance(obj, (datetime.date, datetime.datetime)):
        return obj.isoformat()
    if isinstance(obj, Decimal):
        return str(obj)
    return str(obj)


def compute_row_hash(payload: dict[str, Any]) -> str:
    """비즈니스 컬럼 딕셔너리의 정규화 64자리 SHA-256 hex 생성 (DB CHECK: ^[0-9a-f]{64}$)."""
    canonical = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=_json_default,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
