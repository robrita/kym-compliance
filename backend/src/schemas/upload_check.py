"""Upload-check (validation report) request/response schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

UploadCheckStatus = Literal["completed", "partial", "failed", "not_found"]
ValidationVerdict = Literal["consistent", "inconsistent"]


# ---------------------------------------------------------------------------
# API request models
# ---------------------------------------------------------------------------


class UploadCheckBatchRequest(BaseModel):
    """Request body for batch upload-check trigger."""

    partner_ids: list[str] = Field(alias="partnerIds", min_length=1, max_length=50)

    model_config = {"populate_by_name": True}


# ---------------------------------------------------------------------------
# API response models (camelCase aliases — serialised to frontend)
# ---------------------------------------------------------------------------


class FieldReferenceResponse(BaseModel):
    """Single field reference within a validation finding."""

    file_name: str = Field(alias="fileName")
    field_name: str = Field(alias="fieldName")
    field_value: str = Field(alias="fieldValue")

    model_config = {"populate_by_name": True}


class ValidationFindingResponse(BaseModel):
    """Per-category validation result."""

    category: str
    verdict: ValidationVerdict
    explanation: str
    references: list[FieldReferenceResponse] = Field(default_factory=list)

    model_config = {"populate_by_name": True}


class DocumentSummaryResponse(BaseModel):
    """Metadata for a validated document."""

    file_name: str = Field(alias="fileName")
    file_metadata_id: str = Field(alias="fileMetadataId")
    field_count: int = Field(alias="fieldCount")

    model_config = {"populate_by_name": True}


class UploadCheckResponse(BaseModel):
    """Full validation report API response."""

    partner_id: str = Field(alias="partnerId")
    status: UploadCheckStatus
    overall_verdict: ValidationVerdict | None = Field(default=None, alias="overallVerdict")
    findings: list[ValidationFindingResponse] = Field(default_factory=list)
    summary: str | None = None
    detailed_analysis: str | None = Field(default=None, alias="detailedAnalysis")
    document_count: int = Field(default=0, alias="documentCount")
    documents: list[DocumentSummaryResponse] = Field(default_factory=list)
    error_message: str | None = Field(default=None, alias="errorMessage")
    created_at: datetime | None = Field(default=None, alias="createdAt")
    updated_at: datetime | None = Field(default=None, alias="updatedAt")

    model_config = {"populate_by_name": True}


class UploadCheckBatchResponse(BaseModel):
    """Batch response wrapping results for multiple partners."""

    results: list[UploadCheckResponse]


# ---------------------------------------------------------------------------
# Internal LLM response models (snake_case — matches OpenAI JSON schema)
# ---------------------------------------------------------------------------


class LLMFieldReference(BaseModel):
    """Field reference as returned by the LLM."""

    file_name: str
    field_name: str
    field_value: str


class LLMValidationFinding(BaseModel):
    """Single finding as returned by the LLM."""

    category: str
    verdict: ValidationVerdict
    explanation: str
    references: list[LLMFieldReference] = Field(default_factory=list)


class LLMValidationResponse(BaseModel):
    """Full LLM structured output for document cross-validation."""

    overall_verdict: ValidationVerdict
    findings: list[LLMValidationFinding] = Field(default_factory=list)
    summary: str
    detailed_analysis: str
