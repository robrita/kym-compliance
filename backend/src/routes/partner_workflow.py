"""Partner POC confirmation workflow routes."""

from typing import Any

from fastapi import APIRouter, Depends, Header, Query, Request

from src.dependencies import (
    get_access_control_service,
    get_partner_confirmation_service,
    require_capability,
    require_compliance_or_admin_role,
)
from src.exceptions import ForbiddenError
from src.middleware.auth_policy import AuthUser
from src.schemas.partner_workflow import (
    ComplianceConfirmRequest,
    ComplianceReturnRequest,
    PartnerNominationRequest,
    SubmitPartnerFeedbackRequest,
)
from src.services.partners.confirmation_service import PartnerConfirmationService
from src.services.security.access_control import AccessControlService

router = APIRouter(prefix="/partners/workflow", tags=["partner-workflow"])


@router.get("/tasks")
async def list_tasks_for_manager(
    email: str | None = None,
    status: str | None = None,
    account_manager_name: str | None = Query(None, alias="accountManagerName"),
    offset: int = 0,
    limit: int = 50,
    user: AuthUser = Depends(require_capability("partners:view")),
    service: PartnerConfirmationService = Depends(get_partner_confirmation_service),
) -> dict[str, Any]:
    """List confirmation tasks with optional filters and pagination."""
    return await service.list_tasks_paginated(
        offset=offset,
        limit=limit,
        status=status,
        email=email,
        account_manager_name=account_manager_name,
    )


@router.post("/nominate")
async def nominate_partners(
    request: Request,
    body: PartnerNominationRequest,
    user: AuthUser = Depends(require_compliance_or_admin_role),
    service: PartnerConfirmationService = Depends(get_partner_confirmation_service),
) -> dict[str, Any]:
    """Nominate selected partners for account manager confirmation."""
    base_url = request.headers.get("origin") or str(request.base_url).rstrip("/")
    return await service.nominate_partners(body, user.user_id, base_url=base_url)


@router.get("/tasks/{task_id}")
async def get_task_for_manager(
    task_id: str,
    token: str | None = Query(default=None),
    user: AuthUser = Depends(require_capability("partners:view")),
    service: PartnerConfirmationService = Depends(get_partner_confirmation_service),
    access_control: AccessControlService = Depends(get_access_control_service),
) -> dict[str, Any]:
    """Get task details. Token required for account managers; admin/compliance can omit."""
    if token:
        return await service.get_task_for_manager(task_id, token)
    if not await access_control.is_allowed(user, "configuration:view"):
        raise ForbiddenError("Token is required for non-admin users")
    return await service.get_task_for_admin(task_id)


@router.post("/tasks/{task_id}/feedback")
async def submit_feedback(
    task_id: str,
    body: SubmitPartnerFeedbackRequest,
    user: AuthUser = Depends(require_capability("partners:view")),
    service: PartnerConfirmationService = Depends(get_partner_confirmation_service),
) -> dict[str, Any]:
    """Submit granular feedback per partner."""
    return await service.submit_feedback(task_id, body.token, user.user_id, body.feedback_items)


@router.post("/tasks/{task_id}/return")
async def return_to_account_manager(
    request: Request,
    task_id: str,
    body: ComplianceReturnRequest,
    user: AuthUser = Depends(require_capability("configuration:view")),
    service: PartnerConfirmationService = Depends(get_partner_confirmation_service),
) -> dict[str, Any]:
    """Return task back to account manager with questions."""
    base_url = request.headers.get("origin") or str(request.base_url).rstrip("/")
    return await service.return_to_manager(task_id, user.user_id, body, base_url=base_url)


@router.post("/tasks/{task_id}/confirm")
async def confirm_partner_updates(
    task_id: str,
    body: ComplianceConfirmRequest,
    user: AuthUser = Depends(require_capability("configuration:view")),
    service: PartnerConfirmationService = Depends(get_partner_confirmation_service),
) -> dict[str, Any]:
    """Confirm updates and resolve selected partners."""
    return await service.confirm_updates(task_id, user.user_id, body)


@router.post("/tasks/{task_id}/resend")
async def resend_task_email(
    request: Request,
    task_id: str,
    user: AuthUser = Depends(require_capability("configuration:view")),
    service: PartnerConfirmationService = Depends(get_partner_confirmation_service),
) -> dict[str, Any]:
    """Re-send the nomination email to the account manager."""
    base_url = request.headers.get("origin") or str(request.base_url).rstrip("/")
    return await service.resend_task_email(task_id, user.user_id, base_url=base_url)


@router.post("/nudges/run")
async def run_nudges(
    scheduler_key: str | None = Header(default=None, alias="X-Scheduler-Key"),
    service: PartnerConfirmationService = Depends(get_partner_confirmation_service),
) -> dict[str, Any]:
    """Run daily nudges for unresolved partner tasks."""
    await service.validate_scheduler_key(scheduler_key)
    return await service.run_daily_nudges(actor_id="scheduler")
