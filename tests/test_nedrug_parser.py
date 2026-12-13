from __future__ import annotations

import datetime

from yak.etl.nedrug.parser import (
    extract_cache_ts,
    infer_doc_scope,
    parse_item_detail_html,
)
from yak.etl.nedrug.sanitizer import sanitize_nedrug_html

SAMPLE_HTML = """
<!doctype html>
<html lang="ko">
<body>
  <div id="scroll_01">
    <a href="/pbp/cmn/itemImageDownload/12345">첨부문서다운로드</a>
  </div>
  <div id="scroll_02">
    <h3 class="cont_title3 mt27 pb10">1정(589.3 밀리그램) 중-</h3>
  </div>
  <div id="scroll_99">
    <a class="btn_small btn_icon" href="#">
      <span class="icon_movie" onclick="javascript:pbpPopup('/searchEasyDrug/easyMovie?itemSeq=197900277', '동영상보기', 860, 484, 0, 0); return false;">동영상보기</span>
    </a>
  </div>
  <div id="_ee_doc">
    <p style="color:red" onclick="alert(1)">두통, 치통 진통</p>
    <script>alert('xss')</script>
  </div>
  <div id="_ud_doc">
    <p>성인 1회 1정 1일 3회</p>
  </div>
  <div id="_nb_doc">
    <p>주의사항</p>
    <table class="indent" border="1" style="width:100%">
      <caption>이상반응 빈도표</caption>
      <tbody>
        <tr><th scope="row" colspan="1">면역계</th><td rowspan="1">매우 드물게</td></tr>
      </tbody>
    </table>
    <iframe src="https://evil.example"></iframe>
  </div>
  <div id="scroll_07">
    <table>
      <tr><th>재심사대상</th><td></td></tr>
      <tr><th>RMP대상</th><td>대상(2025-01-01)</td></tr>
      <tr><th>포장정보</th><td>10 정/상자(10정/PTP x 1)</td></tr>
    </table>
  </div>
  <div id="scroll_08">
    <table>
      <tbody>
        <tr><td>2024</td><td>20,016,453</td></tr>
        <tr><td>2025</td><td>17,709,180</td></tr>
      </tbody>
    </table>
  </div>
  <table id="tblChf">
    <tbody>
      <tr>
        <td><span>순번</span> 1</td>
        <td><span>변경일자</span> 2025-11-10</td>
        <td><span>변경항목</span> 사용상주의사항변경(부작용포함)</td>
      </tr>
      <tr>
        <td><span>순번</span> 2</td>
        <td><span>변경일자</span> 2012-06-20</td>
        <td><span>변경항목</span> 효능효과변경</td>
      </tr>
      <tr>
        <td><span>순번</span> 3</td>
        <td><span>변경일자</span> 2010-01-05</td>
        <td><span>변경항목</span> 포장단위변경</td>
      </tr>
    </tbody>
  </table>
</body>
</html>
"""


def test_extract_cache_ts() -> None:
    url = "https://nedrug.mfds.go.kr/pbp/CCBBB01/getItemDetailCache?cacheSeq=197900277aupdateTs2026-11-13%2001:51:58.0b"
    assert extract_cache_ts(url) == "2026-11-13 01:51:58.0"
    assert extract_cache_ts("https://nedrug.mfds.go.kr/pbp/CCBBB01/getItemDetail?itemSeq=1") is None


def test_infer_doc_scope() -> None:
    assert infer_doc_scope("효능효과변경") == "EE"
    assert infer_doc_scope("용법용량변경") == "UD"
    assert infer_doc_scope("사용상주의사항변경(부작용포함)") == "NB"
    assert infer_doc_scope("효능효과 및 용법용량 변경") == "ALL"
    assert infer_doc_scope("포장단위변경") == "ALL"


def test_sanitize_preserves_table_and_blocks_xss() -> None:
    raw = (
        '<div onclick="evil()"><p style="color:red">안전문구</p>'
        '<script>steal()</script>'
        '<table class="x"><tr><th colspan="2" onclick="x()">항목</th></tr></table>'
        "</div>"
    )
    cleaned, has_table = sanitize_nedrug_html(raw)
    assert cleaned is not None
    assert has_table is True
    assert "<script" not in cleaned
    assert "onclick" not in cleaned
    assert "style=" not in cleaned
    assert 'colspan="2"' in cleaned
    assert "<table>" in cleaned
    assert "안전문구" in cleaned


def test_parse_item_detail_html_full() -> None:
    final_url = "https://nedrug.mfds.go.kr/pbp/CCBBB01/getItemDetailCache?cacheSeq=197900277aupdateTs2026-11-13%2001:51:58.0b"
    parsed = parse_item_detail_html(
        "197900277",
        SAMPLE_HTML,
        final_url=final_url,
        http_status=200,
    )

    enr = parsed.enrichment
    assert enr["status"] == "OK"
    assert enr["is_rmp_target"] is True
    assert enr["rmp_summary"] == "대상(2025-01-01)"
    assert enr["unit_weight_text"] == "1정(589.3 밀리그램) 중"
    assert enr["pack_detail_text"] == "10 정/상자(10정/PTP x 1)"
    assert enr["eguide_video_url"] == "https://nedrug.mfds.go.kr/searchEasyDrug/easyMovie?itemSeq=197900277"
    assert enr["source_cache_ts"] == "2026-11-13 01:51:58.0"
    assert enr["has_html_table"] is True
    assert len(enr["row_hash"]) == 64
    assert "<script" not in (enr["ee_html"] or "")
    assert "<iframe" not in (enr["nb_html"] or "")
    assert "<table>" in (enr["nb_html"] or "")

    assert len(parsed.production_records) == 2
    assert parsed.production_records[0] == {
        "item_seq": "197900277",
        "prod_year": 2024,
        "prod_amount_thousand": 20016453,
        "source_channel": "nedrug_page",
    }

    assert len(parsed.change_history) == 3
    assert parsed.change_history[0]["doc_scope"] == "NB"
    assert parsed.change_history[0]["change_date"] == datetime.date(2025, 11, 10)
    assert parsed.change_history[0]["change_type"] == "사용상주의사항변경(부작용포함)"
    assert parsed.change_history[1]["doc_scope"] == "EE"
    assert parsed.change_history[2]["doc_scope"] == "ALL"
    assert len(parsed.change_history[0]["change_key"]) == 64


def test_parse_empty_rmp_is_false() -> None:
    html = '<div id="scroll_07"><table><tr><th>RMP대상</th><td></td></tr><tr><th>포장정보</th><td>30정</td></tr></table></div>'
    parsed = parse_item_detail_html("200000001", html)
    assert parsed.enrichment["is_rmp_target"] is False
    assert parsed.enrichment["rmp_summary"] is None
    assert parsed.enrichment["status"] == "OK"


def test_row_hash_ignores_volatile_cache_ts_and_url() -> None:
    p1 = parse_item_detail_html(
        "197900277",
        SAMPLE_HTML,
        final_url="https://nedrug.mfds.go.kr/pbp/CCBBB01/getItemDetailCache?cacheSeq=197900277aupdateTs2026-11-13%2001:00:00.0b",
    )
    p2 = parse_item_detail_html(
        "197900277",
        SAMPLE_HTML,
        final_url="https://nedrug.mfds.go.kr/pbp/CCBBB01/getItemDetailCache?cacheSeq=197900277aupdateTs2026-11-13%2002:00:00.0b",
    )
    assert p1.enrichment["source_cache_ts"] != p2.enrichment["source_cache_ts"]
    assert p1.enrichment["row_hash"] == p2.enrichment["row_hash"]
