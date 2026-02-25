"""Document versioning service (monotonic counter + Drive revisions API)."""

import uuid
from datetime import UTC, datetime
from typing import Any

from src.integrations.google_drive.client import GoogleDriveClient
from src.repositories.document import DocumentRepository


class DocumentVersioningService:
    """Manage document version numbering and Drive revision tracking."""

    def __init__(
        self,
        doc_repo: DocumentRepository,
        drive_client: GoogleDriveClient,
    ) -> None:
        self._doc_repo = doc_repo
        self._drive = drive_client

    async def create_submission(
        self,
        case_id: str,
        merchant_id: str,
        file_id: str,
        file_name: str,
        mime_type: str,
    ) -> dict[str, Any]:
        """Create a new document submission with monotonic version number."""
        current_version = await self._doc_repo.get_latest_version_number(case_id)
        new_version = current_version + 1

        # Get file metadata from Google Drive (async)
        try:
            file_meta = await self._drive.get_file_metadata(file_id)
            file_size = int(file_meta.get("size", 0))
            revision_id = file_meta.get("headRevisionId")
        except Exception:
            file_size = 0
            revision_id = None

        submission_id = str(uuid.uuid4())
        now = datetime.now(UTC).isoformat()

        doc = {
            "id": submission_id,
            "submissionId": submission_id,
            "caseId": case_id,
            "merchantId": merchant_id,
            "submittedByMerchantId": merchant_id,
            "versionNumber": new_version,
            "completenessStatus": "incomplete",
            "storageObjectRef": file_id,
            "googleDriveRevisionId": revision_id,
            "fileName": file_name,
            "mimeType": mime_type,
            "fileSizeBytes": file_size,
            "submittedAt": now,
            "validationFindings": None,
        }

        return await self._doc_repo.create(doc)
