from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from urllib.parse import quote_plus

from dotenv import load_dotenv


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return int(raw.strip())


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return float(raw.strip())


def _env_csv(name: str, default: tuple[str, ...]) -> tuple[str, ...]:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    items = tuple(part.strip() for part in raw.split(",") if part.strip())
    return items or default


@dataclass(frozen=True, slots=True)
class ApiSettings:
    """API 서버 환경 설정 (환경변수가 .env보다 우선)."""

    app_name: str
    app_version: str
    app_env: str
    api_v1_prefix: str

    # PostgreSQL (yak_api 읽기 전용 계정)
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str
    db_pool_size: int
    db_max_overflow: int
    db_pool_timeout: float
    db_pool_recycle: int

    # Redis 8.2 Fail-Open 캐시
    redis_host: str
    redis_port: int
    redis_password: str | None
    redis_db: int
    redis_socket_timeout: float
    cache_prefix: str
    cache_version_key: str
    cache_version_local_ttl: float

    # 리소스별 캐시 TTL (초)
    ttl_meta: int
    ttl_detail: int
    ttl_code: int
    ttl_search: int
    ttl_recall: int
    ttl_negative: int

    # CORS
    cors_origins: tuple[str, ...]

    # SEO / Public URL & SPA Shell Template
    public_base_url: str | None = None
    spa_index_url: str = "http://nginx/index.html"

    @property
    def is_dev(self) -> bool:
        return self.app_env.lower() in {"development", "dev", "local", "test"}

    @property
    def db_url(self) -> str:
        user = quote_plus(self.db_user)
        password = quote_plus(self.db_password)
        return (
            f"postgresql+psycopg://{user}:{password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


@lru_cache(maxsize=1)
def get_api_settings() -> ApiSettings:
    load_dotenv(override=False)
    redis_pw = os.getenv("REDIS_PASSWORD")
    return ApiSettings(
        app_name=os.getenv("APP_NAME", "yak Drug Information API"),
        app_version=os.getenv("APP_VERSION", "0.1.0"),
        app_env=os.getenv("APP_ENV", "production"),
        api_v1_prefix="/api/v1",
        db_host=os.getenv("API_DB_HOST", "localhost"),
        db_port=_env_int("API_DB_PORT", 5432),
        db_name=os.getenv("API_DB_NAME", os.getenv("POSTGRES_DB", "yak")),
        db_user=os.getenv("API_DB_USER", "yak_api"),
        db_password=os.getenv("API_DB_PASSWORD", ""),
        db_pool_size=_env_int("API_DB_POOL_SIZE", 10),
        db_max_overflow=_env_int("API_DB_MAX_OVERFLOW", 20),
        db_pool_timeout=_env_float("API_DB_POOL_TIMEOUT", 5.0),
        db_pool_recycle=_env_int("API_DB_POOL_RECYCLE", 1800),
        redis_host=os.getenv("REDIS_HOST", "localhost"),
        redis_port=_env_int("REDIS_PORT", 6379),
        redis_password=redis_pw if redis_pw else None,
        redis_db=_env_int("REDIS_DB", 0),
        redis_socket_timeout=_env_float("REDIS_SOCKET_TIMEOUT", 0.5),
        cache_prefix=os.getenv("CACHE_PREFIX", "yak:v1"),
        cache_version_key=os.getenv("CACHE_VERSION_KEY", "yak:cache:ver"),
        cache_version_local_ttl=_env_float("CACHE_VERSION_LOCAL_TTL", 3.0),
        ttl_meta=_env_int("CACHE_TTL_META", 43_200),
        ttl_detail=_env_int("CACHE_TTL_DETAIL", 21_600),
        ttl_code=_env_int("CACHE_TTL_CODE", 3_600),
        ttl_search=_env_int("CACHE_TTL_SEARCH", 900),
        ttl_recall=_env_int("CACHE_TTL_RECALL", 900),
        ttl_negative=_env_int("CACHE_TTL_NEGATIVE", 60),
        cors_origins=_env_csv(
            "CORS_ORIGINS",
            ("http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:5173"),
        ),
        public_base_url=(os.getenv("PUBLIC_BASE_URL", "").strip().rstrip("/") or None),
        spa_index_url=os.getenv("SPA_INDEX_URL", "http://nginx/index.html").strip(),
    )
