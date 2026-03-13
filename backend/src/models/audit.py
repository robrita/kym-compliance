"""AuditEvent Pydantic model."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class AuditEvent(BaseModel):
    """Append-only audit event for activity tracking across partners and tracker."""

    id: str = Field(..., description="Cosmos DB document ID = auditEventId")
    audit_event_id: str = Field(..., alias="auditEventId")
    year_created: int = Field(
        ...,
        alias="yearCreated",
        description="Partition key — year from occurredAt",
    )
    entity_id: str = Field(..., alias="entityId")
    entity_type: str = Field(..., alias="entityType", description="e.g. partner, tracker_task")
    entity_name: str | None = Field(None, alias="entityName", description="Human-readable name")
    actor_type: str = Field(..., alias="actorType", pattern="^(user|system_agent)$")
    actor_id: str = Field(..., alias="actorId")
    action: str
    from_state: str | None = Field(None, alias="fromState")
    to_state: str | None = Field(None, alias="toState")
    reason: str | None = None
    metadata: dict[str, Any] | None = None
    occurred_at: datetime = Field(..., alias="occurredAt")
    hash: str = Field(..., description="Integrity hash for append-only verification")

    model_config = {"populate_by_name": True}
