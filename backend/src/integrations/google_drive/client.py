"""Google Drive API client with async aiohttp — serverless-safe (no file I/O)."""

import json
import logging
from typing import Any

import aiohttp
from google.oauth2 import service_account

logger = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/drive"]
DRIVE_API_BASE = "https://www.googleapis.com/drive/v3"
DRIVE_UPLOAD_BASE = "https://www.googleapis.com/upload/drive/v3"


class GoogleDriveClient:
    """Async Google Drive API client using aiohttp. Loads credentials from JSON string in memory."""

    def __init__(self, credentials_json: str) -> None:
        self._credentials = service_account.Credentials.from_service_account_info(  # type: ignore[no-untyped-call]
            json.loads(credentials_json), scopes=SCOPES
        )
        self._session: aiohttp.ClientSession | None = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session

    async def _get_headers(self) -> dict[str, str]:
        """Return auth headers, refreshing token if needed."""
        if not self._credentials.valid:
            from google.auth.transport import _http_client  # noqa: F811

            self._credentials.refresh(_http_client.Request())
        return {"Authorization": f"Bearer {self._credentials.token}"}

    async def close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()

    async def create_file_placeholder(
        self, name: str, mime_type: str, folder_id: str
    ) -> dict[str, Any]:
        """Create an empty file placeholder in Google Drive and return metadata."""
        session = await self._get_session()
        headers = await self._get_headers()
        headers["Content-Type"] = "application/json"

        file_metadata = {
            "name": name,
            "mimeType": mime_type,
            "parents": [folder_id],
        }

        async with session.post(
            f"{DRIVE_API_BASE}/files",
            headers=headers,
            params={"fields": "id,webViewLink"},
            json=file_metadata,
        ) as resp:
            resp.raise_for_status()
            result: dict[str, Any] = await resp.json()
            return result

    async def get_file_metadata(self, file_id: str) -> dict[str, Any]:
        """Get file metadata including size and revision info."""
        session = await self._get_session()
        headers = await self._get_headers()

        async with session.get(
            f"{DRIVE_API_BASE}/files/{file_id}",
            headers=headers,
            params={"fields": "id,name,mimeType,size,headRevisionId"},
        ) as resp:
            resp.raise_for_status()
            meta: dict[str, Any] = await resp.json()
            return meta

    async def get_revisions(self, file_id: str) -> list[dict[str, Any]]:
        """List revisions for a file."""
        session = await self._get_session()
        headers = await self._get_headers()

        async with session.get(
            f"{DRIVE_API_BASE}/files/{file_id}/revisions",
            headers=headers,
        ) as resp:
            resp.raise_for_status()
            result: dict[str, Any] = await resp.json()
            return list(result.get("revisions", []))

    async def set_read_only(self, file_id: str) -> None:
        """Set a file to read-only by adding content restriction."""
        session = await self._get_session()
        headers = await self._get_headers()
        headers["Content-Type"] = "application/json"

        async with session.patch(
            f"{DRIVE_API_BASE}/files/{file_id}",
            headers=headers,
            json={"contentRestrictions": [{"readOnly": True, "reason": "Archived"}]},
        ) as resp:
            resp.raise_for_status()
