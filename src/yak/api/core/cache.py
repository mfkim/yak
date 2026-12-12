from __future__ import annotations

import hashlib
import json
import logging
import time
from typing import Any

from fastapi import Request
from redis import Redis
from redis.exceptions import RedisError

from yak.api.core.config import ApiSettings

logger = logging.getLogger("yak.api.cache")

NOT_FOUND_SENTINEL = "__YAK_NOT_FOUND__"


def hash_params(params: dict[str, Any]) -> str:
    """쿼리 파라미터 딕셔너리를 순서 무관한 16자리 SHA-256 해시로 정규화."""
    normalized = {k: v for k, v in params.items() if v is not None}
    payload = json.dumps(normalized, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


class CacheClient:
    """Redis 8.2 Fail-Open 캐시 클라이언트 (세대 버전 키 기반 O(1) 무효화)."""

    def __init__(
        self,
        client: Redis,
        *,
        prefix: str = "yak:v1",
        version_key: str = "yak:cache:ver",
        version_local_ttl: float = 3.0,
    ) -> None:
        self._client = client
        self._prefix = prefix.rstrip(":")
        self._version_key = version_key
        self._version_local_ttl = version_local_ttl
        self._cached_ver: str = "1"
        self._cached_ver_expires_at: float = 0.0

    @classmethod
    def from_settings(cls, settings: ApiSettings) -> CacheClient:
        client = Redis(
            host=settings.redis_host,
            port=settings.redis_port,
            password=settings.redis_password,
            db=settings.redis_db,
            decode_responses=True,
            socket_connect_timeout=settings.redis_socket_timeout,
            socket_timeout=settings.redis_socket_timeout,
            retry_on_timeout=False,
        )
        return cls(
            client,
            prefix=settings.cache_prefix,
            version_key=settings.cache_version_key,
            version_local_ttl=settings.cache_version_local_ttl,
        )

    def get_version(self) -> str:
        """현재 캐시 세대 버전을 로컬 메모리 캐시와 함께 반환."""
        now = time.monotonic()
        if now < self._cached_ver_expires_at:
            return self._cached_ver
        try:
            ver = self._client.get(self._version_key)
            if ver is None:
                ver = "1"
                self._client.set(self._version_key, ver, nx=True)
            self._cached_ver = str(ver)
            self._cached_ver_expires_at = now + self._version_local_ttl
        except RedisError as exc:
            logger.warning("Redis version read failed (fail-open): %s", exc)
            self._cached_ver_expires_at = now + min(self._version_local_ttl, 1.0)
        return self._cached_ver

    def build_key(self, domain: str, identifier: str | dict[str, Any]) -> str:
        ver = self.get_version()
        suffix = hash_params(identifier) if isinstance(identifier, dict) else identifier
        return f"{self._prefix}:{ver}:{domain}:{suffix}"

    def get_json(self, key: str) -> Any | None:
        try:
            raw = self._client.get(key)
        except RedisError as exc:
            logger.warning("Redis GET failed for key=%s (fail-open): %s", key, exc)
            return None
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            logger.warning("Invalid JSON cached at key=%s; ignoring", key)
            return None

    def set_json(self, key: str, value: Any, *, ttl: int) -> bool:
        if ttl <= 0:
            return False
        try:
            payload = json.dumps(value, ensure_ascii=False, default=str)
            self._client.setex(key, ttl, payload)
            return True
        except (RedisError, TypeError, ValueError) as exc:
            logger.warning("Redis SETEX failed for key=%s (fail-open): %s", key, exc)
            return False

    def bump_version(self) -> int | None:
        """배치 완료 후 전체 캐시를 O(1)으로 무효화."""
        try:
            new_ver = int(self._client.incr(self._version_key))
            self._cached_ver = str(new_ver)
            self._cached_ver_expires_at = time.monotonic() + self._version_local_ttl
            return new_ver
        except RedisError as exc:
            logger.warning("Redis INCR version failed: %s", exc)
            return None

    def check_health(self) -> tuple[bool, str]:
        try:
            if self._client.ping():
                return True, "ok"
            return False, "error: no pong"
        except Exception as exc:  # noqa: BLE001
            return False, f"error: {type(exc).__name__}"

    def close(self) -> None:
        try:
            self._client.close()
        except Exception as exc:  # noqa: BLE001
            logger.debug("Redis close ignored: %s", exc)


def get_cache(request: Request) -> CacheClient:
    return request.app.state.cache
