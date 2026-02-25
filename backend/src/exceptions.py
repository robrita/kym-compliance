"""Custom exceptions and global error handlers."""

from azure.cosmos.exceptions import CosmosHttpResponseError, CosmosResourceNotFoundError
from fastapi import Request
from fastapi.responses import JSONResponse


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


async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
    """Handle application errors."""
    headers = {}
    if isinstance(exc, RateLimitExceededError):
        headers["Retry-After"] = str(exc.retry_after)
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message},
        headers=headers,
    )


async def cosmos_not_found_handler(
    _request: Request, _exc: CosmosResourceNotFoundError
) -> JSONResponse:
    """Handle Cosmos DB not found errors."""
    return JSONResponse(status_code=404, content={"detail": "Resource not found"})


async def cosmos_error_handler(_request: Request, exc: CosmosHttpResponseError) -> JSONResponse:
    """Handle Cosmos DB HTTP errors."""
    if exc.status_code == 409:
        return JSONResponse(status_code=409, content={"detail": "Resource conflict"})
    if exc.status_code == 429:
        return JSONResponse(
            status_code=429,
            content={"detail": "Database rate limit exceeded"},
            headers={"Retry-After": "5"},
        )
    return JSONResponse(
        status_code=502,
        content={"detail": "Database error"},
    )
