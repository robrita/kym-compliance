"""Completion orchestrator — Partner DB sync + Completed transition + archive trigger."""

import asyncio
import logging
from datetime import UTC, datetime
from typing import Any

from src.exceptions import ExternalServiceError
from src.integrations.partner_db.retry_policy import PartnerDbRetryPolicy
from src.repositories.case import CaseRepository
from src.services.audit.audit_writer import AuditWriter
from src.services.workflow.state_machine import CaseState
from src.services.workflow.transition_guard import TransitionGuardService

logger = logging.getLogger(__name__)


class CompletionOrchestrator:
    """Orchestrates case completion: Partner DB sync → Completed transition → archive trigger."""

    def __init__(
        self,
        case_repo: CaseRepository,
        transition_guard: TransitionGuardService,
        audit_writer: AuditWriter,
        partner_db_retry: PartnerDbRetryPolicy,
    ) -> None:
        self._case_repo = case_repo
        self._transition_guard = transition_guard
        self._audit_writer = audit_writer
        self._partner_db_retry = partner_db_retry

    async def complete_case(
        self,
        case_id: str,
        merchant_id: str,
        actor_id: str,
    ) -> dict[str, Any]:
        """Execute deterministic completion: sync to Partner DB, transition to Completed.

        On Partner DB failure, transitions case to Exception state.
        """
        case = await self._case_repo.read(case_id, merchant_id)
        current_state = case["currentState"]

        # Validate transition Approved → Completed
        self._transition_guard.validate_transition(CaseState(current_state), CaseState.COMPLETED)

        # Attempt Partner DB sync with retry
        try:
            sync_result = await self._partner_db_retry.sync_with_retry(
                merchant_id=merchant_id,
                case_id=case_id,
                completed_data={
                    "caseId": case_id,
                    "merchantId": merchant_id,
                    "completedAt": datetime.now(UTC).isoformat(),
                },
            )
        except ExternalServiceError:
            # Partner DB sync failed — move to Exception state
            logger.error("Partner DB sync failed for case %s, moving to Exception", case_id)
            case["currentState"] = CaseState.EXCEPTION
            await asyncio.gather(
                self._case_repo.upsert(case),
                self._audit_writer.write_state_transition(
                    case_id=case_id,
                    actor_id="system",
                    actor_type="system_agent",
                    from_state=current_state,
                    to_state=CaseState.EXCEPTION,
                    reason="Partner DB sync failed after exhausting retries",
                ),
            )
            raise

        # Sync succeeded — transition to Completed
        now = datetime.now(UTC).isoformat()
        case["currentState"] = CaseState.COMPLETED
        case["completedAt"] = now
        await asyncio.gather(
            self._case_repo.upsert(case),
            self._audit_writer.write_state_transition(
                case_id=case_id,
                actor_id=actor_id,
                actor_type="user",
                from_state=current_state,
                to_state=CaseState.COMPLETED,
                reason="Partner DB sync successful",
            ),
        )

        return {
            "caseId": case_id,
            "currentState": CaseState.COMPLETED,
            "completedAt": now,
            "partnerDbRef": sync_result.get("partnerDbRef"),
        }
