"""Case repository — CRUD, query by merchantId/state, duplicate active check."""

from typing import Any

from azure.cosmos.aio import DatabaseProxy

from src.repositories.base import BaseRepository
from src.services.workflow.state_machine import CaseState


class CaseRepository(BaseRepository):
    """Data access for rekym-cases container (partition key: /merchantId)."""

    def __init__(self, database: DatabaseProxy) -> None:
        super().__init__(database, "rekym-cases")

    async def get_by_case_id(self, case_id: str, merchant_id: str) -> dict[str, Any]:
        """Read a case by caseId within merchant partition."""
        return await self.read(case_id, merchant_id)

    async def list_by_merchant(self, merchant_id: str) -> list[dict[str, Any]]:
        """List all cases for a merchant."""
        return await self.query(
            "SELECT * FROM c WHERE c.merchantId = @merchantId ORDER BY c.createdAt DESC",
            parameters=[{"name": "@merchantId", "value": merchant_id}],
            partition_key=merchant_id,
        )

    async def list_by_state(self, state: str) -> list[dict[str, Any]]:
        """List cases across merchants filtered by state (cross-partition)."""
        return await self.query(
            "SELECT * FROM c WHERE c.currentState = @state ORDER BY c.dueAt ASC",
            parameters=[{"name": "@state", "value": state}],
        )

    async def list_filtered(
        self,
        state: str | None = None,
        merchant_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """List cases with optional state and merchant filters."""
        conditions: list[str] = []
        params: list[dict[str, Any]] = []

        if state:
            conditions.append("c.currentState = @state")
            params.append({"name": "@state", "value": state})
        if merchant_id:
            conditions.append("c.merchantId = @merchantId")
            params.append({"name": "@merchantId", "value": merchant_id})

        where = " AND ".join(conditions) if conditions else "1=1"
        query_text = f"SELECT * FROM c WHERE {where} ORDER BY c.createdAt DESC"  # noqa: S608  # nosec B608

        return await self.query(
            query_text,
            parameters=params,
            partition_key=merchant_id,
        )

    async def has_active_case(self, merchant_id: str, trigger_type: str) -> bool:
        """Check if an active (non-terminal/completed) case exists for merchant + trigger."""
        terminal_states = [CaseState.COMPLETED, CaseState.REJECTED]
        result = await self.count(
            "SELECT VALUE COUNT(1) FROM c WHERE c.merchantId = @merchantId "
            "AND c.triggerType = @triggerType "
            "AND c.currentState NOT IN (@s1, @s2)",
            parameters=[
                {"name": "@merchantId", "value": merchant_id},
                {"name": "@triggerType", "value": trigger_type},
                {"name": "@s1", "value": terminal_states[0]},
                {"name": "@s2", "value": terminal_states[1]},
            ],
            partition_key=merchant_id,
        )
        return result > 0
