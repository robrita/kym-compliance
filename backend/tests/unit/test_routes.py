"""Route-layer tests — verify HTTP interface contracts using TestClient with mocked deps."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

from fastapi import FastAPI
from src.dependencies import (
    get_access_control_service,
    get_audit_repo,
    get_partner_confirmation_service,
    get_partner_document_service,
    get_partner_service,
    get_tracker_service,
    get_upload_check_service,
    require_admin_role,
    require_capability,
    require_compliance_or_admin_role,
)
from src.exceptions import AppError, NotFoundError, app_error_handler
from src.middleware.auth_policy import AuthUser, get_current_user
from src.routes import (
    audit,
    partner_workflow,
    partner_workflow_admin,
    partners,
    tracker,
    upload_checks,
)
from src.services.security.access_control import AccessControlService
from starlette.testclient import TestClient

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_ADMIN = AuthUser(user_id="admin-1", user_type="internal", roles=["admin"])
_MAKER = AuthUser(user_id="maker-1", user_type="internal", roles=["maker"])
_CHECKER = AuthUser(user_id="checker-1", user_type="internal", roles=["checker"])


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


def _app_with_router(router_module: Any, prefix: str = "/api/v1") -> FastAPI:
    """Build minimal FastAPI app with a given router and auth bypass."""
    app = FastAPI()
    app.state.settings = SimpleNamespace(correlation_header_name="X-Request-Id")
    app.add_exception_handler(AppError, app_error_handler)  # type: ignore[arg-type]
    if prefix:
        app.include_router(router_module.router, prefix=prefix)
    else:
        app.include_router(router_module.router)
    return app


def _override_user(app: FastAPI, user: AuthUser) -> None:
    app.dependency_overrides[get_current_user] = lambda: user
    # Override all capability guards to allow the user through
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
        app.dependency_overrides[require_capability(cap)] = lambda: user
    app.dependency_overrides[require_admin_role] = lambda: user
    app.dependency_overrides[require_compliance_or_admin_role] = lambda: user


# ---------------------------------------------------------------------------
# Partners routes
# ---------------------------------------------------------------------------


class TestPartnersRoutes:
    def _make_client(
        self,
        svc: AsyncMock | None = None,
        doc_svc: AsyncMock | None = None,
    ) -> TestClient:
        app = _app_with_router(partners)
        _override_user(app, _ADMIN)
        if svc:
            app.dependency_overrides[get_partner_service] = lambda: svc
        if doc_svc:
            app.dependency_overrides[get_partner_document_service] = lambda: doc_svc
        return TestClient(app)

    def test_get_dashboard_stats(self) -> None:
        svc = AsyncMock()
        svc.get_dashboard_stats = AsyncMock(
            return_value={
                "total": 100,
                "byProduct": {},
                "open": 10,
                "awaitingAccountManager": 5,
                "feedbackSubmitted": 8,
                "returnedForClarification": 3,
                "confirmed": 20,
                "trackerOpen": 15,
                "trackerPendingReview": 7,
                "trackerReturnedForMaker": 2,
                "trackerApproved": 30,
            }
        )
        client = self._make_client(svc=svc)
        resp = client.get("/api/v1/partners/stats")
        assert resp.status_code == 200
        assert resp.json()["total"] == 100

    def test_list_partners(self) -> None:
        svc = AsyncMock()
        svc.list_partners_paginated = AsyncMock(
            return_value={
                "items": [_SAMPLE_PARTNER_LIST_ITEM],
                "total": 1,
                "offset": 0,
                "limit": 50,
            }
        )
        client = self._make_client(svc=svc)
        resp = client.get("/api/v1/partners")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1

    def test_get_partner(self) -> None:
        svc = AsyncMock()
        svc.get_partner = AsyncMock(return_value=_SAMPLE_PARTNER)
        client = self._make_client(svc=svc)
        resp = client.get("/api/v1/partners/p-1?yearCreated=2026")
        assert resp.status_code == 200
        assert resp.json()["id"] == "p-1"

    def test_get_partner_not_found(self) -> None:
        svc = AsyncMock()
        svc.get_partner = AsyncMock(side_effect=NotFoundError("Partner not found"))
        client = self._make_client(svc=svc)
        resp = client.get("/api/v1/partners/missing?yearCreated=2026")
        assert resp.status_code == 404

    def test_get_partner_documents(self) -> None:
        doc_svc = AsyncMock()
        doc_svc.get_partner_documents = AsyncMock(return_value={"documents": []})
        client = self._make_client(doc_svc=doc_svc)
        resp = client.get("/api/v1/partners/p-1/documents")
        assert resp.status_code == 200
        assert resp.json()["documents"] == []

    def test_create_partner(self) -> None:
        svc = AsyncMock()
        svc.create_partner = AsyncMock(return_value=_SAMPLE_PARTNER)
        client = self._make_client(svc=svc)
        resp = client.post(
            "/api/v1/partners",
            json={
                "name": "New Inc",
                "product": "EasyBiz",
                "mobileNumber": "09171234567",
                "businessRegisteredName": "New Inc",
                "monthlyIncomeRange": "100k-500k",
                "businessEmailAddress": "new@test.com",
                "businessStructure": "Corporation",
                "companyIndustry": "Retail",
                "industrySubcategory": "General",
                "numberOfEmployees": "10-50",
                "businessAddressRegion": "NCR",
                "businessAddressProvince": "Metro Manila",
                "businessAddressCity": "Makati",
            },
        )
        assert resp.status_code == 201

    def test_update_partner(self) -> None:
        svc = AsyncMock()
        svc.update_partner = AsyncMock(return_value=_SAMPLE_PARTNER)
        client = self._make_client(svc=svc)
        resp = client.put("/api/v1/partners/p-1?yearCreated=2026", json={"name": "Updated"})
        assert resp.status_code == 200
        assert resp.json()["id"] == "p-1"

    def test_delete_partner(self) -> None:
        svc = AsyncMock()
        svc.delete_partner = AsyncMock(return_value=None)
        client = self._make_client(svc=svc)
        resp = client.delete("/api/v1/partners/p-1?yearCreated=2026")
        assert resp.status_code == 204


# ---------------------------------------------------------------------------
# Tracker routes
# ---------------------------------------------------------------------------


class TestTrackerRoutes:
    def _make_client(self, svc: AsyncMock | None = None) -> TestClient:
        app = _app_with_router(tracker)
        _override_user(app, _MAKER)
        if svc:
            app.dependency_overrides[get_tracker_service] = lambda: svc
        return TestClient(app)

    def test_list_tracker_tasks(self) -> None:
        svc = AsyncMock()
        svc.list_tasks = AsyncMock(return_value={"items": [], "total": 0, "offset": 0, "limit": 50})
        client = self._make_client(svc=svc)
        resp = client.get("/api/v1/partners/tracker/tasks")
        assert resp.status_code == 200
        assert resp.json()["total"] == 0

    def test_get_latest_tracker_task(self) -> None:
        svc = AsyncMock()
        svc.get_latest_task = AsyncMock(return_value={"taskId": "t-1", "status": "emailSent"})
        client = self._make_client(svc=svc)
        resp = client.get("/api/v1/partners/tracker/tasks/latest?partnerId=p-1&yearCreated=2026")
        assert resp.status_code == 200
        assert resp.json()["taskId"] == "t-1"

    def test_prepare_upload_link(self) -> None:
        svc = AsyncMock()
        svc.prepare_upload_link = AsyncMock(
            return_value={"uploadId": "u-1", "uploadLink": "https://example.com"}
        )
        client = self._make_client(svc=svc)
        resp = client.get(
            "/api/v1/partners/tracker/prepare-upload-link?partnerId=p-1&yearCreated=2026"
        )
        assert resp.status_code == 200
        assert resp.json()["uploadId"] == "u-1"

    def test_send_tracker_review(self) -> None:
        svc = AsyncMock()
        svc.submit_maker_review = AsyncMock(
            return_value={"taskId": "t-1", "status": "pendingCheckerReview"}
        )
        client = self._make_client(svc=svc)
        resp = client.post(
            "/api/v1/partners/tracker/tasks/send-review",
            json={
                "taskId": "t-1",
                "attentionSeverity": "normal",
                "documentValidationComment": "OK",
            },
        )
        assert resp.status_code == 200

    def test_submit_checker_feedback(self) -> None:
        svc = AsyncMock()
        svc.submit_checker_feedback = AsyncMock(
            return_value={"taskId": "t-1", "status": "approved"}
        )
        app = _app_with_router(tracker)
        _override_user(app, _CHECKER)
        app.dependency_overrides[get_tracker_service] = lambda: svc
        client = TestClient(app)
        resp = client.post(
            "/api/v1/partners/tracker/tasks/t-1/checker-feedback",
            json={"decision": "approve", "feedbackComment": "Looks good"},
        )
        assert resp.status_code == 200

    def test_email_webhook(self) -> None:
        svc = AsyncMock()
        svc.validate_webhook_secret = AsyncMock(return_value=None)
        svc.receive_email = AsyncMock(return_value={"taskId": "t-1", "status": "emailReceived"})
        client = self._make_client(svc=svc)
        resp = client.post(
            "/api/v1/partners/tracker/tasks/email-webhook",
            json={
                "refCode": "REF-1",
                "fromEmail": "partner@test.com",
                "toEmail": "kym@test.com",
                "subject": "Re: KYM",
                "body": "Here are my docs",
            },
            headers={"X-Webhook-Secret": "test-secret"},
        )
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Audit routes
# ---------------------------------------------------------------------------


class TestAuditRoutes:
    def _make_client(self, repo: AsyncMock | None = None) -> TestClient:
        app = _app_with_router(audit)
        _override_user(app, _ADMIN)
        if repo:
            app.dependency_overrides[get_audit_repo] = lambda: repo
        return TestClient(app)

    def test_get_filter_options(self) -> None:
        client = self._make_client()
        resp = client.get("/api/v1/audit-trail/filter-options")
        assert resp.status_code == 200
        data = resp.json()
        assert "entityTypes" in data
        assert "actions" in data
        assert len(data["actions"]) > 0

    def test_browse_audit_events(self) -> None:
        repo = AsyncMock()
        repo.browse_page = AsyncMock(return_value=([{"id": "e-1"}], None))
        client = self._make_client(repo)
        resp = client.get("/api/v1/audit-trail/browse?yearCreated=2026")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) == 1
        assert data["continuationToken"] is None

    def test_get_audit_trail(self) -> None:
        repo = AsyncMock()
        repo.get_timeline = AsyncMock(return_value=[{"id": "e-1"}])
        client = self._make_client(repo)
        resp = client.get("/api/v1/audit-trail?entityId=p-1&entityType=partner")
        assert resp.status_code == 200
        assert len(resp.json()) == 1

    def test_export_audit_trail_json(self) -> None:
        repo = AsyncMock()
        repo.get_timeline = AsyncMock(return_value=[{"id": "e-1", "action": "partner_created"}])
        client = self._make_client(repo)
        resp = client.get(
            "/api/v1/audit-trail/export?entityId=p-1&entityType=partner&export_format=json"
        )
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Partner workflow admin routes
# ---------------------------------------------------------------------------


class TestPartnerWorkflowAdminRoutes:
    def _make_client(self, svc: AsyncMock | None = None) -> TestClient:
        app = _app_with_router(partner_workflow_admin)
        _override_user(app, _ADMIN)
        if svc:
            app.dependency_overrides[get_partner_confirmation_service] = lambda: svc
        acs = AccessControlService()
        app.dependency_overrides[get_access_control_service] = lambda: acs
        return TestClient(app)

    def test_get_config(self) -> None:
        svc = AsyncMock()
        svc.get_workflow_config = AsyncMock(
            return_value={
                "complianceDistributionList": ["admin@test.com"],
                "defaultDueDays": 7,
                "nudgeIntervalDays": 3,
                "partnersPageLocked": False,
            }
        )
        client = self._make_client(svc)
        resp = client.get("/api/v1/configuration/config")
        assert resp.status_code == 200

    def test_upsert_config(self) -> None:
        svc = AsyncMock()
        svc.upsert_workflow_config = AsyncMock(
            return_value={
                "complianceDistributionList": ["admin@test.com"],
                "defaultDueDays": 14,
                "nudgeIntervalDays": 5,
                "partnersPageLocked": False,
            }
        )
        client = self._make_client(svc)
        resp = client.put(
            "/api/v1/configuration/config",
            json={
                "complianceDistributionList": ["admin@test.com"],
                "defaultDueDays": 14,
                "nudgeIntervalDays": 5,
            },
        )
        assert resp.status_code == 200

    def test_list_account_managers(self) -> None:
        svc = AsyncMock()
        svc.list_account_managers = AsyncMock(return_value=[{"id": "am-1", "name": "John"}])
        client = self._make_client(svc)
        resp = client.get("/api/v1/configuration/account-managers")
        assert resp.status_code == 200
        assert len(resp.json()) == 1

    def test_create_account_manager(self) -> None:
        svc = AsyncMock()
        svc.create_account_manager = AsyncMock(
            return_value={"id": "am-1", "name": "John", "email": "john@test.com", "team": "Ops"}
        )
        client = self._make_client(svc)
        resp = client.post(
            "/api/v1/configuration/account-managers",
            json={"name": "John", "email": "john@test.com", "team": "Ops"},
        )
        assert resp.status_code == 201

    def test_delete_account_manager(self) -> None:
        svc = AsyncMock()
        svc.delete_account_manager = AsyncMock(return_value=None)
        client = self._make_client(svc)
        resp = client.delete("/api/v1/configuration/account-managers/am-1")
        assert resp.status_code == 204

    def test_get_access_matrix(self) -> None:
        client = self._make_client()
        resp = client.get("/api/v1/configuration/access-matrix")
        assert resp.status_code == 200
        data = resp.json()
        assert "roles" in data or "payload" in data

    def test_get_my_effective_access(self) -> None:
        app = _app_with_router(partner_workflow_admin)
        _override_user(app, _ADMIN)
        acs = AccessControlService()
        app.dependency_overrides[get_access_control_service] = lambda: acs
        client = TestClient(app)
        resp = client.get("/api/v1/configuration/access/me")
        assert resp.status_code == 200
        data = resp.json()
        assert "roles" in data
        assert "capabilities" in data


# ---------------------------------------------------------------------------
# Upload checks routes
# ---------------------------------------------------------------------------


class TestUploadChecksRoutes:
    def _make_client(self, svc: AsyncMock | None = None) -> TestClient:
        app = _app_with_router(upload_checks)
        _override_user(app, _ADMIN)
        if svc:
            app.dependency_overrides[get_upload_check_service] = lambda: svc
        acs = AccessControlService()
        app.dependency_overrides[get_access_control_service] = lambda: acs
        return TestClient(app)

    def test_get_upload_check(self) -> None:
        svc = AsyncMock()
        svc.get_report = AsyncMock(
            return_value={"partnerId": "p-1", "status": "completed", "checks": []}
        )
        client = self._make_client(svc)
        resp = client.get("/api/v1/upload-checks/p-1")
        assert resp.status_code == 200
        assert resp.json()["partnerId"] == "p-1"

    def test_get_upload_check_not_found(self) -> None:
        svc = AsyncMock()
        svc.get_report = AsyncMock(
            return_value={
                "partnerId": "missing",
                "status": "not_found",
                "checks": [],
                "overallResult": "not_found",
                "checkedAt": "2026-01-01T00:00:00Z",
            }
        )
        client = self._make_client(svc)
        resp = client.get("/api/v1/upload-checks/missing")
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Partner workflow routes
# ---------------------------------------------------------------------------


class TestPartnerWorkflowRoutes:
    def _make_client(self, svc: AsyncMock | None = None) -> TestClient:
        app = _app_with_router(partner_workflow)
        _override_user(app, _ADMIN)
        if svc:
            app.dependency_overrides[get_partner_confirmation_service] = lambda: svc
        acs = AccessControlService()
        app.dependency_overrides[get_access_control_service] = lambda: acs
        return TestClient(app)

    def test_list_tasks_for_manager(self) -> None:
        svc = AsyncMock()
        svc.list_tasks_paginated = AsyncMock(
            return_value={"items": [], "total": 0, "offset": 0, "limit": 50}
        )
        client = self._make_client(svc)
        resp = client.get("/api/v1/partners/workflow/tasks")
        assert resp.status_code == 200
        assert resp.json()["total"] == 0

    def test_nominate_partners(self) -> None:
        svc = AsyncMock()
        svc.nominate_partners = AsyncMock(return_value={"taskId": "wt-1", "status": "pending"})
        client = self._make_client(svc)
        resp = client.post(
            "/api/v1/partners/workflow/nominate",
            json={
                "partners": [{"partnerId": "p-1", "yearCreated": "2026"}],
                "accountManagerId": "am-1",
            },
        )
        assert resp.status_code == 200
