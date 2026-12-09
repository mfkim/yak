from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
from sqlalchemy import text

from yak.config import get_settings
from yak.db import get_engine
from yak.etl.runner import run_datagokr_full
from yak.http import _parse_datagokr_json, fetch_datagokr_pages
from yak.ops import WapViolationError


def test_parse_datagokr_json_unwraps_nested_item_dicts() -> None:
    payload = {
        "header": {"resultCode": "00", "resultMsg": "NORMAL SERVICE."},
        "body": {
            "totalCount": 2,
            "items": [
                {"item": {"ITEM_SEQ": "200103035", "ITEM_NAME": "아크리움주사"}},
                {"ITEM_SEQ": "200103036", "ITEM_NAME": "평면응답품목"},
            ],
        },
    }
    resp = httpx.Response(200, content=json.dumps(payload).encode("utf-8"))
    code, _msg, total, items = _parse_datagokr_json(resp)
    assert code == "00"
    assert total == 2
    assert items == [
        {"ITEM_SEQ": "200103035", "ITEM_NAME": "아크리움주사"},
        {"ITEM_SEQ": "200103036", "ITEM_NAME": "평면응답품목"},
    ]


def test_fetch_datagokr_pages_retries_transient_code_99(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {"n": 0}
    err_xml = (
        b"<response><header><resultCode>99</resultCode>"
        b"<resultMsg>ResourceLimitException: No resources currently available in pool</resultMsg>"
        b"</header><body/></response>"
    )
    ok_xml = (
        b"<response><header><resultCode>00</resultCode><resultMsg>NORMAL</resultMsg></header>"
        b"<body><totalCount>1</totalCount><items><item><mdsCd>645302132</mdsCd></item></items>"
        b"</body></response>"
    )

    def _mock_request(
        _client: httpx.Client, _url: str, **_kwargs: object
    ) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(200, content=err_xml if calls["n"] == 1 else ok_xml)

    monkeypatch.setattr("yak.http.request_with_retry", _mock_request)
    monkeypatch.setattr("yak.http.time.sleep", lambda _sec: None)

    with httpx.Client() as client:
        pages = list(
            fetch_datagokr_pages(
                client,
                "https://example.test/api",
                response_format="xml",
                type_param=None,
                service_key="dummy",
            )
        )
    assert calls["n"] == 2
    assert len(pages) == 1
    assert pages[0][2] == [{"mdsCd": "645302132"}]


def test_runner_blocks_zero_transform_drop(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    with get_engine().connect() as conn:
        max_run_id = conn.execute(
            text("SELECT COALESCE(MAX(run_id), 0) FROM ops.etl_run_logs")
        ).scalar_one()

    monkeypatch.setattr(
        "yak.etl.runner.fetch_datagokr_pages",
        lambda *_a, **_kw: iter([(1, 2, [{"bad": 1}, {"bad": 2}])]),
    )
    monkeypatch.setenv("YAK_BRONZE_DIR", str(tmp_path))
    get_settings.cache_clear()

    try:
        with pytest.raises(WapViolationError):
            run_datagokr_full(
                source_name="mfds_drug_comp",
                url="https://example.test/api",
                pk_columns=["item_seq"],
                transform=lambda _raw: None,
                run_date="20261209",
                check_wap=False,
            )
    finally:
        get_settings.cache_clear()
        with get_engine().begin() as conn:
            conn.execute(
                text("DELETE FROM ops.etl_run_logs WHERE run_id > :mid"),
                {"mid": max_run_id},
            )
