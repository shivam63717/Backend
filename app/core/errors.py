from __future__ import annotations

from typing import Any, Iterable

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse

from app.core.logging import get_logger

logger = get_logger(__name__)


class AppError(Exception):
    def __init__(self, *, code: str, message: str, field: str | None = None, status_code: int = status.HTTP_400_BAD_REQUEST) -> None:
        self.code = code
        self.message = message
        self.field = field
        self.status_code = status_code
        super().__init__(message)

    def to_dict(self) -> dict[str, Any]:
        payload = {"code": self.code, "message": self.message}
        if self.field:
            payload["field"] = self.field
        return payload


def envelope(data: Any = None, *, meta: dict[str, Any] | None = None, errors: Iterable[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {"data": data, "meta": meta or {}, "errors": list(errors or [])}


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=envelope(data=None, errors=[exc.to_dict()]),
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_: Request, exc: HTTPException) -> JSONResponse:
        detail = exc.detail
        if isinstance(detail, dict):
            return JSONResponse(status_code=exc.status_code, content=detail)
        return JSONResponse(
            status_code=exc.status_code,
            content=envelope(data=None, errors=[{"code": "HTTP_ERROR", "message": str(detail)}]),
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled exception", error=str(exc))
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=envelope(
                data=None,
                errors=[{"code": "INTERNAL_SERVER_ERROR", "message": "Unexpected server error"}],
            ),
        )

