"""Utility tests — observability, blob_storage (stub mode), rate_limit,
cosmos client, models.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

from fastapi import FastAPI
from src.lib.observability import (
    CorrelationIdFilter,
    JsonLogFormatter,
    build_log_extra,
    configure_logging,
    get_correlation_id,
    reset_correlation_id,
    set_correlation_id,
)
from src.middleware.rate_limit import RateLimitMiddleware
from src.models.audit import AuditEvent
from src.services.security.rate_limit import RateLimitService
from starlette.testclient import TestClient

# ---------------------------------------------------------------------------
# Observability
# ---------------------------------------------------------------------------


class TestCorrelationId:
    def test_set_and_get(self) -> None:
        token = set_correlation_id("abc-123")
        assert get_correlation_id() == "abc-123"
        reset_correlation_id(token)

    def test_default_value(self) -> None:
        # After reset, should fallback to default
        token = set_correlation_id("temp")
        reset_correlation_id(token)
        assert get_correlation_id() == "-"


class TestCorrelationIdFilter:
    def test_injects_defaults(self) -> None:
        filt = CorrelationIdFilter()
        record = logging.LogRecord("test", logging.INFO, "", 0, "msg", (), None)
        result = filt.filter(record)
        assert result is True
        assert hasattr(record, "correlationId")
        assert hasattr(record, "method")
        assert hasattr(record, "path")
        assert hasattr(record, "status")
        assert hasattr(record, "durationMs")

    def test_does_not_overwrite_existing(self) -> None:
        filt = CorrelationIdFilter()
        record = logging.LogRecord("test", logging.INFO, "", 0, "msg", (), None)
        record.correlationId = "existing"  # type: ignore[attr-defined]
        filt.filter(record)
        assert record.correlationId == "existing"  # type: ignore[attr-defined]


class TestJsonLogFormatter:
    def test_formats_as_json(self) -> None:
        import json

        fmt = JsonLogFormatter()
        record = logging.LogRecord("test", logging.INFO, "", 0, "hello world", (), None)
        record.correlationId = "abc"  # type: ignore[attr-defined]
        record.method = "GET"  # type: ignore[attr-defined]
        record.path = "/api/v1/test"  # type: ignore[attr-defined]
        record.status = 200  # type: ignore[attr-defined]
        record.durationMs = 12.5  # type: ignore[attr-defined]
        output = fmt.format(record)
        data = json.loads(output)
        assert data["level"] == "INFO"
        assert data["message"] == "hello world"
        assert data["correlationId"] == "abc"
        assert data["method"] == "GET"
        assert data["path"] == "/api/v1/test"

    def test_includes_exception(self) -> None:
        import json

        fmt = JsonLogFormatter()
        try:
            raise ValueError("test error")
        except ValueError:
            import sys

            record = logging.LogRecord("test", logging.ERROR, "", 0, "error!", (), sys.exc_info())
        record.correlationId = ""  # type: ignore[attr-defined]
        record.method = "-"  # type: ignore[attr-defined]
        record.path = "-"  # type: ignore[attr-defined]
        record.status = 500  # type: ignore[attr-defined]
        record.durationMs = 0.0  # type: ignore[attr-defined]
        output = fmt.format(record)
        data = json.loads(output)
        assert "exception" in data
        assert "ValueError" in data["exception"]


class TestConfigureLogging:
    def test_json_mode(self) -> None:
        settings = MagicMock()
        settings.log_level = "INFO"
        settings.log_json = True
        settings.log_include_uvicorn_access = False
        configure_logging(settings)
        root = logging.getLogger()
        assert len(root.handlers) >= 1

    def test_text_mode(self) -> None:
        settings = MagicMock()
        settings.log_level = "DEBUG"
        settings.log_json = False
        settings.log_include_uvicorn_access = True
        configure_logging(settings)
        root = logging.getLogger()
        assert len(root.handlers) >= 1


class TestBuildLogExtra:
    def test_returns_expected_keys(self) -> None:
        extra = build_log_extra(
            correlation_id="abc",
            method="POST",
            path="/api",
            status=201,
            duration_ms=10.123456,
        )
        assert extra["correlationId"] == "abc"
        assert extra["method"] == "POST"
        assert extra["status"] == 201
        assert extra["durationMs"] == 10.12


# ---------------------------------------------------------------------------
# BlobStorageClient (stub mode only — avoiding Azure SDK calls)
# ---------------------------------------------------------------------------


class TestBlobStorageStubMode:
    def test_stub_mode_not_available(self) -> None:
        from src.lib.blob_storage import BlobStorageClient

        client = BlobStorageClient(account_url="", container_name="uploads")
        assert client.is_available is False

    async def test_stub_mode_generate_sas_url_returns_none(self) -> None:
        from src.lib.blob_storage import BlobStorageClient

        client = BlobStorageClient(account_url="", container_name="uploads")
        result = await client.generate_sas_url("test.pdf")
        assert result is None

    async def test_stub_mode_generate_sas_urls_batch_returns_none_vals(self) -> None:
        from src.lib.blob_storage import BlobStorageClient

        client = BlobStorageClient(account_url="", container_name="uploads")
        result = await client.generate_sas_urls_batch(["a.pdf", "b.pdf"])
        assert result == {"a.pdf": None, "b.pdf": None}

    async def test_stub_mode_close_is_safe(self) -> None:
        from src.lib.blob_storage import BlobStorageClient

        client = BlobStorageClient(account_url="", container_name="uploads")
        await client.close()  # should not raise


# ---------------------------------------------------------------------------
# RateLimitMiddleware
# ---------------------------------------------------------------------------


class TestRateLimitMiddleware:
    def _make_client(self, rate_svc: RateLimitService | None = None) -> TestClient:
        app = FastAPI()
        settings = MagicMock()
        if rate_svc is None:
            rate_svc = RateLimitService(
                tenant_per_min=120,
                tenant_per_hr=3000,
                user_per_min=30,
                user_per_hr=600,
            )
        app.add_middleware(
            RateLimitMiddleware,
            settings=settings,
            rate_limit_service=rate_svc,
        )

        @app.get("/health")
        def health() -> dict[str, str]:
            return {"status": "ok"}

        @app.get("/api/test")
        def test_endpoint() -> dict[str, str]:
            return {"ok": "true"}

        return TestClient(app)

    def test_health_bypasses_rate_limit(self) -> None:
        client = self._make_client()
        resp = client.get("/health")
        assert resp.status_code == 200

    def test_normal_request_passes(self) -> None:
        client = self._make_client()
        resp = client.get("/api/test")
        assert resp.status_code == 200

    def test_tenant_rate_limit_blocks(self) -> None:
        rate_svc = AsyncMock(spec=RateLimitService)
        limit_result = MagicMock()
        limit_result.allowed = False
        limit_result.retry_after = 60
        rate_svc.check_tenant_limit = AsyncMock(return_value=limit_result)
        rate_svc.check_user_limit = AsyncMock(return_value=MagicMock(allowed=True))

        client = self._make_client(rate_svc)
        resp = client.get("/api/test", headers={"X-Merchant-Id": "m-1"})
        assert resp.status_code == 429
        assert resp.headers["Retry-After"] == "60"

    def test_user_rate_limit_blocks(self) -> None:
        rate_svc = AsyncMock(spec=RateLimitService)
        limit_result = MagicMock()
        limit_result.allowed = False
        limit_result.retry_after = 30
        rate_svc.check_tenant_limit = AsyncMock(return_value=MagicMock(allowed=True))
        rate_svc.check_user_limit = AsyncMock(return_value=limit_result)

        client = self._make_client(rate_svc)
        resp = client.get(
            "/api/test",
            headers={"X-Merchant-Id": "m-1", "X-User-Id": "u-1"},
        )
        assert resp.status_code == 429


# ---------------------------------------------------------------------------
# AuditEvent model
# ---------------------------------------------------------------------------


class TestAuditEventModel:
    def test_valid_audit_event(self) -> None:
        event = AuditEvent(
            id="evt-1",
            auditEventId="evt-1",
            yearCreated=2026,
            entityId="p-1",
            entityType="partner",
            actorType="user",
            actorId="admin-1",
            action="partner_created",
            occurredAt=datetime.now(UTC),
            hash="abc123",
        )
        assert event.id == "evt-1"
        assert event.entity_type == "partner"

    def test_audit_event_optional_fields(self) -> None:
        event = AuditEvent(
            id="evt-2",
            auditEventId="evt-2",
            yearCreated=2026,
            entityId="p-1",
            entityType="tracker_task",
            entityName="Task XYZ",
            actorType="system_agent",
            actorId="scheduler",
            action="tracker_review_sent",
            fromState="emailSent",
            toState="pendingCheckerReview",
            reason="Auto-approved",
            metadata={"key": "value"},
            occurredAt=datetime.now(UTC),
            hash="def456",
        )
        assert event.entity_name == "Task XYZ"
        assert event.from_state == "emailSent"
        assert event.to_state == "pendingCheckerReview"
        assert event.metadata == {"key": "value"}


# ---------------------------------------------------------------------------
# CosmosClientManager (stub only — no real Cosmos connection)
# ---------------------------------------------------------------------------


class TestCosmosClientManager:
    def test_lazy_init_no_connection(self) -> None:
        """CosmosClientManager should work in lazy mode without connecting."""
        settings = MagicMock()
        settings.cosmos_endpoint = ""
        settings.cosmos_key = MagicMock()
        settings.cosmos_key.get_secret_value.return_value = ""
        settings.cosmos_database_name = "test-db"
        settings.cosmos_use_entra_id = False

        from src.cosmos.client import CosmosClientManager

        manager = CosmosClientManager(settings)
        assert manager is not None

    async def test_ping_returns_false_without_connection(self) -> None:
        settings = MagicMock()
        settings.cosmos_endpoint = ""
        settings.cosmos_key = MagicMock()
        settings.cosmos_key.get_secret_value.return_value = ""
        settings.cosmos_database_name = "test-db"
        settings.cosmos_use_entra_id = False

        from src.cosmos.client import CosmosClientManager

        manager = CosmosClientManager(settings)
        result = await manager.ping()
        assert result is False

    async def test_close_without_connection(self) -> None:
        settings = MagicMock()
        settings.cosmos_endpoint = ""
        settings.cosmos_key = MagicMock()
        settings.cosmos_key.get_secret_value.return_value = ""
        settings.cosmos_database_name = "test-db"
        settings.cosmos_use_entra_id = False

        from src.cosmos.client import CosmosClientManager

        manager = CosmosClientManager(settings)
        await manager.close()  # should not raise
