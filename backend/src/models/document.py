"""DocumentSubmission Pydantic model."""

from datetime import datetime

from pydantic import BaseModel, Field


class DocumentSubmission(BaseModel):
    """Document submission with Google Drive storage reference."""

    id: str = Field(description="Cosmos DB document ID = submissionId")
    submission_id: str = Field(alias="submissionId")
    case_id: str = Field(alias="caseId")
    merchant_id: str = Field(alias="merchantId")
    submitted_by_merchant_id: str = Field(alias="submittedByMerchantId")
    version_number: int = Field(alias="versionNumber")
    completeness_status: str = Field(
        alias="completenessStatus",
        description="complete | incomplete | invalid",
    )
    storage_object_ref: str = Field(alias="storageObjectRef", description="Google Drive file ID")
    google_drive_revision_id: str | None = Field(default=None, alias="googleDriveRevisionId")
    file_name: str = Field(alias="fileName")
    mime_type: str = Field(alias="mimeType")
    file_size_bytes: int = Field(alias="fileSizeBytes")
    submitted_at: datetime = Field(alias="submittedAt")
    validation_findings: list[str] | None = Field(default=None, alias="validationFindings")

    model_config = {"populate_by_name": True}
