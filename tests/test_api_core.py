from __future__ import annotations

from dataclasses import replace
from typing import Any, Self

from fastapi import Query
from fastapi.testclient import TestClient
from redis.exceptions import ConnectionError as RedisConnectionError

from yak.api.core.cache import CacheClient, hash_params
from yak.api.core.config import get_api_settings
from yak.api.core.database import check_db_health, create_api_engine
from yak.api.core.exceptions import DrugNotFoundError, InvalidParameterError
from yak.api.main import create_app
from yak.api.schemas.common import PaginationMeta


class _FakeRedis:
    """메모리 기반 Redis 테스트 대역 (장애 시뮬레이션 지원)."""

    def __init__(self, *, fail: bool = False) -> None:
        self.store: dict[str, str] = {}
        self.fail = fail
        self.closed = False

    def _guard(self) -> None:
        if self.fail:
            raise RedisConnectionError("simulated redis down")

    def get(self, key: str) -> str | None:
        self._guard()
        return self.store.get(key)

    def set(self, key: str, value: str, *, nx: bool = False) -> bool:
        self._guard()
        if nx and key in self.store:
            return False
        self.store[key] = str(value)
        return True

    def setex(self, key: str, _ttl: int, value: str) -> bool:
        self._guard()
        self.store[key] = str(value)
        return True

    def incr(self, key: str) -> int:
        self._guard()
        cur = int(self.store.get(key, "0")) + 1
        self.store[key] = str(cur)
        return cur

    def ping(self) -> bool:
        self._guard()
        return True

    def close(self) -> None:
        self.closed = True


class _FakeConn:
    def __init__(self, *, fail: bool = False) -> None:
        self._fail = fail

    def __enter__(self) -> Self:
        if self._fail:
            raise RuntimeError("simulated db down")
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def execute(self, _stmt: Any) -> Any:
        if self._fail:
            raise RuntimeError("simulated query error")

        class _Res:
            @staticmethod
            def scalar_one() -> int:
                return 1

        return _Res()


class _FakeEngine:
    def __init__(self, *, fail: bool = False) -> None:
        self._fail = fail

    def connect(self) -> _FakeConn:
        return _FakeConn(fail=self._fail)

    def dispose(self) -> None:
        return None


def _make_test_app(
    *, db_fail: bool = False, redis_fail: bool = False, is_dev: bool = False
):
    base = get_api_settings()
    settings = replace(base, app_env="development" if is_dev else "production")
    app = create_app(settings)
    app.state.db_engine = _FakeEngine(fail=db_fail)
    app.state.cache = CacheClient(_FakeRedis(fail=redis_fail))  # type: ignore[arg-type]

    @app.get("/_test/drug-not-found")
    def _raise_not_found() -> None:
        raise DrugNotFoundError("999999999")

    @app.get("/_test/invalid-param")
    def _raise_invalid() -> None:
        raise InvalidParameterError("비교 품목은 2~5개 사이여야 합니다.")

    @app.get("/_test/validate")
    def _validate(limit: int = Query(..., ge=1, le=50)) -> dict[str, int]:
        return {"limit": limit}

    @app.get("/_test/boom")
    def _boom() -> None:
        raise RuntimeError("secret-internal-trace")

    return app


def test_healthz_and_request_id_middleware() -> None:
    app = _make_test_app()
    with TestClient(app) as client:
        res1 = client.get("/healthz", headers={"X-Request-ID": "nginx-req-1234"})
        assert res1.status_code == 200
        assert res1.json() == {"status": "ok"}
        assert res1.headers["X-Request-ID"] == "nginx-req-1234"
        assert float(res1.headers["X-Process-Time-Ms"]) >= 0.0

        # 허용되지 않는 문자 포함 X-Request-ID는 무시하고 새 UUID 발급
        res2 = client.get("/healthz", headers={"X-Request-ID": "bad header value!"})
        assert res2.status_code == 200
        assert res2.headers["X-Request-ID"] != "bad header value!"
        assert len(res2.headers["X-Request-ID"]) == 32


def test_readyz_healthy_and_degraded() -> None:
    with TestClient(_make_test_app()) as client:
        ok = client.get("/readyz")
        assert ok.status_code == 200
        assert ok.json() == {
            "status": "ready",
            "checks": {"postgres": "ok", "redis": "ok"},
        }

    with TestClient(_make_test_app(redis_fail=True)) as client:
        deg_redis = client.get("/readyz")
        assert deg_redis.status_code == 503
        body = deg_redis.json()
        assert body["status"] == "degraded"
        assert body["checks"]["postgres"] == "ok"
        assert body["checks"]["redis"].startswith("error:")

    with TestClient(_make_test_app(db_fail=True)) as client:
        deg_db = client.get("/readyz")
        assert deg_db.status_code == 503
        body = deg_db.json()
        assert body["status"] == "degraded"
        assert body["checks"]["postgres"].startswith("error:")
        assert body["checks"]["redis"] == "ok"


def test_rfc9457_problem_details_handlers() -> None:
    app = _make_test_app(is_dev=False)
    with TestClient(app, raise_server_exceptions=False) as client:
        r404 = client.get("/_test/drug-not-found", headers={"X-Request-ID": "req-404"})
        assert r404.status_code == 404
        assert r404.headers["content-type"].startswith("application/problem+json")
        b404 = r404.json()
        assert b404["code"] == "DRUG_NOT_FOUND"
        assert b404["request_id"] == "req-404"
        assert b404["instance"] == "/_test/drug-not-found"

        r400 = client.get("/_test/invalid-param")
        assert r400.status_code == 400
        assert r400.json()["code"] == "INVALID_PARAMETER"

        r422 = client.get("/_test/validate?limit=999")
        assert r422.status_code == 422
        b422 = r422.json()
        assert b422["code"] == "VALIDATION_ERROR"
        assert isinstance(b422["errors"], list) and len(b422["errors"]) == 1

        r_route = client.get("/api/v1/does-not-exist")
        assert r_route.status_code == 404
        assert r_route.json()["code"] == "RESOURCE_NOT_FOUND"

        r500 = client.get("/_test/boom")
        assert r500.status_code == 500
        b500 = r500.json()
        assert b500["code"] == "INTERNAL_SERVER_ERROR"
        assert "secret-internal-trace" not in b500["detail"]
        assert r500.headers.get("X-Request-ID") == b500["request_id"]


def test_cache_client_versioning_and_fail_open() -> None:
    assert hash_params({"b": 2, "a": 1, "c": None}) == hash_params({"a": 1, "b": 2})

    fake_redis = _FakeRedis()
    cache = CacheClient(fake_redis, version_local_ttl=0.0)  # type: ignore[arg-type]

    k1 = cache.build_key("drug:detail", "200410090")
    assert ":1:drug:detail:200410090" in k1
    assert cache.set_json(k1, {"item_seq": "200410090", "price": 638}, ttl=300) is True
    assert cache.get_json(k1) == {"item_seq": "200410090", "price": 638}

    # O(1) 버전 증가 후 새 키 생성 -> 구버전 캐시 즉시 미스
    assert cache.bump_version() == 2
    k2 = cache.build_key("drug:detail", "200410090")
    assert ":2:drug:detail:200410090" in k2
    assert cache.get_json(k2) is None

    # Redis 장애 시 예외 전파 없이 Fail-Open
    fake_redis.fail = True
    assert cache.get_json(k2) is None
    assert cache.set_json(k2, {"ok": True}, ttl=60) is False
    ok, msg = cache.check_health()
    assert ok is False and msg.startswith("error:")


def test_pagination_meta_edge_cases() -> None:
    empty = PaginationMeta.from_total(page=1, size=20, total=0)
    assert (empty.total_pages, empty.has_prev, empty.has_next) == (0, False, False)

    exact = PaginationMeta.from_total(page=2, size=20, total=40)
    assert (exact.total_pages, exact.has_prev, exact.has_next) == (2, True, False)

    mid = PaginationMeta.from_total(page=2, size=20, total=41)
    assert (mid.total_pages, mid.has_prev, mid.has_next) == (3, True, True)


def test_real_yak_api_readonly_postgres_connection() -> None:
    """호스트(localhost:5432)에서 yak_api 읽기 전용 계정으로 gold 뷰 조회 검증."""
    settings = get_api_settings()
    engine = create_api_engine(settings)
    try:
        ok, msg = check_db_health(engine)
        assert ok is True, f"yak_api DB health check failed: {msg}"
    finally:
        engine.dispose()
