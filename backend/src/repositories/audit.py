"""Audit event repository — append-only writes, timeline query, cursor browse."""

from typing import Any

from azure.cosmos.aio import DatabaseProxy

from src.repositories.base import BaseRepository

# Projection for browse queries — avoids returning hash, metadata, Cosmos system fields
_BROWSE_PROJECTION = (
    "SELECT c.auditEventId, c.entityId, c.entityType, c.entityName, c.actorId, c.actorType, "
    "c.action, c.fromState, c.toState, c.reason, c.occurredAt "
    "FROM c"
)


class AuditEventRepository(BaseRepository):
    """Data access for audit-events container (partition key: /yearCreated)."""

    def __init__(self, database: DatabaseProxy) -> None:
        super().__init__(database, "audit-events")

    async def append_event(self, event: dict[str, Any]) -> dict[str, Any]:
        """Append an audit event (create-only, no updates)."""
        return await self.create(event)

    async def get_timeline(self, entity_id: str) -> list[dict[str, Any]]:
        """Get ordered audit timeline for an entity (cross-partition)."""
        return await self.query(
            'SELECT * FROM c WHERE c["entityId"] = @entityId ORDER BY c.occurredAt ASC',
            parameters=[{"name": "@entityId", "value": entity_id}],
        )

    async def get_latest_event(self, entity_id: str) -> dict[str, Any] | None:
        """Get the most recent audit event for an entity (for hash chain)."""
        results = await self.query(
            "SELECT * FROM c"
            ' WHERE c["entityId"] = @entityId'
            " ORDER BY c.occurredAt DESC OFFSET 0 LIMIT 1",
            parameters=[{"name": "@entityId", "value": entity_id}],
        )
        return results[0] if results else None

    async def count_events(self, entity_id: str) -> int:
        """Count audit events for an entity."""
        return await self.count(
            'SELECT VALUE COUNT(1) FROM c WHERE c["entityId"] = @entityId',
            parameters=[{"name": "@entityId", "value": entity_id}],
        )

    # ---- Browse / cursor-based paginated listing ----

    @staticmethod
    def _build_where(
        year_created: int | None = None,
        entity_id: str | None = None,
        entity_type: str | None = None,
        action: str | None = None,
        actor_type: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        entity_name: str | None = None,
    ) -> tuple[str, list[dict[str, Any]]]:
        """Build a WHERE clause and parameter list from optional filters."""
        conditions: list[str] = []
        parameters: list[dict[str, Any]] = []
        if year_created is not None:
            conditions.append('c["yearCreated"] = @yearCreated')
            parameters.append({"name": "@yearCreated", "value": year_created})
        if entity_id:
            conditions.append('c["entityId"] = @entityId')
            parameters.append({"name": "@entityId", "value": entity_id})
        if entity_type:
            conditions.append('c["entityType"] = @entityType')
            parameters.append({"name": "@entityType", "value": entity_type})
        if action:
            conditions.append('c["action"] = @action')
            parameters.append({"name": "@action", "value": action})
        if actor_type:
            conditions.append('c["actorType"] = @actorType')
            parameters.append({"name": "@actorType", "value": actor_type})
        if date_from:
            conditions.append("c.occurredAt >= @dateFrom")
            parameters.append({"name": "@dateFrom", "value": date_from})
        if date_to:
            conditions.append("c.occurredAt <= @dateTo")
            parameters.append({"name": "@dateTo", "value": date_to})
        if entity_name:
            conditions.append("CONTAINS(c.entityName, @entityName, true)")
            parameters.append({"name": "@entityName", "value": entity_name})
        where_clause = " AND ".join(conditions) if conditions else "1=1"
        return where_clause, parameters

    async def browse_page(
        self,
        limit: int = 50,
        continuation_token: str | None = None,
        year_created: int | None = None,
        entity_id: str | None = None,
        entity_type: str | None = None,
        action: str | None = None,
        actor_type: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        entity_name: str | None = None,
    ) -> tuple[list[dict[str, Any]], str | None]:
        """Return one page of audit events with a continuation token."""
        where, params = self._build_where(
            year_created,
            entity_id,
            entity_type,
            action,
            actor_type,
            date_from,
            date_to,
            entity_name,
        )
        query_text = (
            f"{_BROWSE_PROJECTION} "  # noqa: S608  # nosec B608
            f"WHERE {where} "
            f"ORDER BY c.occurredAt DESC"
        )
        return await self.query_page(
            query_text,
            parameters=params or None,
            partition_key=year_created,  # single-partition when yearCreated provided
            max_item_count=limit,
            continuation_token=continuation_token,
        )
