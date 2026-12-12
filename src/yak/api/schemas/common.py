from __future__ import annotations

import math
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field

KST = ZoneInfo("Asia/Seoul")


class ResponseMeta(BaseModel):
    request_id: str = Field(..., description="요청 추적 ID (Nginx X-Request-ID 연계)")
    cached: bool = Field(default=False, description="Redis 캐시 적중 여부")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(tz=KST),
        description="응답 생성 시각 (KST)",
    )


class PaginationMeta(BaseModel):
    page: int = Field(..., ge=1, description="현재 페이지 번호 (1부터 시작)")
    size: int = Field(..., ge=1, description="페이지당 항목 수")
    total: int = Field(..., ge=0, description="전체 건수")
    total_pages: int = Field(..., ge=0, description="전체 페이지 수")
    has_next: bool = Field(..., description="다음 페이지 존재 여부")
    has_prev: bool = Field(..., description="이전 페이지 존재 여부")

    @classmethod
    def from_total(cls, *, page: int, size: int, total: int) -> PaginationMeta:
        total_pages = math.ceil(total / size) if total > 0 else 0
        return cls(
            page=page,
            size=size,
            total=total,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_prev=page > 1 and total_pages > 0,
        )


class ApiResponse[T](BaseModel):
    data: T
    meta: ResponseMeta


class PaginatedResponse[T](BaseModel):
    data: list[T]
    pagination: PaginationMeta
    meta: ResponseMeta


class ProblemDetail(BaseModel):
    """RFC 9457 Problem Details 표준 에러 모델."""

    type: str
    title: str
    status: int
    code: str
    detail: str
    instance: str
    request_id: str
    errors: list[dict[str, Any]] | None = None


class HealthResponse(BaseModel):
    status: str = "ok"


class ReadyResponse(BaseModel):
    status: str
    checks: dict[str, str]
