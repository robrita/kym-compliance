"""Checker decision service.

approve -> Approved, reject -> NeedsCorrection, reject_terminal -> Rejected.
"""

import asyncio
import uuid
from datetime import UTC, datetime
from typing import Any

from src.exceptions import PolicyViolationError
from src.repositories.case import CaseRepository
from src.repositories.review import ApprovalDecisionRepository, ReviewRecordRepository
from src.services.audit.audit_writer import AuditWriter
from src.services.workflow.maker_checker import MakerCheckerPolicy
from src.services.workflow.state_machine import CaseState
from src.services.workflow.transition_guard import TransitionGuardService

DECISION_STATE_MAP = {
    "approve": CaseState.APPROVED,
    "reject": CaseState.NEEDS_CORRECTION,
    "reject_terminal": CaseState.REJECTED,
}


class CheckerDecisionService:
    """Handle checker approval/rejection decisions."""

    def __init__(
        self,
        case_repo: CaseRepository,
        review_repo: ReviewRecordRepository,
        decision_repo: ApprovalDecisionRepository,
        transition_guard: TransitionGuardService,
        maker_checker: MakerCheckerPolicy,
        audit_writer: AuditWriter,
    ) -> None:
        self._case_repo = case_repo
        self._review_repo = review_repo
        self._decision_repo = decision_repo
        self._transition_guard = transition_guard
        self._maker_checker = maker_checker
        self._audit_writer = audit_writer

    async def submit_decision(
        self,
        case_id: str,
        merchant_id: str,
        checker_user_id: str,
        decision: str,
        reason: str,
    ) -> dict[str, Any]:
        """Submit a checker decision and transition case state."""
        case = await self._case_repo.get_by_case_id(case_id, merchant_id)
        current_state = CaseState(case["currentState"])

        # Get latest review to check maker identity
        latest_review = await self._review_repo.get_latest(case_id)
        if latest_review:
            try:
                self._maker_checker.validate_checker(latest_review["makerUserId"], checker_user_id)
            except PolicyViolationError:
                # Log self-approval attempt as policy violation
                await self._audit_writer.write_policy_violation(
                    case_id=case_id,
                    actor_id=checker_user_id,
                    violation_type="self_approval_attempt",
                    details={
                        "makerUserId": latest_review["makerUserId"],
                        "checkerUserId": checker_user_id,
                    },
                )
                raise

        target_state = DECISION_STATE_MAP[decision]
        self._transition_guard.validate_transition(current_state, target_state)

        decision_id = str(uuid.uuid4())
        now = datetime.now(UTC)

        decision_doc = {
            "id": decision_id,
            "decisionId": decision_id,
            "caseId": case_id,
            "checkerUserId": checker_user_id,
            "decision": decision,
            "reason": reason,
            "decidedAt": now.isoformat(),
        }

        # Persist decision, update case state, and write audit event in parallel
        case["currentState"] = target_state
        case["latestDecision"] = {
            "checkerUserId": checker_user_id,
            "decision": decision,
            "reason": reason[:500],
            "decidedAt": now.isoformat(),
        }
        await asyncio.gather(
            self._decision_repo.create(decision_doc),
            self._case_repo.upsert(case),
            self._audit_writer.write_state_transition(
                case_id=case_id,
                actor_id=checker_user_id,
                actor_type="user",
                from_state=current_state,
                to_state=target_state,
                reason=f"Checker decision: {decision} — {reason}",
            ),
        )

        return decision_doc
