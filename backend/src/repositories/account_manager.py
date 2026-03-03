"""Account manager directory repository."""

from typing import Any

from azure.cosmos.aio import DatabaseProxy

from src.repositories.base import BaseRepository


class AccountManagerRepository(BaseRepository):
    """Data access for account manager entries."""

    MANAGER_TYPE = "accountManager"

    def __init__(self, database: DatabaseProxy) -> None:
        super().__init__(database, "configuration")

    async def list_active(self) -> list[dict[str, Any]]:
        """List active account managers."""
        return await self.query(
            (
                "SELECT * FROM c "
                "WHERE c.type = @type AND c.payload.isActive = true "
                "ORDER BY c.payload.name"
            ),
            parameters=[{"name": "@type", "value": self.MANAGER_TYPE}],
        )

    async def list_all(self) -> list[dict[str, Any]]:
        """List all account managers."""
        return await self.query(
            "SELECT * FROM c WHERE c.type = @type ORDER BY c.payload.name",
            parameters=[{"name": "@type", "value": self.MANAGER_TYPE}],
        )

    async def get_by_id(self, manager_id: str) -> dict[str, Any] | None:
        """Get one account manager by id."""
        items = await self.query(
            "SELECT * FROM c WHERE c.type = @type AND c.id = @id",
            parameters=[
                {"name": "@type", "value": self.MANAGER_TYPE},
                {"name": "@id", "value": manager_id},
            ],
        )
        if not items:
            return None
        return items[0]

    async def delete_by_id(self, manager_id: str) -> None:
        """Delete one account manager by id."""
        item = await self.get_by_id(manager_id)
        if item is None:
            return
        await self.delete(manager_id, item["yearCreated"])
