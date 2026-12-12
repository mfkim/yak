from __future__ import annotations

import json
import logging
import re
import time
import uuid

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger("yak.api.access")

_SAFE_REQ_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
_QUIET_PATHS = frozenset({"/healthz", "/nginx-health"})


def _extract_or_create_request_id(scope: Scope) -> str:
    headers = Headers(scope=scope)
    incoming = headers.get("x-request-id")
    if incoming and _SAFE_REQ_ID_RE.match(incoming):
        return incoming
    return uuid.uuid4().hex


class RequestContextMiddleware:
    """순수 ASGI 미들웨어: X-Request-ID 전파, 처리 시간 헤더, JSON 액세스 로그."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = _extract_or_create_request_id(scope)
        state = scope.setdefault("state", {})
        state["request_id"] = request_id

        start = time.perf_counter()
        status_code = 500

        async def send_with_headers(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = int(message["status"])
                elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
                headers = MutableHeaders(scope=message)
                headers["X-Request-ID"] = request_id
                headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
            await send(message)

        try:
            await self.app(scope, receive, send_with_headers)
        finally:
            path = str(scope.get("path", ""))
            if path not in _QUIET_PATHS or status_code >= 400:
                elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
                client = scope.get("client")
                log_record = {
                    "request_id": request_id,
                    "method": scope.get("method", ""),
                    "path": path,
                    "status": status_code,
                    "duration_ms": elapsed_ms,
                    "client_ip": client[0] if client else None,
                }
                logger.info(json.dumps(log_record, ensure_ascii=False))
