"""Archive repository — immutable write, retention query."""

from typing import Any

from azure.cosmos.aio import DatabaseProxy

from src.repositories.base import BaseRepository


class ArchiveRepository(BaseRepository):
    """Data access for archive-packages container (partition key: /caseId)."""

    def __init__(self, database: DatabaseProxy) -> None:
        super().__init__(database, "archive-packages")

    async def create_package(self, package: dict[str, Any]) -> dict[str, Any]:
        """Create an immutable archive package (create-only, no updates)."""
        return await self.create(package)

    async def get_by_case_id(self, case_id: str) -> dict[str, Any] | None:
        """Get archive package for a case."""
        results = await self.query(
            "SELECT * FROM c WHERE c.caseId = @caseId",
            parameters=[{"name": "@caseId", "value": case_id}],
            partition_key=case_id,
        )
        return results[0] if results else None

    async def list_expired(self, before_date: str) -> list[dict[str, Any]]:
        """List archive packages past retention date (cross-partition)."""
        return await self.query(
            "SELECT * FROM c WHERE c.retentionUntil < @beforeDate",
            parameters=[{"name": "@beforeDate", "value": before_date}],
        )
