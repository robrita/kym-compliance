"""Tests for PartnerConfirmationService — the largest uncovered module."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from src.exceptions import ConflictError, ForbiddenError, NotFoundError
from src.schemas.partner_workflow import (
    AccountManagerCreateRequest,
    AccountManagerUpdateRequest,
    ComplianceConfirmRequest,
    ComplianceReturnRequest,
    PartnerFeedbackItem,
    PartnerNominationRequest,
    PartnerSelection,
    PartnerWorkflowConfig,
)
from src.services.partners.confirmation_service import PartnerConfirmationService


def _make_service(
    partner_repo: AsyncMock | None = None,
    account_manager_repo: AsyncMock | None = None,
    config_repo: AsyncMock | None = None,
    audit_writer: AsyncMock | None = None,
    email_provider: AsyncMock | None = None,
    settings: MagicMock | None = None,
) -> PartnerConfirmationService:
    partner_repo = partner_repo or AsyncMock()
    account_manager_repo = account_manager_repo or AsyncMock()
    config_repo = config_repo or AsyncMock()
    audit_writer = audit_writer or AsyncMock()
    audit_writer.write_event = AsyncMock(return_value=None)
    email_provider = email_provider or AsyncMock()
    email_provider.send = AsyncMock(return_value=True)
    settings = settings or MagicMock()
    settings.app_public_url = "https://app.test.com"
    settings.scheduler_static_key = MagicMock()
    settings.scheduler_static_key.get_secret_value.return_value = "test-key"
    return PartnerConfirmationService(
        partner_repo=partner_repo,
        task_repo=None,
        account_manager_repo=account_manager_repo,
        config_repo=config_repo,
        audit_writer=audit_writer,
        email_provider=email_provider,
        settings=settings,
    )


_SAMPLE_PARTNER: dict[str, Any] = {
    "id": "p-1",
    "yearCreated": "2026",
    "name": "Test Corp",
    "product": "EasyBiz",
    "businessEmailAddress": "test@corp.com",
    "businessAddressRegion": "NCR",
    "businessAddressProvince": "Metro Manila",
    "businessAddressCity": "Makati",
    "companyIndustry": "Retail",
    "mobileNumber": "09171234567",
    "confirmationLocked": False,
    "confirmationStatus": None,
    "confirmationTaskId": None,
    "confirmationToken": None,
}

_SAMPLE_MANAGER_DOC: dict[str, Any] = {
    "id": "am-1",
    "type": "accountManager",
    "payload": {
        "name": "John Doe",
        "email": "john@test.com",
        "team": "Ops",
        "isActive": True,
    },
    "isActive": True,
    "yearCreated": "2026",
    "createdAt": "2026-01-01T00:00:00Z",
    "updatedAt": "2026-01-01T00:00:00Z",
}


class TestToAccountManagerEntry:
    def test_converts_payload(self) -> None:
        result = PartnerConfirmationService._to_account_manager_entry(_SAMPLE_MANAGER_DOC)
        assert result["id"] == "am-1"
        assert result["name"] == "John Doe"
        assert result["email"] == "john@test.com"
        assert result["team"] == "Ops"
        assert result["isActive"] is True


class TestListAccountManagers:
    async def test_list_all(self) -> None:
        repo = AsyncMock()
        repo.list_all = AsyncMock(return_value=[_SAMPLE_MANAGER_DOC])
        svc = _make_service(account_manager_repo=repo)
        result = await svc.list_account_managers(active_only=False)
        assert len(result) == 1
        assert result[0]["name"] == "John Doe"

    async def test_list_active_only(self) -> None:
        repo = AsyncMock()
        repo.list_active = AsyncMock(return_value=[_SAMPLE_MANAGER_DOC])
        svc = _make_service(account_manager_repo=repo)
        result = await svc.list_account_managers(active_only=True)
        assert len(result) == 1


class TestCreateAccountManager:
    async def test_creates_and_audits(self) -> None:
        repo = AsyncMock()
        repo.create = AsyncMock(side_effect=lambda doc: doc)
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)
        svc = _make_service(account_manager_repo=repo, audit_writer=audit)
        body = AccountManagerCreateRequest(name="Jane", email="jane@test.com", team="Ops")
        result = await svc.create_account_manager(body, actor_id="admin-1")
        assert result["name"] == "Jane"
        assert result["email"] == "jane@test.com"
        audit.write_event.assert_called_once()


class TestUpdateAccountManager:
    async def test_updates_existing(self) -> None:
        repo = AsyncMock()
        repo.get_by_id = AsyncMock(return_value=dict(_SAMPLE_MANAGER_DOC))
        repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)
        svc = _make_service(account_manager_repo=repo, audit_writer=audit)
        body = AccountManagerUpdateRequest(name="Updated Name")
        result = await svc.update_account_manager("am-1", body, actor_id="admin-1")
        assert result["name"] == "Updated Name"

    async def test_not_found(self) -> None:
        repo = AsyncMock()
        repo.get_by_id = AsyncMock(return_value=None)
        svc = _make_service(account_manager_repo=repo)
        body = AccountManagerUpdateRequest(name="X")
        with pytest.raises(NotFoundError):
            await svc.update_account_manager("missing", body, actor_id="admin-1")


class TestDeleteAccountManager:
    async def test_deletes_and_audits(self) -> None:
        repo = AsyncMock()
        repo.get_by_id = AsyncMock(return_value=_SAMPLE_MANAGER_DOC)
        repo.delete_by_id = AsyncMock(return_value=None)
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)
        svc = _make_service(account_manager_repo=repo, audit_writer=audit)
        await svc.delete_account_manager("am-1", actor_id="admin-1")
        repo.delete_by_id.assert_called_once()
        audit.write_event.assert_called_once()


class TestGetWorkflowConfig:
    async def test_returns_config_from_db(self) -> None:
        config_repo = AsyncMock()
        config_repo.get_config = AsyncMock(
            return_value={
                "payload": {
                    "complianceDistributionList": ["a@test.com"],
                    "defaultDueDays": 14,
                    "nudgeIntervalDays": 3,
                    "partnersPageLocked": False,
                }
            }
        )
        svc = _make_service(config_repo=config_repo)
        config = await svc.get_workflow_config()
        assert config.default_due_days == 14
        assert config.nudge_interval_days == 3

    async def test_returns_defaults_when_none(self) -> None:
        config_repo = AsyncMock()
        config_repo.get_config = AsyncMock(return_value=None)
        svc = _make_service(config_repo=config_repo)
        config = await svc.get_workflow_config()
        assert config.default_due_days == 7
        assert config.nudge_interval_days == 1


class TestUpsertWorkflowConfig:
    async def test_creates_new_config(self) -> None:
        config_repo = AsyncMock()
        config_repo.get_config = AsyncMock(return_value=None)
        config_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)
        svc = _make_service(config_repo=config_repo, audit_writer=audit)
        body = PartnerWorkflowConfig(
            complianceDistributionList=["admin@test.com"],
            defaultDueDays=14,
            nudgeIntervalDays=3,
        )
        result = await svc.upsert_workflow_config(body, actor_id="admin-1")
        assert result["nudgeIntervalDays"] == 3

    async def test_updates_existing_config(self) -> None:
        config_repo = AsyncMock()
        config_repo.get_config = AsyncMock(
            return_value={
                "createdAt": "2026-01-01T00:00:00Z",
                "version": 1,
            }
        )
        config_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)
        svc = _make_service(config_repo=config_repo, audit_writer=audit)
        body = PartnerWorkflowConfig(
            complianceDistributionList=["admin@test.com"],
            defaultDueDays=7,
            nudgeIntervalDays=1,
        )
        result = await svc.upsert_workflow_config(body, actor_id="admin-1")
        assert "nudgeIntervalDays" in result


class TestSetPartnersPageLock:
    async def test_sets_lock(self) -> None:
        config_repo = AsyncMock()
        config_repo.get_config = AsyncMock(return_value=None)
        config_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)
        svc = _make_service(config_repo=config_repo, audit_writer=audit)
        result = await svc.set_partners_page_lock(True, actor_id="admin-1")
        assert result["partnersPageLocked"] is True


class TestValidateSchedulerKey:
    async def test_valid_key(self) -> None:
        svc = _make_service()
        await svc.validate_scheduler_key("test-key")

    async def test_invalid_key(self) -> None:
        svc = _make_service()
        with pytest.raises(ForbiddenError):
            await svc.validate_scheduler_key("wrong-key")

    async def test_no_key(self) -> None:
        svc = _make_service()
        with pytest.raises(ForbiddenError):
            await svc.validate_scheduler_key(None)

    async def test_empty_configured_key(self) -> None:
        settings = MagicMock()
        settings.scheduler_static_key = MagicMock()
        settings.scheduler_static_key.get_secret_value.return_value = ""
        settings.app_public_url = "https://app.test.com"
        svc = _make_service(settings=settings)
        with pytest.raises(ForbiddenError):
            await svc.validate_scheduler_key("any")


class TestNominatePartners:
    async def test_nominates_successfully(self) -> None:
        partner_repo = AsyncMock()
        partner_repo.get_by_id = AsyncMock(return_value=dict(_SAMPLE_PARTNER))
        partner_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        am_repo = AsyncMock()
        am_repo.get_by_id = AsyncMock(return_value=_SAMPLE_MANAGER_DOC)
        config_repo = AsyncMock()
        config_repo.get_config = AsyncMock(return_value=None)
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)
        email = AsyncMock()
        email.send = AsyncMock(return_value=True)
        svc = _make_service(
            partner_repo=partner_repo,
            account_manager_repo=am_repo,
            config_repo=config_repo,
            audit_writer=audit,
            email_provider=email,
        )
        body = PartnerNominationRequest(
            partners=[PartnerSelection(partnerId="p-1", yearCreated="2026")],
            accountManagerId="am-1",
        )
        result = await svc.nominate_partners(body, actor_id="admin-1")
        assert result["selectedCount"] == 1
        assert len(result["taskIds"]) == 1
        assert result["accountManagerEmail"] == "john@test.com"

    async def test_rejects_locked_partner(self) -> None:
        partner = dict(_SAMPLE_PARTNER, confirmationLocked=True)
        partner_repo = AsyncMock()
        partner_repo.get_by_id = AsyncMock(return_value=partner)
        am_repo = AsyncMock()
        am_repo.get_by_id = AsyncMock(return_value=_SAMPLE_MANAGER_DOC)
        config_repo = AsyncMock()
        config_repo.get_config = AsyncMock(return_value=None)
        svc = _make_service(
            partner_repo=partner_repo,
            account_manager_repo=am_repo,
            config_repo=config_repo,
        )
        body = PartnerNominationRequest(
            partners=[PartnerSelection(partnerId="p-1", yearCreated="2026")],
            accountManagerId="am-1",
        )
        with pytest.raises(ConflictError):
            await svc.nominate_partners(body, actor_id="admin-1")


class TestGetTaskForManager:
    async def test_success(self) -> None:
        partner = dict(
            _SAMPLE_PARTNER,
            confirmationTaskId="t-1",
            confirmationToken="tok-1",
            confirmationStatus="awaitingAccountManager",
            confirmationDueAt="2026-02-01T00:00:00Z",
            confirmationManagerName="John",
            confirmationManagerEmail="john@test.com",
            confirmationFeedback=None,
            confirmationQuestionHistory=[],
        )
        partner_repo = AsyncMock()
        partner_repo.get_by_confirmation_task_id = AsyncMock(return_value=partner)
        svc = _make_service(partner_repo=partner_repo)
        result = await svc.get_task_for_manager("t-1", "tok-1")
        assert result["taskId"] == "t-1"
        assert result["status"] == "awaitingAccountManager"

    async def test_invalid_token(self) -> None:
        partner = dict(
            _SAMPLE_PARTNER,
            confirmationTaskId="t-1",
            confirmationToken="correct-token",
        )
        partner_repo = AsyncMock()
        partner_repo.get_by_confirmation_task_id = AsyncMock(return_value=partner)
        svc = _make_service(partner_repo=partner_repo)
        with pytest.raises(ForbiddenError):
            await svc.get_task_for_manager("t-1", "wrong-token")

    async def test_revoked_token(self) -> None:
        partner = dict(
            _SAMPLE_PARTNER,
            confirmationTaskId="t-1",
            confirmationToken="tok-1",
            confirmationTokenRevokedAt="2026-01-15T00:00:00Z",
        )
        partner_repo = AsyncMock()
        partner_repo.get_by_confirmation_task_id = AsyncMock(return_value=partner)
        svc = _make_service(partner_repo=partner_repo)
        with pytest.raises(ForbiddenError):
            await svc.get_task_for_manager("t-1", "tok-1")

    async def test_not_found(self) -> None:
        partner_repo = AsyncMock()
        partner_repo.get_by_confirmation_task_id = AsyncMock(return_value=None)
        svc = _make_service(partner_repo=partner_repo)
        with pytest.raises(NotFoundError):
            await svc.get_task_for_manager("missing", "tok")


class TestListTasksPaginated:
    async def test_returns_paginated(self) -> None:
        partner = dict(
            _SAMPLE_PARTNER,
            confirmationTaskId="t-1",
            confirmationToken="tok-1",
            confirmationStatus="awaitingAccountManager",
            confirmationDueAt="2026-02-01T00:00:00Z",
            confirmationManagerName="John",
            confirmationManagerEmail="john@test.com",
        )
        partner_repo = AsyncMock()
        partner_repo.count_confirmation_tasks_filtered = AsyncMock(return_value=1)
        partner_repo.list_confirmation_tasks_paginated = AsyncMock(return_value=[partner])
        svc = _make_service(partner_repo=partner_repo)
        result = await svc.list_tasks_paginated(offset=0, limit=50)
        assert result["total"] == 1
        assert len(result["items"]) == 1


class TestSubmitFeedback:
    async def test_submits_successfully(self) -> None:
        partner = dict(
            _SAMPLE_PARTNER,
            confirmationTaskId="t-1",
            confirmationToken="tok-1",
            confirmationStatus="awaitingAccountManager",
            confirmationComplianceDistributionList=["admin@test.com"],
        )
        partner_repo = AsyncMock()
        partner_repo.get_by_confirmation_task_id = AsyncMock(return_value=partner)
        partner_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)
        email = AsyncMock()
        email.send = AsyncMock(return_value=True)
        svc = _make_service(partner_repo=partner_repo, audit_writer=audit, email_provider=email)
        feedback = PartnerFeedbackItem(
            partnerId="p-1",
            pocName="New POC",
            pocEmail="newpoc@test.com",
            feedbackType="confirmed",
        )
        result = await svc.submit_feedback("t-1", "tok-1", "am-1", [feedback])
        assert result["status"] == "feedbackSubmitted"

    async def test_rejects_already_confirmed(self) -> None:
        partner = dict(
            _SAMPLE_PARTNER,
            confirmationTaskId="t-1",
            confirmationToken="tok-1",
            confirmationStatus="confirmed",
        )
        partner_repo = AsyncMock()
        partner_repo.get_by_confirmation_task_id = AsyncMock(return_value=partner)
        svc = _make_service(partner_repo=partner_repo)
        feedback = PartnerFeedbackItem(
            partnerId="p-1",
            pocName="X",
            pocEmail="x@test.com",
            feedbackType="confirmed",
        )
        with pytest.raises(ConflictError):
            await svc.submit_feedback("t-1", "tok-1", "am-1", [feedback])


class TestReturnToManager:
    async def test_returns_successfully(self) -> None:
        partner = dict(
            _SAMPLE_PARTNER,
            confirmationTaskId="t-1",
            confirmationToken="tok-1",
            confirmationStatus="feedbackSubmitted",
            confirmationManagerEmail="john@test.com",
            confirmationManagerName="John",
            confirmationNudgeIntervalDays=1,
            confirmationQuestionHistory=[],
            confirmationIterationCount=0,
        )
        partner_repo = AsyncMock()
        partner_repo.get_by_confirmation_task_id = AsyncMock(return_value=partner)
        partner_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)
        email = AsyncMock()
        email.send = AsyncMock(return_value=True)
        svc = _make_service(
            partner_repo=partner_repo,
            audit_writer=audit,
            email_provider=email,
        )
        body = ComplianceReturnRequest(
            token="tok-1",  # noqa: S106
            partnerIds=["p-1"],
            question="Please clarify POC email",
        )
        result = await svc.return_to_manager("t-1", "admin-1", body)
        assert result["status"] == "returnedForClarification"
        assert result["iterationCount"] == 1


class TestConfirmUpdates:
    async def test_confirms_successfully(self) -> None:
        partner = dict(
            _SAMPLE_PARTNER,
            confirmationTaskId="t-1",
            confirmationToken="tok-1",
            confirmationStatus="feedbackSubmitted",
            confirmationFeedback={
                "partnerId": "p-1",
                "pocName": "Jane Doe",
                "pocEmail": "jane@test.com",
                "feedbackType": "confirmed",
            },
        )
        partner_repo = AsyncMock()
        partner_repo.get_by_confirmation_task_id = AsyncMock(return_value=partner)
        partner_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)
        svc = _make_service(partner_repo=partner_repo, audit_writer=audit)
        body = ComplianceConfirmRequest(
            token="tok-1",  # noqa: S106
            partnerIds=["p-1"],
        )
        result = await svc.confirm_updates("t-1", "admin-1", body)
        assert result["status"] == "confirmed"
        assert result["confirmedCount"] == 1

    async def test_rejects_no_feedback(self) -> None:
        partner = dict(
            _SAMPLE_PARTNER,
            confirmationTaskId="t-1",
            confirmationToken="tok-1",
            confirmationStatus="returnedForClarification",
            confirmationFeedback=None,
        )
        partner_repo = AsyncMock()
        partner_repo.get_by_confirmation_task_id = AsyncMock(return_value=partner)
        svc = _make_service(partner_repo=partner_repo)
        body = ComplianceConfirmRequest(
            token="tok-1",  # noqa: S106
            partnerIds=["p-1"],
        )
        with pytest.raises(ConflictError):
            await svc.confirm_updates("t-1", "admin-1", body)


class TestRunDailyNudges:
    async def test_sends_nudges(self) -> None:
        partner = dict(
            _SAMPLE_PARTNER,
            confirmationTaskId="t-1",
            confirmationToken="tok-1",
            confirmationStatus="awaitingAccountManager",
            confirmationManagerEmail="john@test.com",
            confirmationManagerName="John",
            confirmationNudgeIntervalDays=1,
            confirmationNudgeCount=0,
        )
        partner_repo = AsyncMock()
        partner_repo.list_due_confirmation_nudges = AsyncMock(return_value=[partner])
        partner_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)
        email = AsyncMock()
        email.send = AsyncMock(return_value=True)
        svc = _make_service(partner_repo=partner_repo, audit_writer=audit, email_provider=email)
        result = await svc.run_daily_nudges("scheduler")
        assert result["processedTasks"] == 1
        assert result["sentEmails"] == 1

    async def test_skips_confirmed_tasks(self) -> None:
        partner = dict(
            _SAMPLE_PARTNER,
            confirmationStatus="confirmed",
        )
        partner_repo = AsyncMock()
        partner_repo.list_due_confirmation_nudges = AsyncMock(return_value=[partner])
        svc = _make_service(partner_repo=partner_repo)
        result = await svc.run_daily_nudges("scheduler")
        assert result["sentEmails"] == 0


class TestResendTaskEmail:
    async def test_resends_successfully(self) -> None:
        partner = dict(
            _SAMPLE_PARTNER,
            confirmationTaskId="t-1",
            confirmationToken="tok-1",
            confirmationStatus="awaitingAccountManager",
            confirmationManagerEmail="john@test.com",
            confirmationManagerName="John",
            confirmationDueAt="2026-02-01T00:00:00Z",
        )
        partner_repo = AsyncMock()
        partner_repo.get_by_confirmation_task_id = AsyncMock(return_value=partner)
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)
        email = AsyncMock()
        email.send = AsyncMock(return_value=True)
        svc = _make_service(partner_repo=partner_repo, audit_writer=audit, email_provider=email)
        result = await svc.resend_task_email("t-1", "admin-1")
        assert result["resent"] is True

    async def test_rejects_confirmed(self) -> None:
        partner = dict(
            _SAMPLE_PARTNER,
            confirmationTaskId="t-1",
            confirmationStatus="confirmed",
        )
        partner_repo = AsyncMock()
        partner_repo.get_by_confirmation_task_id = AsyncMock(return_value=partner)
        svc = _make_service(partner_repo=partner_repo)
        with pytest.raises(ConflictError):
            await svc.resend_task_email("t-1", "admin-1")


class TestBuildNominationEmailBody:
    def test_builds_body(self) -> None:
        from datetime import UTC, datetime

        result = PartnerConfirmationService._build_nomination_email_body(
            [_SAMPLE_PARTNER],
            ["https://app.test.com/partners?task=1"],
            datetime(2026, 2, 1, tzinfo=UTC),
            "John Doe",
        )
        assert result["body1"].startswith("Hi John Doe")
        assert "1 partner(s)" in result["body2"]
        assert "Test Corp" in result["body3"]
        assert "body4" in result
        assert "body5" in result


class TestSendEmailRetry:
    async def test_retry_on_failure(self) -> None:
        email = AsyncMock()
        email.send = AsyncMock(side_effect=[False, False, True])
        settings = MagicMock()
        settings.app_public_url = "https://app.test.com"
        settings.scheduler_static_key = MagicMock()
        settings.scheduler_static_key.get_secret_value.return_value = "test-key"
        svc = PartnerConfirmationService(
            partner_repo=AsyncMock(),
            task_repo=None,
            account_manager_repo=AsyncMock(),
            config_repo=AsyncMock(),
            audit_writer=AsyncMock(),
            email_provider=email,
            settings=settings,
        )
        await svc._send_email(
            recipient="test@test.com",
            subject="test",
            body1="Hi",
            template_id="test",
            tracking_id="t-1",
        )
        assert email.send.call_count == 3

    async def test_all_retries_fail(self) -> None:
        email = AsyncMock()
        email.send = AsyncMock(return_value=False)
        settings = MagicMock()
        settings.app_public_url = "https://app.test.com"
        settings.scheduler_static_key = MagicMock()
        settings.scheduler_static_key.get_secret_value.return_value = "test-key"
        svc = PartnerConfirmationService(
            partner_repo=AsyncMock(),
            task_repo=None,
            account_manager_repo=AsyncMock(),
            config_repo=AsyncMock(),
            audit_writer=AsyncMock(),
            email_provider=email,
            settings=settings,
        )
        await svc._send_email(
            recipient="test@test.com",
            subject="test",
            body1="Hi",
            template_id="test",
            tracking_id="t-1",
        )
        # 1 initial + 3 retries = 4
        assert email.send.call_count == 4
