"""Document Intelligence — validation rules for document completeness."""

import logging
from typing import Any

logger = logging.getLogger(__name__)


class ValidationRules:
    """Rule engine for document validation.

    Provides AI-assistive validation checks on submitted documents.
    All validation results are advisory — final decisions require human approval.
    """

    # MIME types considered valid for compliance documents
    VALID_MIME_TYPES = frozenset(
        {
            "application/pdf",
            "image/jpeg",
            "image/png",
            "image/tiff",
            "application/msword",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        }
    )

    MIN_FILE_SIZE_BYTES = 1024  # 1 KB minimum (reject empty/stub files)
    MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB maximum

    def validate_document(self, document: dict[str, Any]) -> list[str]:
        """Run all validation rules against a document submission.

        Returns list of findings (empty = valid).
        """
        findings: list[str] = []

        mime_type = document.get("mimeType", "")
        file_size = document.get("fileSizeBytes", 0)
        file_name = document.get("fileName", "")

        # MIME type check
        if mime_type not in self.VALID_MIME_TYPES:
            findings.append(
                f"Invalid file type: {mime_type}. Accepted types: PDF, JPEG, PNG, TIFF, DOC, DOCX"
            )

        # File size check
        if file_size < self.MIN_FILE_SIZE_BYTES:
            findings.append(
                f"File too small ({file_size} bytes). Minimum: {self.MIN_FILE_SIZE_BYTES} bytes"
            )
        elif file_size > self.MAX_FILE_SIZE_BYTES:
            findings.append(
                f"File too large ({file_size} bytes). Maximum: {self.MAX_FILE_SIZE_BYTES} bytes"
            )

        # File name check
        if not file_name or file_name.isspace():
            findings.append("File name is empty or blank")

        return findings

    def assess_completeness(
        self,
        submitted_types: list[str],
        required_types: list[str],
    ) -> dict[str, Any]:
        """Assess whether all required document types have been submitted.

        Returns completeness assessment with missing types.
        """
        submitted_set = set(submitted_types)
        required_set = set(required_types)
        missing = required_set - submitted_set

        status = "complete" if not missing else "incomplete"

        return {
            "status": status,
            "submittedCount": len(submitted_set),
            "requiredCount": len(required_set),
            "missingTypes": sorted(missing),
        }
