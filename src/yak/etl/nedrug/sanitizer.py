from __future__ import annotations

import re

import nh3

ALLOWED_TAGS: set[str] = {
    "p",
    "br",
    "ul",
    "ol",
    "li",
    "strong",
    "b",
    "em",
    "sub",
    "sup",
    "h3",
    "h4",
    "h5",
    "h6",
    "table",
    "caption",
    "thead",
    "tbody",
    "tfoot",
    "colgroup",
    "col",
    "tr",
    "th",
    "td",
}

ALLOWED_ATTRIBUTES: dict[str, set[str]] = {
    "th": {"colspan", "rowspan", "scope"},
    "td": {"colspan", "rowspan"},
    "col": {"span"},
}

_EMPTY_WRAPPER_RE = re.compile(r"<p>\s*(?:&nbsp;|\u00a0)?\s*</p>", re.IGNORECASE)
_MULTI_BR_RE = re.compile(r"(?:<br\s*/?>\s*){3,}", re.IGNORECASE)
_MULTI_BLANK_LINES_RE = re.compile(r"\n{3,}")


def sanitize_nedrug_html(raw_html: str | None) -> tuple[str | None, bool]:
    """허가원문 HTML에서 XSS·인라인스타일을 제거하고 표 구조만 안전하게 보존.

    Returns:
        (정제된 HTML 또는 None, <table> 포함 여부)
    """
    if not raw_html or not raw_html.strip():
        return None, False

    cleaned = nh3.clean(
        raw_html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        strip_comments=True,
    )
    cleaned = _EMPTY_WRAPPER_RE.sub("", cleaned)
    cleaned = _MULTI_BR_RE.sub("<br><br>", cleaned)
    lines = [line.strip() for line in cleaned.splitlines()]
    normalized = "\n".join(line for line in lines if line)
    normalized = _MULTI_BLANK_LINES_RE.sub("\n\n", normalized).strip()

    if not normalized:
        return None, False

    has_table = "<table" in normalized.lower()
    return normalized, has_table
