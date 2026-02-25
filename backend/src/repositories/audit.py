"""Audit event repository — append-only writes, timeline query by caseId."""

from typing import Any

from azure.cosmos.aio import DatabaseProxy

from src.repositories.base import BaseRepository


class AuditEventRepository(BaseRepository):
    """Data access for audit-events container (partition key: /caseId)."""

    def __init__(self, database: DatabaseProxy) -> None:
        super().__init__(database, "audit-events")

    async def append_event(self, event: dict[str, Any]) -> dict[str, Any]:
        """Append an audit event (create-only, no updates)."""
        return await self.create(event)

    async def get_timeline(self, case_id: str) -> list[dict[str, Any]]:
        """Get ordered audit timeline for a case."""
        return await self.query(
            "SELECT * FROM c WHERE c.caseId = @caseId ORDER BY c.occurredAt ASC",
            parameters=[{"name": "@caseId", "value": case_id}],
            partition_key=case_id,
        )

    async def get_latest_event(self, case_id: str) -> dict[str, Any] | None:
        """Get the most recent audit event for a case (for hash chain)."""
        results = await self.query(
            "SELECT * FROM c WHERE c.caseId = @caseId ORDER BY c.occurredAt DESC OFFSET 0 LIMIT 1",
            parameters=[{"name": "@caseId", "value": case_id}],
            partition_key=case_id,
        )
        return results[0] if results else None

    async def count_events(self, case_id: str) -> int:
        """Count audit events for a case."""
        return await self.count(
            "SELECT VALUE COUNT(1) FROM c WHERE c.caseId = @caseId",
            parameters=[{"name": "@caseId", "value": case_id}],
            partition_key=case_id,
        )
