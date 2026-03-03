"""Rate limiting middleware (tenant 120/min, 3000/hr; user 30/min, 600/hr; 429 + audit log)."""

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from src.config import Settings
from src.services.security.rate_limit import RateLimitService


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Apply per-tenant and per-user rate limits to incoming requests."""

    def __init__(
        self,
        app: object,
        settings: Settings,
        rate_limit_service: RateLimitService,
    ) -> None:  # noqa: ANN001
        super().__init__(app)  # type: ignore[arg-type]
        self._settings = settings
        self._rate_limit_service = rate_limit_service

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        user_id = request.headers.get("X-User-Id")
        merchant_id = request.headers.get("X-Merchant-Id")

        # Skip rate limiting for health checks
        if request.url.path in {"/health", "/health/live", "/health/ready"}:
            return await call_next(request)

        if merchant_id:
            result = await self._rate_limit_service.check_tenant_limit(merchant_id)
            if not result.allowed:
                return Response(
                    content='{"detail":"Rate limit exceeded"}',
                    status_code=429,
                    media_type="application/json",
                    headers={"Retry-After": str(result.retry_after)},
                )

        if user_id:
            result = await self._rate_limit_service.check_user_limit(user_id)
            if not result.allowed:
                return Response(
                    content='{"detail":"Rate limit exceeded"}',
                    status_code=429,
                    media_type="application/json",
                    headers={"Retry-After": str(result.retry_after)},
                )

        return await call_next(request)
