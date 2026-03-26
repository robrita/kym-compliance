"""Integration tests — verify multi-layer interactions with TestClient against real app."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

from src.middleware.auth_policy import AuthUser
from starlette.testclient import TestClient

# ---------------------------------------------------------------------------
# Fixtures — lightweight app with mocked Cosmos/Blob backends
# ---------------------------------------------------------------------------

_ADMIN = AuthUser(user_id="admin-1", user_type="internal", roles=["admin"])
_MAKER = AuthUser(user_id="maker-1", user_type="internal", roles=["maker"])


def _build_app() -> Any:
    """Build the real FastAPI app with mocked external dependencies."""
    mock_cosmos = MagicMock()
    mock_cosmos.database = MagicMock()
    mock_cosmos.ping = AsyncMock(return_value=True)
    mock_cosmos.close = AsyncMock()
    mock_blob = MagicMock()
    mock_blob.generate_sas_urls_batch = AsyncMock(return_value={})
    mock_settings = MagicMock()
    mock_settings.cors_origins = ["*"]
    mock_settings.correlation_header_name = "X-Request-Id"
    mock_settings.rate_limit_tenant_per_min = 1000
    mock_settings.rate_limit_tenant_per_hr = 10000
    mock_settings.rate_limit_user_per_min = 500
    mock_settings.rate_limit_user_per_hr = 5000

    with (
        patch("src.main.get_settings", return_value=mock_settings),
        patch("src.main.configure_logging"),
        patch("src.main.configure_application_insights"),
        patch("src.main.CosmosClientManager", return_value=mock_cosmos),
        patch("src.main.BlobStorageClient", return_value=mock_blob),
        patch("src.main.FRONTEND_DIR", MagicMock(is_dir=MagicMock(return_value=False))),
    ):
        from src.main import create_app

        app = create_app()

    # Set state that lifespan normally provides
    app.state.cosmos_manager = mock_cosmos
    app.state.settings = mock_settings
    app.state.blob_storage = mock_blob

    # Override auth to bypass real auth middleware
    from src.middleware.auth_policy import get_current_user

    app.dependency_overrides[get_current_user] = lambda: _ADMIN

    return app


class TestHealthEndpoints:
    """Integration: health endpoints work through full middleware stack."""

    def test_liveness(self) -> None:
        app = _build_app()
        client = TestClient(app, raise_server_exceptions=False)
        resp = client.get("/health/live")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "alive"

    def test_readiness(self) -> None:
        app = _build_app()
        client = TestClient(app, raise_server_exceptions=False)
        resp = client.get("/health/ready")
        # Readiness may fail if cosmos ping fails, but should return 200 or 503
        assert resp.status_code in (200, 503)


class TestCorsHeaders:
    """Integration: CORS middleware is attached and returns correct headers."""

    def test_cors_preflight(self) -> None:
        app = _build_app()
        client = TestClient(app, raise_server_exceptions=False)
        resp = client.options(
            "/api/v1/partners",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert resp.status_code == 200
        assert "access-control-allow-origin" in resp.headers


class TestObservabilityMiddleware:
    """Integration: correlation ID middleware attaches headers."""

    def test_correlation_id_returned(self) -> None:
        app = _build_app()
        client = TestClient(app, raise_server_exceptions=False)
        resp = client.get(
            "/health/live",
            headers={"X-Request-Id": "test-corr-123"},
        )
        assert resp.headers.get("X-Request-Id") == "test-corr-123"

    def test_correlation_id_generated(self) -> None:
        app = _build_app()
        client = TestClient(app, raise_server_exceptions=False)
        resp = client.get("/health/live")
        corr_id = resp.headers.get("X-Request-Id")
        assert corr_id is not None
        assert len(corr_id) > 0
