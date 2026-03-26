"""Contract tests — verify API response payloads conform to expected schema shapes."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

from fastapi import FastAPI
from src.dependencies import (
    get_audit_repo,
    get_partner_confirmation_service,
    get_partner_service,
    get_tracker_service,
    require_admin_role,
    require_capability,
    require_compliance_or_admin_role,
)
from src.exceptions import AppError, app_error_handler
from src.middleware.auth_policy import AuthUser, get_current_user
from src.routes import audit, partner_workflow_admin, partners, tracker
from starlette.testclient import TestClient

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_ADMIN = AuthUser(user_id="admin-1", user_type="internal", roles=["admin"])


def _app_with_router(router_module: Any) -> FastAPI:
    app = FastAPI()
    app.state.settings = SimpleNamespace(correlation_header_name="X-Request-Id")
    app.add_exception_handler(AppError, app_error_handler)  # type: ignore[arg-type]
    app.include_router(router_module.router, prefix="/api/v1")
    # Bypass auth
    app.dependency_overrides[get_current_user] = lambda: _ADMIN
    for cap in [
        "partners:view",
        "partners:manage",
        "partners:lock",
        "audit:view",
        "audit:export",
        "tracker:send-review",
        "tracker:checker-action",
        "route:tracker:view",
        "configuration:view",
        "configuration:manage",
    ]:
        app.dependency_overrides[require_capability(cap)] = lambda: _ADMIN
    app.dependency_overrides[require_admin_role] = lambda: _ADMIN
    app.dependency_overrides[require_compliance_or_admin_role] = lambda: _ADMIN
    return app


_SAMPLE_PARTNER_LIST_ITEM = {
    "id": "p-1",
    "yearCreated": "2026",
    "product": "EasyBiz",
    "name": "Test Corp",
    "mobileNumber": "09171234567",
    "businessRegisteredName": "Test Corp Inc",
    "businessEmailAddress": "test@corp.com",
    "companyIndustry": "Retail",
    "businessAddressRegion": "NCR",
}

_SAMPLE_PARTNER = {
    **_SAMPLE_PARTNER_LIST_ITEM,
    "monthlyIncomeRange": "100k-500k",
    "businessStructure": "Corporation",
    "industrySubcategory": "General",
    "numberOfEmployees": "10-50",
    "businessAddressProvince": "Metro Manila",
    "businessAddressCity": "Makati",
    "createdAt": "2026-01-01T00:00:00Z",
    "updatedAt": "2026-01-01T00:00:00Z",
}


# ---------------------------------------------------------------------------
# Partner endpoints — response schema contracts
# ---------------------------------------------------------------------------


class TestPartnerContracts:
    """Verify partners API responses contain expected top-level keys."""

    def _setup(self) -> tuple[TestClient, AsyncMock]:
        app = _app_with_router(partners)
        svc = AsyncMock()
        app.dependency_overrides[get_partner_service] = lambda: svc
        return TestClient(app), svc

    def test_list_partners_response_shape(self) -> None:
        client, svc = self._setup()
        svc.list_partners_paginated = AsyncMock(
            return_value={
                "items": [_SAMPLE_PARTNER_LIST_ITEM],
                "total": 1,
                "offset": 0,
                "limit": 10,
            }
        )
        resp = client.get("/api/v1/partners?offset=0&limit=10")
        assert resp.status_code == 200
        body = resp.json()
        assert "items" in body
        assert "total" in body
        item = body["items"][0]
        for key in ["id", "yearCreated", "name", "product"]:
            assert key in item, f"Missing key {key} in partner list item"

    def test_get_partner_response_shape(self) -> None:
        client, svc = self._setup()
        svc.get_partner = AsyncMock(return_value=_SAMPLE_PARTNER)
        resp = client.get("/api/v1/partners/p-1?yearCreated=2026")
        assert resp.status_code == 200
        body = resp.json()
        for key in ["id", "yearCreated", "name", "product"]:
            assert key in body, f"Missing key {key} in partner response"

    def test_dashboard_stats_response_shape(self) -> None:
        client, svc = self._setup()
        svc.get_dashboard_stats = AsyncMock(
            return_value={
                "total": 100,
                "compliant": 40,
                "nonCompliant": 10,
                "pending": 20,
                "open": 30,
                "byProduct": {},
                "awaitingAccountManager": 5,
                "awaitingPartnerDocuments": 10,
                "underComplianceReview": 5,
                "feedbackSubmitted": 8,
                "returnedForClarification": 3,
                "confirmed": 20,
                "trackerOpen": 15,
                "trackerPendingReview": 7,
                "trackerReturnedForMaker": 2,
                "trackerApproved": 30,
            }
        )
        resp = client.get("/api/v1/partners/stats")
        assert resp.status_code == 200
        body = resp.json()
        for key in ["total", "open", "confirmed", "trackerOpen", "trackerApproved"]:
            assert key in body, f"Missing key {key} in dashboard stats"


# ---------------------------------------------------------------------------
# Tracker endpoints — response schema contracts
# ---------------------------------------------------------------------------


class TestTrackerContracts:
    def _setup(self) -> tuple[TestClient, AsyncMock]:
        app = _app_with_router(tracker)
        svc = AsyncMock()
        app.dependency_overrides[get_tracker_service] = lambda: svc
        return TestClient(app), svc

    def test_list_tasks_response_shape(self) -> None:
        client, svc = self._setup()
        svc.list_tasks = AsyncMock(
            return_value={
                "items": [{"taskId": "t-1", "status": "emailSent"}],
                "total": 1,
                "offset": 0,
                "limit": 50,
            }
        )
        resp = client.get("/api/v1/partners/tracker/tasks")
        assert resp.status_code == 200
        body = resp.json()
        assert "items" in body
        assert "total" in body


# ---------------------------------------------------------------------------
# Audit endpoints — response schema contracts
# ---------------------------------------------------------------------------


class TestAuditContracts:
    def _setup(self) -> tuple[TestClient, AsyncMock]:
        app = _app_with_router(audit)
        repo = AsyncMock()
        app.dependency_overrides[get_audit_repo] = lambda: repo
        return TestClient(app), repo

    def test_browse_response_shape(self) -> None:
        client, repo = self._setup()
        repo.browse_page = AsyncMock(
            return_value=(
                [{"auditEventId": "e-1", "entityId": "p-1", "action": "create"}],
                None,
            )
        )
        resp = client.get("/api/v1/audit-trail/browse")
        assert resp.status_code == 200
        body = resp.json()
        assert "items" in body


# ---------------------------------------------------------------------------
# Admin config — response schema contracts
# ---------------------------------------------------------------------------


class TestAdminContracts:
    def _setup(self) -> tuple[TestClient, AsyncMock]:
        app = _app_with_router(partner_workflow_admin)
        svc = AsyncMock()
        app.dependency_overrides[get_partner_confirmation_service] = lambda: svc
        return TestClient(app), svc

    def test_get_config_response_shape(self) -> None:
        client, svc = self._setup()
        svc.get_workflow_config = AsyncMock(
            return_value={
                "id": "cfg-1",
                "complianceDistributionList": ["compliance@gcash.com"],
                "reminderFrequencyDays": 7,
                "escalationThresholdDays": 30,
            }
        )
        resp = client.get("/api/v1/configuration/config")
        assert resp.status_code == 200
        body = resp.json()
        assert "complianceDistributionList" in body
