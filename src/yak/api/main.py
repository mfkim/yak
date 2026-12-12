from __future__ import annotations

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from urllib.parse import quote_plus

from fastapi import FastAPI, Request, Response, status
from redis import Redis
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine


def _build_api_db_url() -> str:
    host = os.getenv("API_DB_HOST", "localhost")
    port = os.getenv("API_DB_PORT", "5432")
    name = os.getenv("API_DB_NAME", "yak")
    user = quote_plus(os.getenv("API_DB_USER", "yak_api"))
    password = quote_plus(os.getenv("API_DB_PASSWORD", ""))
    return f"postgresql+psycopg://{user}:{password}@{host}:{port}/{name}"


def _build_redis_client() -> Redis:
    return Redis(
        host=os.getenv("REDIS_HOST", "localhost"),
        port=int(os.getenv("REDIS_PORT", "6379")),
        password=os.getenv("REDIS_PASSWORD") or None,
        db=0,
        decode_responses=True,
        socket_connect_timeout=2.0,
        socket_timeout=2.0,
    )


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    engine: Engine = create_engine(
        _build_api_db_url(),
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
    )
    redis_client = _build_redis_client()
    app.state.db_engine = engine
    app.state.redis = redis_client
    try:
        yield
    finally:
        redis_client.close()
        engine.dispose()


app = FastAPI(
    title="yak v3 Drug Information API",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/healthz", tags=["system"])
def healthz() -> dict[str, str]:
    """컨테이너 생존 확인 (외부 의존성 호출 없음)."""
    return {"status": "ok"}


@app.get("/readyz", tags=["system"])
def readyz(request: Request, response: Response) -> dict[str, object]:
    """PostgreSQL(yak_api · gold 읽기 전용) 및 Redis 연결 상태 확인."""
    checks: dict[str, str] = {}
    ok = True

    try:
        engine: Engine = request.app.state.db_engine
        with engine.connect() as conn:
            conn.execute(text("SELECT 1 FROM gold.v_drug_master LIMIT 1")).scalar_one()
        checks["postgres"] = "ok"
    except Exception as exc:  # noqa: BLE001
        checks["postgres"] = f"error: {type(exc).__name__}"
        ok = False

    try:
        redis_client: Redis = request.app.state.redis
        if redis_client.ping():
            checks["redis"] = "ok"
        else:
            checks["redis"] = "error: no pong"
            ok = False
    except Exception as exc:  # noqa: BLE001
        checks["redis"] = f"error: {type(exc).__name__}"
        ok = False

    if not ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {
        "status": "ready" if ok else "degraded",
        "checks": checks,
    }
