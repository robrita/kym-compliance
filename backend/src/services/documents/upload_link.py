"""Upload link generation service (scoped Google Drive upload URL)."""

from datetime import UTC, datetime, timedelta
from typing import Any

from src.integrations.google_drive.client import GoogleDriveClient
from src.integrations.google_drive.folder_manager import FolderManager


class UploadLinkService:
    """Generate scoped Google Drive upload links for merchant submissions."""

    def __init__(self, drive_client: GoogleDriveClient, folder_manager: FolderManager) -> None:
        self._drive = drive_client
        self._folder_manager = folder_manager

    async def generate_upload_link(
        self,
        merchant_id: str,
        case_id: str,
        file_name: str,
        mime_type: str,
    ) -> dict[str, Any]:
        """Create a file placeholder and return an upload URL with expiry.

        Returns dict with uploadUrl, googleDriveFileId, expiresAt.
        """
        folder_id = await self._folder_manager.get_active_folder_id(merchant_id, case_id)

        # Create file placeholder in Google Drive
        result = await self._drive.create_file_placeholder(file_name, mime_type, folder_id)
        file_id = result["id"]
        web_link = result.get("webViewLink", "")

        expires_at = datetime.now(UTC) + timedelta(hours=1)

        return {
            "uploadUrl": web_link or f"https://drive.google.com/file/d/{file_id}/edit",
            "googleDriveFileId": file_id,
            "expiresAt": expires_at.isoformat(),
        }
