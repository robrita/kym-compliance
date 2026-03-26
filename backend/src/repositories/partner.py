"""Partner repository — CRUD and query operations for the partners container."""

from typing import Any

from azure.cosmos.aio import DatabaseProxy

from src.repositories.base import BaseRepository


class PartnerRepository(BaseRepository):
    """Data access for partners container (partition key: /yearCreated)."""

    def __init__(self, database: DatabaseProxy) -> None:
        super().__init__(database, "partners")

    async def get_by_id(self, partner_id: str, year_created: str) -> dict[str, Any]:
        """Read a partner by ID with partition key."""
        return await self.read(partner_id, year_created)

    async def list_all(self, year: str | None = None) -> list[dict[str, Any]]:
        """List all partners, optionally scoped to a partition (year)."""
        if year:
            return await self.query("SELECT * FROM c", partition_key=year)
        return await self.query("SELECT * FROM c")

    async def search(self, term: str, year: str | None = None) -> list[dict[str, Any]]:
        """Search partners by name, mobile, business name, or email."""
        query_text = (
            "SELECT * FROM c WHERE "
            "CONTAINS(LOWER(c.name), LOWER(@term)) OR "
            "CONTAINS(c.mobileNumber, @term) OR "
            "CONTAINS(LOWER(c.businessRegisteredName), LOWER(@term)) OR "
            "CONTAINS(LOWER(c.businessEmailAddress), LOWER(@term))"
        )
        parameters: list[dict[str, Any]] = [{"name": "@term", "value": term}]
        return await self.query(query_text, parameters=parameters, partition_key=year)

    async def list_by_filters(
        self,
        product: str | None = None,
        industry: str | None = None,
        region: str | None = None,
        year: str | None = None,
    ) -> list[dict[str, Any]]:
        """List partners filtered by product, industry, and/or region."""
        conditions: list[str] = []
        parameters: list[dict[str, Any]] = []

        if product:
            conditions.append("c.product = @product")
            parameters.append({"name": "@product", "value": product})
        if industry:
            conditions.append("c.companyIndustry = @industry")
            parameters.append({"name": "@industry", "value": industry})
        if region:
            conditions.append("c.businessAddressRegion = @region")
            parameters.append({"name": "@region", "value": region})

        where_clause = " AND ".join(conditions) if conditions else "1=1"
        query_text = f"SELECT * FROM c WHERE {where_clause}"  # noqa: S608  # nosec B608 — conditions are hardcoded, values parameterized

        return await self.query(
            query_text,
            parameters=parameters if parameters else None,
            partition_key=year,
        )

    # ---- Paginated variants ----

    def _build_where(
        self,
        search: str | None = None,
        product: str | None = None,
        industry: str | None = None,
        region: str | None = None,
        confirmation_status: str | None = None,
        tracker_status: str | None = None,
        tracker_attention_severity: str | None = None,
    ) -> tuple[str, list[dict[str, Any]]]:
        """Build a WHERE clause + parameters from optional filters."""
        conditions: list[str] = []
        parameters: list[dict[str, Any]] = []

        if search:
            conditions.append(
                "(CONTAINS(LOWER(c.name), LOWER(@term)) OR "
                "CONTAINS(c.mobileNumber, @term) OR "
                "CONTAINS(LOWER(c.businessRegisteredName), LOWER(@term)) OR "
                "CONTAINS(LOWER(c.businessEmailAddress), LOWER(@term)))"
            )
            parameters.append({"name": "@term", "value": search})
        if product:
            conditions.append("c.product = @product")
            parameters.append({"name": "@product", "value": product})
        if industry:
            conditions.append("c.companyIndustry = @industry")
            parameters.append({"name": "@industry", "value": industry})
        if region:
            conditions.append("c.businessAddressRegion = @region")
            parameters.append({"name": "@region", "value": region})
        if confirmation_status:
            conditions.append("c.confirmationStatus = @confirmationStatus")
            parameters.append({"name": "@confirmationStatus", "value": confirmation_status})
        if tracker_status:
            conditions.append("c.trackerStatus = @trackerStatus")
            parameters.append({"name": "@trackerStatus", "value": tracker_status})
        if tracker_attention_severity:
            conditions.append("c.trackerAttentionSeverity = @trackerAttentionSeverity")
            parameters.append(
                {"name": "@trackerAttentionSeverity", "value": tracker_attention_severity}
            )

        where_clause = " AND ".join(conditions) if conditions else "1=1"
        return where_clause, parameters

    async def count_filtered(
        self,
        search: str | None = None,
        product: str | None = None,
        industry: str | None = None,
        region: str | None = None,
        year: str | None = None,
        confirmation_status: str | None = None,
        tracker_status: str | None = None,
        tracker_attention_severity: str | None = None,
    ) -> int:
        """Return total count matching the given filters."""
        where, params = self._build_where(
            search,
            product,
            industry,
            region,
            confirmation_status,
            tracker_status,
            tracker_attention_severity,
        )
        query_text = f"SELECT VALUE COUNT(1) FROM c WHERE {where}"  # noqa: S608  # nosec B608
        return await self.count(query_text, parameters=params or None, partition_key=year)

    async def list_paginated(
        self,
        offset: int = 0,
        limit: int = 50,
        search: str | None = None,
        product: str | None = None,
        industry: str | None = None,
        region: str | None = None,
        year: str | None = None,
        confirmation_status: str | None = None,
        tracker_status: str | None = None,
        tracker_attention_severity: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return one page of partners matching the given filters."""
        where, params = self._build_where(
            search,
            product,
            industry,
            region,
            confirmation_status,
            tracker_status,
            tracker_attention_severity,
        )
        query_text = (
            f"SELECT * FROM c WHERE {where} "  # noqa: S608  # nosec B608
            f"ORDER BY c.name "
            f"OFFSET @offset LIMIT @limit"
        )
        params.append({"name": "@offset", "value": offset})
        params.append({"name": "@limit", "value": limit})
        return await self.query(query_text, parameters=params, partition_key=year)

    async def get_dashboard_stats(self) -> dict[str, Any]:
        """Return aggregate dashboard counts."""
        import asyncio

        total_q = "SELECT VALUE COUNT(1) FROM c"
        awaiting_q = (
            "SELECT VALUE COUNT(1) FROM c WHERE c.confirmationStatus = 'awaitingAccountManager'"
        )
        submitted_q = (
            "SELECT VALUE COUNT(1) FROM c WHERE c.confirmationStatus = 'feedbackSubmitted'"
        )
        returned_q = (
            "SELECT VALUE COUNT(1) FROM c WHERE c.confirmationStatus = 'returnedForClarification'"
        )
        confirmed_q = "SELECT VALUE COUNT(1) FROM c WHERE c.confirmationStatus = 'confirmed'"
        pending_q = "SELECT VALUE COUNT(1) FROM c WHERE c.trackerStatus = 'pendingCheckerReview'"
        tracker_returned_q = (
            "SELECT VALUE COUNT(1) FROM c WHERE c.trackerStatus = 'returnedForMaker'"
        )
        reviewed_q = "SELECT VALUE COUNT(1) FROM c WHERE c.trackerStatus = 'approved'"

        (
            total,
            awaiting,
            submitted,
            returned,
            confirmed,
            tracker_pending,
            tracker_returned,
            tracker_reviewed,
        ) = await asyncio.gather(
            self.count(total_q),
            self.count(awaiting_q),
            self.count(submitted_q),
            self.count(returned_q),
            self.count(confirmed_q),
            self.count(pending_q),
            self.count(tracker_returned_q),
            self.count(reviewed_q),
        )

        open_count = total - awaiting - submitted - returned - confirmed

        return {
            "total": total,
            "open": open_count,
            "awaitingAccountManager": awaiting,
            "feedbackSubmitted": submitted,
            "returnedForClarification": returned,
            "confirmed": confirmed,
            "trackerOpen": total - tracker_pending - tracker_returned - tracker_reviewed,
            "trackerPendingReview": tracker_pending,
            "trackerReturnedForMaker": tracker_returned,
            "trackerApproved": tracker_reviewed,
        }

    async def get_by_confirmation_task_id(self, task_id: str) -> dict[str, Any] | None:
        """Find partner with matching confirmation task id."""
        query_text = "SELECT TOP 1 * FROM c WHERE c.confirmationTaskId = @taskId"
        rows = await self.query(query_text, parameters=[{"name": "@taskId", "value": task_id}])
        return rows[0] if rows else None

    async def list_due_confirmation_nudges(self, now_iso: str) -> list[dict[str, Any]]:
        """List partners due for confirmation nudges."""
        query_text = (
            "SELECT * FROM c WHERE "
            "(c.confirmationStatus = 'awaitingAccountManager' "
            "OR c.confirmationStatus = 'returnedForClarification') "
            "AND IS_DEFINED(c.confirmationNextNudgeAt) "
            "AND c.confirmationNextNudgeAt <= @now"
        )
        return await self.query(query_text, parameters=[{"name": "@now", "value": now_iso}])

    async def count_confirmation_tasks_filtered(
        self,
        status: str | None = None,
        email: str | None = None,
        account_manager_name: str | None = None,
    ) -> int:
        """Count partner-level confirmation tasks with optional filters."""
        conditions = ["IS_DEFINED(c.confirmationTaskId)"]
        parameters: list[dict[str, Any]] = []
        if status:
            conditions.append("c.confirmationStatus = @status")
            parameters.append({"name": "@status", "value": status})
        if email:
            conditions.append("c.confirmationManagerEmail = @email")
            parameters.append({"name": "@email", "value": email})
        if account_manager_name:
            conditions.append(
                "CONTAINS(LOWER(c.confirmationManagerName), LOWER(@accountManagerName))"
            )
            parameters.append({"name": "@accountManagerName", "value": account_manager_name})
        where = " AND ".join(conditions)
        query_text = f"SELECT VALUE COUNT(1) FROM c WHERE {where}"  # noqa: S608  # nosec B608
        return await self.count(query_text, parameters=parameters or None)

    async def list_confirmation_tasks_paginated(
        self,
        offset: int = 0,
        limit: int = 50,
        status: str | None = None,
        email: str | None = None,
        account_manager_name: str | None = None,
    ) -> list[dict[str, Any]]:
        """List partner-level confirmation tasks with optional filters."""
        conditions = ["IS_DEFINED(c.confirmationTaskId)"]
        parameters: list[dict[str, Any]] = []
        if status:
            conditions.append("c.confirmationStatus = @status")
            parameters.append({"name": "@status", "value": status})
        if email:
            conditions.append("c.confirmationManagerEmail = @email")
            parameters.append({"name": "@email", "value": email})
        if account_manager_name:
            conditions.append(
                "CONTAINS(LOWER(c.confirmationManagerName), LOWER(@accountManagerName))"
            )
            parameters.append({"name": "@accountManagerName", "value": account_manager_name})
        where = " AND ".join(conditions)
        query_text = (
            f"SELECT * FROM c WHERE {where} "  # noqa: S608  # nosec B608
            "ORDER BY c.updatedAt DESC "
            "OFFSET @offset LIMIT @limit"
        )
        parameters.extend(
            [
                {"name": "@offset", "value": offset},
                {"name": "@limit", "value": limit},
            ]
        )
        return await self.query(query_text, parameters=parameters)
