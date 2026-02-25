"""Exception recovery service — checker proposal + supervisor approval + state restore."""

import asyncio
import uuid
from datetime import UTC, datetime
from typing import Any

from src.exceptions import (
    InvalidTransitionError,
    NotFoundError,
    PolicyViolationError,
)
from src.repositories.case import CaseRepository
from src.repositories.exception_resolution import ExceptionResolutionRepository
from src.services.audit.audit_writer import AuditWriter
from src.services.workflow.state_machine import EXCEPTION_RESTORE_TARGETS, CaseState


class ExceptionRecoveryService:
    """Handles exception resolution: checker proposes, supervisor approves, state restores."""

    def __init__(
        self,
        case_repo: CaseRepository,
        exception_repo: ExceptionResolutionRepository,
        audit_writer: AuditWriter,
    ) -> None:
        self._case_repo = case_repo
        self._exception_repo = exception_repo
        self._audit_writer = audit_writer

    async def propose_restoration(
        self,
        case_id: str,
        merchant_id: str,
        checker_user_id: str,
        reason: str,
        target_state: str,
    ) -> dict[str, Any]:
        """Checker proposes restoring a case from Exception to a prior valid state."""
        case = await self._case_repo.read(case_id, merchant_id)

        if case["currentState"] != CaseState.EXCEPTION:
            raise InvalidTransitionError(
                f"Case {case_id} is not in Exception state (current: {case['currentState']})"
            )

        # Validate target state is a valid restore target
        if target_state not in {s.value for s in EXCEPTION_RESTORE_TARGETS}:
            raise InvalidTransitionError(
                f"Invalid restore target state: {target_state}. "
                f"Valid targets: {[s.value for s in EXCEPTION_RESTORE_TARGETS]}"
            )

        resolution_id = str(uuid.uuid4())
        resolution = {
            "id": resolution_id,
            "resolutionId": resolution_id,
            "caseId": case_id,
            "proposedByCheckerUserId": checker_user_id,
            "approvedBySupervisorUserId": "",  # Pending supervisor approval
            "proposalReason": reason,
            "approvedAt": "",
            "targetState": target_state,
        }

        # Persist resolution and audit event in parallel
        await asyncio.gather(
            self._exception_repo.create_resolution(resolution),
            self._audit_writer.write_event(
                case_id=case_id,
                actor_id=checker_user_id,
                actor_type="user",
                action="exception_proposal",
                reason=reason,
                metadata={"targetState": target_state, "resolutionId": resolution_id},
            ),
        )

        return {
            "resolutionId": resolution_id,
            "caseId": case_id,
            "status": "pending_supervisor_approval",
            "targetState": target_state,
        }

    async def approve_restoration(
        self,
        case_id: str,
        merchant_id: str,
        supervisor_user_id: str,
        approval_reason: str,
    ) -> dict[str, Any]:
        """Supervisor approves and executes restoration from Exception state."""
        case = await self._case_repo.read(case_id, merchant_id)

        if case["currentState"] != CaseState.EXCEPTION:
            raise InvalidTransitionError(
                f"Case {case_id} is not in Exception state (current: {case['currentState']})"
            )

        # Find pending proposal
        proposal = await self._exception_repo.get_pending_proposal(case_id)
        if not proposal:
            raise NotFoundError(f"No pending exception proposal for case {case_id}")

        # Enforce distinct actors: supervisor != proposing checker
        if supervisor_user_id == proposal["proposedByCheckerUserId"]:
            raise PolicyViolationError("Supervisor must be different from the proposing checker")

        # Execute restoration
        target_state = proposal["targetState"]
        now = datetime.now(UTC).isoformat()

        # Update proposal, transition case, and write audit in parallel
        proposal["approvedBySupervisorUserId"] = supervisor_user_id
        proposal["approvedAt"] = now
        case["currentState"] = target_state
        await asyncio.gather(
            self._exception_repo.upsert(proposal),
            self._case_repo.upsert(case),
            self._audit_writer.write_state_transition(
                case_id=case_id,
                actor_id=supervisor_user_id,
                actor_type="user",
                from_state=CaseState.EXCEPTION,
                to_state=target_state,
                reason=f"Exception resolved: {approval_reason}",
            ),
        )

        return {
            "caseId": case_id,
            "currentState": target_state,
            "resolutionId": proposal["resolutionId"],
            "approvedAt": now,
        }
