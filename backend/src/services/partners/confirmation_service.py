"""Partner POC confirmation workflow service."""

import asyncio
import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlencode

from src.config import Settings
from src.exceptions import ConflictError, ForbiddenError, NotFoundError
from src.integrations.email.provider import EmailMessage, EmailProvider
from src.repositories.account_manager import AccountManagerRepository
from src.repositories.partner import PartnerRepository
from src.repositories.workflow_config import WorkflowConfigRepository
from src.schemas.partner_workflow import (
    AccountManagerCreateRequest,
    AccountManagerUpdateRequest,
    ComplianceConfirmRequest,
    ComplianceReturnRequest,
    PartnerFeedbackItem,
    PartnerNominationRequest,
    PartnerWorkflowConfig,
)
from src.services.audit.audit_writer import AuditWriter

logger = logging.getLogger(__name__)

_MAX_EMAIL_RETRIES = 3


class PartnerConfirmationService:
    """Handle partner nomination and account manager feedback workflow."""

    def __init__(
        self,
        partner_repo: PartnerRepository,
        task_repo: Any | None,
        account_manager_repo: AccountManagerRepository,
        config_repo: WorkflowConfigRepository,
        audit_writer: AuditWriter,
        email_provider: EmailProvider,
        settings: Settings,
    ) -> None:
        self._partner_repo = partner_repo
        self._account_manager_repo = account_manager_repo
        self._config_repo = config_repo
        self._audit_writer = audit_writer
        self._email_provider = email_provider
        self._settings = settings

    @staticmethod
    def _current_year() -> str:
        """Return current local/server year as partition value."""
        return str(datetime.now().year)

    @staticmethod
    def _to_account_manager_entry(doc: dict[str, Any]) -> dict[str, Any]:
        """Project generic configuration doc to account manager API shape."""
        payload = doc.get("payload", {})
        return {
            "id": doc["id"],
            "name": payload.get("name", ""),
            "email": payload.get("email", ""),
            "team": payload.get("team", ""),
            "isActive": bool(payload.get("isActive", doc.get("isActive", False))),
            "createdAt": doc["createdAt"],
            "updatedAt": doc["updatedAt"],
        }

    async def nominate_partners(
        self, body: PartnerNominationRequest, actor_id: str, *, base_url: str | None = None
    ) -> dict[str, Any]:
        """Create partner-level nomination tasks and lock selected partners immediately."""
        workflow_config = await self.get_workflow_config()

        manager_name, manager_email, manager_id, source = await self._resolve_manager(body)
        now = datetime.now(UTC)
        due_at = now + timedelta(days=workflow_config.default_due_days)
        nudge_interval_days = workflow_config.nudge_interval_days

        partners: list[dict[str, Any]] = []
        task_ids: list[str] = []
        task_links: list[str] = []
        for selection in body.partners:
            partner = await self._partner_repo.get_by_id(
                selection.partner_id,
                selection.year_created,
            )
            if partner.get("confirmationLocked", False):
                raise ConflictError(
                    f"Partner {selection.partner_id} is already in account manager confirmation"
                )
            task_id = str(uuid.uuid4())
            token = str(uuid.uuid4())
            if not partner.get("pointOfContactName"):
                partner["pointOfContactName"] = partner.get("name", "")
            if not partner.get("pointOfContactEmail"):
                partner["pointOfContactEmail"] = partner.get("businessEmailAddress", "")
            partner["confirmationLocked"] = True
            partner["confirmationStatus"] = "awaitingAccountManager"
            partner["confirmationTaskId"] = task_id
            partner["confirmationToken"] = token
            partner["confirmationTokenRevokedAt"] = None
            partner["confirmationDueAt"] = due_at.isoformat()
            partner["confirmationNudgeIntervalDays"] = nudge_interval_days
            partner["confirmationNextNudgeAt"] = (
                now + timedelta(days=nudge_interval_days)
            ).isoformat()
            partner["confirmationNudgeCount"] = 0
            partner["confirmationLastNudgedAt"] = None
            partner["confirmationIterationCount"] = 0
            partner["confirmationManagerId"] = manager_id
            partner["confirmationManagerName"] = manager_name
            partner["confirmationManagerEmail"] = manager_email
            partner["confirmationManagerSource"] = source
            partner["confirmationFeedback"] = None
            partner["confirmationQuestionHistory"] = []
            partner["confirmationComplianceDistributionList"] = [
                str(email) for email in workflow_config.compliance_distribution_list
            ]
            partner["updatedAt"] = now.isoformat()
            partners.append(partner)
            task_ids.append(task_id)
            task_links.append(
                self._build_task_link(
                    task_id,
                    token,
                    partner_id=partner["id"],
                    year_created=partner["yearCreated"],
                    base_url=base_url,
                )
            )

        # Build a single consolidated email with details for all nominated partners
        email_parts = self._build_nomination_email_body(partners, task_links, due_at, manager_name)

        await asyncio.gather(
            *[self._partner_repo.upsert(p) for p in partners],
            self._send_email(
                recipient=manager_email,
                subject=f"Partner POC confirmation \u2013 {len(partners)} partner(s) assigned",
                body1=email_parts["body1"],
                body2=email_parts["body2"],
                body3=email_parts["body3"],
                body4=email_parts["body4"],
                body5=email_parts["body5"],
                template_id="partner-poc-nomination",
                tracking_id=task_ids[0],
            ),
            self._audit_writer.write_event(
                entity_id="batch-partner-nomination",
                entity_type="partner",
                actor_id=actor_id,
                actor_type="user",
                action="partner_nomination_sent",
                metadata={
                    "partnerIds": [p["id"] for p in partners],
                    "dueAt": due_at.isoformat(),
                    "accountManagerEmail": manager_email,
                    "taskIds": task_ids,
                },
            ),
        )

        return {
            "selectedCount": len(partners),
            "dueAt": due_at.isoformat(),
            "accountManagerEmail": manager_email,
            "taskIds": task_ids,
        }

    async def get_task_for_manager(self, task_id: str, token: str) -> dict[str, Any]:
        """Return partner-level task details after token validation."""
        partner = await self._get_task_partner(task_id)
        self._validate_partner_token(partner, token)
        return self._to_task_payload(partner)

    async def get_task_for_admin(self, task_id: str) -> dict[str, Any]:
        """Return partner-level task details for admin/compliance without token."""
        partner = await self._get_task_partner(task_id)
        return self._to_task_payload(partner)

    async def list_tasks_for_manager(self, email: str) -> list[dict[str, Any]]:
        """List all confirmation tasks assigned to a given account manager email."""
        tasks = await self._partner_repo.list_confirmation_tasks_paginated(
            offset=0,
            limit=500,
            email=email,
        )
        return [self._to_task_summary(item) for item in tasks]

    async def list_tasks_paginated(
        self,
        offset: int = 0,
        limit: int = 50,
        status: str | None = None,
        email: str | None = None,
        account_manager_name: str | None = None,
    ) -> dict[str, Any]:
        """Return a paginated slice of tasks with total count."""
        total, items = await asyncio.gather(
            self._partner_repo.count_confirmation_tasks_filtered(
                status,
                email,
                account_manager_name,
            ),
            self._partner_repo.list_confirmation_tasks_paginated(
                offset,
                limit,
                status,
                email,
                account_manager_name,
            ),
        )
        return {
            "items": [self._to_task_summary(item) for item in items],
            "total": total,
            "offset": offset,
            "limit": limit,
        }

    async def submit_feedback(
        self,
        task_id: str,
        token: str,
        actor_id: str,
        feedback_items: list[PartnerFeedbackItem],
    ) -> dict[str, Any]:
        """Submit granular account manager feedback."""
        partner = await self._get_task_partner(task_id)
        self._validate_partner_token(partner, token)
        if partner.get("confirmationStatus") == "confirmed":
            raise ConflictError("Task is already confirmed")
        if partner.get("confirmationStatus") == "feedbackSubmitted":
            raise ConflictError("Feedback already submitted — awaiting compliance officer review")

        now = datetime.now(UTC)
        feedback = next(
            (item for item in feedback_items if item.partner_id == partner["id"]),
            feedback_items[0],
        )
        partner["confirmationFeedback"] = {
            "partnerId": feedback.partner_id,
            "pocName": feedback.poc_name,
            "pocEmail": str(feedback.poc_email),
            "feedbackType": feedback.feedback_type,
            "comment": feedback.comment,
            "submittedAt": now.isoformat(),
            "submittedBy": actor_id,
        }
        partner["confirmationStatus"] = "feedbackSubmitted"
        partner["updatedAt"] = now.isoformat()
        compliance_list = partner.get("confirmationComplianceDistributionList", [])
        feedback_link = self._build_task_link(
            task_id,
            token,
            partner_id=partner["id"],
            year_created=partner["yearCreated"],
        )
        await asyncio.gather(
            self._partner_repo.upsert(partner),
            *[
                self._send_email(
                    recipient=recipient,
                    subject="Account manager feedback submitted",
                    body1="Hi,",
                    body2=(f"Account manager has submitted feedback for task {task_id}."),
                    body4=f"Open task: {feedback_link}",
                    template_id="partner-poc-feedback-submitted",
                    tracking_id=task_id,
                )
                for recipient in compliance_list
            ],
            self._audit_writer.write_event(
                entity_id=task_id,
                entity_type="partner",
                actor_id=actor_id,
                actor_type="user",
                action="partner_feedback_submitted",
                metadata={"count": len(feedback_items)},
                entity_name=partner.get("name"),
            ),
        )

        return {
            "taskId": task_id,
            "status": partner["confirmationStatus"],
            "feedbackCount": 1,
        }

    async def return_to_manager(
        self,
        task_id: str,
        actor_id: str,
        body: ComplianceReturnRequest,
        *,
        base_url: str | None = None,
    ) -> dict[str, Any]:
        """Return selected partners back to AM for clarification."""
        partner = await self._get_task_partner(task_id)
        self._validate_partner_token(partner, body.token)
        if partner.get("confirmationStatus") == "awaitingAccountManager":
            raise ConflictError("Awaiting account manager tasks are read-only for compliance")
        if partner.get("confirmationStatus") == "confirmed":
            raise ConflictError("Task is already confirmed")

        now = datetime.now(UTC)
        partner["confirmationStatus"] = "returnedForClarification"
        partner["updatedAt"] = now.isoformat()
        iteration = int(partner.get("confirmationIterationCount", 0))
        partner["confirmationIterationCount"] = iteration + 1
        nudge_days = int(partner.get("confirmationNudgeIntervalDays", 1))
        partner["confirmationNextNudgeAt"] = (now + timedelta(days=nudge_days)).isoformat()
        question_history = partner.get("confirmationQuestionHistory", [])
        question_history.append(
            {
                "question": body.question,
                "partnerIds": [partner["id"]],
                "askedAt": now.isoformat(),
                "askedBy": actor_id,
            }
        )
        partner["confirmationQuestionHistory"] = question_history

        return_link = self._build_task_link(
            task_id,
            body.token,
            partner_id=partner["id"],
            year_created=partner["yearCreated"],
            base_url=base_url,
        )
        await asyncio.gather(
            self._partner_repo.upsert(partner),
            self._send_email(
                recipient=partner["confirmationManagerEmail"],
                subject="Partner POC clarification requested",
                body1=f"Hi {partner.get('confirmationManagerName', '')},",
                body2=(f"Compliance has returned task {task_id} with questions."),
                body3=f"Question: {body.question}",
                body4=f"Open task: {return_link}",
                template_id="partner-poc-returned",
                tracking_id=task_id,
            ),
            self._audit_writer.write_event(
                entity_id=task_id,
                entity_type="partner",
                actor_id=actor_id,
                actor_type="user",
                action="partner_feedback_returned",
                metadata={"partnerIds": [partner["id"]], "question": body.question},
                entity_name=partner.get("name"),
            ),
        )

        return {
            "taskId": task_id,
            "status": partner["confirmationStatus"],
            "iterationCount": partner["confirmationIterationCount"],
        }

    async def confirm_updates(
        self,
        task_id: str,
        actor_id: str,
        body: ComplianceConfirmRequest,
    ) -> dict[str, Any]:
        """Apply confirmed POC updates and unlock resolved partner."""
        partner = await self._get_task_partner(task_id)
        self._validate_partner_token(partner, body.token)
        if partner.get("confirmationStatus") in {"awaitingAccountManager", "confirmed"}:
            raise ConflictError("Task is not actionable for confirmation")

        feedback = partner.get("confirmationFeedback")
        if feedback is None:
            raise ConflictError(f"Partner {partner['id']} has no account manager feedback yet")

        now = datetime.now(UTC)
        partner["name"] = feedback["pocName"]
        partner["businessEmailAddress"] = feedback["pocEmail"]
        partner["pointOfContactName"] = feedback["pocName"]
        partner["pointOfContactEmail"] = feedback["pocEmail"]
        partner["confirmationStatus"] = "confirmed"
        partner["confirmationLocked"] = False
        partner["confirmationResolvedAt"] = now.isoformat()
        partner["updatedAt"] = now.isoformat()

        await asyncio.gather(
            self._partner_repo.upsert(partner),
            self._audit_writer.write_event(
                entity_id=task_id,
                entity_type="partner",
                actor_id=actor_id,
                actor_type="user",
                action="partner_updates_confirmed",
                metadata={"partnerIds": [partner["id"]], "allResolved": True},
                entity_name=partner.get("name"),
            ),
        )

        return {
            "taskId": task_id,
            "status": partner["confirmationStatus"],
            "confirmedCount": 1,
        }

    async def run_daily_nudges(self, actor_id: str) -> dict[str, Any]:
        """Send nudges for unresolved tasks due for reminder."""
        now = datetime.now(UTC)
        due_tasks = await self._partner_repo.list_due_confirmation_nudges(now.isoformat())

        sent_emails = 0
        for partner in due_tasks:
            if partner.get("confirmationStatus") not in {
                "awaitingAccountManager",
                "returnedForClarification",
            }:
                continue
            nudge_link = self._build_task_link(
                partner["confirmationTaskId"],
                partner["confirmationToken"],
                partner_id=partner["id"],
                year_created=partner["yearCreated"],
            )
            await self._send_email(
                recipient=partner["confirmationManagerEmail"],
                subject="Daily reminder: partner POC confirmation pending",
                body1=f"Hi {partner.get('confirmationManagerName', '')},",
                body2=(f"Task {partner['confirmationTaskId']} is still pending your action."),
                body4=f"Open task: {nudge_link}",
                template_id="partner-poc-daily-nudge",
                tracking_id=partner["confirmationTaskId"],
            )
            sent_emails += 1

            nudge_days = int(partner.get("confirmationNudgeIntervalDays", 1))
            partner["confirmationNudgeCount"] = int(partner.get("confirmationNudgeCount", 0)) + 1
            partner["confirmationLastNudgedAt"] = now.isoformat()
            partner["confirmationNextNudgeAt"] = (now + timedelta(days=nudge_days)).isoformat()
            partner["updatedAt"] = now.isoformat()
            await self._partner_repo.upsert(partner)

            await self._audit_writer.write_event(
                entity_id=partner["confirmationTaskId"],
                entity_type="partner",
                actor_id=actor_id,
                actor_type="system_agent",
                action="partner_daily_nudge_sent",
                metadata={"nudgeCount": partner["confirmationNudgeCount"]},
                entity_name=partner.get("name"),
            )

        return {"processedTasks": len(due_tasks), "sentEmails": sent_emails}

    async def list_account_managers(self, active_only: bool = False) -> list[dict[str, Any]]:
        """List account manager directory entries."""
        if active_only:
            docs = await self._account_manager_repo.list_active()
        else:
            docs = await self._account_manager_repo.list_all()
        return [self._to_account_manager_entry(doc) for doc in docs]

    async def create_account_manager(
        self, body: AccountManagerCreateRequest, actor_id: str
    ) -> dict[str, Any]:
        """Create account manager directory entry."""
        now = datetime.now(UTC).isoformat()
        manager_id = str(uuid.uuid4())
        doc = {
            "id": manager_id,
            "type": "accountManager",
            "key": manager_id,
            "payload": {
                "name": body.name,
                "email": str(body.email),
                "team": body.team,
                "isActive": body.is_active,
            },
            "version": 1,
            "isActive": body.is_active,
            "yearCreated": self._current_year(),
            "createdAt": now,
            "updatedAt": now,
            "createdBy": actor_id,
        }
        results = await asyncio.gather(
            self._account_manager_repo.create(doc),
            self._audit_writer.write_event(
                entity_id=manager_id,
                entity_type="account_manager",
                actor_id=actor_id,
                actor_type="user",
                action="account_manager_created",
                metadata={"name": body.name, "email": str(body.email), "team": body.team},
                entity_name=body.name,
            ),
        )
        created: dict[str, Any] = results[0]
        return self._to_account_manager_entry(created)

    async def update_account_manager(
        self, manager_id: str, body: AccountManagerUpdateRequest, *, actor_id: str
    ) -> dict[str, Any]:
        """Update account manager entry."""
        manager = await self._account_manager_repo.get_by_id(manager_id)
        if manager is None:
            raise NotFoundError(f"Account manager {manager_id} not found")
        payload = manager.get("payload", {})
        updates = body.model_dump(by_alias=True, exclude_none=True)
        changed_fields = list(updates.keys())
        for key, value in updates.items():
            payload[key] = str(value) if key == "email" else value
            if key == "isActive":
                manager["isActive"] = bool(value)
        manager["payload"] = payload
        manager["version"] = int(manager.get("version", 1)) + 1
        manager["updatedAt"] = datetime.now(UTC).isoformat()
        results = await asyncio.gather(
            self._account_manager_repo.upsert(manager),
            self._audit_writer.write_event(
                entity_id=manager_id,
                entity_type="account_manager",
                actor_id=actor_id,
                actor_type="user",
                action="account_manager_updated",
                metadata={"changedFields": changed_fields},
                entity_name=payload.get("name"),
            ),
        )
        updated: dict[str, Any] = results[0]
        return self._to_account_manager_entry(updated)

    async def delete_account_manager(self, manager_id: str, *, actor_id: str) -> None:
        """Delete account manager entry."""
        manager = await self._account_manager_repo.get_by_id(manager_id)
        manager_name = manager.get("payload", {}).get("name") if manager else None
        await asyncio.gather(
            self._account_manager_repo.delete_by_id(manager_id),
            self._audit_writer.write_event(
                entity_id=manager_id,
                entity_type="account_manager",
                actor_id=actor_id,
                actor_type="user",
                action="account_manager_deleted",
                entity_name=manager_name,
            ),
        )

    async def get_workflow_config(self) -> PartnerWorkflowConfig:
        """Get workflow config with defaults fallback."""
        config_doc = await self._config_repo.get_config()
        if config_doc is None:
            return PartnerWorkflowConfig(
                complianceDistributionList=[],
                defaultDueDays=7,
                nudgeIntervalDays=1,
            )
        payload = config_doc.get("payload", {})
        return PartnerWorkflowConfig.model_validate(payload)

    async def set_partners_page_lock(self, locked: bool, *, actor_id: str) -> dict[str, Any]:
        """Toggle the partners page editing lock."""
        config = await self.get_workflow_config()
        config.partners_page_locked = locked
        return await self.upsert_workflow_config(config, actor_id=actor_id)

    async def upsert_workflow_config(
        self, body: PartnerWorkflowConfig, *, actor_id: str = "system"
    ) -> dict[str, Any]:
        """Upsert singleton workflow config."""
        now = datetime.now(UTC).isoformat()
        existing = await self._config_repo.get_config()
        created_at = existing.get("createdAt", now) if existing else now
        version = int(existing.get("version", 1)) + 1 if existing else 1
        doc = {
            "id": WorkflowConfigRepository.DEFAULT_CONFIG_ID,
            "type": WorkflowConfigRepository.CONFIG_TYPE,
            "key": WorkflowConfigRepository.CONFIG_KEY,
            "payload": {
                "complianceDistributionList": [str(v) for v in body.compliance_distribution_list],
                "defaultDueDays": body.default_due_days,
                "nudgeIntervalDays": body.nudge_interval_days,
                "partnersPageLocked": body.partners_page_locked,
            },
            "version": version,
            "isActive": True,
            "yearCreated": self._current_year(),
            "createdAt": created_at,
            "updatedAt": now,
        }
        results = await asyncio.gather(
            self._config_repo.upsert(doc),
            self._audit_writer.write_event(
                entity_id=WorkflowConfigRepository.DEFAULT_CONFIG_ID,
                entity_type="workflow_config",
                actor_id=actor_id,
                actor_type="user",
                action="workflow_config_updated",
                metadata={
                    "version": version,
                    "partnersPageLocked": body.partners_page_locked,
                    "defaultDueDays": body.default_due_days,
                    "nudgeIntervalDays": body.nudge_interval_days,
                },
            ),
        )
        saved: dict[str, Any] = results[0]
        payload = saved.get("payload", {})
        return PartnerWorkflowConfig.model_validate(payload).model_dump(by_alias=True)

    async def validate_scheduler_key(self, provided_key: str | None) -> None:
        """Validate static scheduler key."""
        configured_key = self._settings.scheduler_static_key.get_secret_value()
        if not configured_key:
            raise ForbiddenError("Scheduler key is not configured")
        if provided_key != configured_key:
            raise ForbiddenError("Invalid scheduler key")

    async def _resolve_manager(
        self, body: PartnerNominationRequest
    ) -> tuple[str, str, str | None, str]:
        """Resolve account manager from directory selection."""
        manager = await self._account_manager_repo.get_by_id(body.account_manager_id)
        if manager is None:
            raise NotFoundError(f"Account manager {body.account_manager_id} not found")
        payload = manager.get("payload", {})
        if not payload.get("isActive", manager.get("isActive", False)):
            raise ConflictError("Selected account manager is inactive")
        return payload["name"], payload["email"], manager["id"], "directory"

    async def _get_task_partner(self, task_id: str) -> dict[str, Any]:
        """Get partner document by confirmation task id."""
        partner = await self._partner_repo.get_by_confirmation_task_id(task_id)
        if partner is None:
            raise NotFoundError(f"Task {task_id} not found")
        return partner

    def _validate_partner_token(self, partner: dict[str, Any], token: str) -> None:
        """Validate partner workflow token."""
        if partner.get("confirmationTokenRevokedAt"):
            raise ForbiddenError("Task token is revoked")
        if partner.get("confirmationToken") != token:
            raise ForbiddenError("Invalid task token")

    def _build_task_link(
        self,
        task_id: str,
        token: str,
        *,
        partner_id: str,
        year_created: str,
        base_url: str | None = None,
    ) -> str:
        """Build account manager task URL on partners page."""
        base = (base_url or self._settings.app_public_url).rstrip("/")
        query = urlencode(
            {
                "mode": "confirmation",
                "taskId": task_id,
                "partnerId": partner_id,
                "yearCreated": year_created,
                "token": token,
            }
        )
        return f"{base}/partners?{query}"

    def _to_task_payload(self, partner: dict[str, Any]) -> dict[str, Any]:
        """Build task payload shape expected by frontend from a partner doc."""
        feedback = partner.get("confirmationFeedback")
        return {
            "taskId": partner.get("confirmationTaskId"),
            "status": partner.get("confirmationStatus"),
            "dueAt": partner.get("confirmationDueAt"),
            "token": partner.get("confirmationToken"),
            "accountManagerName": partner.get("confirmationManagerName"),
            "accountManagerEmail": partner.get("confirmationManagerEmail"),
            "selectedPartners": [
                {
                    "partnerId": partner["id"],
                    "yearCreated": partner["yearCreated"],
                    "name": partner["name"],
                    "pointOfContactName": partner.get("pointOfContactName", ""),
                    "pointOfContactEmail": partner.get("pointOfContactEmail", ""),
                }
            ],
            "partnerFeedbacks": [feedback] if feedback else [],
            "questionHistory": partner.get("confirmationQuestionHistory", []),
        }

    def _to_task_summary(self, partner: dict[str, Any]) -> dict[str, Any]:
        """Build task summary from partner workflow fields."""
        return {
            "taskId": partner.get("confirmationTaskId"),
            "token": partner.get("confirmationToken"),
            "status": partner.get("confirmationStatus"),
            "dueAt": partner.get("confirmationDueAt"),
            "createdAt": partner.get("updatedAt"),
            "accountManagerName": partner.get("confirmationManagerName"),
            "accountManagerEmail": partner.get("confirmationManagerEmail"),
            "selectedPartners": [
                {
                    "partnerId": partner["id"],
                    "yearCreated": partner["yearCreated"],
                    "name": partner["name"],
                }
            ],
        }

    @staticmethod
    def _build_nomination_email_body(
        partners: list[dict[str, Any]],
        task_links: list[str],
        due_at: datetime,
        manager_name: str,
    ) -> dict[str, str]:
        """Build a consolidated email body listing all nominated partners.

        Returns a dict with keys body1 (salutation), body2 (summary),
        body3 (partner details), and body4 (call to action).
        """
        body1 = f"Hi {manager_name},"
        body2 = (
            f"You have been assigned {len(partners)} partner(s) for POC confirmation.\n"
            f"Due by: {due_at.date().isoformat()}"
        )

        detail_lines: list[str] = []
        for idx, (partner, link) in enumerate(zip(partners, task_links, strict=True), start=1):
            poc_name = partner.get("pointOfContactName") or partner.get("name", "")
            poc_email = partner.get("pointOfContactEmail") or partner.get(
                "businessEmailAddress", ""
            )
            region = partner.get("businessAddressRegion", "")
            province = partner.get("businessAddressProvince", "")
            city = partner.get("businessAddressCity", "")
            location_parts = [p for p in (city, province, region) if p]
            detail_lines.extend(
                [
                    f"[{idx}] {partner.get('name', 'N/A')}",
                    f"    Product:       {partner.get('product', 'N/A')}",
                    f"    Industry:      {partner.get('companyIndustry', 'N/A')}",
                    f"    Location:      {', '.join(location_parts) or 'N/A'}",
                    f"    Mobile:        {partner.get('mobileNumber', 'N/A')}",
                    f"    Email:         {partner.get('businessEmailAddress', 'N/A')}",
                    f"    POC Name:      {poc_name}",
                    f"    POC Email:     {poc_email}",
                    f"    Open task:     {link}",
                    "",
                ]
            )
        body3 = "\n".join(detail_lines).rstrip()
        body4 = (
            "Please review and confirm the details for each partner.\n"
            "Thank you for your prompt attention to this matter."
        )
        body5 = "Regards,\nGCash KYM Compliance Team"

        return {"body1": body1, "body2": body2, "body3": body3, "body4": body4, "body5": body5}

    async def _send_email(
        self,
        recipient: str,
        subject: str,
        *,
        body1: str = "",
        body2: str = "",
        body3: str = "",
        body4: str = "",
        body5: str = "",
        template_id: str,
        tracking_id: str,
    ) -> None:
        """Send tracked email notification with retry."""
        message = EmailMessage(
            to=recipient,
            subject=subject,
            body1=body1,
            body2=body2,
            body3=body3,
            body4=body4,
            body5=body5,
            template_id=template_id,
        )
        success = await self._email_provider.send(message)
        retry_count = 0

        if not success:
            for attempt in range(1, _MAX_EMAIL_RETRIES + 1):
                retry_count = attempt
                logger.info("Retry %d for task %s email to %s", attempt, tracking_id, recipient)
                success = await self._email_provider.send(message)
                if success:
                    break

        if not success:
            logger.warning(
                "All %d retries failed for task %s email to %s",
                _MAX_EMAIL_RETRIES,
                tracking_id,
                recipient,
            )

        logger.info(
            "Email delivery %s for task %s to %s (retries: %d)",
            "succeeded" if success else "failed",
            tracking_id,
            recipient,
            retry_count,
        )

    async def resend_task_email(
        self, task_id: str, actor_id: str, *, base_url: str | None = None
    ) -> dict[str, Any]:
        """Re-send the nomination email for an existing unresolved task."""
        partner = await self._get_task_partner(task_id)
        if partner.get("confirmationStatus") == "confirmed":
            raise ConflictError("Task is already confirmed")
        if partner.get("confirmationTokenRevokedAt"):
            raise ConflictError("Task token is revoked — cannot resend")

        token = partner["confirmationToken"]
        task_link = self._build_task_link(
            task_id,
            token,
            partner_id=partner["id"],
            year_created=partner["yearCreated"],
            base_url=base_url,
        )
        due_at_str = str(partner.get("confirmationDueAt", ""))

        await asyncio.gather(
            self._send_email(
                recipient=partner["confirmationManagerEmail"],
                subject="Partner POC confirmation task (resent)",
                body1=f"Hi {partner.get('confirmationManagerName', '')},",
                body2=(
                    f"Reminder: you have a partner POC confirmation task for "
                    f"{partner['name']}. "
                    f"Due by {due_at_str[:10]}."
                ),
                body4=f"Open task: {task_link}",
                template_id="partner-poc-nomination-resend",
                tracking_id=task_id,
            ),
            self._audit_writer.write_event(
                entity_id=task_id,
                entity_type="partner",
                actor_id=actor_id,
                actor_type="user",
                action="partner_nomination_resent",
                metadata={"accountManagerEmail": partner["confirmationManagerEmail"]},
                entity_name=partner.get("name"),
            ),
        )

        return {
            "taskId": task_id,
            "accountManagerEmail": partner["confirmationManagerEmail"],
            "resent": True,
        }
