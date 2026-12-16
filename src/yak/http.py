from __future__ import annotations

import random
import time
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from typing import Any

import httpx

from yak.config import get_settings

_TRANSIENT_RESULT_CODES = frozenset({"99", "04", "05", "23"})
_TRANSIENT_MSG_KEYWORDS = (
    "resourcelimit",
    "no resources",
    "pool",
    "timeout",
    "timed out",
    "temporarily",
    "service_error",
    "deadlock",
    "per_second",
    "exceeds",
)


class ApiRequestError(RuntimeError):
    """외부 공공 API 호출 또는 응답 프로토콜 오류."""


def create_http_client(timeout: float | None = None) -> httpx.Client:
    settings = get_settings()
    return httpx.Client(
        timeout=httpx.Timeout(timeout or settings.http_timeout),
        follow_redirects=True,
        headers={"User-Agent": "yak-etl/1.0"},
    )


def request_with_retry(
    client: httpx.Client,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    max_retries: int | None = None,
) -> httpx.Response:
    settings = get_settings()
    retries = settings.http_max_retries if max_retries is None else max_retries

    last_exc: Exception | None = None
    for attempt in range(retries + 1):
        try:
            resp = client.get(url, params=params)
            if resp.status_code in {429, 500, 502, 503, 504}:
                raise httpx.HTTPStatusError(
                    f"HTTP {resp.status_code}",
                    request=resp.request,
                    response=resp,
                )
            resp.raise_for_status()
            return resp
        except (httpx.TransportError, httpx.HTTPStatusError) as exc:
            last_exc = exc
            if attempt >= retries:
                break
            sleep_sec = min(2**attempt, 16) + random.uniform(0.1, 0.5)
            time.sleep(sleep_sec)

    raise ApiRequestError(f"API 호출 실패 ({url}): {last_exc}") from last_exc


def _unwrap_item(obj: dict[str, Any]) -> dict[str, Any]:
    """Data.go.kr 일부 JSON API의 {'item': {...}} 중첩 래핑을 자동 해제."""
    inner = obj.get("item")
    if len(obj) == 1 and isinstance(inner, dict):
        return inner
    return obj


def _is_transient_api_error(code: str, msg: str) -> bool:
    if code in _TRANSIENT_RESULT_CODES:
        return True
    lowered = msg.lower()
    return any(kw in lowered for kw in _TRANSIENT_MSG_KEYWORDS)


def _parse_datagokr_xml(content: bytes) -> tuple[str, str, int, list[dict[str, Any]]]:
    try:
        root = ET.fromstring(content)
    except ET.ParseError as exc:
        raise ApiRequestError(f"XML 파싱 실패: {exc}") from exc

    err_msg = root.findtext(".//returnAuthMsg") or root.findtext(".//errMsg")
    if err_msg:
        reason_code = (root.findtext(".//returnReasonCode") or "ERR").strip()
        return reason_code, err_msg.strip(), 0, []

    result_code = (root.findtext(".//header/resultCode") or "").strip()
    result_msg = (root.findtext(".//header/resultMsg") or "").strip()
    total_text = (root.findtext(".//body/totalCount") or "0").strip()
    total_count = int(total_text) if total_text.isdigit() else 0

    items: list[dict[str, Any]] = []
    for item_el in root.findall(".//body/items/item"):
        row = {
            child.tag: (child.text if child.text is not None else "")
            for child in item_el
        }
        items.append(row)
    return result_code, result_msg, total_count, items


def _parse_datagokr_json(
    resp: httpx.Response,
) -> tuple[str, str, int, list[dict[str, Any]]]:
    text = resp.text.lstrip()
    if text.startswith("<"):
        return _parse_datagokr_xml(resp.content)

    data = resp.json()
    envelope = data.get("response", data)
    header = envelope.get("header") or {}
    body = envelope.get("body") or {}

    result_code = str(header.get("resultCode", "")).strip()
    result_msg = str(header.get("resultMsg", "")).strip()
    total_count = int(body.get("totalCount") or 0)

    raw_items = body.get("items")
    if not raw_items:
        items: list[dict[str, Any]] = []
    elif isinstance(raw_items, list):
        items = [_unwrap_item(x) for x in raw_items if isinstance(x, dict)]
    elif isinstance(raw_items, dict):
        inner = raw_items.get("item")
        if inner is None:
            items = []
        elif isinstance(inner, list):
            items = [_unwrap_item(x) for x in inner if isinstance(x, dict)]
        elif isinstance(inner, dict):
            items = [_unwrap_item(inner)]
        else:
            items = []
    else:
        items = []

    return result_code, result_msg, total_count, items


def fetch_datagokr_pages(
    client: httpx.Client,
    url: str,
    *,
    extra_params: dict[str, Any] | None = None,
    num_of_rows: int = 100,
    response_format: str = "json",
    page_param: str = "pageNo",
    rows_param: str = "numOfRows",
    type_param: str | None = "type",
    service_key: str | None = None,
    delay: float = 0.0,
    max_api_retries: int = 5,
) -> Iterator[tuple[int, int, list[dict[str, Any]]]]:
    """공공데이터포털(JSON/XML) 페이지를 순회하며 (page_no, total_count, items) 반환."""
    key = service_key or get_settings().data_go_kr_api_key
    if not key:
        raise ApiRequestError("DATA_GO_KR_API_KEY 환경변수가 비어 있습니다.")

    page_no = 1
    total_count = 0

    while True:
        params: dict[str, Any] = {
            "serviceKey": key,
            page_param: page_no,
            rows_param: num_of_rows,
        }
        if type_param and response_format == "json":
            params[type_param] = "json"
        if extra_params:
            params.update(extra_params)

        code = ""
        msg = ""
        items: list[dict[str, Any]] = []

        for attempt in range(max_api_retries + 1):
            resp = request_with_retry(client, url, params=params)
            if response_format == "xml":
                code, msg, total_count, items = _parse_datagokr_xml(resp.content)
            else:
                code, msg, total_count, items = _parse_datagokr_json(resp)

            if code in {"00", "0", ""}:
                break

            if attempt < max_api_retries and _is_transient_api_error(code, msg):
                wait_sec = min(2 ** (attempt + 1), 20) + random.uniform(0.3, 1.0)
                print(
                    f"  [재시도 {attempt + 1}/{max_api_retries}] "
                    f"page={page_no} 일시 오류 [{code}] -> {wait_sec:.1f}s 대기"
                )
                time.sleep(wait_sec)
                continue

            raise ApiRequestError(
                f"API 응답 오류 [{code}] {msg} (page={page_no}, url={url})"
            )

        yield page_no, total_count, items

        if not items or page_no * num_of_rows >= total_count:
            break
        page_no += 1
        if delay > 0:
            time.sleep(delay)
