from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.schemas.common import Problem, ProblemFieldError
from app.domain.errors import DomainError, RateLimitExceeded


def problem_response(
    request: Request,
    status_code: int,
    title: str,
    detail: str,
    error_type: str,
    field_errors: list[dict[str, str]] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    payload = Problem(
        type=f"https://errors.cotizacion.local/{error_type}",
        title=title,
        status=status_code,
        detail=detail,
        instance=request.url.path,
        correlation_id=getattr(request.state, "correlation_id", "unknown"),
        field_errors=[ProblemFieldError(**item) for item in field_errors or []],
    )
    return JSONResponse(
        status_code=status_code,
        content=payload.model_dump(),
        media_type="application/problem+json",
        headers=headers,
    )


def register_error_handlers(app: Any) -> None:
    @app.exception_handler(DomainError)
    async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
        headers = None
        if isinstance(exc, RateLimitExceeded):
            headers = {"Retry-After": str(exc.retry_after)}
        return problem_response(
            request,
            exc.status_code,
            exc.title,
            str(exc),
            exc.error_type,
            headers=headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        fields = []
        for error in exc.errors():
            location = ".".join(str(part) for part in error["loc"] if part not in ("body", "query", "path"))
            fields.append({"field": location or "body", "message": error["msg"]})
        return problem_response(
            request,
            422,
            "Error de validación",
            "La solicitud contiene datos inválidos.",
            "validation-error",
            fields,
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        return problem_response(
            request,
            exc.status_code,
            "Solicitud rechazada",
            str(exc.detail),
            "http-error",
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        return problem_response(
            request,
            500,
            "Error interno",
            f"Error interno. correlation_id={getattr(request.state, 'correlation_id', 'unknown')}",
            "internal-error",
        )
