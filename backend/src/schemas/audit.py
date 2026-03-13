"""Audit API request/response schemas."""

from typing import Any

from pydantic import BaseModel, Field


class AuditEventResponse(BaseModel):
    """Audit event response for timeline display."""

    audit_event_id: str = Field(alias="auditEventId")
    entity_id: str = Field(alias="entityId")
    entity_type: str = Field(alias="entityType")
    entity_name: str | None = Field(default=None, alias="entityName")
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
