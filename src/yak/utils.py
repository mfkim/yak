from __future__ import annotations

import datetime
import hashlib
import html
import json
import re
import xml.etree.ElementTree as ET
from decimal import Decimal
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import nh3
from bs4 import BeautifulSoup

_DATE_RE = re.compile(r"^(\d{4})[-./]?(\d{2})[-./]?(\d{2})")
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_TABLE_BLOCK_RE = re.compile(r"(?is)(<table\b.*?</table>)")
_MULTI_SPACE_RE = re.compile(r"[ \t]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")

_ALLOWED_TABLE_TAGS: set[str] = {
    "table",
    "caption",
    "colgroup",
    "col",
    "thead",
    "tbody",
    "tfoot",
    "tr",
    "th",
    "td",
    "p",
    "br",
    "ul",
    "ol",
    "li",
    "sup",
    "sub",
    "strong",
    "b",
    "em",
    "i",
}

_ALLOWED_TABLE_ATTRS: dict[str, set[str]] = {
    "th": {"colspan", "rowspan", "scope"},
    "td": {"colspan", "rowspan"},
    "col": {"span"},
}


def clean_str(val: Any) -> str | None:
    """앞뒤 공백을 제거하고 빈 문자열·널 표기('None'/'nan'/'null')를 None으로 통일."""
    if val is None:
        return None
    s = str(val).strip()
    if not s or s.lower() in {"none", "nan", "null"}:
        return None
    return s


_NEDRUG_PDF_URL_RE = re.compile(
    r"^(?:https?://nedrug\.mfds\.go\.kr)?/pbp/cmn/(?:pdfdownload|pdf/drb)/([^/?#\s]+)/([^/?#\s]+)(.*)$",
    re.IGNORECASE,
)


def normalize_mfds_doc_url(val: Any) -> str | None:
    """식약처 구형 PDF URL(/PBP/CMN/PDFDOWNLOAD/{seq}/{doc})을 현행(/pbp/cmn/pdf/drb/{seq}/{DOC})으로 정규화."""
    s = clean_str(val)
    if not s:
        return None
    m = _NEDRUG_PDF_URL_RE.match(s)
    if m:
        item_seq, doc_code, tail = m.group(1), m.group(2).upper(), m.group(3)
        return f"https://nedrug.mfds.go.kr/pbp/cmn/pdf/drb/{item_seq}/{doc_code}{tail}"
    if s.lower().startswith(("http://", "https://")):
        parts = urlsplit(s)
        scheme = parts.scheme.lower()
        netloc = parts.netloc.lower()
        if netloc == "nedrug.mfds.go.kr":
            scheme = "https"
        return urlunsplit((scheme, netloc, parts.path, parts.query, parts.fragment))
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


def sanitize_mfds_table_html(raw_html: str) -> str | None:
    """식약처 공식 XML 내 표 마크업을 nh3로 살균하고 단일 행<table> HTML로 정규화."""
    s = clean_str(raw_html)
    if not s:
        return None
    lower = s.lower()
    if "<table" not in lower:
        if any(tok in lower for tok in ("<tbody", "<thead", "<tr", "<td", "<th")):
            s = f"<table>{s}</table>"
        else:
            return None
    cleaned = nh3.clean(
        s,
        tags=_ALLOWED_TABLE_TAGS,
        attributes=_ALLOWED_TABLE_ATTRS,
        clean_content_tags={"script", "style"},
    )
    if "<table" not in cleaned or ("<td" not in cleaned and "<th" not in cleaned):
        return None
    return re.sub(r"\s+", " ", cleaned).strip()


def table_html_to_text(table_html: str) -> str:
    """<table> HTML을 행 단위 '셀1 | 셀2' 평문으로 변환 (검색·신/간장애 스니펫용)."""
    soup = BeautifulSoup(table_html, "html.parser")
    rows_out: list[str] = []
    caption = soup.find("caption")
    if caption:
        cap_txt = _MULTI_SPACE_RE.sub(" ", caption.get_text(" ", strip=True)).strip()
        if cap_txt:
            rows_out.append(cap_txt)
    for tr in soup.find_all("tr"):
        cells: list[str] = []
        for cell in tr.find_all(["th", "td"]):
            txt = _MULTI_SPACE_RE.sub(" ", cell.get_text(" ", strip=True)).strip()
            if txt and txt != "\xa0":
                cells.append(txt)
        if cells:
            rows_out.append(" | ".join(cells))
    return "\n".join(rows_out).strip()


def clean_html(val: Any) -> str | None:
    """HTML 태그가 포함된 문서를 줄바꿈·표 행 구조를 보존한 평문으로 정제."""
    s = clean_str(val)
    if not s:
        return None
    if "<table" in s.lower():
        chunks: list[str] = []
        for part in _TABLE_BLOCK_RE.split(s):
            if not part:
                continue
            if _TABLE_BLOCK_RE.fullmatch(part):
                tbl_txt = table_html_to_text(part)
                if tbl_txt:
                    chunks.append(tbl_txt)
            else:
                plain = _strip_non_table_html(part)
                if plain:
                    chunks.append(plain)
        joined = "\n".join(chunks).strip()
        return _MULTI_NEWLINE_RE.sub("\n\n", joined) or None
    return _strip_non_table_html(s)


def _strip_non_table_html(s: str) -> str | None:
    s = re.sub(r"(?i)<br\s*/?>", "\n", s)
    s = re.sub(r"(?i)</(p|div|li|tr|h[1-6])>", "\n", s)
    s = _HTML_TAG_RE.sub("", s)
    s = html.unescape(s)
    lines = [_MULTI_SPACE_RE.sub(" ", line).strip() for line in s.splitlines()]
    text = "\n".join(line for line in lines if line)
    return _MULTI_NEWLINE_RE.sub("\n\n", text).strip() or None


def clean_mfds_xml(val: Any) -> str | None:
    """식약처 EE/UD/NB/PN 공식 XML을 정제하되 tagName='table' 표는 nh3 살균 HTML로 보존."""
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
            tag_name = (elem.attrib.get("tagName") or "").strip().lower()
            if len(elem) == 0:
                raw_inner = elem.text or ""
            else:
                raw_inner = (elem.text or "") + "".join(
                    ET.tostring(ch, encoding="unicode") for ch in elem
                )

            if tag_name == "table":
                tbl_html = sanitize_mfds_table_html(raw_inner)
                if tbl_html:
                    parts.append(tbl_html)
                    continue

            if "<table" in raw_inner.lower():
                for chunk in _TABLE_BLOCK_RE.split(raw_inner):
                    if not chunk or not chunk.strip():
                        continue
                    if _TABLE_BLOCK_RE.fullmatch(chunk):
                        tbl_html = sanitize_mfds_table_html(chunk)
                        if tbl_html:
                            parts.append(tbl_html)
                        else:
                            cleaned_fallback = clean_html(chunk)
                            if cleaned_fallback:
                                parts.append(cleaned_fallback)
                    else:
                        cleaned_chunk = clean_html(chunk)
                        if cleaned_chunk:
                            parts.append(cleaned_chunk)
                continue

            cleaned_p = clean_html("".join(elem.itertext()))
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


_DUR_GLUED_HEADER_RE = re.compile(
    r"(안전성(?:\s*및\s*유효성)?\s*미확립)(?=[A-Za-z0-9(\[])"
    r"|(안전성(?:\s*및\s*유효성)?\s*미확립)(?!\s)"
    r"(?!(?:임|됨|된|으로|에|하|시|이|며|고)(?:\s|[.,)]|$))(?=[가-힣]{2})"
)
_DUR_TRUNCATED_TAILS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"발생\s*가$"), "발생 가능"),
    (
        re.compile(
            r"(나타날|증가할|감소할|초래할|유발할|일으킬|미칠|악화될|저하될)\s*수\s*있$"
        ),
        r"\1 수 있음",
    ),
    (re.compile(r"(위험이|가능성이|우려가|보고가|사례가)\s*있$"), r"\1 있음"),
    (re.compile(r"병용\s*금$"), "병용 금기"),
    (re.compile(r"투여\s*금$"), "투여 금기"),
)


_DUR_SENTENCE_DOT_RE = re.compile(r"([가-힣])\.(?=[가-힣A-Za-z0-9])")
_DUR_HANJA_UNITS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(\d+)\s*週"), r"\1주"),
    (re.compile(r"(\d+)\s*歲"), r"\1세"),
    (re.compile(r"(\d+)\s*日"), r"\1일"),
)


_DUR_SYMBOL_MAP: tuple[tuple[str, str], ...] = (
    ("㎎", "mg"),
    ("㎍", "μg"),
    ("㎏", "kg"),
    ("㎖", "mL"),
    ("㎕", "μL"),
)

_DUR_SHORT_UNIT_TAIL = r"(?=$|[^가-힣]|(?:을|를|이|가|은|는|의|에|에서|으로|로|씩|당|까지|만|이상|이하|미만|초과)(?=$|[^가-힣]))"

_DUR_NUMERIC_UNIT_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(
            r"(\d)\s*(?:밀리그램|밀리그람|미리그램|미리그람)(?:\s*\(\s*(?:mg|㎎)\s*\))?",
            re.IGNORECASE,
        ),
        r"\1mg",
    ),
    (
        re.compile(
            r"(\d)\s*(?:마이크로그램|마이크로그람)(?:\s*\(\s*(?:μg|ug|mcg|㎍)\s*\))?",
            re.IGNORECASE,
        ),
        r"\1μg",
    ),
    (
        re.compile(
            r"(\d)\s*(?:킬로그램|킬로그람)(?:\s*\(\s*(?:kg|㎏)\s*\))?",
            re.IGNORECASE,
        ),
        r"\1kg",
    ),
    (
        re.compile(
            r"(\d)\s*(?:나노그램|나노그람)(?:\s*\(\s*ng\s*\))?",
            re.IGNORECASE,
        ),
        r"\1ng",
    ),
    (
        re.compile(
            r"(\d)\s*(?:밀리리터|밀리리타|미리리터)(?:\s*\(\s*(?:mL|ml|㎖)\s*\))?",
            re.IGNORECASE,
        ),
        r"\1mL",
    ),
    (
        re.compile(
            r"(\d)\s*(?:마이크로리터|마이크로리타)(?:\s*\(\s*(?:μL|ul|㎕)\s*\))?",
            re.IGNORECASE,
        ),
        r"\1μL",
    ),
    (
        re.compile(
            r"(\d)\s*국제단위(?:\s*\(\s*(?:IU|I\.U\.)\s*\))?",
            re.IGNORECASE,
        ),
        r"\1IU",
    ),
    (
        re.compile(r"(\d)\s*밀리당량(?:\s*\(\s*mEq\s*\))?", re.IGNORECASE),
        r"\1mEq",
    ),
    (
        re.compile(r"(\d)\s*밀리몰(?:\s*\(\s*mmol\s*\))?", re.IGNORECASE),
        r"\1mmol",
    ),
    (
        re.compile(
            r"(\d)\s*(?:그램|그람)(?:\s*\(\s*g\s*\))?" + _DUR_SHORT_UNIT_TAIL,
            re.IGNORECASE,
        ),
        r"\1g",
    ),
    (
        re.compile(
            r"(\d)\s*(?:리터|리타)(?:\s*\(\s*(?:L|l|ℓ)\s*\))?" + _DUR_SHORT_UNIT_TAIL,
            re.IGNORECASE,
        ),
        r"\1L",
    ),
)


def normalize_dur_units(val: str | None) -> str | None:
    """DUR 정량 기준 및 안내문 내 숫자 뒤 한글 용량 단위(2,000밀리그램 -> 2,000mg)를 표준 기호로 정규화."""
    if val is None:
        return None
    s = val.strip()
    if not s:
        return None
    for sym_old, sym_new in _DUR_SYMBOL_MAP:
        s = s.replace(sym_old, sym_new)
    for pat, repl in _DUR_NUMERIC_UNIT_RULES:
        s = pat.sub(repl, s)
    return s


def clean_dur_text(val: Any) -> str | None:
    """식약처 DUR 원문의 외곽 따옴표, 마침표 공백 누락, 한자 단위(1週), 절단 어미를 정제."""
    s = clean_str(val)
    if not s:
        return None
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"' and s.count('"') == 2:
        s = s[1:-1].strip()
    for h_pat, h_repl in _DUR_HANJA_UNITS:
        s = h_pat.sub(h_repl, s)
    s = _DUR_GLUED_HEADER_RE.sub(lambda m: f"{m.group(1) or m.group(2)} · ", s)
    s = _DUR_SENTENCE_DOT_RE.sub(r"\1. ", s)
    for pat, repl in _DUR_TRUNCATED_TAILS:
        s = pat.sub(repl, s)
    s = normalize_dur_units(s) or ""
    return s or None


def _split_top_level_commas(line: str) -> list[str]:
    parts: list[str] = []
    buf: list[str] = []
    depth = 0
    for ch in line:
        if ch in "([":
            depth += 1
        elif ch in ")]" and depth > 0:
            depth -= 1
        if ch == "," and depth == 0:
            parts.append("".join(buf).strip())
            buf.clear()
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def clean_easy_guide_text(val: Any) -> str | None:
    """식약처 e약은요 원문의 연속 중복 나열 구절(예: 식욕부진..구토 2회 반복)을 정제."""
    s = clean_str(val)
    if not s:
        return None
    out_lines: list[str] = []
    for raw_line in s.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if "," not in line:
            out_lines.append(line)
            continue
        tokens = _split_top_level_commas(line)
        deduped: list[str] = []
        i = 0
        n = len(tokens)
        while i < n:
            matched_w = 0
            max_w = min(8, (n - i) // 2)
            for w in range(max_w, 0, -1):
                left = [re.sub(r"\s+", "", t) for t in tokens[i : i + w]]
                right = [re.sub(r"\s+", "", t) for t in tokens[i + w : i + 2 * w]]
                if left == right and any(left):
                    matched_w = w
                    break
            if matched_w > 0:
                deduped.extend(tokens[i : i + matched_w])
                i += matched_w * 2
            else:
                deduped.append(tokens[i])
                i += 1
        out_lines.append(", ".join(deduped))
    return "\n".join(out_lines) if out_lines else None
