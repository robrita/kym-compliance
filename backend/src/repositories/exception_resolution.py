"""Exception resolution repository — CRUD, query by caseId."""

from typing import Any

from azure.cosmos.aio import DatabaseProxy

from src.repositories.base import BaseRepository


class ExceptionResolutionRepository(BaseRepository):
    """Data access for exception-resolutions container (partition key: /caseId)."""

    def __init__(self, database: DatabaseProxy) -> None:
        super().__init__(database, "exception-resolutions")

    async def create_resolution(self, resolution: dict[str, Any]) -> dict[str, Any]:
        """Create an exception resolution record."""
        return await self.create(resolution)

    async def get_by_case_id(self, case_id: str) -> list[dict[str, Any]]:
        """Get all exception resolutions for a case."""
        return await self.query(
            "SELECT * FROM c WHERE c.caseId = @caseId ORDER BY c.approvedAt DESC",
            parameters=[{"name": "@caseId", "value": case_id}],
            partition_key=case_id,
        )

    async def get_pending_proposal(self, case_id: str) -> dict[str, Any] | None:
        """Get the latest pending proposal (no supervisor approval yet)."""
        results = await self.query(
            "SELECT * FROM c WHERE c.caseId = @caseId "
            "AND c.approvedBySupervisorUserId = '' "
            "ORDER BY c._ts DESC OFFSET 0 LIMIT 1",
            parameters=[{"name": "@caseId", "value": case_id}],
            partition_key=case_id,
        )
        return results[0] if results else None
