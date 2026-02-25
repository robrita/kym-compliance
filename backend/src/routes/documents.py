"""Documents route — upload, validate, version history."""

from datetime import UTC
from typing import Any

from fastapi import APIRouter, Depends

from src.dependencies import get_case_repo, get_document_repo, get_tenant_guard
from src.exceptions import NotFoundError
from src.middleware.auth_policy import AuthUser, get_current_user
from src.middleware.tenant_scope import TenantScopeGuard
from src.repositories.case import CaseRepository
from src.repositories.document import DocumentRepository
from src.schemas.document import UploadLinkRequest
from src.services.documents.validation import DocumentValidationService

router = APIRouter(prefix="/cases/{case_id}/documents", tags=["documents"])


async def _get_case_or_404(case_id: str, case_repo: CaseRepository) -> dict[str, Any]:
    results = await case_repo.query(
        "SELECT * FROM c WHERE c.caseId = @caseId",
        parameters=[{"name": "@caseId", "value": case_id}],
    )
    if not results:
        raise NotFoundError(f"Case {case_id} not found")
    return results[0]


@router.post("/upload-link")
async def generate_upload_link(
    case_id: str,
    body: UploadLinkRequest,
    user: AuthUser = Depends(get_current_user),
    case_repo: CaseRepository = Depends(get_case_repo),
    tenant_guard: TenantScopeGuard = Depends(get_tenant_guard),
) -> dict[str, Any]:
    """Generate a secure Google Drive upload link for merchant."""
    case = await _get_case_or_404(case_id, case_repo)
    tenant_guard.enforce(user, case["merchantId"])

    # In production, uses GoogleDriveClient + FolderManager
    # For now, return placeholder response
    from datetime import datetime, timedelta

    return {
        "uploadUrl": f"https://drive.google.com/upload/{case_id}/{body.file_name}",
        "googleDriveFileId": f"gdrive-{case_id}-{body.file_name}",
        "expiresAt": (datetime.now(UTC) + timedelta(hours=1)).isoformat(),
    }


@router.get("")
async def list_documents(
    case_id: str,
    user: AuthUser = Depends(get_current_user),
    case_repo: CaseRepository = Depends(get_case_repo),
    tenant_guard: TenantScopeGuard = Depends(get_tenant_guard),
    doc_repo: DocumentRepository = Depends(get_document_repo),
) -> list[dict[str, Any]]:
    """List document submissions with version history for a case."""
    case = await _get_case_or_404(case_id, case_repo)
    tenant_guard.enforce(user, case["merchantId"])
    return await doc_repo.get_by_case_id(case_id)


@router.post("/validate")
async def validate_documents(
    case_id: str,
    user: AuthUser = Depends(get_current_user),
    case_repo: CaseRepository = Depends(get_case_repo),
    tenant_guard: TenantScopeGuard = Depends(get_tenant_guard),
    doc_repo: DocumentRepository = Depends(get_document_repo),
) -> dict[str, Any]:
    """Run document completeness and consistency validation."""
    case = await _get_case_or_404(case_id, case_repo)
    tenant_guard.enforce(user, case["merchantId"])

    validation_service = DocumentValidationService(doc_repo)
    return await validation_service.validate(case_id)
