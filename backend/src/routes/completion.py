"""Completion route — complete case, exception propose, exception approve-restore."""

from typing import Any

from fastapi import APIRouter, Depends

from src.dependencies import (
    get_audit_writer,
    get_case_repo,
    get_exception_repo,
    get_tenant_guard,
    get_transition_guard,
)
from src.exceptions import NotFoundError
from src.integrations.partner_db.client import PartnerDbClient
from src.integrations.partner_db.retry_policy import PartnerDbRetryPolicy
from src.middleware.auth_policy import AuthUser, get_current_user
from src.middleware.tenant_scope import TenantScopeGuard
from src.repositories.case import CaseRepository
from src.repositories.exception_resolution import ExceptionResolutionRepository
from src.schemas.audit import ExceptionApprovalRequest, ExceptionProposalRequest
from src.services.audit.audit_writer import AuditWriter
from src.services.workflow.completion import CompletionOrchestrator
from src.services.workflow.exception_recovery import ExceptionRecoveryService
from src.services.workflow.transition_guard import TransitionGuardService

router = APIRouter(prefix="/cases/{case_id}", tags=["completion"])


@router.post("/complete")
async def complete_case(
    case_id: str,
    user: AuthUser = Depends(get_current_user),
    case_repo: CaseRepository = Depends(get_case_repo),
    tenant_guard: TenantScopeGuard = Depends(get_tenant_guard),
    transition_guard: TransitionGuardService = Depends(get_transition_guard),
    audit_writer: AuditWriter = Depends(get_audit_writer),
) -> dict[str, Any]:
    """Execute completion with synchronous Partner DB sync.

    Returns 502 if Partner DB sync fails (case moved to Exception).
    """
    # Find case to verify it exists and get merchantId
    results = await case_repo.query(
        "SELECT * FROM c WHERE c.caseId = @caseId",
        parameters=[{"name": "@caseId", "value": case_id}],
    )
    if not results:
        raise NotFoundError(f"Case {case_id} not found")

    case = results[0]
    tenant_guard.enforce(user, case["merchantId"])

    partner_client = PartnerDbClient()
    retry_policy = PartnerDbRetryPolicy(partner_client)

    orchestrator = CompletionOrchestrator(case_repo, transition_guard, audit_writer, retry_policy)
    return await orchestrator.complete_case(
        case_id=case_id,
        merchant_id=case["merchantId"],
        actor_id=user.user_id,
    )


@router.post("/exception/propose")
async def propose_exception_restore(
    case_id: str,
    body: ExceptionProposalRequest,
    user: AuthUser = Depends(get_current_user),
    case_repo: CaseRepository = Depends(get_case_repo),
    tenant_guard: TenantScopeGuard = Depends(get_tenant_guard),
    audit_writer: AuditWriter = Depends(get_audit_writer),
    exception_repo: ExceptionResolutionRepository = Depends(get_exception_repo),
) -> dict[str, Any]:
    """Checker proposes restoration from Exception state."""
    results = await case_repo.query(
        "SELECT * FROM c WHERE c.caseId = @caseId",
        parameters=[{"name": "@caseId", "value": case_id}],
    )
    if not results:
        raise NotFoundError(f"Case {case_id} not found")

    case = results[0]
    tenant_guard.enforce(user, case["merchantId"])

    service = ExceptionRecoveryService(case_repo, exception_repo, audit_writer)
    return await service.propose_restoration(
        case_id=case_id,
        merchant_id=case["merchantId"],
        checker_user_id=user.user_id,
        reason=body.reason,
        target_state=body.target_state,
    )


@router.post("/exception/approve-restore")
async def approve_exception_restore(
    case_id: str,
    body: ExceptionApprovalRequest,
    user: AuthUser = Depends(get_current_user),
    case_repo: CaseRepository = Depends(get_case_repo),
    tenant_guard: TenantScopeGuard = Depends(get_tenant_guard),
    audit_writer: AuditWriter = Depends(get_audit_writer),
    exception_repo: ExceptionResolutionRepository = Depends(get_exception_repo),
) -> dict[str, Any]:
    """Supervisor approves and executes restoration to prior valid state."""
    results = await case_repo.query(
        "SELECT * FROM c WHERE c.caseId = @caseId",
        parameters=[{"name": "@caseId", "value": case_id}],
    )
    if not results:
        raise NotFoundError(f"Case {case_id} not found")

    case = results[0]
    tenant_guard.enforce(user, case["merchantId"])

    service = ExceptionRecoveryService(case_repo, exception_repo, audit_writer)
    return await service.approve_restoration(
        case_id=case_id,
        merchant_id=case["merchantId"],
        supervisor_user_id=user.user_id,
        approval_reason=body.approval_reason,
    )
