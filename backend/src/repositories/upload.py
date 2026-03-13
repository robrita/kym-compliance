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
