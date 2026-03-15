"""Azure Blob Storage client — SAS URL generation via Entra ID user-delegation keys.

Uses DefaultAzureCredential (no account keys). Requires 'Storage Blob Delegator'
and 'Storage Blob Data Contributor' RBAC roles on the storage account.

See backend/data/blob-storage-guide.md for full reference.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from urllib.parse import quote

from azure.core.exceptions import HttpResponseError
from azure.identity.aio import DefaultAzureCredential
from azure.storage.blob import BlobSasPermissions, generate_blob_sas
from azure.storage.blob.aio import BlobServiceClient

logger = logging.getLogger(__name__)


class BlobStorageClient:
    """Thin wrapper around Azure Blob Storage for SAS URL generation.

    Designed as a singleton — create once at app startup, close on shutdown.
    When ``account_url`` is empty the client operates in **stub mode** and
    returns ``None`` for all SAS URL requests (safe for local dev without Azure).
    """

    def __init__(self, account_url: str, container_name: str) -> None:
        self._account_url = account_url.rstrip("/") if account_url else ""
        self._container_name = container_name
        self._credential: DefaultAzureCredential | None = None
        self._service_client: BlobServiceClient | None = None

        if self._account_url:
            self._credential = DefaultAzureCredential()
            self._service_client = BlobServiceClient(
                account_url=self._account_url,
                credential=self._credential,
            )
            # Extract account name from URL: https://<account>.blob.core.windows.net/
            self._account_name = self._account_url.split("//")[1].split(".")[0]
        else:
            self._account_name = ""
            logger.warning(
                "BLOB_STORAGE_ACCOUNT_URL is empty — blob SAS generation disabled (stub mode)",
                extra={
                    "correlationId": "startup",
                    "method": "-",
                    "path": "blob_storage",
                    "status": 200,
                    "durationMs": 0.0,
                },
            )

    @property
    def is_available(self) -> bool:
        """True when a real blob storage account is configured."""
        return self._service_client is not None

    async def generate_sas_url(
        self,
        blob_name: str,
        *,
        expiry_minutes: int = 30,
    ) -> str | None:
        """Generate a read-only user-delegation SAS URL for a single blob.

        Returns ``None`` in stub mode (no account URL configured).
        """
        if not self._service_client:
            return None

        now = datetime.now(UTC)
        expiry = now + timedelta(minutes=expiry_minutes)
        try:
            delegation_key = await self._service_client.get_user_delegation_key(
                key_start_time=now,
                key_expiry_time=expiry,
            )
        except HttpResponseError:
            logger.warning(
                "Failed to obtain user delegation key — missing 'Storage Blob Delegator' role? "
                "Falling back to unsigned blob URL.",
                exc_info=True,
            )
            encoded_blob = quote(blob_name, safe="/")
            return f"{self._account_url}/{self._container_name}/{encoded_blob}"
        sas_token = generate_blob_sas(
            account_name=self._account_name,
            container_name=self._container_name,
            blob_name=blob_name,
            user_delegation_key=delegation_key,
            permission=BlobSasPermissions(read=True),
            expiry=expiry,
            start=now,
        )
        encoded_blob = quote(blob_name, safe="/")
        return f"{self._account_url}/{self._container_name}/{encoded_blob}?{sas_token}"

    async def generate_sas_urls_batch(
        self,
        blob_names: list[str],
        *,
        expiry_minutes: int = 30,
    ) -> dict[str, str | None]:
        """Generate SAS URLs for multiple blobs using a single delegation key.

        Returns a mapping of ``blob_name → sas_url``. In stub mode every value
        is ``None``.
        """
        if not self._service_client or not blob_names:
            return dict.fromkeys(blob_names)

        now = datetime.now(UTC)
        expiry = now + timedelta(minutes=expiry_minutes)

        # Single network call for the delegation key — reused for all blobs.
        try:
            delegation_key = await self._service_client.get_user_delegation_key(
                key_start_time=now,
                key_expiry_time=expiry,
            )
        except HttpResponseError:
            logger.warning(
                "Failed to obtain user delegation key — missing 'Storage Blob Delegator' role? "
                "Falling back to unsigned blob URLs.",
                exc_info=True,
            )
            # Return direct blob URLs without SAS tokens.
            # These work when the caller has Entra ID 'Storage Blob Data Reader'
            # or the container allows public/anonymous access.
            return {
                name: f"{self._account_url}/{self._container_name}/{quote(name, safe='/')}"
                for name in blob_names
            }

        result: dict[str, str | None] = {}
        for blob_name in blob_names:
            sas_token = generate_blob_sas(
                account_name=self._account_name,
                container_name=self._container_name,
                blob_name=blob_name,
                user_delegation_key=delegation_key,
                permission=BlobSasPermissions(read=True),
                expiry=expiry,
                start=now,
            )
            encoded_blob = quote(blob_name, safe="/")
            result[blob_name] = (
                f"{self._account_url}/{self._container_name}/{encoded_blob}?{sas_token}"
            )
        return result

    async def close(self) -> None:
        """Release underlying HTTP connections."""
        if self._service_client:
            await self._service_client.close()
        if self._credential:
            await self._credential.close()
