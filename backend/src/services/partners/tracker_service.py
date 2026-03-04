"""Tracker service for in-app maker/checker partner review."""

import asyncio
import secrets
import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from src.exceptions import ConflictError, ForbiddenError, NotFoundError
from src.integrations.email.provider import EmailMessage, EmailProvider
from src.repositories.partner import PartnerRepository
from src.repositories.tracker_task import TrackerTaskRepository
from src.schemas.tracker import (
    TrackerCheckerFeedbackRequest,
    TrackerEmailWebhookRequest,
    TrackerMakerSendRequest,
    TrackerSendNoticeRequest,
)
from src.services.audit.audit_writer import AuditWriter

if TYPE_CHECKING:
    from src.config import Settings


class TrackerService:
    """Orchestrates tracker maker/checker interactions."""

    def __init__(
        self,
        partner_repo: PartnerRepository,
        task_repo: TrackerTaskRepository,
        audit_writer: AuditWriter,
        email_provider: EmailProvider,
        settings: "Settings",
    ) -> None:
        self._partner_repo = partner_repo
        self._task_repo = task_repo
        self._audit_writer = audit_writer
        self._email_provider = email_provider
        self._settings = settings

    async def get_latest_task(self, partner_id: str, year_created: str) -> dict[str, Any]:
        """Return latest tracker task for a partner."""
        task = await self._task_repo.get_latest_for_partner(partner_id, year_created)
        if task is None:
            raise NotFoundError("No tracker review found for this partner")
        return task

    async def list_tasks(
        self,
        *,
        offset: int = 0,
        limit: int = 50,
        status: str | None = None,
        maker_user_id: str | None = None,
    ) -> dict[str, Any]:
        """List tracker tasks with pagination and optional filters."""
        return await self._task_repo.list_tasks(
            offset=offset, limit=limit, status=status, maker_user_id=maker_user_id
        )

    async def submit_maker_review(
        self,
        actor_id: str,
        body: TrackerMakerSendRequest,
    ) -> dict[str, Any]:
        """Submit maker review for checker in tracker flow."""
        partner = await self._partner_repo.get_by_id(body.partner_id, body.year_created)

        pending = await self._task_repo.get_pending_for_partner(body.partner_id, body.year_created)
        if pending is not None:
            raise ConflictError("A pending tracker submission already exists for this partner")

        now_iso = datetime.now(UTC).isoformat()
        task_id = str(uuid.uuid4())
        email_ref_code = secrets.token_urlsafe(6)[:8]
        task = {
            "id": task_id,
            "taskId": task_id,
            "partnerId": body.partner_id,
            "yearCreated": body.year_created,
            "partnerName": partner.get("name", ""),
            "status": "pendingCheckerReview",
            "attentionSeverity": body.attention_severity,
            "secondaryTags": [tag.strip() for tag in body.secondary_tags if tag.strip()],
            "riskTags": [tag.strip() for tag in body.risk_tags if tag.strip()],
            "documentValidationComment": body.document_validation_comment.strip(),
            "makerUserId": actor_id,
            "checkerUserId": None,
            "checkerDecision": None,
            "severityOverride": None,
            "feedbackComment": None,
            "emailRefCode": email_ref_code,
            "createdAt": now_iso,
            "updatedAt": now_iso,
        }

        self._apply_partner_summary(
            partner,
            task_id=task_id,
            status="pendingCheckerReview",
            attention_severity=body.attention_severity,
            secondary_tags=task["secondaryTags"],
            updated_at=now_iso,
            feedback_comment=None,
            checker_decision=None,
        )

        await asyncio.gather(
            self._task_repo.create(task),
            self._partner_repo.upsert(partner),
            self._audit_writer.write_event(
                entity_id=task_id,
                entity_type="tracker_task",
                actor_id=actor_id,
                actor_type="user",
                action="tracker_review_sent",
                metadata={
                    "partnerId": body.partner_id,
                    "yearCreated": body.year_created,
                    "attentionSeverity": body.attention_severity,
                },
            ),
        )
        return task

    async def submit_checker_feedback(
        self,
        task_id: str,
        actor_id: str,
        body: TrackerCheckerFeedbackRequest,
    ) -> dict[str, Any]:
        """Submit checker response for a tracker task."""
        task = await self._task_repo.get_by_task_id(task_id)
        if task is None:
            raise NotFoundError(f"Tracker task {task_id} not found")
        if task.get("status") != "pendingCheckerReview":
            raise ConflictError("Tracker task is not pending checker review")

        maker_user_id = str(task.get("makerUserId", ""))
        if maker_user_id and maker_user_id == actor_id:
            raise ForbiddenError("Checker cannot be the same user as the maker")

        now_iso = datetime.now(UTC).isoformat()
        next_status = "reviewed" if body.decision == "resolve" else "returnedForMaker"
        effective_severity = body.severity_override or task.get("attentionSeverity", "normal")

        task["status"] = next_status
        task["checkerUserId"] = actor_id
        task["checkerDecision"] = body.decision
        task["severityOverride"] = body.severity_override
        task["feedbackComment"] = body.feedback_comment.strip()
        task["attentionSeverity"] = effective_severity
        task["updatedAt"] = now_iso

        partner = await self._partner_repo.get_by_id(
            task["partnerId"],
            task["yearCreated"],
        )
        self._apply_partner_summary(
            partner,
            task_id=task_id,
            status=next_status,
            attention_severity=effective_severity,
            secondary_tags=task.get("secondaryTags", []),
            updated_at=now_iso,
            feedback_comment=task["feedbackComment"],
            checker_decision=body.decision,
        )

        await asyncio.gather(
            self._task_repo.upsert(task),
            self._partner_repo.upsert(partner),
            self._audit_writer.write_event(
                entity_id=task_id,
                entity_type="tracker_task",
                actor_id=actor_id,
                actor_type="user",
                action="tracker_checker_feedback_submitted",
                metadata={
                    "partnerId": task["partnerId"],
                    "status": next_status,
                    "decision": body.decision,
                    "severity": effective_severity,
                },
            ),
        )
        return task

    async def send_notice(
        self,
        actor_id: str,
        body: TrackerSendNoticeRequest,
    ) -> dict[str, Any]:
        """Send email notice to a partner for a completed tracker task."""
        task = await self._task_repo.get_by_task_id(body.task_id)
        if task is None:
            raise NotFoundError(f"Tracker task {body.task_id} not found")
        if task.get("status") not in ("reviewed", "emailReceived"):
            raise ConflictError("Can only send notices for reviewed or replied tracker tasks")

        partner = await self._partner_repo.get_by_id(body.partner_id, body.year_created)

        # Build structured email parts for the Logic App template.
        # Closing/signature is omitted — the Logic App template adds it.
        poc_name = partner.get("pointOfContactName") or partner.get("name", "")
        business_name = partner.get("businessRegisteredName") or partner.get("name", "")
        email_body1 = f"Dear {poc_name},"
        email_body2 = (
            f"We are writing to inform you that your KYM (Know Your Merchant) "
            f'compliance review for "{business_name}" has been completed and '
            f"requires your attention."
        )

        detail_lines: list[str] = []
        if task.get("documentValidationComment"):
            detail_lines.extend(["Review Summary:", task["documentValidationComment"]])
        if task.get("feedbackComment"):
            detail_lines.extend(["Checker Notes:", task["feedbackComment"]])
        if task.get("secondaryTags"):
            detail_lines.append(f"Tags: {', '.join(task['secondaryTags'])}")
        if task.get("attentionSeverity"):
            detail_lines.append(f"Severity: {task['attentionSeverity']}")
        email_body3 = "\n".join(detail_lines)

        email_body4 = (
            "Please update the required documents or details at your earliest convenience."
        )

        ref_code = task.get("emailRefCode", "")
        tagged_subject = f"{body.subject} | REF-{ref_code}" if ref_code else body.subject

        message = EmailMessage(
            to=body.to_email,
            subject=tagged_subject,
            body1=email_body1,
            body2=email_body2,
            body3=email_body3,
            body4=email_body4,
            body5="",
            template_id="tracker_partner_notice",
        )
        await self._email_provider.send(message)

        now_iso = datetime.now(UTC).isoformat()
        thread_entry = {
            "direction": "sent",
            "fromEmail": actor_id,
            "toEmail": body.to_email,
            "subject": body.subject,
            "body": body.body,
            "timestamp": now_iso,
        }
        email_thread: list[dict[str, Any]] = task.get("emailThread", [])
        email_thread.append(thread_entry)

        task["emailThread"] = email_thread
        task["status"] = "emailSent"
        task["updatedAt"] = now_iso

        self._apply_partner_summary(
            partner,
            task_id=body.task_id,
            status="emailSent",
            attention_severity=task.get("attentionSeverity", "normal"),
            secondary_tags=task.get("secondaryTags", []),
            updated_at=now_iso,
            feedback_comment=task.get("feedbackComment"),
            checker_decision=task.get("checkerDecision"),
        )

        await asyncio.gather(
            self._task_repo.upsert(task),
            self._partner_repo.upsert(partner),
            self._audit_writer.write_event(
                entity_id=body.task_id,
                entity_type="tracker_task",
                actor_id=actor_id,
                actor_type="user",
                action="tracker_notice_sent",
                metadata={
                    "partnerId": body.partner_id,
                    "yearCreated": body.year_created,
                    "toEmail": body.to_email,
                },
            ),
        )
        return task

    async def validate_webhook_secret(self, provided_secret: str | None) -> None:
        """Validate the shared webhook secret from the X-Webhook-Secret header."""
        configured = self._settings.webhook_email_secret.get_secret_value()
        if not configured:
            raise ForbiddenError("Webhook email secret is not configured")
        if provided_secret != configured:
            raise ForbiddenError("Invalid webhook secret")

    async def receive_email(
        self,
        body: TrackerEmailWebhookRequest,
    ) -> dict[str, Any]:
        """Record an inbound email reply from a partner (webhook)."""
        task = await self._task_repo.get_by_email_ref_code(body.ref_code)
        if task is None:
            raise NotFoundError(f"No tracker task found for ref code {body.ref_code}")
        if task.get("status") not in ("emailSent", "emailReceived"):
            raise ConflictError("Can only receive replies for tasks with active email threads")

        now_iso = datetime.now(UTC).isoformat()
        thread_entry = {
            "direction": "received",
            "fromEmail": body.from_email,
            "toEmail": body.to_email,
            "subject": body.subject,
            "body": body.body,
            "timestamp": now_iso,
        }
        email_thread: list[dict[str, Any]] = task.get("emailThread", [])
        email_thread.append(thread_entry)

        task["emailThread"] = email_thread
        task["status"] = "emailReceived"
        task["updatedAt"] = now_iso

        task_id = task["taskId"]
        partner = await self._partner_repo.get_by_id(task["partnerId"], task["yearCreated"])
        self._apply_partner_summary(
            partner,
            task_id=task_id,
            status="emailReceived",
            attention_severity=task.get("attentionSeverity", "normal"),
            secondary_tags=task.get("secondaryTags", []),
            updated_at=now_iso,
            feedback_comment=task.get("feedbackComment"),
            checker_decision=task.get("checkerDecision"),
        )

        await asyncio.gather(
            self._task_repo.upsert(task),
            self._partner_repo.upsert(partner),
            self._audit_writer.write_event(
                entity_id=task_id,
                entity_type="tracker_task",
                actor_id="webhook",
                actor_type="system",
                action="tracker_email_received",
                metadata={
                    "partnerId": task["partnerId"],
                    "fromEmail": body.from_email,
                },
            ),
        )
        return task

    @staticmethod
    def _apply_partner_summary(
        partner: dict[str, Any],
        *,
        task_id: str,
        status: str,
        attention_severity: str,
        secondary_tags: list[str],
        updated_at: str,
        feedback_comment: str | None,
        checker_decision: str | None,
    ) -> None:
        """Update denormalized tracker summary fields on partner document."""
        partner["trackerLastTaskId"] = task_id
        partner["trackerStatus"] = status
        partner["trackerAttentionSeverity"] = attention_severity
        partner["trackerSecondaryTags"] = secondary_tags
        partner["trackerPendingChecker"] = status == "pendingCheckerReview"
        partner["trackerUpdatedAt"] = updated_at
        partner["trackerCheckerDecision"] = checker_decision
        partner["trackerFeedbackComment"] = feedback_comment
        partner["updatedAt"] = updated_at
