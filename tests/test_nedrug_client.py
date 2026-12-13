from __future__ import annotations

import httpx
import pytest

from yak.etl.nedrug.client import CircuitOpenError, NedrugClient
from yak.etl.nedrug.sync import _check_structure_wap
from yak.ops import WapViolationError


def test_client_skips_body_on_matching_update_ts() -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        return httpx.Response(
            302,
            headers={
                "location": "/pbp/CCBBB01/getItemDetailCache?cacheSeq=197900277aupdateTs2026-11-13%2001:51:58.0b"
            },
            request=request,
        )

    client = NedrugClient(min_interval_sec=0.0, jitter_sec=0.0)
    client._client = httpx.Client(
        transport=httpx.MockTransport(handler),
        follow_redirects=False,
    )
    try:
        res = client.fetch_item_detail(
            "197900277",
            known_cache_ts="2026-11-13 01:51:58.0",
        )
    finally:
        client._client.close()

    assert res.cache_hit is True
    assert res.status_code == 304
    assert res.html is None
    assert len(calls) == 1


def test_client_opens_circuit_after_consecutive_failures() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, request=request)

    client = NedrugClient(
        min_interval_sec=0.0,
        jitter_sec=0.0,
        max_consecutive_failures=3,
    )
    client._client = httpx.Client(
        transport=httpx.MockTransport(handler),
        follow_redirects=False,
    )
    try:
        with pytest.raises(httpx.HTTPStatusError):
            client.fetch_item_detail("1")
        with pytest.raises(httpx.HTTPStatusError):
            client.fetch_item_detail("2")
        with pytest.raises(CircuitOpenError):
            client.fetch_item_detail("3")
    finally:
        client._client.close()


def test_structure_wap_guard_blocks_high_warn_ratio() -> None:
    _check_structure_wap(10, 7)  # 70% -> 통과
    with pytest.raises(WapViolationError):
        _check_structure_wap(10, 8)  # 80% -> 차단
