"""Upload aggregate repository."""

from typing import Any

from azure.cosmos.aio import DatabaseProxy

from src.repositories.base import BaseRepository


class UploadRepository(BaseRepository):
    """Data access for the upload container."""

    def __init__(self, database: DatabaseProxy) -> None:
        super().__init__(database, "upload")

    async def get_by_upload_id(self, upload_id: str) -> dict[str, Any] | None:
        """Get an upload document by its ID (cross-partition)."""
        results = await self.query(
            "SELECT * FROM c WHERE c.id = @id",
            parameters=[{"name": "@id", "value": upload_id}],
        )
        return results[0] if results else None

    async def get_active_for_partner(self, partner_id: str) -> dict[str, Any] | None:
        """Return the most recent active, non-expired upload for a partner."""
        results = await self.query(
            (
                "SELECT TOP 1 * FROM c "
                "WHERE c.partnerId = @partnerId "
                "AND c.status = 'active' "
                "ORDER BY c.createdAt DESC"
            ),
            parameters=[{"name": "@partnerId", "value": partner_id}],
        )
        return results[0] if results else None
