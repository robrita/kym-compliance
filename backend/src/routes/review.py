"""Review route — maker review and checker decision endpoints."""

from typing import Any

from fastapi import APIRouter, Depends

from src.dependencies import (
    get_audit_writer,
    get_case_repo,
    get_decision_repo,
    get_review_repo,
    get_tenant_guard,
    get_transition_guard,
)
from src.exceptions import NotFoundError
from src.middleware.auth_policy import AuthUser, get_current_user
from src.middleware.tenant_scope import TenantScopeGuard
from src.repositories.case import CaseRepository
from src.repositories.review import ApprovalDecisionRepository, ReviewRecordRepository
from src.schemas.review import CheckerDecisionRequest, MakerReviewRequest
from src.services.audit.audit_writer import AuditWriter
from src.services.workflow.checker_decision import CheckerDecisionService
from src.services.workflow.maker_checker import MakerCheckerPolicy
from src.services.workflow.maker_review import MakerReviewService
from src.services.workflow.transition_guard import TransitionGuardService

router = APIRouter(prefix="/cases/{case_id}", tags=["review"])


@router.post("/maker-review")
async def submit_maker_review(
    case_id: str,
    body: MakerReviewRequest,
    user: AuthUser = Depends(get_current_user),
    case_repo: CaseRepository = Depends(get_case_repo),
    tenant_guard: TenantScopeGuard = Depends(get_tenant_guard),
    transition_guard: TransitionGuardService = Depends(get_transition_guard),
    audit_writer: AuditWriter = Depends(get_audit_writer),
    review_repo: ReviewRecordRepository = Depends(get_review_repo),
) -> dict[str, Any]:
    """Submit maker review package."""
    # Find case
    results = await case_repo.query(
        "SELECT * FROM c WHERE c.caseId = @caseId",
        parameters=[{"name": "@caseId", "value": case_id}],
    )
    if not results:
        raise NotFoundError(f"Case {case_id} not found")

    case = results[0]
    tenant_guard.enforce(user, case["merchantId"])

    service = MakerReviewService(case_repo, review_repo, transition_guard, audit_writer)
    return await service.submit_review(
        case_id=case_id,
        merchant_id=case["merchantId"],
        maker_user_id=user.user_id,
        risk_tags=body.risk_tags,
        remarks=body.remarks,
    )


@router.post("/checker-decision")
async def submit_checker_decision(
    case_id: str,
    body: CheckerDecisionRequest,
    user: AuthUser = Depends(get_current_user),
    case_repo: CaseRepository = Depends(get_case_repo),
    tenant_guard: TenantScopeGuard = Depends(get_tenant_guard),
    transition_guard: TransitionGuardService = Depends(get_transition_guard),
    audit_writer: AuditWriter = Depends(get_audit_writer),
    review_repo: ReviewRecordRepository = Depends(get_review_repo),
    decision_repo: ApprovalDecisionRepository = Depends(get_decision_repo),
) -> dict[str, Any]:
    """Approve or reject case as checker. Returns 409 on self-approval."""
    results = await case_repo.query(
        "SELECT * FROM c WHERE c.caseId = @caseId",
        parameters=[{"name": "@caseId", "value": case_id}],
    )
    if not results:
        raise NotFoundError(f"Case {case_id} not found")

    case = results[0]
    tenant_guard.enforce(user, case["merchantId"])

    maker_checker = MakerCheckerPolicy()
    service = CheckerDecisionService(
        case_repo,
        review_repo,
        decision_repo,
        transition_guard,
        maker_checker,
        audit_writer,
    )
    return await service.submit_decision(
        case_id=case_id,
        merchant_id=case["merchantId"],
        checker_user_id=user.user_id,
        decision=body.decision,
        reason=body.reason,
    )
