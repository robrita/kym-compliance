"""Upload-checks route — cross-document validation reports."""

from typing import Any

from fastapi import APIRouter, Depends

from src.dependencies import get_upload_check_service, require_capability
from src.middleware.auth_policy import AuthUser
from src.schemas.upload_check import (
    UploadCheckBatchRequest,
    UploadCheckBatchResponse,
    UploadCheckResponse,
)
from src.services.upload_check.upload_check_service import UploadCheckService

router = APIRouter(prefix="/upload-checks", tags=["upload-checks"])


@router.get("/{partner_id}", response_model=UploadCheckResponse)
async def get_upload_check(
    partner_id: str,
    user: AuthUser = Depends(require_capability("partners:view")),
    service: UploadCheckService = Depends(get_upload_check_service),
) -> dict[str, Any]:
    """Return the latest validation report for a partner (or not_found sentinel)."""
    return await service.get_report(partner_id)


@router.post("", response_model=UploadCheckBatchResponse)
async def trigger_upload_check(
    body: UploadCheckBatchRequest,
    user: AuthUser = Depends(require_capability("partners:view")),
    service: UploadCheckService = Depends(get_upload_check_service),
) -> dict[str, Any]:
    """Trigger (or re-trigger) cross-document validation for one or more partners."""
    results = await service.run_checks_batch(body.partner_ids, actor_id=user.user_id)
    return {"results": results}
