"""AuditEvent and ArchivePackage Pydantic models."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class AuditEvent(BaseModel):
    """Append-only audit event for case workflow tracking."""

    id: str = Field(..., description="Cosmos DB document ID = auditEventId")
    audit_event_id: str = Field(..., alias="auditEventId")
    case_id: str = Field(..., alias="caseId")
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


class ArchivePackage(BaseModel):
    """Immutable archive package for compliance retention."""

    id: str = Field(..., description="Cosmos DB document ID = archiveId")
    archive_id: str = Field(..., alias="archiveId")
    case_id: str = Field(..., alias="caseId")
    locked_at: datetime = Field(..., alias="lockedAt")
    retention_until: datetime = Field(..., alias="retentionUntil")
    artifact_manifest_ref: str = Field(
        ..., alias="artifactManifestRef", description="Google Drive folder ID"
    )
    audit_event_count: int = Field(..., alias="auditEventCount")
    document_version_count: int = Field(..., alias="documentVersionCount")

    model_config = {"populate_by_name": True}
