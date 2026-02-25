"""Notifications route — initial and reminder notifications."""

from typing import Any

from fastapi import APIRouter, Depends

from src.dependencies import (
    get_case_repo,
    get_merchant_repo,
    get_reminder_scheduler,
    get_tenant_guard,
)
from src.exceptions import NotFoundError
from src.middleware.auth_policy import AuthUser, get_current_user
from src.middleware.tenant_scope import TenantScopeGuard
from src.repositories.case import CaseRepository
from src.repositories.merchant_profile import MerchantProfileRepository
from src.services.communications.reminder_scheduler import ReminderScheduler

router = APIRouter(prefix="/cases/{case_id}/notifications", tags=["notifications"])


@router.post("/initial", status_code=202)
async def send_initial_notice(
    case_id: str,
    user: AuthUser = Depends(get_current_user),
    case_repo: CaseRepository = Depends(get_case_repo),
    tenant_guard: TenantScopeGuard = Depends(get_tenant_guard),
    merchant_repo: MerchantProfileRepository = Depends(get_merchant_repo),
    scheduler: ReminderScheduler = Depends(get_reminder_scheduler),
) -> dict[str, Any]:
    """Send initial Re-KYM notice to merchant."""
    results = await case_repo.query(
        "SELECT * FROM c WHERE c.caseId = @caseId",
        parameters=[{"name": "@caseId", "value": case_id}],
    )
    if not results:
        raise NotFoundError(f"Case {case_id} not found")

    case = results[0]
    tenant_guard.enforce(user, case["merchantId"])

    merchant = await merchant_repo.get_by_merchant_id(case["merchantId"])

    await scheduler.send_initial_notice(
        case_id=case_id,
        recipient_email=merchant["contactEmail"],
        merchant_name=merchant["legalName"],
    )

    return {"status": "accepted", "caseId": case_id, "type": "initial"}


@router.post("/reminder", status_code=202)
async def send_reminder(
    case_id: str,
    user: AuthUser = Depends(get_current_user),
    case_repo: CaseRepository = Depends(get_case_repo),
    tenant_guard: TenantScopeGuard = Depends(get_tenant_guard),
    merchant_repo: MerchantProfileRepository = Depends(get_merchant_repo),
    scheduler: ReminderScheduler = Depends(get_reminder_scheduler),
) -> dict[str, Any]:
    """Send reminder/escalation notice to merchant."""
    results = await case_repo.query(
        "SELECT * FROM c WHERE c.caseId = @caseId",
        parameters=[{"name": "@caseId", "value": case_id}],
    )
    if not results:
        raise NotFoundError(f"Case {case_id} not found")

    case = results[0]
    tenant_guard.enforce(user, case["merchantId"])

    merchant = await merchant_repo.get_by_merchant_id(case["merchantId"])

    await scheduler.send_reminder(
        case_id=case_id,
        recipient_email=merchant["contactEmail"],
        merchant_name=merchant["legalName"],
    )

    return {"status": "accepted", "caseId": case_id, "type": "reminder"}
