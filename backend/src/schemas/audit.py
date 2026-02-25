"""Audit API request/response schemas."""

from typing import Any

from pydantic import BaseModel, Field


class ExceptionProposalRequest(BaseModel):
    """Request to propose restoration from exception state."""

    reason: str
    target_state: str = Field(alias="targetState")

    model_config = {"populate_by_name": True}


class ExceptionApprovalRequest(BaseModel):
    """Request for supervisor to approve exception restoration."""

    approval_reason: str = Field(alias="approvalReason")

    model_config = {"populate_by_name": True}


class AuditEventResponse(BaseModel):
    """Audit event response for timeline display."""

    audit_event_id: str = Field(alias="auditEventId")
    case_id: str = Field(alias="caseId")
    actor_type: str = Field(alias="actorType")
    actor_id: str = Field(alias="actorId")
    action: str
    from_state: str | None = Field(default=None, alias="fromState")
    to_state: str | None = Field(default=None, alias="toState")
    reason: str | None = None
    metadata: dict[str, Any] | None = None
    occurred_at: str = Field(alias="occurredAt")
    hash: str

    model_config = {"populate_by_name": True}
