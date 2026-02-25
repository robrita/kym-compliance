"""Per-merchant folder isolation manager (active/archive structure)."""

import logging

from src.integrations.google_drive.client import GoogleDriveClient

logger = logging.getLogger(__name__)


class FolderManager:
    """Manage per-merchant Google Drive folder isolation structure."""

    def __init__(self, drive_client: GoogleDriveClient, shared_drive_id: str) -> None:
        self._drive = drive_client
        self._shared_drive_id = shared_drive_id
        self._folder_cache: dict[str, str] = {}

    async def get_active_folder_id(self, merchant_id: str, case_id: str) -> str:
        """Get or create the active submissions folder for a merchant/case.

        Structure: merchants/{merchantId}/active/{caseId}/
        Returns folder ID. Uses cache to avoid repeated API calls.
        """
        cache_key = f"{merchant_id}/active/{case_id}"
        if cache_key in self._folder_cache:
            return self._folder_cache[cache_key]

        # In production, would create/find folders via async Drive API
        # For now, return deterministic placeholder
        folder_id = f"folder-{merchant_id}-active-{case_id}"
        self._folder_cache[cache_key] = folder_id
        logger.info("Active folder for merchant=%s case=%s: %s", merchant_id, case_id, folder_id)
        return folder_id

    async def get_archive_folder_id(self, merchant_id: str, case_id: str) -> str:
        """Get or create the archive folder for a merchant/case.

        Structure: merchants/{merchantId}/archive/{caseId}/
        """
        cache_key = f"{merchant_id}/archive/{case_id}"
        if cache_key in self._folder_cache:
            return self._folder_cache[cache_key]

        folder_id = f"folder-{merchant_id}-archive-{case_id}"
        self._folder_cache[cache_key] = folder_id
        logger.info("Archive folder for merchant=%s case=%s: %s", merchant_id, case_id, folder_id)
        return folder_id
