"""Custom exceptions and global error handlers."""

import logging
from typing import Any

from azure.cosmos.exceptions import CosmosHttpResponseError, CosmosResourceNotFoundError
from fastapi import Request
from fastapi.responses import JSONResponse

from src.lib.observability import get_correlation_id

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Base application error."""

    def __init__(self, message: str, status_code: int = 500) -> None:
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class NotFoundError(AppError):
    """Resource not found."""

    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(message, status_code=404)


class ConflictError(AppError):
    """Duplicate or conflict error."""

    def __init__(self, message: str = "Conflict") -> None:
        super().__init__(message, status_code=409)


class ForbiddenError(AppError):
    """Access denied by policy."""

    def __init__(self, message: str = "Forbidden") -> None:
        super().__init__(message, status_code=403)


class PolicyViolationError(AppError):
    """Policy violation (e.g., self-approval, invalid transition)."""

    def __init__(self, message: str = "Policy violation") -> None:
        super().__init__(message, status_code=409)


class InvalidTransitionError(AppError):
    """Invalid workflow state transition."""

    def __init__(self, message: str = "Invalid state transition") -> None:
        super().__init__(message, status_code=422)


class RateLimitExceededError(AppError):
    """Rate limit exceeded."""

    def __init__(self, message: str = "Rate limit exceeded", retry_after: int = 60) -> None:
        super().__init__(message, status_code=429)
        self.retry_after = retry_after


class ExternalServiceError(AppError):
    """External service failure (e.g., Partner DB, Google Drive)."""

    def __init__(self, message: str = "External service error") -> None:
        super().__init__(message, status_code=502)


def _request_log_context(request: Request, status_code: int) -> dict[str, Any]:
    correlation_id = getattr(request.state, "correlation_id", get_correlation_id())
    return {
        "correlationId": correlation_id,
        "method": request.method,
        "path": request.url.path,
        "status": status_code,
        "durationMs": 0.0,
    }


def _response_headers(
    request: Request,
    extra_headers: dict[str, str] | None = None,
) -> dict[str, str]:
    settings = request.app.state.settings
    header_name = settings.correlation_header_name
    headers = dict(extra_headers or {})
    headers[header_name] = getattr(request.state, "correlation_id", get_correlation_id())
    return headers


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    """Handle application errors."""
    headers: dict[str, str] = {}
    if isinstance(exc, RateLimitExceededError):
        headers["Retry-After"] = str(exc.retry_after)

    logger.warning(
        "Application error response emitted",
        extra=_request_log_context(request, exc.status_code),
    )

    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message},
        headers=_response_headers(request, headers),
    )


async def cosmos_not_found_handler(
    request: Request, _exc: CosmosResourceNotFoundError
) -> JSONResponse:
    """Handle Cosmos DB not found errors."""
    logger.warning(
        "Cosmos resource not found",
        extra=_request_log_context(request, 404),
    )
    return JSONResponse(
        status_code=404,
        content={"detail": "Resource not found"},
        headers=_response_headers(request),
    )


async def cosmos_error_handler(request: Request, exc: CosmosHttpResponseError) -> JSONResponse:
    """Handle Cosmos DB HTTP errors."""
    if exc.status_code == 409:
        logger.warning(
            "Cosmos conflict response emitted",
            extra=_request_log_context(request, 409),
        )
        return JSONResponse(
            status_code=409,
            content={"detail": "Resource conflict"},
            headers=_response_headers(request),
        )
    if exc.status_code == 429:
        logger.warning(
            "Cosmos throttling response emitted",
            extra=_request_log_context(request, 429),
        )
        return JSONResponse(
            status_code=429,
            content={"detail": "Database rate limit exceeded"},
            headers=_response_headers(request, {"Retry-After": "5"}),
        )
    logger.error(
        "Cosmos database error response emitted",
        extra=_request_log_context(request, 502),
    )
    return JSONResponse(
        status_code=502,
        content={"detail": "Database error"},
        headers=_response_headers(request),
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle unhandled exceptions with sanitized response and detailed server logs."""
    logger.exception(
        "Unhandled exception in request processing",
        extra=_request_log_context(request, 500),
        exc_info=exc,
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
        headers=_response_headers(request),
    )
