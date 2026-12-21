from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from yak.api.core.cache import CacheClient
from yak.api.core.config import ApiSettings, get_api_settings
from yak.api.core.database import create_api_engine
from yak.api.core.exceptions import register_exception_handlers
from yak.api.core.middleware import RequestContextMiddleware
from yak.api.routers.seo import router as seo_router
from yak.api.routers.system import router as system_router
from yak.api.routers.v1.router import api_v1_router


def _configure_logging() -> None:
    root_logger = logging.getLogger("yak.api")
    if not root_logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
        )
        root_logger.addHandler(handler)
    root_logger.setLevel(logging.INFO)


def create_app(settings: ApiSettings | None = None) -> FastAPI:
    """FastAPI 앱 팩토리 (테스트·운영 공용)."""
    cfg = settings or get_api_settings()
    _configure_logging()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if getattr(app.state, "db_engine", None) is None:
            app.state.db_engine = create_api_engine(cfg)
            owns_engine = True
        else:
            owns_engine = False

        if getattr(app.state, "cache", None) is None:
            app.state.cache = CacheClient.from_settings(cfg)
            owns_cache = True
        else:
            owns_cache = False

        try:
            yield
        finally:
            if owns_cache:
                app.state.cache.close()
            if owns_engine:
                app.state.db_engine.dispose()

    app = FastAPI(
        title=cfg.app_name,
        version=cfg.app_version,
        description="yak 의약품 정보 플랫폼 Read-Only API (gold 31개 서빙 뷰 기반)",
        lifespan=lifespan,
        docs_url="/docs" if cfg.is_dev else None,
        redoc_url="/redoc" if cfg.is_dev else None,
        openapi_url="/openapi.json" if cfg.is_dev else None,
    )
    app.state.settings = cfg

    # 미들웨어 순서: 바깥쪽 RequestContext -> 안쪽 CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(cfg.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-Process-Time-Ms", "X-Cache"],
    )
    app.add_middleware(RequestContextMiddleware)

    register_exception_handlers(app, is_dev=cfg.is_dev)

    app.include_router(system_router)
    app.include_router(seo_router)
    app.include_router(api_v1_router, prefix=cfg.api_v1_prefix)
    return app


app = create_app()
