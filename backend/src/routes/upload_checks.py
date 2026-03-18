"""Upload-checks route — cross-document validation reports."""

import hmac
import logging
from typing import Any

from fastapi import APIRouter, Depends, Header, Request

from src.config import get_settings
from src.dependencies import (
    get_access_control_service,
    get_upload_check_service,
    require_capability,
)
from src.exceptions import ForbiddenError
from src.middleware.auth_policy import AuthUser, get_current_user
from src.schemas.upload_check import (
    UploadCheckBatchRequest,
    UploadCheckBatchResponse,
    UploadCheckResponse,
)
from src.services.security.access_control import AccessControlService
from src.services.upload_check.upload_check_service import UploadCheckService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/upload-checks", tags=["upload-checks"])


@router.get("/{partner_id}", response_model=UploadCheckResponse)
async def get_upload_check(
    partner_id: str,
    user: AuthUser = Depends(require_capability("partners:view")),
    service: UploadCheckService = Depends(get_upload_check_service),
) -> dict[str, Any]:
    """Return the latest validation report for a partner (or not_found sentinel)."""
    return await service.get_report(partner_id)


def _is_valid_service_key(provided: str | None) -> bool:
    """Check whether the X-Service-Key header matches SCHEDULER_STATIC_KEY."""
    configured = get_settings().scheduler_static_key.get_secret_value()
    if not configured or not provided:
        return False
    return hmac.compare_digest(provided, configured)


@router.post("", response_model=UploadCheckBatchResponse)
async def trigger_upload_check(
    body: UploadCheckBatchRequest,
    request: Request,
    service_key: str | None = Header(default=None, alias="X-Service-Key"),
    service: UploadCheckService = Depends(get_upload_check_service),
    access_control: AccessControlService = Depends(get_access_control_service),
) -> dict[str, Any]:
    """Trigger cross-document validation for one or more partners.

    Accepts either user auth (``partners:view`` capability) or a service key
    (``X-Service-Key`` header matching ``SCHEDULER_STATIC_KEY``).  Logic Apps
    and other machine callers use the service-key path.
    """
    # Path 1: service-key auth (Logic App / machine callers)
    if _is_valid_service_key(service_key):
        logger.info("upload_check_trigger_via_service_key partner_count=%d", len(body.partner_ids))
        results = await service.run_checks_batch(body.partner_ids, actor_id="service")
        return {"results": results}

    # Path 2: user auth (frontend / human callers)
    user = await get_current_user(request)
    if not await access_control.is_allowed(user, "partners:view"):
        raise ForbiddenError("Missing capability: partners:view")

    results = await service.run_checks_batch(body.partner_ids, actor_id=user.user_id)
    return {"results": results}
