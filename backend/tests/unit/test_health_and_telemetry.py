"""Unit tests for health/readiness and telemetry ingestion routes."""

from types import SimpleNamespace

from fastapi import FastAPI
from src.routes import health, telemetry
from starlette.testclient import TestClient


class _FakeCosmosManager:
    def __init__(self, ready: bool) -> None:
        self._ready = ready

    async def ping(self) -> bool:
        return self._ready


class TestHealthRoutes:
    def _make_client(self, ready: bool) -> TestClient:
        app = FastAPI()
        app.include_router(health.router)
        app.state.cosmos_manager = _FakeCosmosManager(ready)
        app.state.settings = SimpleNamespace(correlation_header_name="X-Request-Id")
        return TestClient(app)

    def test_health_live(self) -> None:
        client = self._make_client(ready=True)
        response = client.get("/health/live")
        assert response.status_code == 200
        assert response.json()["status"] == "alive"

    def test_health_ready_success(self) -> None:
        client = self._make_client(ready=True)
        response = client.get("/health/ready")
        assert response.status_code == 200
        assert response.json()["status"] == "ready"

    def test_health_ready_failure(self) -> None:
        client = self._make_client(ready=False)
        response = client.get("/health/ready")
        assert response.status_code == 503
        assert response.json()["status"] == "not_ready"


class TestTelemetryRoute:
    def test_frontend_error_ingest(self) -> None:
        app = FastAPI()
        app.include_router(telemetry.router, prefix="/api/v1")
        app.state.settings = SimpleNamespace(correlation_header_name="X-Request-Id")
        client = TestClient(app)

        response = client.post(
            "/api/v1/telemetry/frontend-error",
            json={
                "kind": "runtime",
                "message": "frontend exploded",
                "metadata": {"page": "dashboard"},
            },
        )

        assert response.status_code == 202
        payload = response.json()
        assert payload["status"] == "accepted"
        assert payload["kind"] == "runtime"
