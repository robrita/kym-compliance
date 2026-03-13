"""Unit tests for custom exceptions, error handlers, and security services."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

from src.config import Settings
from src.exceptions import (
    AppError,
    ConflictError,
    ExternalServiceError,
    ForbiddenError,
    InvalidTransitionError,
    NotFoundError,
    PolicyViolationError,
    RateLimitExceededError,
)
from src.services.security.mfa_lockout import MfaLockoutService
from src.services.security.rate_limit import RateLimitService
from starlette.requests import Request


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------
class TestExceptions:
    def test_app_error_defaults(self) -> None:
        err = AppError("fail")
        assert err.message == "fail"
        assert err.status_code == 500

    def test_not_found_error(self) -> None:
        err = NotFoundError("missing")
        assert err.status_code == 404
        assert err.message == "missing"

    def test_not_found_default(self) -> None:
        err = NotFoundError()
        assert err.message == "Resource not found"

    def test_conflict_error(self) -> None:
        err = ConflictError("dup")
        assert err.status_code == 409

    def test_forbidden_error(self) -> None:
        err = ForbiddenError()
        assert err.status_code == 403

    def test_policy_violation_error(self) -> None:
        err = PolicyViolationError()
        assert err.status_code == 409

    def test_invalid_transition_error(self) -> None:
        err = InvalidTransitionError()
        assert err.status_code == 422

    def test_rate_limit_error(self) -> None:
        err = RateLimitExceededError(retry_after=120)
        assert err.status_code == 429
        assert err.retry_after == 120

    def test_external_service_error(self) -> None:
        err = ExternalServiceError("timeout")
        assert err.status_code == 502


# ---------------------------------------------------------------------------
# Error Handlers
# ---------------------------------------------------------------------------
class TestErrorHandlers:
    @staticmethod
    def _make_request() -> Request:
        settings = Settings(_env_file=None, cosmos_endpoint="https://test.documents.azure.com:443/")  # type: ignore[call-arg]
        scope = {
            "type": "http",
            "method": "GET",
            "path": "/test",
            "headers": [],
            "query_string": b"",
            "scheme": "http",
            "server": ("testserver", 80),
            "client": ("127.0.0.1", 12345),
            "app": SimpleNamespace(state=SimpleNamespace(settings=settings)),
        }
        request = Request(scope)
        request.state.correlation_id = "corr-test"
        return request

    async def test_app_error_handler(self) -> None:
        from src.exceptions import app_error_handler

        err = NotFoundError("not here")
        resp = await app_error_handler(self._make_request(), err)
        assert resp.status_code == 404
        assert b"not here" in resp.body
        assert resp.headers.get("X-Request-Id") == "corr-test"

    async def test_rate_limit_error_handler(self) -> None:
        from src.exceptions import app_error_handler

        err = RateLimitExceededError(retry_after=30)
        resp = await app_error_handler(self._make_request(), err)
        assert resp.status_code == 429
        assert resp.headers.get("Retry-After") == "30"

    async def test_cosmos_not_found_handler(self) -> None:
        from azure.cosmos.exceptions import CosmosResourceNotFoundError
        from src.exceptions import cosmos_not_found_handler

        exc = CosmosResourceNotFoundError(status_code=404, message="not found")
        resp = await cosmos_not_found_handler(self._make_request(), exc)
        assert resp.status_code == 404

    async def test_cosmos_error_handler_409(self) -> None:
        from azure.cosmos.exceptions import CosmosHttpResponseError
        from src.exceptions import cosmos_error_handler

        exc = CosmosHttpResponseError(status_code=409, message="conflict")
        resp = await cosmos_error_handler(self._make_request(), exc)
        assert resp.status_code == 409

    async def test_cosmos_error_handler_429(self) -> None:
        from azure.cosmos.exceptions import CosmosHttpResponseError
        from src.exceptions import cosmos_error_handler

        exc = CosmosHttpResponseError(status_code=429, message="throttled")
        resp = await cosmos_error_handler(self._make_request(), exc)
        assert resp.status_code == 429

    async def test_cosmos_error_handler_500(self) -> None:
        from azure.cosmos.exceptions import CosmosHttpResponseError
        from src.exceptions import cosmos_error_handler

        exc = CosmosHttpResponseError(status_code=500, message="server error")
        resp = await cosmos_error_handler(self._make_request(), exc)
        assert resp.status_code == 502

    async def test_unhandled_exception_handler(self) -> None:
        from src.exceptions import unhandled_exception_handler

        resp = await unhandled_exception_handler(self._make_request(), RuntimeError("boom"))
        assert resp.status_code == 500
        assert b"Internal server error" in resp.body


# ---------------------------------------------------------------------------
# MFA Lockout Service
# ---------------------------------------------------------------------------
class TestMfaLockoutService:
    def setup_method(self) -> None:
        self.svc = MfaLockoutService(max_attempts=3, lockout_minutes=15)

    def test_initial_check_not_locked(self) -> None:
        status = self.svc.check_lockout("m-1")
        assert status.locked is False
        assert status.remaining_attempts == 3

    def test_failed_attempts_count_down(self) -> None:
        self.svc.record_failed_attempt("m-1")
        status = self.svc.check_lockout("m-1")
        assert status.remaining_attempts == 2

    def test_lockout_after_max_attempts(self) -> None:
        for _ in range(3):
            self.svc.record_failed_attempt("m-1")
        status = self.svc.check_lockout("m-1")
        assert status.locked is True
        assert status.remaining_attempts == 0
        assert status.locked_until is not None

    def test_record_while_locked(self) -> None:
        for _ in range(3):
            self.svc.record_failed_attempt("m-1")
        status = self.svc.record_failed_attempt("m-1")
        assert status.locked is True

    def test_success_resets(self) -> None:
        self.svc.record_failed_attempt("m-1")
        self.svc.record_failed_attempt("m-1")
        self.svc.record_success("m-1")
        status = self.svc.check_lockout("m-1")
        assert status.locked is False
        assert status.remaining_attempts == 3

    def test_separate_merchants(self) -> None:
        self.svc.record_failed_attempt("m-1")
        status = self.svc.check_lockout("m-2")
        assert status.remaining_attempts == 3


# ---------------------------------------------------------------------------
# Rate Limit Service
# ---------------------------------------------------------------------------
class TestRateLimitService:
    def setup_method(self) -> None:
        self.svc = RateLimitService(
            tenant_per_min=3, tenant_per_hr=10, user_per_min=2, user_per_hr=5
        )

    async def test_under_limit_allowed(self) -> None:
        result = await self.svc.check_tenant_limit("t-1")
        assert result.allowed is True

    async def test_tenant_minute_limit(self) -> None:
        for _ in range(3):
            await self.svc.check_tenant_limit("t-1")
        result = await self.svc.check_tenant_limit("t-1")
        assert result.allowed is False
        assert result.retry_after == 60

    async def test_user_minute_limit(self) -> None:
        for _ in range(2):
            await self.svc.check_user_limit("u-1")
        result = await self.svc.check_user_limit("u-1")
        assert result.allowed is False

    async def test_separate_tenants(self) -> None:
        for _ in range(3):
            await self.svc.check_tenant_limit("t-1")
        result = await self.svc.check_tenant_limit("t-2")
        assert result.allowed is True


# ---------------------------------------------------------------------------
# Audit Writer
# ---------------------------------------------------------------------------
class TestAuditWriter:
    def setup_method(self) -> None:
        from src.services.audit.audit_writer import AuditWriter

        self.audit_repo = AsyncMock()
        self.writer = AuditWriter(self.audit_repo)

    async def test_write_event_genesis(self) -> None:
        self.audit_repo.get_latest_event.return_value = None
        self.audit_repo.append_event.return_value = {"id": "ae-1"}

        await self.writer.write_event(
            entity_id="c-1",
            entity_type="partner",
            actor_id="user-1",
            actor_type="user",
            action="test_action",
            entity_name="Acme Corp",
        )

        call_arg = self.audit_repo.append_event.call_args[0][0]
        assert call_arg["entityId"] == "c-1"
        assert call_arg["entityType"] == "partner"
        assert call_arg["entityName"] == "Acme Corp"
        assert call_arg["action"] == "test_action"
        assert isinstance(call_arg["yearCreated"], int)
        assert len(call_arg["hash"]) == 64  # SHA-256 hex

    async def test_write_event_chained(self) -> None:
        self.audit_repo.get_latest_event.return_value = {"hash": "previous-hash"}
        self.audit_repo.append_event.return_value = {"id": "ae-2"}

        await self.writer.write_event(
            entity_id="c-1",
            entity_type="tracker_task",
            actor_id="user-1",
            actor_type="user",
            action="second_action",
        )

        call_arg = self.audit_repo.append_event.call_args[0][0]
        # Hash should incorporate previous hash
        assert call_arg["hash"] != "previous-hash"
        assert len(call_arg["hash"]) == 64
        # entityName defaults to None when not provided
        assert call_arg["entityName"] is None

    async def test_write_state_transition(self) -> None:
        self.audit_repo.get_latest_event.return_value = None
        self.audit_repo.append_event.return_value = {"id": "ae-3"}

        await self.writer.write_state_transition(
            entity_id="c-1",
            entity_type="partner",
            actor_id="user-1",
            actor_type="user",
            from_state="Due",
            to_state="Notified",
            reason="Notified",
        )

        call_arg = self.audit_repo.append_event.call_args[0][0]
        assert "state_transition" in call_arg["action"]
        assert call_arg["fromState"] == "Due"
        assert call_arg["toState"] == "Notified"
        assert isinstance(call_arg["yearCreated"], int)


# ---------------------------------------------------------------------------
# Compliance Export
# ---------------------------------------------------------------------------
class TestComplianceExport:
    def setup_method(self) -> None:
        from src.services.audit.compliance_export import ComplianceExportService

        self.audit_repo = AsyncMock()
        self.exporter = ComplianceExportService(self.audit_repo)

    async def test_export_json(self) -> None:
        self.audit_repo.get_timeline.return_value = [
            {
                "auditEventId": "ae-1",
                "entityId": "c-1",
                "entityType": "partner",
                "actorType": "user",
                "actorId": "u-1",
                "action": "test",
                "fromState": None,
                "toState": None,
                "reason": None,
                "occurredAt": "2025-01-01T00:00:00",
                "hash": "abc",
            }
        ]

        result = await self.exporter.export_timeline("c-1", "json")

        assert '"auditEventId": "ae-1"' in result
        assert '"entityId": "c-1"' in result

    async def test_export_csv(self) -> None:
        self.audit_repo.get_timeline.return_value = [
            {
                "auditEventId": "ae-1",
                "entityId": "c-1",
                "entityType": "partner",
                "actorType": "user",
                "actorId": "u-1",
                "action": "test",
                "fromState": "Due",
                "toState": "Notified",
                "reason": "Reason",
                "occurredAt": "2025-01-01T00:00:00",
                "hash": "abc",
            }
        ]

        result = await self.exporter.export_timeline("c-1", "csv")

        assert "auditEventId" in result
        assert "ae-1" in result

    async def test_export_csv_empty(self) -> None:
        self.audit_repo.get_timeline.return_value = []
        result = await self.exporter.export_timeline("c-1", "csv")
        assert result == ""
