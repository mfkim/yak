from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from yak.api.schemas.common import ProblemDetail

logger = logging.getLogger("yak.api.errors")

PROBLEM_MEDIA_TYPE = "application/problem+json"
ERROR_TYPE_BASE = "https://yak.internal/errors"


class ApiError(Exception):
    """도메인 표준 API 예외."""

    def __init__(
        self,
        *,
        status_code: int,
        code: str,
        title: str,
        detail: str,
        errors: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.code = code
        self.title = title
        self.detail = detail
        self.errors = errors


class InvalidParameterError(ApiError):
    def __init__(
        self, detail: str, *, errors: list[dict[str, Any]] | None = None
    ) -> None:
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_PARAMETER",
            title="요청 파라미터가 올바르지 않습니다",
            detail=detail,
            errors=errors,
        )


class NotFoundError(ApiError):
    def __init__(
        self,
        detail: str,
        *,
        code: str = "RESOURCE_NOT_FOUND",
        title: str = "요청한 리소스를 찾을 수 없습니다",
    ) -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            code=code,
            title=title,
            detail=detail,
        )


class DrugNotFoundError(NotFoundError):
    def __init__(self, identifier: str) -> None:
        super().__init__(
            detail=f"식별자 '{identifier}'에 해당하는 의약품이 존재하지 않습니다.",
            code="DRUG_NOT_FOUND",
            title="의약품을 찾을 수 없습니다",
        )


class ServiceUnavailableError(ApiError):
    def __init__(self, detail: str = "일시적으로 서비스를 이용할 수 없습니다.") -> None:
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            code="SERVICE_UNAVAILABLE",
            title="서비스를 일시적으로 사용할 수 없습니다",
            detail=detail,
        )


def _get_request_id(request: Request) -> str:
    return str(getattr(request.state, "request_id", "unknown"))


def _problem_response(
    request: Request,
    *,
    status_code: int,
    code: str,
    title: str,
    detail: str,
    errors: list[dict[str, Any]] | None = None,
) -> JSONResponse:
    req_id = _get_request_id(request)
    slug = code.lower().replace("_", "-")
    body = ProblemDetail(
        type=f"{ERROR_TYPE_BASE}/{slug}",
        title=title,
        status=status_code,
        code=code,
        detail=detail,
        instance=str(request.url.path),
        request_id=req_id,
        errors=errors,
    )
    return JSONResponse(
        status_code=status_code,
        content=body.model_dump(mode="json"),
        media_type=PROBLEM_MEDIA_TYPE,
        headers={"X-Request-ID": req_id},
    )


def register_exception_handlers(app: FastAPI, *, is_dev: bool) -> None:
    """FastAPI 앱에 RFC 9457 전역 예외 핸들러 등록."""

    @app.exception_handler(ApiError)
    async def handle_api_error(request: Request, exc: ApiError) -> JSONResponse:
        return _problem_response(
            request,
            status_code=exc.status_code,
            code=exc.code,
            title=exc.title,
            detail=exc.detail,
            errors=exc.errors,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        formatted = [
            {
                "loc": [str(part) for part in err.get("loc", ())],
                "msg": str(err.get("msg", "")),
                "type": str(err.get("type", "")),
            }
            for err in exc.errors()
        ]
        return _problem_response(
            request,
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_ERROR",
            title="요청 값 검증에 실패했습니다",
            detail="입력된 파라미터 형식 또는 범위를 확인해 주세요.",
            errors=formatted,
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        code_map = {
            400: ("BAD_REQUEST", "잘못된 요청입니다"),
            404: ("RESOURCE_NOT_FOUND", "요청한 경로를 찾을 수 없습니다"),
            405: ("METHOD_NOT_ALLOWED", "허용되지 않은 HTTP 메서드입니다"),
            429: ("RATE_LIMIT_EXCEEDED", "요청 한도를 초과했습니다"),
        }
        code, title = code_map.get(
            exc.status_code, ("HTTP_ERROR", "HTTP 오류가 발생했습니다")
        )
        return _problem_response(
            request,
            status_code=exc.status_code,
            code=code,
            title=title,
            detail=str(exc.detail),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        req_id = _get_request_id(request)
        logger.exception("Unhandled exception [request_id=%s]: %s", req_id, exc)
        detail = (
            f"{type(exc).__name__}: {exc}"
            if is_dev
            else "내부 서버 오류가 발생했습니다. 잠시 후 다시 시도해 주세요."
        )
        return _problem_response(
            request,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="INTERNAL_SERVER_ERROR",
            title="서버 내부 오류",
            detail=detail,
        )


class CompanyNotFoundError(NotFoundError):
    def __init__(self, identifier: str) -> None:
        super().__init__(
            detail=f"식별자 '{identifier}'에 해당하는 제약사(업체)가 존재하지 않습니다.",
            code="COMPANY_NOT_FOUND",
            title="제약사(업체)를 찾을 수 없습니다",
        )
