from __future__ import annotations

from fastapi import APIRouter, Request, Response, status

from yak.api.core.cache import CacheClient
from yak.api.core.database import check_db_health
from yak.api.schemas.common import HealthResponse, ReadyResponse

router = APIRouter(tags=["system"])


@router.get("/healthz", response_model=HealthResponse, summary="컨테이너 생존 확인")
def healthz() -> HealthResponse:
    """외부 의존성 호출 없이 프로세스 생존 여부만 즉시 반환."""
    return HealthResponse(status="ok")


@router.get(
    "/readyz", response_model=ReadyResponse, summary="DB · Redis 준비 상태 확인"
)
def readyz(request: Request, response: Response) -> ReadyResponse:
    """PostgreSQL(yak_api · gold 읽기 전용) 및 Redis 8.2 연결 점검."""
    db_ok, db_status = check_db_health(request.app.state.db_engine)
    cache: CacheClient = request.app.state.cache
    redis_ok, redis_status = cache.check_health()

    all_ok = db_ok and redis_ok
    if not all_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return ReadyResponse(
        status="ready" if all_ok else "degraded",
        checks={"postgres": db_status, "redis": redis_status},
    )
