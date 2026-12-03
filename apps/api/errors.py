"""Standardized Error Envelope and FastAPI exception handlers (Gate 2 Section 5.1)."""

from __future__ import annotations

import logging
from typing import Any
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from packages.shared.constants import ErrorCode
from packages.shared.dto import VaultValidationError

logger = logging.getLogger("tuneright.api")


class ApiError(Exception):
    """Structured API error rendered into TuneRight's standard JSON Error Envelope."""

    def __init__(
        self,
        *,
        status_code: int,
        code: str | ErrorCode,
        message: str,
        details: list[dict[str, Any]] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code.value if isinstance(code, ErrorCode) else str(code)
        self.message = message
        self.details = details or []
        self.headers = headers or {}


def _request_id(request: Request) -> str:
    rid = getattr(request.state, "request_id", None)
    if rid:
        return str(rid)
    rid = f"req_{uuid4().hex[:16]}"
    request.state.request_id = rid
    return rid


def error_envelope(
    *,
    code: str,
    message: str,
    request_id: str,
    details: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details or [],
            "request_id": request_id,
        }
    }


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def _handle_api_error(request: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=error_envelope(
                code=exc.code,
                message=exc.message,
                details=exc.details,
                request_id=_request_id(request),
            ),
            headers=exc.headers,
        )

    @app.exception_handler(VaultValidationError)
    async def _handle_vault_error(request: Request, exc: VaultValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.http_status,
            content=error_envelope(
                code=exc.code,
                message=exc.message,
                request_id=_request_id(request),
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def _handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        sanitized_details = [
            {
                "field": ".".join(str(part) for part in err.get("loc", []) if part != "body"),
                "reason": str(err.get("msg", "Invalid value")),
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=400,
            content=error_envelope(
                code=ErrorCode.VALIDATION_ERROR.value,
                message="Dữ liệu đầu vào không hợp lệ. Vui lòng kiểm tra lại các trường thông tin.",
                details=sanitized_details,
                request_id=_request_id(request),
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def _handle_http_exception(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        code = (
            ErrorCode.RESOURCE_NOT_FOUND.value
            if exc.status_code == 404
            else ErrorCode.VALIDATION_ERROR.value
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=error_envelope(
                code=code,
                message=str(exc.detail) if exc.status_code < 500 else "Yêu cầu không thể xử lý.",
                request_id=_request_id(request),
            ),
        )

    @app.exception_handler(Exception)
    async def _handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        # Log server-side with request_id (no PII/secrets) while returning sanitized 500 to client (IF-12 / OWASP ASVS V7)
        rid = _request_id(request)
        logger.exception("Unhandled error request_id=%s path=%s exc=%s", rid, request.url.path, type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content=error_envelope(
                code="INTERNAL_SERVER_ERROR",
                message="Đã xảy ra lỗi hệ thống nội bộ. Vui lòng thử lại sau.",
                request_id=rid,
            ),
        )
