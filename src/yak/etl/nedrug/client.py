from __future__ import annotations

import random
import time
from dataclasses import dataclass
from types import TracebackType
from typing import Self
from urllib.parse import urljoin

import httpx

from yak.etl.nedrug.parser import NEDRUG_BASE_URL, extract_cache_ts

DETAIL_ENDPOINT = f"{NEDRUG_BASE_URL}/pbp/CCBBB01/getItemDetail"

_DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.5",
}


class CircuitOpenError(RuntimeError):
    """연속 차단/서버 오류 감지로 안전나라 수집 서킷 브레이커가 개방됨."""


@dataclass(frozen=True)
class FetchResult:
    item_seq: str
    status_code: int
    final_url: str
    cache_ts: str | None
    html: str | None
    cache_hit: bool = False


class NedrugClient:
    """Rate-limited + Circuit Breaker + 302 updateTs 캐시 스킵 HTTP 클라이언트."""

    def __init__(
        self,
        *,
        min_interval_sec: float = 0.8,
        jitter_sec: float = 0.6,
        timeout: float = 20.0,
        max_consecutive_failures: int = 5,
    ) -> None:
        self.min_interval_sec = max(0.0, min_interval_sec)
        self.jitter_sec = max(0.0, jitter_sec)
        self.timeout = timeout
        self.max_consecutive_failures = max(1, max_consecutive_failures)
        self._client: httpx.Client | None = None
        self._last_request_monotonic: float = 0.0
        self._consecutive_failures: int = 0

    def __enter__(self) -> Self:
        self._client = httpx.Client(
            timeout=self.timeout,
            headers=_DEFAULT_HEADERS,
            follow_redirects=False,
        )
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None

    def _sleep_for_rate_limit(self) -> None:
        if self._last_request_monotonic <= 0:
            return
        target = self.min_interval_sec + random.uniform(0.0, self.jitter_sec)
        elapsed = time.monotonic() - self._last_request_monotonic
        if elapsed < target:
            time.sleep(target - elapsed)

    def _record_failure(self, reason: str) -> None:
        self._consecutive_failures += 1
        if self._consecutive_failures >= self.max_consecutive_failures:
            raise CircuitOpenError(
                f"의약품안전나라 연속 실패 {self._consecutive_failures}회 감지 ({reason}) — "
                "서버 보호를 위해 배치를 즉시 중단합니다."
            )

    def _record_success(self) -> None:
        self._consecutive_failures = 0

    def fetch_item_detail(
        self,
        item_seq: str,
        *,
        known_cache_ts: str | None = None,
    ) -> FetchResult:
        """품목 상세 HTML 조회.

        getItemDetail의 302 Location 헤더에 포함된 updateTs가 known_cache_ts와
        동일하면 본문 다운로드를 생략하고 cache_hit=True를 반환합니다.
        """
        if self._client is None:
            raise RuntimeError("NedrugClient는 with 문 안에서 사용해야 합니다.")

        self._sleep_for_rate_limit()
        try:
            self._last_request_monotonic = time.monotonic()
            resp = self._client.get(DETAIL_ENDPOINT, params={"itemSeq": item_seq})
        except httpx.HTTPError as exc:
            self._record_failure(f"network error: {exc}")
            raise

        # 302/301 캐시 리다이렉트 감지 -> updateTs 일치 시 본문 다운로드 생략
        if resp.status_code in {301, 302, 303, 307, 308} and "location" in resp.headers:
            next_url = urljoin(str(resp.url), resp.headers["location"])
            cache_ts = extract_cache_ts(next_url)
            if known_cache_ts and cache_ts and cache_ts == known_cache_ts:
                self._record_success()
                return FetchResult(
                    item_seq=item_seq,
                    status_code=304,
                    final_url=next_url,
                    cache_ts=cache_ts,
                    html=None,
                    cache_hit=True,
                )

            try:
                resp = self._client.get(next_url, follow_redirects=True)
            except httpx.HTTPError as exc:
                self._record_failure(f"redirect network error: {exc}")
                raise

        final_url = str(resp.url)
        cache_ts = extract_cache_ts(final_url)

        if resp.status_code == 404:
            self._record_success()
            return FetchResult(
                item_seq=item_seq,
                status_code=404,
                final_url=final_url,
                cache_ts=cache_ts,
                html=None,
                cache_hit=False,
            )

        if resp.status_code in {403, 429} or resp.status_code >= 500:
            self._record_failure(f"HTTP {resp.status_code}")
            raise httpx.HTTPStatusError(
                f"HTTP {resp.status_code} for item_seq={item_seq}",
                request=resp.request,
                response=resp,
            )

        resp.raise_for_status()
        self._record_success()
        return FetchResult(
            item_seq=item_seq,
            status_code=resp.status_code,
            final_url=final_url,
            cache_ts=cache_ts,
            html=resp.text,
            cache_hit=False,
        )
