"""Upload-content (extraction records) repository."""

from typing import Any

from azure.cosmos.aio import DatabaseProxy

from src.repositories.base import BaseRepository


class UploadContentRepository(BaseRepository):
    """Data access for the upload-content container (extracted documents)."""

    def __init__(self, database: DatabaseProxy) -> None:
        super().__init__(database, "upload-content")

    async def get_completed_for_partner(self, partner_id: str) -> list[dict[str, Any]]:
        """Return all completed extraction records for a partner (partition-scoped)."""
        return await self.query(
            "SELECT * FROM c WHERE c.partnerId = @partnerId AND c.status = 'completed'",
            parameters=[{"name": "@partnerId", "value": partner_id}],
            partition_key=partner_id,
        )
