"""Upload-check (validation report) repository."""

from typing import Any

from azure.cosmos.aio import DatabaseProxy
from azure.cosmos.exceptions import CosmosResourceNotFoundError

from src.repositories.base import BaseRepository


class UploadCheckRepository(BaseRepository):
    """Data access for the upload-check container (validation reports)."""

    def __init__(self, database: DatabaseProxy) -> None:
        super().__init__(database, "upload-check")

    async def get_by_partner_id(self, partner_id: str) -> dict[str, Any] | None:
        """Point-read the singleton validation report for a partner.

        Returns None if no report exists.
        """
        doc_id = f"check:{partner_id}"
        try:
            return await self.container.read_item(item=doc_id, partition_key=partner_id)
        except CosmosResourceNotFoundError:
            return None

    async def upsert_result(self, item: dict[str, Any]) -> dict[str, Any]:
        """Upsert a validation report (create or overwrite)."""
        return await self.upsert(item)
