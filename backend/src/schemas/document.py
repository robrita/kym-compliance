"""Document API request/response schemas."""

from datetime import datetime

from pydantic import BaseModel, Field


class UploadLinkRequest(BaseModel):
    """Request a secure Google Drive upload link."""

    file_name: str = Field(alias="fileName")
    mime_type: str = Field(alias="mimeType")

    model_config = {"populate_by_name": True}


class UploadLinkResponse(BaseModel):
    """Response with Google Drive upload URL and metadata."""

    upload_url: str = Field(alias="uploadUrl")
    google_drive_file_id: str = Field(alias="googleDriveFileId")
    expires_at: datetime = Field(alias="expiresAt")

    model_config = {"populate_by_name": True}


class DocumentSubmissionResponse(BaseModel):
    """Document submission in API responses."""

    submission_id: str = Field(alias="submissionId")
    case_id: str = Field(alias="caseId")
    version_number: int = Field(alias="versionNumber")
    completeness_status: str = Field(alias="completenessStatus")
    storage_object_ref: str = Field(alias="storageObjectRef")
    file_name: str = Field(alias="fileName")
    mime_type: str = Field(alias="mimeType")
    file_size_bytes: int = Field(alias="fileSizeBytes")
    submitted_at: datetime = Field(alias="submittedAt")
    validation_findings: list[str] | None = Field(default=None, alias="validationFindings")

    model_config = {"populate_by_name": True, "from_attributes": True}


class ValidationResult(BaseModel):
    """Result of document validation."""

    status: str = Field(description="complete | incomplete | invalid")
    findings: list[str] = Field(default_factory=list)
