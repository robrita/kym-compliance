"""Service for fetching partner documents from upload-content with SAS URLs."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from src.lib.blob_storage import BlobStorageClient
    from src.repositories.upload_content import UploadContentRepository

logger = logging.getLogger(__name__)


def _parse_entity(raw: str) -> dict[str, str]:
    """Parse ``"key=value"`` entity string into ``{"key": ..., "value": ...}``.

    Falls back to ``key=""`` when there is no ``=`` separator.
    """
    if "=" in raw:
        k, v = raw.split("=", 1)
        return {"key": k.strip(), "value": v.strip()}
    return {"key": raw.strip(), "value": ""}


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
            entities = [_parse_entity(e) for e in (doc.get("entities") or []) if isinstance(e, str)]

            documents.append(
                {
                    "fileMetadataId": doc.get("fileMetadataId", ""),
                    "originalFileName": doc.get("originalFileName", ""),
                    "contentType": doc.get("contentType", ""),
                    "blobUrl": sas_map.get(doc.get("blobName", ""))
                    if doc.get("blobName")
                    else None,
                    "docType": doc.get("docType"),
                    "fileType": doc.get("fileType"),
                    "status": doc.get("status", "completed"),
                    "entities": entities,
                    "markdown": doc.get("markdown"),
                    "pageCount": doc.get("pageCount"),
                    "extractedAt": doc.get("extractedAt"),
                }
            )

        return {"documents": documents}
