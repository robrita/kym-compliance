"""Review repository for review-records and approval-decisions containers."""

from typing import Any

from azure.cosmos.aio import DatabaseProxy

from src.repositories.base import BaseRepository


class ReviewRecordRepository(BaseRepository):
    """Data access for review-records container (partition key: /caseId)."""

    def __init__(self, database: DatabaseProxy) -> None:
        super().__init__(database, "review-records")

    async def get_by_case_id(self, case_id: str) -> list[dict[str, Any]]:
        """Get all review records for a case."""
        return await self.query(
            "SELECT * FROM c WHERE c.caseId = @caseId ORDER BY c.submittedForCheckAt DESC",
            parameters=[{"name": "@caseId", "value": case_id}],
            partition_key=case_id,
        )

    async def get_latest(self, case_id: str) -> dict[str, Any] | None:
        """Get the most recent review for a case."""
        results = await self.query(
            "SELECT * FROM c WHERE c.caseId = @caseId"
            " ORDER BY c.submittedForCheckAt DESC OFFSET 0 LIMIT 1",
            parameters=[{"name": "@caseId", "value": case_id}],
            partition_key=case_id,
        )
        return results[0] if results else None


class ApprovalDecisionRepository(BaseRepository):
    """Data access for approval-decisions container (partition key: /caseId)."""

    def __init__(self, database: DatabaseProxy) -> None:
        super().__init__(database, "approval-decisions")

    async def get_by_case_id(self, case_id: str) -> list[dict[str, Any]]:
        """Get all decisions for a case."""
        return await self.query(
            "SELECT * FROM c WHERE c.caseId = @caseId ORDER BY c.decidedAt DESC",
            parameters=[{"name": "@caseId", "value": case_id}],
            partition_key=case_id,
        )

    async def get_latest(self, case_id: str) -> dict[str, Any] | None:
        """Get the most recent decision for a case."""
        results = await self.query(
            "SELECT * FROM c WHERE c.caseId = @caseId ORDER BY c.decidedAt DESC OFFSET 0 LIMIT 1",
            parameters=[{"name": "@caseId", "value": case_id}],
            partition_key=case_id,
        )
        return results[0] if results else None
