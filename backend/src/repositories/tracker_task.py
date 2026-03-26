"""Tracker task repository."""

from typing import Any

from azure.cosmos.aio import DatabaseProxy

from src.repositories.base import BaseRepository


class TrackerTaskRepository(BaseRepository):
    """Data access for tracker tasks container."""

    def __init__(self, database: DatabaseProxy) -> None:
        super().__init__(database, "tracker-tasks")

    async def get_by_task_id(self, task_id: str) -> dict[str, Any] | None:
        """Get one task by task ID across partitions."""
        results = await self.query(
            "SELECT * FROM c WHERE c.taskId = @taskId",
            parameters=[{"name": "@taskId", "value": task_id}],
        )
        return results[0] if results else None

    async def get_latest_for_partner(
        self,
        partner_id: str,
        year_created: str,
    ) -> dict[str, Any] | None:
        """Return latest tracker task for a partner/year partition."""
        results = await self.query(
            (
                "SELECT TOP 1 * FROM c "
                "WHERE c.partnerId = @partnerId AND c.yearCreated = @yearCreated "
                "ORDER BY c.createdAt DESC"
            ),
            parameters=[
                {"name": "@partnerId", "value": partner_id},
                {"name": "@yearCreated", "value": year_created},
            ],
            partition_key=partner_id,
        )
        return results[0] if results else None

    async def get_pending_for_partner(
        self,
        partner_id: str,
        year_created: str,
    ) -> dict[str, Any] | None:
        """Return active checker-pending task for a partner/year if present."""
        results = await self.query(
            (
                "SELECT TOP 1 * FROM c "
                "WHERE c.partnerId = @partnerId "
                "AND c.yearCreated = @yearCreated "
                "AND c.status = 'pendingCheckerReview' "
                "ORDER BY c.createdAt DESC"
            ),
            parameters=[
                {"name": "@partnerId", "value": partner_id},
                {"name": "@yearCreated", "value": year_created},
            ],
            partition_key=partner_id,
        )
        return results[0] if results else None

    async def get_by_upload_id(self, upload_id: str) -> dict[str, Any] | None:
        """Get one task by upload ID across partitions (used by email webhook)."""
        results = await self.query(
            "SELECT * FROM c WHERE c.uploadId = @uploadId",
            parameters=[{"name": "@uploadId", "value": upload_id}],
        )
        return results[0] if results else None

    async def list_tasks(
        self,
        *,
        offset: int = 0,
        limit: int = 50,
        status: str | None = None,
        maker_user_id: str | None = None,
    ) -> dict[str, Any]:
        """List tracker tasks with pagination and optional filters."""
        conditions = ["1=1"]
        parameters: list[dict[str, Any]] = []

        if status:
            conditions.append("c.status = @status")
            parameters.append({"name": "@status", "value": status})
        if maker_user_id:
            conditions.append("c.makerUserId = @makerUserId")
            parameters.append({"name": "@makerUserId", "value": maker_user_id})

        where_clause = " AND ".join(conditions)

        count_results = await self.query(
            f"SELECT VALUE COUNT(1) FROM c WHERE {where_clause}",  # noqa: S608  # nosec B608
            parameters=parameters,
        )
        total = count_results[0] if count_results else 0

        items = await self.query(
            (
                f"SELECT * FROM c WHERE {where_clause} "  # noqa: S608  # nosec B608
                "ORDER BY c.createdAt DESC "
                "OFFSET @offset LIMIT @limit"
            ),
            parameters=[
                *parameters,
                {"name": "@offset", "value": offset},
                {"name": "@limit", "value": limit},
            ],
        )

        return {"items": items, "total": total, "offset": offset, "limit": limit}
