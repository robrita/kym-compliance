"""Document repository — version history, monotonic version check, tenant-scoped validation."""

from typing import Any

from azure.cosmos.aio import DatabaseProxy

from src.repositories.base import BaseRepository


class DocumentRepository(BaseRepository):
    """Data access for documents container (partition key: /caseId)."""

    def __init__(self, database: DatabaseProxy) -> None:
        super().__init__(database, "documents")

    async def get_by_case_id(self, case_id: str) -> list[dict[str, Any]]:
        """Get all document submissions for a case, ordered by version."""
        return await self.query(
            "SELECT * FROM c WHERE c.caseId = @caseId ORDER BY c.versionNumber ASC",
            parameters=[{"name": "@caseId", "value": case_id}],
            partition_key=case_id,
        )

    async def get_latest_version_number(self, case_id: str) -> int:
        """Get the highest version number for a case. Returns 0 if none."""
        results = await self.query(
            "SELECT VALUE MAX(c.versionNumber) FROM c WHERE c.caseId = @caseId",
            parameters=[{"name": "@caseId", "value": case_id}],
            partition_key=case_id,
        )
        first = results[0] if results and results[0] is not None else 0
        return int(first)  # type: ignore[arg-type]

    async def validate_tenant_access(self, case_id: str, merchant_id: str) -> bool:
        """Verify all documents for a case belong to the expected merchant."""
        result = await self.count(
            "SELECT VALUE COUNT(1) FROM c WHERE c.caseId = @caseId AND c.merchantId != @merchantId",
            parameters=[
                {"name": "@caseId", "value": case_id},
                {"name": "@merchantId", "value": merchant_id},
            ],
            partition_key=case_id,
        )
        return result == 0

    async def count_versions(self, case_id: str) -> int:
        """Count document versions for a case."""
        return await self.count(
            "SELECT VALUE COUNT(1) FROM c WHERE c.caseId = @caseId",
            parameters=[{"name": "@caseId", "value": case_id}],
            partition_key=case_id,
        )
