"""Merchant profile repository — CRUD, query by merchantId."""

from typing import Any

from azure.cosmos.aio import DatabaseProxy

from src.repositories.base import BaseRepository


class MerchantProfileRepository(BaseRepository):
    """Data access for merchant-profiles container (partition key: /merchantId)."""

    def __init__(self, database: DatabaseProxy) -> None:
        super().__init__(database, "merchant-profiles")

    async def get_by_merchant_id(self, merchant_id: str) -> dict[str, Any]:
        """Read a merchant profile by merchantId."""
        return await self.read(merchant_id, merchant_id)

    async def list_by_status(self, status: str) -> list[dict[str, Any]]:
        """List merchants filtered by status (cross-partition)."""
        return await self.query(
            "SELECT * FROM c WHERE c.status = @status",
            parameters=[{"name": "@status", "value": status}],
        )

    async def list_all(self) -> list[dict[str, Any]]:
        """List all merchant profiles."""
        return await self.query("SELECT * FROM c")
