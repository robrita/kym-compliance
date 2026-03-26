"""Tracker service for in-app maker/checker partner review."""

import asyncio
import secrets
import string
import uuid
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

from src.exceptions import ConflictError, ForbiddenError, NotFoundError
from src.integrations.email.provider import EmailMessage, EmailProvider
from src.repositories.partner import PartnerRepository
from src.repositories.tracker_task import TrackerTaskRepository
from src.repositories.upload import UploadRepository
from src.schemas.tracker import (
    TrackerCheckerFeedbackRequest,
    TrackerEmailWebhookRequest,
    TrackerMakerDirectReviewRequest,
    TrackerMakerSendReviewRequest,
    TrackerSendNoticeRequest,
)
from src.services.audit.audit_writer import AuditWriter

if TYPE_CHECKING:
    from src.config import Settings

_UPLOAD_ID_ALPHABET = string.ascii_uppercase + string.digits
_UPLOAD_ID_LENGTH = 8


class TrackerService:
    """Orchestrates tracker maker/checker interactions."""

    def __init__(
        self,
        partner_repo: PartnerRepository,
        task_repo: TrackerTaskRepository,
        upload_repo: UploadRepository,
        audit_writer: AuditWriter,
        email_provider: EmailProvider,
        settings: "Settings",
    ) -> None:
        self._partner_repo = partner_repo
        self._task_repo = task_repo
        self._upload_repo = upload_repo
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
        body: TrackerMakerSendReviewRequest,
    ) -> dict[str, Any]:
        """Maker submits review data for checker approval on an existing or new task."""
        task = await self._task_repo.get_by_task_id(body.task_id)
        if task is None:
            raise NotFoundError(f"Tracker task {body.task_id} not found")
        if task.get("status") == "pendingCheckerReview":
            raise ConflictError("Task is already pending checker review")
        if task.get("status") == "approved":
            raise ConflictError("Task has already been approved")

        now_iso = datetime.now(UTC).isoformat()
        task["status"] = "pendingCheckerReview"
        task["attentionSeverity"] = body.attention_severity
        task["secondaryTags"] = [tag.strip() for tag in body.secondary_tags if tag.strip()]
        task["riskTags"] = [tag.strip() for tag in body.risk_tags if tag.strip()]
        task["documentValidationComment"] = body.document_validation_comment.strip()
        task["makerUserId"] = actor_id
        task["checkerUserId"] = None
        task["checkerDecision"] = None
        task["severityOverride"] = None
        task["feedbackComment"] = None
        task["updatedAt"] = now_iso

        partner = await self._partner_repo.get_by_id(task["partnerId"], task["yearCreated"])
        self._apply_partner_summary(
            partner,
            task_id=body.task_id,
            status="pendingCheckerReview",
            attention_severity=body.attention_severity,
            secondary_tags=task["secondaryTags"],
            updated_at=now_iso,
            feedback_comment=None,
            checker_decision=None,
        )

        await asyncio.gather(
            self._task_repo.upsert(task),
            self._partner_repo.upsert(partner),
            self._audit_writer.write_event(
                entity_id=body.task_id,
                entity_type="tracker_task",
                actor_id=actor_id,
                actor_type="user",
                action="tracker_review_sent",
                metadata={
                    "partnerId": task["partnerId"],
                    "yearCreated": task["yearCreated"],
                    "attentionSeverity": body.attention_severity,
                },
                entity_name=partner.get("name"),
            ),
        )
        return task

    async def create_task_and_send_notice(
        self,
        actor_id: str,
        body: TrackerSendNoticeRequest,
    ) -> dict[str, Any]:
        """Create a new tracker task and send the initial email to the partner."""
        partner = await self._partner_repo.get_by_id(body.partner_id, body.year_created)

        now_iso = datetime.now(UTC).isoformat()
        task_id = str(uuid.uuid4())
        task: dict[str, Any] = {
            "id": task_id,
            "taskId": task_id,
            "partnerId": body.partner_id,
            "yearCreated": body.year_created,
            "partnerName": partner.get("name", ""),
            "status": "emailSent",
            "attentionSeverity": "normal",
            "secondaryTags": [],
            "riskTags": [],
            "documentValidationComment": "",
            "makerUserId": actor_id,
            "checkerUserId": None,
            "checkerDecision": None,
            "severityOverride": None,
            "feedbackComment": None,
            "createdAt": now_iso,
            "updatedAt": now_iso,
        }

        # Generate upload link (reuse existing valid upload if available)
        partner_name = partner.get("businessRegisteredName") or partner.get("name", "")
        upload_doc = await self._get_or_create_upload(
            body.partner_id, partner_name, body.year_created
        )
        upload_id = upload_doc["id"]
        expires_at_str = upload_doc.get("expiresAt", "")
        base_url = self._settings.upload_app_url.rstrip("/")
        upload_link = f"{base_url}/upload/{upload_id}"

        await self._send_email_and_record(
            task=task,
            actor_id=actor_id,
            body=body,
            upload_link=upload_link,
            upload_id=upload_id,
            expires_at_str=expires_at_str,
            partner=partner,
        )

        task["uploadId"] = upload_id
        task["uploadLink"] = upload_link
        task["uploadExpiresAt"] = expires_at_str

        self._apply_partner_summary(
            partner,
            task_id=task_id,
            status="emailSent",
            attention_severity="normal",
            secondary_tags=[],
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
                action="tracker_notice_sent",
                metadata={
                    "partnerId": body.partner_id,
                    "yearCreated": body.year_created,
                    "toEmail": body.to_email,
                    "uploadId": upload_id,
                },
                entity_name=partner.get("name"),
            ),
        )
        return task

    async def submit_maker_review_direct(
        self,
        actor_id: str,
        body: TrackerMakerDirectReviewRequest,
    ) -> dict[str, Any]:
        """Create a new task and submit directly for checker review (skip email)."""
        partner = await self._partner_repo.get_by_id(body.partner_id, body.year_created)

        now_iso = datetime.now(UTC).isoformat()
        task_id = str(uuid.uuid4())
        task: dict[str, Any] = {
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
                entity_name=partner.get("name"),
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
        next_status = "approved" if body.decision == "approve" else "returnedForMaker"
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
                entity_name=partner.get("name"),
            ),
        )
        return task

    def _is_upload_valid(self, upload_doc: dict[str, Any]) -> bool:
        """Check whether an upload document is active and not yet expired."""
        if upload_doc.get("status") != "active":
            return False
        expires_at = upload_doc.get("expiresAt", "")
        if not expires_at:
            return False
        try:
            exp_dt = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
            return exp_dt > datetime.now(UTC)
        except (ValueError, TypeError):
            return False

    async def _get_or_create_upload(
        self,
        partner_id: str,
        partner_name: str,
        year_created: str,
    ) -> dict[str, Any]:
        """Return an existing valid upload for the partner, or create a new one."""
        existing = await self._upload_repo.get_active_for_partner(partner_id)
        if existing and self._is_upload_valid(existing):
            return existing
        return await self._create_upload_document(partner_id, partner_name, year_created)

    async def prepare_upload_link(
        self,
        partner_id: str,
        year_created: str,
    ) -> dict[str, Any]:
        """Return a ready-to-use upload link, reusing an existing valid one if possible."""
        # 1. Check latest tracker task for this partner
        task = await self._task_repo.get_latest_for_partner(partner_id, year_created)
        if task and task.get("uploadId"):
            upload_doc = await self._upload_repo.get_by_upload_id(task["uploadId"])
            if upload_doc and self._is_upload_valid(upload_doc):
                base_url = self._settings.upload_app_url.rstrip("/")
                return {
                    "uploadId": upload_doc["id"],
                    "uploadLink": f"{base_url}/upload/{upload_doc['id']}",
                    "uploadExpiresAt": upload_doc.get("expiresAt", ""),
                }

        # 2. Check for any active upload for this partner
        partner = await self._partner_repo.get_by_id(partner_id, year_created)
        partner_name = partner.get("businessRegisteredName") or partner.get("name", "")
        upload_doc = await self._get_or_create_upload(partner_id, partner_name, year_created)
        base_url = self._settings.upload_app_url.rstrip("/")
        return {
            "uploadId": upload_doc["id"],
            "uploadLink": f"{base_url}/upload/{upload_doc['id']}",
            "uploadExpiresAt": upload_doc.get("expiresAt", ""),
        }

    async def _create_upload_document(
        self,
        partner_id: str,
        partner_name: str,
        year_created: str,
    ) -> dict[str, Any]:
        """Create an upload aggregate document and return it."""
        now = datetime.now(UTC)
        expires_at = now + timedelta(days=self._settings.upload_expiry_days)

        for _ in range(10):
            upload_id = "".join(
                secrets.choice(_UPLOAD_ID_ALPHABET) for _ in range(_UPLOAD_ID_LENGTH)
            )
            document: dict[str, Any] = {
                "id": upload_id,
                "yearCreated": now.year,
                "partnerId": partner_id,
                "partnerName": partner_name,
                "expiresAt": expires_at.isoformat().replace("+00:00", "Z"),
                "status": "active",
                "createdAt": now.isoformat().replace("+00:00", "Z"),
                "updatedAt": now.isoformat().replace("+00:00", "Z"),
                "metadata": {
                    "source": "tracker_service.send_notice",
                    "partnerYearCreated": year_created,
                },
            }
            try:
                await self._upload_repo.create(document)
            except Exception as exc:
                if getattr(exc, "status_code", None) == 409:
                    continue
                raise
            return document

        msg = "Unable to generate a unique upload ID after 10 attempts"
        raise RuntimeError(msg)

    async def send_notice(
        self,
        actor_id: str,
        body: TrackerSendNoticeRequest,
    ) -> dict[str, Any]:
        """Maker sends follow-up email on an existing tracker task."""
        if body.task_id is None:
            raise NotFoundError("task_id is required for follow-up notices")
        task_id: str = body.task_id
        task = await self._task_repo.get_by_task_id(task_id)
        if task is None:
            raise NotFoundError(f"Tracker task {task_id} not found")
        if task.get("status") not in ("emailSent", "emailReceived", "returnedForMaker"):
            raise ConflictError(
                "Can only send notices for tasks with active email threads or returned for maker"
            )

        partner = await self._partner_repo.get_by_id(body.partner_id, body.year_created)

        # ---- Upload link: reuse existing or create new ----
        existing_upload_id = task.get("uploadId")
        if existing_upload_id:
            upload_doc = await self._upload_repo.get_by_upload_id(existing_upload_id)
            expires_at_str = upload_doc.get("expiresAt", "") if upload_doc else ""
            upload_id = existing_upload_id
        else:
            partner_name = partner.get("businessRegisteredName") or partner.get("name", "")
            upload_doc = await self._create_upload_document(
                body.partner_id,
                partner_name,
                body.year_created,
            )
            upload_id = upload_doc["id"]
            expires_at_str = upload_doc.get("expiresAt", "")

        base_url = self._settings.upload_app_url.rstrip("/")
        upload_link = f"{base_url}/upload/{upload_id}"

        await self._send_email_and_record(
            task=task,
            actor_id=actor_id,
            body=body,
            upload_link=upload_link,
            upload_id=upload_id,
            expires_at_str=expires_at_str,
            partner=partner,
        )

        now_iso = datetime.now(UTC).isoformat()
        task["status"] = "emailSent"
        task["updatedAt"] = now_iso
        task["uploadId"] = upload_id
        task["uploadLink"] = upload_link
        task["uploadExpiresAt"] = expires_at_str

        self._apply_partner_summary(
            partner,
            task_id=task_id,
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
                entity_id=task_id,
                entity_type="tracker_task",
                actor_id=actor_id,
                actor_type="user",
                action="tracker_notice_sent",
                metadata={
                    "partnerId": body.partner_id,
                    "yearCreated": body.year_created,
                    "toEmail": body.to_email,
                    "uploadId": upload_id,
                },
                entity_name=partner.get("name"),
            ),
        )
        return task

    async def _send_email_and_record(
        self,
        *,
        task: dict[str, Any],
        actor_id: str,
        body: TrackerSendNoticeRequest,
        upload_link: str,
        upload_id: str,
        expires_at_str: str,
        partner: dict[str, Any],
    ) -> None:
        """Build structured email, send via provider, and append to thread."""
        upload_expiry_display = ""
        if expires_at_str:
            try:
                exp_dt = datetime.fromisoformat(expires_at_str.replace("Z", "+00:00"))
                upload_expiry_display = exp_dt.strftime("%B %d, %Y")
            except (ValueError, TypeError):
                upload_expiry_display = expires_at_str

        poc_name = partner.get("pointOfContactName") or partner.get("name", "")
        business_name = partner.get("businessRegisteredName") or partner.get("name", "")
        email_body1 = f"Dear {poc_name},"
        email_body2 = (
            f"We are writing regarding the KYM (Know Your Merchant) "
            f'compliance review for "{business_name}". '
            f"Please review and provide the required documents."
        )

        detail_lines: list[str] = []
        if task.get("documentValidationComment"):
            detail_lines.extend(["Review Summary:", task["documentValidationComment"]])
        if task.get("feedbackComment"):
            detail_lines.extend(["Checker Notes:", task["feedbackComment"]])
        if task.get("secondaryTags"):
            detail_lines.append(f"Tags: {', '.join(task['secondaryTags'])}")
        if task.get("attentionSeverity") and task["attentionSeverity"] != "normal":
            detail_lines.append(f"Severity: {task['attentionSeverity']}")
        email_body3 = "\n".join(detail_lines)

        cta_lines = [
            "Please update the required documents or details at your earliest convenience.",
            "",
            f"Upload Link: {upload_link}",
        ]
        if upload_expiry_display:
            cta_lines.append(f"This link will expire on {upload_expiry_display}.")
        email_body4 = "\n".join(cta_lines)

        message = EmailMessage(
            to=body.to_email,
            subject=body.subject,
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
        task = await self._task_repo.get_by_upload_id(body.ref_code)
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
                entity_name=partner.get("name"),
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
