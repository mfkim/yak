from __future__ import annotations

import datetime
import hashlib
import re
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import unquote, urljoin

from bs4 import BeautifulSoup, Tag

from yak.etl.nedrug.sanitizer import sanitize_nedrug_html
from yak.utils import clean_str, compute_row_hash, parse_date, parse_int

NEDRUG_BASE_URL = "https://nedrug.mfds.go.kr"

_UPDATE_TS_RE = re.compile(r"updateTs([^&]+?)b(?:&|$)")
_POPUP_PATH_RE = re.compile(r"pbpPopup\(\s*['\"]([^'\"]+)['\"]")
_MOBILE_LABEL_RE = re.compile(r"^(?:순번|변경일자|변경항목|변경내용)\s*")
_NEGATIVE_RMP_VALUES = frozenset({"-", "없음", "해당없음", "해당 없음", "비대상", "n", "no"})


@dataclass
class NedrugParsedPage:
    enrichment: dict[str, Any]
    production_records: list[dict[str, Any]] = field(default_factory=list)
    change_history: list[dict[str, Any]] = field(default_factory=list)
    parse_warnings: list[str] = field(default_factory=list)


def extract_cache_ts(url: str | None) -> str | None:
    """getItemDetailCache URL의 cacheSeq 파라미터에서 updateTs 문자열 추출."""
    if not url:
        return None
    decoded = unquote(url)
    m = _UPDATE_TS_RE.search(decoded)
    if not m:
        return None
    ts = clean_str(m.group(1))
    return ts[:64] if ts else None


def infer_doc_scope(change_type: str | None) -> str:
    """변경항목 문자열을 doc_scope('EE' | 'UD' | 'NB' | 'ALL')으로 매핑."""
    text = (change_type or "").replace(" ", "")
    if not text:
        return "ALL"
    hits: set[str] = set()
    if "효능" in text:
        hits.add("EE")
    if "용법" in text or "용량" in text:
        hits.add("UD")
    if "주의사항" in text or "부작용" in text or "이상반응" in text:
        hits.add("NB")
    if len(hits) == 1:
        return next(iter(hits))
    return "ALL"


def build_change_key(
    item_seq: str,
    doc_scope: str,
    change_date_raw: str | None,
    change_type: str | None,
    change_summary: str | None = None,
) -> str:
    """변경이력 멱등 적재용 64자리 SHA-256 키 생성."""
    parts = [
        item_seq.strip(),
        doc_scope.strip(),
        (change_date_raw or "").strip(),
        (change_type or "").strip(),
        (change_summary or "").strip(),
    ]
    return hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()


def _extract_unit_weight(soup: BeautifulSoup) -> str | None:
    sec = soup.select_one("#scroll_02")
    if not sec:
        return None
    for h3 in sec.select("h3.cont_title3, h3"):
        txt = clean_str(h3.get_text(" ", strip=True))
        if txt and ("중" in txt or "밀리그램" in txt or "그램" in txt):
            return txt.rstrip("-").strip() or None
    return None


def _extract_eguide_video_url(soup: BeautifulSoup) -> str | None:
    sec = soup.select_one("#scroll_99")
    if not sec:
        return None
    for el in sec.select("[onclick]"):
        onclick = str(el.get("onclick") or "")
        if "easyMovie" not in onclick:
            continue
        m = _POPUP_PATH_RE.search(onclick)
        if m:
            return urljoin(NEDRUG_BASE_URL, m.group(1))
    return None


def _extract_insert_pdf_url(soup: BeautifulSoup) -> str | None:
    sec = soup.select_one("#scroll_01")
    if not sec:
        return None
    for el in sec.select("a[href]"):
        href = clean_str(el.get("href"))
        if (
                href
                and href != "#"
                and not href.lower().startswith("javascript:")
                and (
                "filedown" in href.lower()
                or "download" in href.lower()
                or "첨부" in el.get_text()
        )
        ):
            return urljoin(NEDRUG_BASE_URL, href)
    return None


def _extract_section_html(soup: BeautifulSoup, element_id: str) -> tuple[str | None, bool]:
    node = soup.find(id=element_id)
    if not isinstance(node, Tag):
        return None, False
    return sanitize_nedrug_html(node.decode_contents())


def _extract_misc_info(soup: BeautifulSoup) -> tuple[bool | None, str | None, str | None]:
    """#scroll_07 표에서 (is_rmp_target, rmp_summary, pack_detail_text) 추출."""
    sec = soup.select_one("#scroll_07")
    if not sec:
        return None, None, None

    is_rmp: bool | None = None
    rmp_summary: str | None = None
    pack_detail: str | None = None

    for tr in sec.select("tr"):
        th = tr.find("th")
        td = tr.find("td")
        if not th or not td:
            continue
        label = th.get_text(" ", strip=True).replace(" ", "")
        value = clean_str(td.get_text(" ", strip=True))

        if "RMP대상" in label:
            rmp_summary = value
            if value is None or value.lower() in _NEGATIVE_RMP_VALUES:
                is_rmp = False
            else:
                is_rmp = True
        elif "포장정보" in label:
            pack_detail = value

    return is_rmp, rmp_summary, pack_detail


def _extract_production_records(
    soup: BeautifulSoup,
    item_seq: str,
) -> list[dict[str, Any]]:
    sec = soup.select_one("#scroll_08")
    if not sec:
        return []

    rows: list[dict[str, Any]] = []
    for tr in sec.select("tbody tr"):
        cells = [c.get_text(" ", strip=True) for c in tr.find_all(["th", "td"])]
        if len(cells) < 2:
            continue
        year = parse_int(cells[0])
        amount = parse_int(cells[1])
        if year is None or amount is None:
            continue
        if not (1990 <= year <= 2100) or amount < 0:
            continue
        rows.append(
            {
                "item_seq": item_seq,
                "prod_year": year,
                "prod_amount_thousand": amount,
                "source_channel": "nedrug_page",
            }
        )
    return rows


def _strip_mobile_label(cell: Tag) -> str | None:
    text = clean_str(cell.get_text(" ", strip=True))
    if not text:
        return None
    cleaned = _MOBILE_LABEL_RE.sub("", text).strip()
    return cleaned or None


def _extract_change_history(
    soup: BeautifulSoup,
    item_seq: str,
) -> list[dict[str, Any]]:
    tbl = soup.find(id="tblChf")
    if not isinstance(tbl, Tag):
        return []

    rows: list[dict[str, Any]] = []
    for tr in tbl.select("tbody tr"):
        cells = tr.find_all(["th", "td"])
        if len(cells) < 3:
            continue

        date_raw = _strip_mobile_label(cells[1])
        change_type = _strip_mobile_label(cells[2])
        if not date_raw and not change_type:
            continue
        if change_type and "없습니다" in change_type and date_raw is None:
            continue

        change_date = parse_date(date_raw)
        doc_scope = infer_doc_scope(change_type)
        key = build_change_key(item_seq, doc_scope, date_raw, change_type, None)

        rows.append(
            {
                "change_key": key,
                "item_seq": item_seq,
                "doc_scope": doc_scope,
                "change_date": change_date,
                "change_date_raw": date_raw[:40] if date_raw else None,
                "change_type": change_type,
                "change_summary": None,
                "detail_url": None,
            }
        )
    return rows


def compute_enrichment_content_hash(enrichment: dict[str, Any]) -> str:
    """변동 수집 메타(last_checked_at/source_cache_ts/source_url)를 제외한 순수 콘텐츠 SHA-256."""
    payload = {
        k: v
        for k, v in enrichment.items()
        if k not in {"last_checked_at", "source_cache_ts", "source_url", "row_hash"}
    }
    return compute_row_hash(payload)


def parse_item_detail_html(
    item_seq: str,
    html_text: str,
    *,
    final_url: str | None = None,
    http_status: int = 200,
    checked_at: datetime.datetime | None = None,
) -> NedrugParsedPage:
    """의약품안전나라 상세 HTML을 3개 테이블 적재용 딕셔너리 구조로 파싱."""
    soup = BeautifulSoup(html_text, "html.parser")
    warnings: list[str] = []

    ee_html, ee_has_tbl = _extract_section_html(soup, "_ee_doc")
    ud_html, ud_has_tbl = _extract_section_html(soup, "_ud_doc")
    nb_html, nb_has_tbl = _extract_section_html(soup, "_nb_doc")
    has_html_table = ee_has_tbl or ud_has_tbl or nb_has_tbl

    is_rmp_target, rmp_summary, pack_detail_text = _extract_misc_info(soup)
    unit_weight_text = _extract_unit_weight(soup)
    eguide_video_url = _extract_eguide_video_url(soup)
    insert_pdf_url = _extract_insert_pdf_url(soup)
    source_cache_ts = extract_cache_ts(final_url)

    production_records = _extract_production_records(soup, item_seq)
    change_history = _extract_change_history(soup, item_seq)

    has_any_signal = any(
        [
            ee_html,
            ud_html,
            nb_html,
            pack_detail_text,
            unit_weight_text,
            production_records,
            change_history,
        ]
    )
    if not has_any_signal:
        warnings.append("주요 섹션(#_ee_doc/#_ud_doc/#_nb_doc/#scroll_07/#scroll_08)을 찾지 못했습니다.")

    status = "OK" if has_any_signal else "PARSE_WARN"
    enrichment: dict[str, Any] = {
        "item_seq": item_seq,
        "is_rmp_target": is_rmp_target,
        "rmp_summary": rmp_summary,
        "unit_weight_text": unit_weight_text,
        "pack_detail_text": pack_detail_text,
        "insert_pdf_url": insert_pdf_url,
        "eguide_video_url": eguide_video_url,
        "ee_html": ee_html,
        "ud_html": ud_html,
        "nb_html": nb_html,
        "has_html_table": has_html_table,
        "source_cache_ts": source_cache_ts,
        "source_url": final_url,
        "http_status": http_status,
        "status": status,
        "error_message": "; ".join(warnings) if warnings else None,
        "last_checked_at": checked_at or datetime.datetime.now(datetime.UTC),
    }
    enrichment["row_hash"] = compute_enrichment_content_hash(enrichment)

    return NedrugParsedPage(
        enrichment=enrichment,
        production_records=production_records,
        change_history=change_history,
        parse_warnings=warnings,
    )
