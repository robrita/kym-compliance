"""Archive package service — immutable lock, manifest, Google Drive read-only."""

import asyncio
import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from src.integrations.google_drive.client import GoogleDriveClient
from src.integrations.google_drive.folder_manager import FolderManager
from src.repositories.archive import ArchiveRepository
from src.repositories.audit import AuditEventRepository
from src.repositories.document import DocumentRepository

logger = logging.getLogger(__name__)

RETENTION_YEARS = 7


class ArchivePackageService:
    """Creates immutable archive packages for completed cases.

    Archives include: audit event count, document version count,
    Google Drive folder reference (set to read-only), and 7-year retention date.
    """

    def __init__(
        self,
        archive_repo: ArchiveRepository,
        audit_repo: AuditEventRepository,
        document_repo: DocumentRepository,
        drive_client: GoogleDriveClient | None = None,
        folder_manager: FolderManager | None = None,
    ) -> None:
        self._archive_repo = archive_repo
        self._audit_repo = audit_repo
        self._document_repo = document_repo
        self._drive_client = drive_client
        self._folder_manager = folder_manager

    async def _lock_drive_file(self, file_id: str) -> None:
        """Lock a single Drive file to read-only, logging failures."""
        try:
            await self._drive_client.set_read_only(file_id)  # type: ignore[union-attr]
        except Exception:
            logger.warning("Failed to lock Drive file %s", file_id)

    async def create_archive(self, case_id: str, merchant_id: str) -> dict[str, Any]:
        """Create an immutable archive package for a completed case."""
        # Check if archive already exists
        existing = await self._archive_repo.get_by_case_id(case_id)
        if existing:
            return existing

        now = datetime.now(UTC)
        archive_id = str(uuid.uuid4())

        # Gather counts + documents in parallel
        audit_count, doc_count, documents = await asyncio.gather(
            self._audit_repo.count_events(case_id),
            self._document_repo.count_versions(case_id),
            self._document_repo.get_by_case_id(case_id),
        )

        # Get or create archive folder reference
        artifact_ref = f"archive/{merchant_id}/{case_id}"
        if self._folder_manager:
            artifact_ref = await self._folder_manager.get_archive_folder_id(merchant_id, case_id)

        # Lock Google Drive documents to read-only in parallel
        if self._drive_client:
            lock_tasks = [
                self._lock_drive_file(doc["storageObjectRef"])
                for doc in documents
                if doc.get("storageObjectRef")
            ]
            if lock_tasks:
                await asyncio.gather(*lock_tasks)

        package = {
            "id": archive_id,
            "archiveId": archive_id,
            "caseId": case_id,
            "lockedAt": now.isoformat(),
            "retentionUntil": (now + timedelta(days=365 * RETENTION_YEARS)).isoformat(),
            "artifactManifestRef": artifact_ref,
            "auditEventCount": audit_count,
            "documentVersionCount": doc_count,
        }

        return await self._archive_repo.create_package(package)
