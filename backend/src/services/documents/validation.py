"""Document completeness validation service."""

from typing import Any

from src.repositories.document import DocumentRepository

# Required document types for Re-KYM compliance
REQUIRED_DOCUMENT_TYPES = [
    "government_id",
    "business_registration",
    "proof_of_address",
]


class DocumentValidationService:
    """Validate document completeness and consistency."""

    def __init__(self, doc_repo: DocumentRepository) -> None:
        self._doc_repo = doc_repo

    async def validate(self, case_id: str) -> dict[str, Any]:
        """Run completeness validation on all documents for a case.

        Returns dict with status and findings list.
        """
        documents = await self._doc_repo.get_by_case_id(case_id)
        findings: list[str] = []

        if not documents:
            return {
                "status": "incomplete",
                "findings": ["No documents submitted"],
            }

        # Check for zero-byte files
        for doc in documents:
            if doc.get("fileSizeBytes", 0) == 0:
                findings.append(f"Document '{doc.get('fileName', 'unknown')}' has zero file size")

        # Check MIME type validity
        allowed_mimes = {"application/pdf", "image/jpeg", "image/png"}
        for doc in documents:
            if doc.get("mimeType") not in allowed_mimes:
                findings.append(
                    f"Document '{doc.get('fileName', 'unknown')}' has unsupported "
                    f"type: {doc.get('mimeType')}"
                )

        if findings:
            return {"status": "invalid", "findings": findings}

        return {"status": "complete", "findings": []}
