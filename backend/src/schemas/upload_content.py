"""Upload-content (partner documents) request/response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class FieldValue(BaseModel):
    """Single extracted field value with confidence and type metadata."""

    value: Any
    confidence: float | None = None
    type: str

    model_config = {"populate_by_name": True}


class PartnerDocumentResponse(BaseModel):
    """Single extracted document for a partner (from upload-content container)."""

    file_metadata_id: str = Field(alias="fileMetadataId")
    original_file_name: str = Field(alias="originalFileName")
    content_type: str = Field(alias="contentType")
    blob_url: str | None = Field(default=None, alias="blobUrl")
    file_type: str | None = Field(default=None, alias="fileType")
    status: str
    fields: dict[str, FieldValue] = Field(default_factory=dict)
    markdown: str | None = None
    page_count: int | None = Field(default=None, alias="pageCount")
    extracted_at: datetime | None = Field(default=None, alias="extractedAt")

    model_config = {"populate_by_name": True}


class PartnerDocumentsListResponse(BaseModel):
    """Response wrapper for the partner documents endpoint."""

    documents: list[PartnerDocumentResponse]

    model_config = {"populate_by_name": True}
