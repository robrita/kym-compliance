"""Service for fetching partner documents from upload-content with SAS URLs."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from src.lib.blob_storage import BlobStorageClient
    from src.repositories.upload_content import UploadContentRepository

logger = logging.getLogger(__name__)


def _filter_fields(raw_fields: dict[str, Any]) -> dict[str, Any]:
    """Remove fields whose value is None, empty string, or empty list."""
    return {
        k: v
        for k, v in raw_fields.items()
        if isinstance(v, dict) and v.get("value") not in (None, "", [])
    }


class PartnerDocumentService:
    """Fetches completed extraction records and enriches them with SAS URLs."""

    def __init__(
        self,
        content_repo: UploadContentRepository,
        blob_storage: BlobStorageClient,
    ) -> None:
        self._content_repo = content_repo
        self._blob_storage = blob_storage

    async def get_partner_documents(self, partner_id: str) -> dict[str, Any]:
        """Return all completed documents for a partner with download URLs."""
        extractions = await self._content_repo.get_completed_for_partner(partner_id)

        # Collect blob names for batch SAS generation
        blob_names = [doc["blobName"] for doc in extractions if doc.get("blobName")]
        sas_map = await self._blob_storage.generate_sas_urls_batch(blob_names) if blob_names else {}

        documents: list[dict[str, Any]] = []
        for doc in extractions:
            documents.append(
                {
                    "fileMetadataId": doc.get("fileMetadataId", ""),
                    "originalFileName": doc.get("originalFileName", ""),
                    "contentType": doc.get("contentType", ""),
                    "blobUrl": sas_map.get(doc.get("blobName", ""))
                    if doc.get("blobName")
                    else None,
                    "fileType": doc.get("fileType"),
                    "status": doc.get("status", "completed"),
                    "fields": _filter_fields(doc.get("fields") or {}),
                    "markdown": doc.get("markdown"),
                    "pageCount": doc.get("pageCount"),
                    "extractedAt": doc.get("extractedAt"),
                }
            )

        return {"documents": documents}
