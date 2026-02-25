"""Communication event repository — CRUD, query by caseId, delivery status tracking."""

from typing import Any

from azure.cosmos.aio import DatabaseProxy

from src.repositories.base import BaseRepository


class CommunicationEventRepository(BaseRepository):
    """Data access for communication-events container (partition key: /caseId)."""

    def __init__(self, database: DatabaseProxy) -> None:
        super().__init__(database, "communication-events")

    async def get_by_case_id(self, case_id: str) -> list[dict[str, Any]]:
        """Get all communication events for a case, ordered by time."""
        return await self.query(
            "SELECT * FROM c WHERE c.caseId = @caseId ORDER BY c.occurredAt DESC",
            parameters=[{"name": "@caseId", "value": case_id}],
            partition_key=case_id,
        )

    async def update_delivery_status(
        self, event_id: str, case_id: str, status: str, failure_reason: str | None = None
    ) -> dict[str, Any]:
        """Update delivery status of a communication event."""
        event = await self.read(event_id, case_id)
        event["deliveryStatus"] = status
        if failure_reason:
            event["failureReason"] = failure_reason
        return await self.upsert(event)
