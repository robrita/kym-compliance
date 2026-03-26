"""Unit tests for service layer — partner, tracker, partner_document, email provider."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from src.exceptions import ConflictError, ForbiddenError, NotFoundError
from src.integrations.email.provider import EmailMessage, EmailProvider
from src.services.partner_document_service import PartnerDocumentService, _filter_fields
from src.services.partners.partner_service import PartnerService
from src.services.partners.tracker_service import TrackerService

# ---------------------------------------------------------------------------
# PartnerService
# ---------------------------------------------------------------------------


class TestPartnerService:
    def _make_service(
        self,
        repo: AsyncMock | None = None,
        audit: AsyncMock | None = None,
    ) -> PartnerService:
        repo = repo or AsyncMock()
        audit = audit or AsyncMock()
        return PartnerService(repo=repo, audit_writer=audit)

    async def test_create_partner(self) -> None:
        repo = AsyncMock()
        repo.create = AsyncMock(side_effect=lambda doc: doc)
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)
        svc = self._make_service(repo, audit)

        result = await svc.create_partner(
            {"name": "Test", "product": "EasyBiz"},
            actor_id="admin-1",
        )
        assert result["name"] == "Test"
        assert "id" in result
        assert "yearCreated" in result
        assert "createdAt" in result
        repo.create.assert_called_once()
        audit.write_event.assert_called_once()

    async def test_get_partner_success(self) -> None:
        repo = AsyncMock()
        repo.get_by_id = AsyncMock(return_value={"id": "p-1", "name": "Test"})
        svc = self._make_service(repo)
        result = await svc.get_partner("p-1", "2026")
        assert result["id"] == "p-1"

    async def test_get_partner_not_found(self) -> None:
        repo = AsyncMock()
        repo.get_by_id = AsyncMock(side_effect=Exception("not found"))
        svc = self._make_service(repo)
        with pytest.raises(NotFoundError):
            await svc.get_partner("missing", "2026")

    async def test_update_partner(self) -> None:
        repo = AsyncMock()
        repo.get_by_id = AsyncMock(return_value={"id": "p-1", "name": "Old", "yearCreated": "2026"})
        repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)
        svc = self._make_service(repo, audit)

        result = await svc.update_partner("p-1", "2026", {"name": "New"}, actor_id="admin-1")
        assert result["name"] == "New"
        assert "updatedAt" in result

    async def test_delete_partner(self) -> None:
        repo = AsyncMock()
        repo.get_by_id = AsyncMock(
            return_value={"id": "p-1", "name": "Test", "yearCreated": "2026"}
        )
        repo.delete = AsyncMock(return_value=None)
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)
        svc = self._make_service(repo, audit)

        await svc.delete_partner("p-1", "2026", actor_id="admin-1")
        repo.delete.assert_called_once_with("p-1", "2026")

    async def test_list_partners_search(self) -> None:
        repo = AsyncMock()
        repo.search = AsyncMock(return_value=[{"id": "p-1"}])
        svc = self._make_service(repo)
        results = await svc.list_partners(search="test")
        assert len(results) == 1
        repo.search.assert_called_once()

    async def test_list_partners_filters(self) -> None:
        repo = AsyncMock()
        repo.list_by_filters = AsyncMock(return_value=[{"id": "p-1"}])
        svc = self._make_service(repo)
        results = await svc.list_partners(product="EasyBiz")
        assert len(results) == 1

    async def test_list_partners_all(self) -> None:
        repo = AsyncMock()
        repo.list_all = AsyncMock(return_value=[{"id": "p-1"}, {"id": "p-2"}])
        svc = self._make_service(repo)
        results = await svc.list_partners()
        assert len(results) == 2

    async def test_get_dashboard_stats(self) -> None:
        repo = AsyncMock()
        repo.get_dashboard_stats = AsyncMock(return_value={"total": 100})
        svc = self._make_service(repo)
        stats = await svc.get_dashboard_stats()
        assert stats["total"] == 100

    async def test_list_partners_paginated(self) -> None:
        repo = AsyncMock()
        repo.count_filtered = AsyncMock(return_value=2)
        repo.list_paginated = AsyncMock(return_value=[{"id": "p-1"}, {"id": "p-2"}])
        svc = self._make_service(repo)
        result = await svc.list_partners_paginated(offset=0, limit=50)
        assert result["total"] == 2
        assert len(result["items"]) == 2


# ---------------------------------------------------------------------------
# TrackerService
# ---------------------------------------------------------------------------


class TestTrackerService:
    def _make_service(
        self,
        partner_repo: AsyncMock | None = None,
        task_repo: AsyncMock | None = None,
        upload_repo: AsyncMock | None = None,
        audit_writer: AsyncMock | None = None,
        email_provider: AsyncMock | None = None,
        settings: MagicMock | None = None,
    ) -> TrackerService:
        partner_repo = partner_repo or AsyncMock()
        task_repo = task_repo or AsyncMock()
        upload_repo = upload_repo or AsyncMock()
        audit_writer = audit_writer or AsyncMock()
        audit_writer.write_event = AsyncMock(return_value=None)
        email_provider = email_provider or AsyncMock()
        email_provider.send = AsyncMock(return_value=True)
        settings = settings or MagicMock()
        settings.upload_app_url = "https://upload.test.com"
        settings.upload_expiry_days = 14
        settings.email_logic_app_url = MagicMock()
        settings.email_logic_app_url.get_secret_value.return_value = ""
        settings.webhook_email_secret = MagicMock()
        settings.webhook_email_secret.get_secret_value.return_value = "test-secret"
        return TrackerService(
            partner_repo=partner_repo,
            task_repo=task_repo,
            upload_repo=upload_repo,
            audit_writer=audit_writer,
            email_provider=email_provider,
            settings=settings,
        )

    async def test_get_latest_task(self) -> None:
        task_repo = AsyncMock()
        task_repo.get_latest_for_partner = AsyncMock(
            return_value={"taskId": "t-1", "status": "emailSent"}
        )
        svc = self._make_service(task_repo=task_repo)
        result = await svc.get_latest_task("p-1", "2026")
        assert result["taskId"] == "t-1"

    async def test_list_tasks(self) -> None:
        task_repo = AsyncMock()
        task_repo.list_tasks = AsyncMock(
            return_value={"items": [{"taskId": "t-1"}], "total": 1, "offset": 0, "limit": 50}
        )
        svc = self._make_service(task_repo=task_repo)
        result = await svc.list_tasks()
        assert result["total"] == 1

    async def test_submit_maker_review_success(self) -> None:
        task_repo = AsyncMock()
        task_repo.get_by_task_id = AsyncMock(
            return_value={
                "id": "t-1",
                "taskId": "t-1",
                "partnerId": "p-1",
                "yearCreated": "2026",
                "status": "emailReceived",
            }
        )
        task_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        partner_repo = AsyncMock()
        partner_repo.get_by_id = AsyncMock(
            return_value={"id": "p-1", "yearCreated": "2026", "name": "Test"}
        )
        partner_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)

        from src.schemas.tracker import TrackerMakerSendReviewRequest

        body = TrackerMakerSendReviewRequest(
            taskId="t-1",
            attentionSeverity="normal",
            documentValidationComment="All clear",
        )
        svc = self._make_service(partner_repo=partner_repo, task_repo=task_repo, audit_writer=audit)
        result = await svc.submit_maker_review(actor_id="maker-1", body=body)
        assert result["status"] == "pendingCheckerReview"

    async def test_submit_maker_review_task_not_found(self) -> None:
        task_repo = AsyncMock()
        task_repo.get_by_task_id = AsyncMock(return_value=None)
        svc = self._make_service(task_repo=task_repo)

        from src.schemas.tracker import TrackerMakerSendReviewRequest

        body = TrackerMakerSendReviewRequest(
            taskId="missing", attentionSeverity="normal", documentValidationComment="OK"
        )
        with pytest.raises(NotFoundError):
            await svc.submit_maker_review(actor_id="maker-1", body=body)

    async def test_submit_maker_review_already_pending(self) -> None:
        task_repo = AsyncMock()
        task_repo.get_by_task_id = AsyncMock(
            return_value={"id": "t-1", "taskId": "t-1", "status": "pendingCheckerReview"}
        )
        svc = self._make_service(task_repo=task_repo)

        from src.schemas.tracker import TrackerMakerSendReviewRequest

        body = TrackerMakerSendReviewRequest(
            taskId="t-1", attentionSeverity="normal", documentValidationComment="OK"
        )
        with pytest.raises(ConflictError):
            await svc.submit_maker_review(actor_id="maker-1", body=body)

    async def test_submit_maker_review_already_approved(self) -> None:
        task_repo = AsyncMock()
        task_repo.get_by_task_id = AsyncMock(
            return_value={"id": "t-1", "taskId": "t-1", "status": "approved"}
        )
        svc = self._make_service(task_repo=task_repo)

        from src.schemas.tracker import TrackerMakerSendReviewRequest

        body = TrackerMakerSendReviewRequest(
            taskId="t-1", attentionSeverity="normal", documentValidationComment="OK"
        )
        with pytest.raises(ConflictError):
            await svc.submit_maker_review(actor_id="maker-1", body=body)

    async def test_submit_checker_feedback_approve(self) -> None:
        task_repo = AsyncMock()
        task_repo.get_by_task_id = AsyncMock(
            return_value={
                "id": "t-1",
                "taskId": "t-1",
                "partnerId": "p-1",
                "yearCreated": "2026",
                "status": "pendingCheckerReview",
                "makerUserId": "maker-1",
                "attentionSeverity": "normal",
                "secondaryTags": [],
            }
        )
        task_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        partner_repo = AsyncMock()
        partner_repo.get_by_id = AsyncMock(
            return_value={"id": "p-1", "yearCreated": "2026", "name": "Test"}
        )
        partner_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)

        from src.schemas.tracker import TrackerCheckerFeedbackRequest

        body = TrackerCheckerFeedbackRequest(decision="approve", feedbackComment="Looks good")
        svc = self._make_service(partner_repo=partner_repo, task_repo=task_repo, audit_writer=audit)
        result = await svc.submit_checker_feedback(task_id="t-1", actor_id="checker-1", body=body)
        assert result["status"] == "approved"
        assert result["checkerDecision"] == "approve"

    async def test_submit_checker_feedback_needs_correction(self) -> None:
        task_repo = AsyncMock()
        task_repo.get_by_task_id = AsyncMock(
            return_value={
                "id": "t-1",
                "taskId": "t-1",
                "partnerId": "p-1",
                "yearCreated": "2026",
                "status": "pendingCheckerReview",
                "makerUserId": "maker-1",
                "attentionSeverity": "normal",
                "secondaryTags": [],
            }
        )
        task_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        partner_repo = AsyncMock()
        partner_repo.get_by_id = AsyncMock(
            return_value={"id": "p-1", "yearCreated": "2026", "name": "Test"}
        )
        partner_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)

        from src.schemas.tracker import TrackerCheckerFeedbackRequest

        body = TrackerCheckerFeedbackRequest(
            decision="needsCorrection", feedbackComment="Fix the docs"
        )
        svc = self._make_service(partner_repo=partner_repo, task_repo=task_repo, audit_writer=audit)
        result = await svc.submit_checker_feedback(task_id="t-1", actor_id="checker-1", body=body)
        assert result["status"] == "returnedForMaker"

    async def test_submit_checker_feedback_task_not_found(self) -> None:
        task_repo = AsyncMock()
        task_repo.get_by_task_id = AsyncMock(return_value=None)
        svc = self._make_service(task_repo=task_repo)

        from src.schemas.tracker import TrackerCheckerFeedbackRequest

        body = TrackerCheckerFeedbackRequest(decision="approve", feedbackComment="OK")
        with pytest.raises(NotFoundError):
            await svc.submit_checker_feedback(task_id="missing", actor_id="checker-1", body=body)

    async def test_submit_checker_feedback_wrong_status(self) -> None:
        task_repo = AsyncMock()
        task_repo.get_by_task_id = AsyncMock(
            return_value={"id": "t-1", "status": "emailSent", "makerUserId": "maker-1"}
        )
        svc = self._make_service(task_repo=task_repo)

        from src.schemas.tracker import TrackerCheckerFeedbackRequest

        body = TrackerCheckerFeedbackRequest(decision="approve", feedbackComment="OK")
        with pytest.raises(ConflictError):
            await svc.submit_checker_feedback(task_id="t-1", actor_id="checker-1", body=body)

    async def test_submit_checker_feedback_same_as_maker(self) -> None:
        task_repo = AsyncMock()
        task_repo.get_by_task_id = AsyncMock(
            return_value={
                "id": "t-1",
                "status": "pendingCheckerReview",
                "makerUserId": "same-user",
            }
        )
        svc = self._make_service(task_repo=task_repo)

        from src.schemas.tracker import TrackerCheckerFeedbackRequest

        body = TrackerCheckerFeedbackRequest(decision="approve", feedbackComment="OK")
        with pytest.raises(ForbiddenError):
            await svc.submit_checker_feedback(task_id="t-1", actor_id="same-user", body=body)

    async def test_submit_maker_review_direct(self) -> None:
        partner_repo = AsyncMock()
        partner_repo.get_by_id = AsyncMock(
            return_value={"id": "p-1", "yearCreated": "2026", "name": "Test"}
        )
        partner_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        task_repo = AsyncMock()
        task_repo.create = AsyncMock(side_effect=lambda doc: doc)
        upload_repo = AsyncMock()
        upload_repo.get_active_for_partner = AsyncMock(return_value=None)
        upload_repo.create = AsyncMock(side_effect=lambda doc: doc)
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)

        from src.schemas.tracker import TrackerMakerDirectReviewRequest

        body = TrackerMakerDirectReviewRequest(
            partnerId="p-1",
            yearCreated="2026",
            attentionSeverity="normal",
            documentValidationComment="Direct review",
        )
        svc = self._make_service(
            partner_repo=partner_repo,
            task_repo=task_repo,
            upload_repo=upload_repo,
            audit_writer=audit,
        )
        result = await svc.submit_maker_review_direct(actor_id="maker-1", body=body)
        assert result["status"] == "pendingCheckerReview"
        assert result["partnerId"] == "p-1"

    async def test_is_upload_valid_active_not_expired(self) -> None:
        from datetime import UTC, datetime, timedelta

        svc = self._make_service()
        future = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
        assert svc._is_upload_valid({"status": "active", "expiresAt": future}) is True

    async def test_is_upload_valid_expired(self) -> None:
        from datetime import UTC, datetime, timedelta

        svc = self._make_service()
        past = (datetime.now(UTC) - timedelta(hours=1)).isoformat()
        assert svc._is_upload_valid({"status": "active", "expiresAt": past}) is False

    async def test_is_upload_valid_inactive(self) -> None:
        svc = self._make_service()
        assert svc._is_upload_valid({"status": "expired", "expiresAt": "2099-01-01"}) is False

    async def test_is_upload_valid_no_expiry(self) -> None:
        svc = self._make_service()
        assert svc._is_upload_valid({"status": "active", "expiresAt": ""}) is False

    async def test_prepare_upload_link_from_task(self) -> None:
        from datetime import UTC, datetime, timedelta

        future = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
        task_repo = AsyncMock()
        task_repo.get_latest_for_partner = AsyncMock(
            return_value={"taskId": "t-1", "uploadId": "u-1"}
        )
        upload_repo = AsyncMock()
        upload_repo.get_by_upload_id = AsyncMock(
            return_value={"id": "u-1", "status": "active", "expiresAt": future}
        )
        partner_repo = AsyncMock()
        svc = self._make_service(
            partner_repo=partner_repo, task_repo=task_repo, upload_repo=upload_repo
        )
        result = await svc.prepare_upload_link("p-1", "2026")
        assert result["uploadId"] == "u-1"
        assert "uploadLink" in result

    async def test_validate_webhook_secret_success(self) -> None:
        svc = self._make_service()
        await svc.validate_webhook_secret("test-secret")

    async def test_validate_webhook_secret_failure(self) -> None:
        svc = self._make_service()
        with pytest.raises(ForbiddenError):
            await svc.validate_webhook_secret("wrong-secret")

    async def test_validate_webhook_secret_none(self) -> None:
        svc = self._make_service()
        with pytest.raises(ForbiddenError):
            await svc.validate_webhook_secret(None)

    async def test_validate_webhook_secret_empty_configured(self) -> None:
        settings = MagicMock()
        settings.webhook_email_secret = MagicMock()
        settings.webhook_email_secret.get_secret_value.return_value = ""
        settings.upload_app_url = "https://upload.test.com"
        settings.upload_expiry_days = 14
        svc = TrackerService(
            partner_repo=AsyncMock(),
            task_repo=AsyncMock(),
            upload_repo=AsyncMock(),
            audit_writer=AsyncMock(),
            email_provider=AsyncMock(),
            settings=settings,
        )
        with pytest.raises(ForbiddenError, match="not configured"):
            await svc.validate_webhook_secret("any-value")

    async def test_create_task_and_send_notice(self) -> None:
        from datetime import UTC, datetime, timedelta

        future = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
        partner_repo = AsyncMock()
        partner_repo.get_by_id = AsyncMock(
            return_value={
                "id": "p-1",
                "yearCreated": "2026",
                "name": "Test Corp",
                "businessRegisteredName": "Test Corp Inc",
                "pointOfContactName": "John",
            }
        )
        partner_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        task_repo = AsyncMock()
        task_repo.create = AsyncMock(side_effect=lambda doc: doc)
        upload_repo = AsyncMock()
        upload_repo.get_active_for_partner = AsyncMock(
            return_value={"id": "u-1", "status": "active", "expiresAt": future}
        )
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)
        email = AsyncMock()
        email.send = AsyncMock(return_value=True)

        from src.schemas.tracker import TrackerSendNoticeRequest

        body = TrackerSendNoticeRequest(
            partnerId="p-1",
            yearCreated="2026",
            toEmail="partner@test.com",
            subject="KYM Notice",
            body="Please comply",
        )
        svc = self._make_service(
            partner_repo=partner_repo,
            task_repo=task_repo,
            upload_repo=upload_repo,
            audit_writer=audit,
            email_provider=email,
        )
        result = await svc.create_task_and_send_notice(actor_id="maker-1", body=body)
        assert result["status"] == "emailSent"
        assert result["partnerId"] == "p-1"
        assert "uploadId" in result
        assert "uploadLink" in result
        email.send.assert_called_once()
        task_repo.create.assert_called_once()

    async def test_send_notice_follow_up(self) -> None:
        from datetime import UTC, datetime, timedelta

        future = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
        task_repo = AsyncMock()
        task_repo.get_by_task_id = AsyncMock(
            return_value={
                "id": "t-1",
                "taskId": "t-1",
                "partnerId": "p-1",
                "yearCreated": "2026",
                "status": "emailSent",
                "uploadId": "u-existing",
                "attentionSeverity": "normal",
                "secondaryTags": [],
                "documentValidationComment": "",
                "feedbackComment": None,
                "checkerDecision": None,
            }
        )
        task_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        partner_repo = AsyncMock()
        partner_repo.get_by_id = AsyncMock(
            return_value={
                "id": "p-1",
                "yearCreated": "2026",
                "name": "Test Corp",
                "pointOfContactName": "Jane",
                "businessRegisteredName": "Test Corp Inc",
            }
        )
        partner_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        upload_repo = AsyncMock()
        upload_repo.get_by_upload_id = AsyncMock(
            return_value={"id": "u-existing", "expiresAt": future}
        )
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)
        email = AsyncMock()
        email.send = AsyncMock(return_value=True)

        from src.schemas.tracker import TrackerSendNoticeRequest

        body = TrackerSendNoticeRequest(
            taskId="t-1",
            partnerId="p-1",
            yearCreated="2026",
            toEmail="partner@test.com",
            subject="Follow-up",
            body="Please comply again",
        )
        svc = self._make_service(
            partner_repo=partner_repo,
            task_repo=task_repo,
            upload_repo=upload_repo,
            audit_writer=audit,
            email_provider=email,
        )
        result = await svc.send_notice(actor_id="maker-1", body=body)
        assert result["status"] == "emailSent"
        assert result["uploadId"] == "u-existing"
        email.send.assert_called_once()

    async def test_send_notice_no_task_id(self) -> None:
        from src.schemas.tracker import TrackerSendNoticeRequest

        body = TrackerSendNoticeRequest(
            partnerId="p-1",
            yearCreated="2026",
            toEmail="p@t.com",
            subject="S",
            body="B",
        )
        svc = self._make_service()
        with pytest.raises(NotFoundError, match="task_id is required"):
            await svc.send_notice(actor_id="maker-1", body=body)

    async def test_send_notice_task_not_found(self) -> None:
        task_repo = AsyncMock()
        task_repo.get_by_task_id = AsyncMock(return_value=None)

        from src.schemas.tracker import TrackerSendNoticeRequest

        body = TrackerSendNoticeRequest(
            taskId="missing",
            partnerId="p-1",
            yearCreated="2026",
            toEmail="p@t.com",
            subject="S",
            body="B",
        )
        svc = self._make_service(task_repo=task_repo)
        with pytest.raises(NotFoundError):
            await svc.send_notice(actor_id="maker-1", body=body)

    async def test_send_notice_wrong_status(self) -> None:
        task_repo = AsyncMock()
        task_repo.get_by_task_id = AsyncMock(
            return_value={"id": "t-1", "taskId": "t-1", "status": "approved"}
        )

        from src.schemas.tracker import TrackerSendNoticeRequest

        body = TrackerSendNoticeRequest(
            taskId="t-1",
            partnerId="p-1",
            yearCreated="2026",
            toEmail="p@t.com",
            subject="S",
            body="B",
        )
        svc = self._make_service(task_repo=task_repo)
        with pytest.raises(ConflictError):
            await svc.send_notice(actor_id="maker-1", body=body)

    async def test_receive_email(self) -> None:
        task_repo = AsyncMock()
        task_repo.get_by_upload_id = AsyncMock(
            return_value={
                "id": "t-1",
                "taskId": "t-1",
                "partnerId": "p-1",
                "yearCreated": "2026",
                "status": "emailSent",
                "emailThread": [],
                "attentionSeverity": "normal",
                "secondaryTags": [],
                "feedbackComment": None,
                "checkerDecision": None,
            }
        )
        task_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        partner_repo = AsyncMock()
        partner_repo.get_by_id = AsyncMock(
            return_value={"id": "p-1", "yearCreated": "2026", "name": "Test"}
        )
        partner_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)

        from src.schemas.tracker import TrackerEmailWebhookRequest

        body = TrackerEmailWebhookRequest(
            refCode="ref-abc",
            fromEmail="partner@test.com",
            toEmail="compliance@gcash.com",
            subject="Re: KYM",
            body="Here are my docs",
        )
        svc = self._make_service(partner_repo=partner_repo, task_repo=task_repo, audit_writer=audit)
        result = await svc.receive_email(body=body)
        assert result["status"] == "emailReceived"
        assert len(result["emailThread"]) == 1
        assert result["emailThread"][0]["direction"] == "received"

    async def test_receive_email_not_found(self) -> None:
        task_repo = AsyncMock()
        task_repo.get_by_upload_id = AsyncMock(return_value=None)

        from src.schemas.tracker import TrackerEmailWebhookRequest

        body = TrackerEmailWebhookRequest(
            refCode="bad-ref",
            fromEmail="p@t.com",
            toEmail="c@g.com",
            subject="S",
            body="B",
        )
        svc = self._make_service(task_repo=task_repo)
        with pytest.raises(NotFoundError):
            await svc.receive_email(body=body)

    async def test_receive_email_wrong_status(self) -> None:
        task_repo = AsyncMock()
        task_repo.get_by_upload_id = AsyncMock(
            return_value={"id": "t-1", "taskId": "t-1", "status": "approved"}
        )

        from src.schemas.tracker import TrackerEmailWebhookRequest

        body = TrackerEmailWebhookRequest(
            refCode="ref-abc",
            fromEmail="p@t.com",
            toEmail="c@g.com",
            subject="S",
            body="B",
        )
        svc = self._make_service(task_repo=task_repo)
        with pytest.raises(ConflictError):
            await svc.receive_email(body=body)

    async def test_is_upload_valid_bad_date(self) -> None:
        svc = self._make_service()
        assert svc._is_upload_valid({"status": "active", "expiresAt": "not-a-date"}) is False

    async def test_send_notice_creates_upload_when_no_existing(self) -> None:
        task_repo = AsyncMock()
        task_repo.get_by_task_id = AsyncMock(
            return_value={
                "id": "t-1",
                "taskId": "t-1",
                "partnerId": "p-1",
                "yearCreated": "2026",
                "status": "emailSent",
                "attentionSeverity": "normal",
                "secondaryTags": [],
                "feedbackComment": None,
                "checkerDecision": None,
            }
        )
        task_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        partner_repo = AsyncMock()
        partner_repo.get_by_id = AsyncMock(
            return_value={
                "id": "p-1",
                "yearCreated": "2026",
                "name": "Corp",
                "businessRegisteredName": "Corp LLC",
                "pointOfContactName": "Alex",
            }
        )
        partner_repo.upsert = AsyncMock(side_effect=lambda doc: doc)
        upload_repo = AsyncMock()
        # No existing upload for this task
        upload_repo.get_by_upload_id = AsyncMock(return_value=None)
        upload_repo.get_active_for_partner = AsyncMock(return_value=None)
        upload_repo.create = AsyncMock(side_effect=lambda doc: doc)
        audit = AsyncMock()
        audit.write_event = AsyncMock(return_value=None)
        email = AsyncMock()
        email.send = AsyncMock(return_value=True)

        from src.schemas.tracker import TrackerSendNoticeRequest

        body = TrackerSendNoticeRequest(
            taskId="t-1",
            partnerId="p-1",
            yearCreated="2026",
            toEmail="partner@test.com",
            subject="Notice",
            body="Comply",
        )
        svc = self._make_service(
            partner_repo=partner_repo,
            task_repo=task_repo,
            upload_repo=upload_repo,
            audit_writer=audit,
            email_provider=email,
        )
        result = await svc.send_notice(actor_id="maker-1", body=body)
        assert result["status"] == "emailSent"
        upload_repo.create.assert_called_once()

    async def test_prepare_upload_link_creates_new(self) -> None:
        task_repo = AsyncMock()
        task_repo.get_latest_for_partner = AsyncMock(return_value=None)
        partner_repo = AsyncMock()
        partner_repo.get_by_id = AsyncMock(
            return_value={
                "id": "p-1",
                "yearCreated": "2026",
                "name": "Corp",
                "businessRegisteredName": "Corp LLC",
            }
        )
        upload_repo = AsyncMock()
        upload_repo.get_active_for_partner = AsyncMock(return_value=None)
        upload_repo.create = AsyncMock(side_effect=lambda doc: doc)
        svc = self._make_service(
            partner_repo=partner_repo,
            task_repo=task_repo,
            upload_repo=upload_repo,
        )
        result = await svc.prepare_upload_link("p-1", "2026")
        assert "uploadId" in result
        assert "uploadLink" in result
        upload_repo.create.assert_called_once()

    async def test_apply_partner_summary(self) -> None:
        partner: dict[str, Any] = {"id": "p-1"}
        TrackerService._apply_partner_summary(
            partner,
            task_id="t-1",
            status="pendingCheckerReview",
            attention_severity="high",
            secondary_tags=["tag1"],
            updated_at="2026-01-01T00:00:00Z",
            feedback_comment="Fix it",
            checker_decision="needsCorrection",
        )
        assert partner["trackerLastTaskId"] == "t-1"
        assert partner["trackerStatus"] == "pendingCheckerReview"
        assert partner["trackerAttentionSeverity"] == "high"
        assert partner["trackerPendingChecker"] is True
        assert partner["trackerCheckerDecision"] == "needsCorrection"


# ---------------------------------------------------------------------------
# PartnerDocumentService
# ---------------------------------------------------------------------------


class TestPartnerDocumentService:
    async def test_get_partner_documents(self) -> None:
        content_repo = AsyncMock()
        content_repo.get_completed_for_partner = AsyncMock(
            return_value=[
                {
                    "fileMetadataId": "fm-1",
                    "originalFileName": "DTI.pdf",
                    "contentType": "application/pdf",
                    "blobName": "partners/p-1/DTI.pdf",
                    "status": "completed",
                    "fields": {"BusinessName": {"value": "Test", "type": "string"}},
                    "markdown": "# DTI",
                    "pageCount": 1,
                    "extractedAt": "2026-01-01T00:00:00Z",
                }
            ]
        )
        blob_storage = AsyncMock()
        blob_storage.generate_sas_urls_batch = AsyncMock(
            return_value={"partners/p-1/DTI.pdf": "https://blob.test/DTI.pdf?sas=token"}
        )
        svc = PartnerDocumentService(content_repo=content_repo, blob_storage=blob_storage)
        result = await svc.get_partner_documents("p-1")
        assert len(result["documents"]) == 1
        assert result["documents"][0]["blobUrl"] is not None

    async def test_get_partner_documents_no_blobs(self) -> None:
        content_repo = AsyncMock()
        content_repo.get_completed_for_partner = AsyncMock(
            return_value=[
                {
                    "fileMetadataId": "fm-1",
                    "originalFileName": "DTI.pdf",
                    "contentType": "application/pdf",
                    "status": "completed",
                    "fields": {},
                }
            ]
        )
        blob_storage = AsyncMock()
        svc = PartnerDocumentService(content_repo=content_repo, blob_storage=blob_storage)
        result = await svc.get_partner_documents("p-1")
        assert result["documents"][0]["blobUrl"] is None

    async def test_get_partner_documents_empty(self) -> None:
        content_repo = AsyncMock()
        content_repo.get_completed_for_partner = AsyncMock(return_value=[])
        blob_storage = AsyncMock()
        svc = PartnerDocumentService(content_repo=content_repo, blob_storage=blob_storage)
        result = await svc.get_partner_documents("p-1")
        assert len(result["documents"]) == 0


class TestFilterFields:
    def test_filters_none_values(self) -> None:
        result = _filter_fields(
            {
                "a": {"value": None, "type": "string"},
                "b": {"value": "ok", "type": "string"},
            }
        )
        assert "a" not in result
        assert "b" in result

    def test_filters_empty_string(self) -> None:
        result = _filter_fields({"a": {"value": "", "type": "string"}})
        assert "a" not in result

    def test_filters_empty_list(self) -> None:
        result = _filter_fields({"a": {"value": [], "type": "array"}})
        assert "a" not in result

    def test_keeps_valid_values(self) -> None:
        result = _filter_fields({"a": {"value": "test", "type": "string"}})
        assert "a" in result

    def test_filters_non_dict(self) -> None:
        result = _filter_fields({"a": "not a dict"})
        assert "a" not in result


# ---------------------------------------------------------------------------
# EmailProvider
# ---------------------------------------------------------------------------


class TestEmailProvider:
    async def test_dev_stub_returns_true(self) -> None:
        provider = EmailProvider(settings=None)
        msg = EmailMessage(
            to="test@example.com",
            subject="Test",
            body1="Hi",
            body2="Summary",
            body3="Details",
            body4="CTA",
            body5="",
            template_id="test",
        )
        result = provider._send_dev_stub(msg)
        assert result is True

    async def test_dev_stub_sets_default_closing(self) -> None:
        provider = EmailProvider(settings=None)
        msg = EmailMessage(
            to="test@example.com",
            subject="Test",
            body1="Hi",
            body2="",
            body3="",
            body4="",
            body5="",
            template_id="test",
        )
        provider._send_dev_stub(msg)
        assert "Regards" in msg.body5

    async def test_send_dispatches_to_dev_stub_when_no_url(self) -> None:
        provider = EmailProvider(settings=None)
        msg = EmailMessage(
            to="test@example.com",
            subject="Test",
            body1="Hi",
            body2="",
            body3="",
            body4="",
            body5="Closing",
            template_id="test",
        )
        result = await provider.send(msg)
        assert result is True
