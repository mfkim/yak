from __future__ import annotations

from collections.abc import Iterator

from fastapi import Request
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine

from yak.api.core.config import ApiSettings


def create_api_engine(settings: ApiSettings) -> Engine:
    """yak_api 읽기 전용 SQLAlchemy Core 엔진 생성."""
    return create_engine(
        settings.db_url,
        pool_pre_ping=True,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_timeout=settings.db_pool_timeout,
        pool_recycle=settings.db_pool_recycle,
        future=True,
    )


def check_db_health(engine: Engine) -> tuple[bool, str]:
    """gold 서빙 뷰 읽기 가능 여부 검증."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1 FROM gold.v_drug_master LIMIT 1")).scalar_one()
        return True, "ok"
    except Exception as exc:  # noqa: BLE001
        return False, f"error: {type(exc).__name__}"


def get_db_engine(request: Request) -> Engine:
    return request.app.state.db_engine


def get_db_conn(request: Request) -> Iterator[Connection]:
    """요청 단위 읽기 전용 DB 커넥션 의존성."""
    engine: Engine = request.app.state.db_engine
    with engine.connect() as conn:
        yield conn
