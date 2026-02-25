"""Cases route — POST /cases/trigger, GET /cases, GET /cases/{caseId}."""

import asyncio
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, Query

from src.dependencies import (
    get_audit_writer,
    get_case_repo,
    get_tenant_guard,
)
from src.exceptions import ConflictError
from src.middleware.auth_policy import AuthUser, get_current_user
from src.middleware.tenant_scope import TenantScopeGuard
from src.repositories.case import CaseRepository
from src.schemas.case import TriggerRequest
from src.services.audit.audit_writer import AuditWriter
from src.services.workflow.case_assignment import CaseAssignmentService
from src.services.workflow.state_machine import CaseState

router = APIRouter(prefix="/cases", tags=["cases"])


@router.post("/trigger", status_code=201)
async def trigger_case(
    body: TriggerRequest,
    user: AuthUser = Depends(get_current_user),
    case_repo: CaseRepository = Depends(get_case_repo),
    audit_writer: AuditWriter = Depends(get_audit_writer),
) -> dict[str, Any]:
    """Create a case from schedule or data-change trigger. Returns 409 on duplicate."""
    # Check for duplicate active case
    has_active = await case_repo.has_active_case(body.merchant_id, body.trigger_type)
    if has_active:
        raise ConflictError(
            f"Active case already exists for merchant {body.merchant_id}"
            f" with trigger {body.trigger_type}"
        )

    assignment_service = CaseAssignmentService()
    owner_id = assignment_service.assign_owner(body.merchant_id, body.trigger_type)

    case_id = str(uuid.uuid4())
    now = datetime.now(UTC)

    case_doc = {
        "id": case_id,
        "caseId": case_id,
        "merchantId": body.merchant_id,
        "triggerType": body.trigger_type,
        "currentState": CaseState.DUE,
        "ownerUserId": owner_id,
        "dueAt": (now + timedelta(days=30)).isoformat(),
        "priority": "normal",
        "createdAt": now.isoformat(),
        "completedAt": None,
        "latestReview": None,
        "latestDecision": None,
        "communicationStatus": None,
    }

    gathered = await asyncio.gather(
        case_repo.create(case_doc),
        audit_writer.write_state_transition(
            case_id=case_id,
            actor_id=user.user_id,
            actor_type="user" if user.user_type == "internal" else "system_agent",
            from_state="",
            to_state=CaseState.DUE,
            reason=f"Case triggered by {body.trigger_type}",
        ),
    )
    created_case: dict[str, Any] = gathered[0]

    return dict(created_case)


@router.get("")
async def list_cases(
    state: str | None = Query(default=None),
    merchant_id: str | None = Query(default=None, alias="merchantId"),
    user: AuthUser = Depends(get_current_user),
    case_repo: CaseRepository = Depends(get_case_repo),
    tenant_guard: TenantScopeGuard = Depends(get_tenant_guard),
) -> list[dict[str, Any]]:
    """List cases with optional state/merchantId filter."""
    # Enforce tenant isolation for merchant users
    effective_merchant_id = merchant_id
    if user.user_type == "merchant":
        effective_merchant_id = user.merchant_id

    if effective_merchant_id:
        tenant_guard.enforce(user, effective_merchant_id)

    return await case_repo.list_filtered(state=state, merchant_id=effective_merchant_id)


@router.get("/{case_id}")
async def get_case(
    case_id: str,
    user: AuthUser = Depends(get_current_user),
    case_repo: CaseRepository = Depends(get_case_repo),
    tenant_guard: TenantScopeGuard = Depends(get_tenant_guard),
) -> dict[str, Any]:
    """Get case details with role-appropriate view."""
    # Cross-partition query to find case by caseId
    results = await case_repo.query(
        "SELECT * FROM c WHERE c.caseId = @caseId",
        parameters=[{"name": "@caseId", "value": case_id}],
    )
    if not results:
        from src.exceptions import NotFoundError

        raise NotFoundError(f"Case {case_id} not found")

    case = results[0]
    tenant_guard.enforce(user, case["merchantId"])
    return case
