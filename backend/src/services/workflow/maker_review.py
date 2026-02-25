"""Maker review service (risk tags, remarks, submit for check)."""

import asyncio
import uuid
from datetime import UTC, datetime
from typing import Any

from src.repositories.case import CaseRepository
from src.repositories.review import ReviewRecordRepository
from src.services.audit.audit_writer import AuditWriter
from src.services.workflow.state_machine import CaseState
from src.services.workflow.transition_guard import TransitionGuardService


class MakerReviewService:
    """Handle maker review submissions."""

    def __init__(
        self,
        case_repo: CaseRepository,
        review_repo: ReviewRecordRepository,
        transition_guard: TransitionGuardService,
        audit_writer: AuditWriter,
    ) -> None:
        self._case_repo = case_repo
        self._review_repo = review_repo
        self._transition_guard = transition_guard
        self._audit_writer = audit_writer

    async def submit_review(
        self,
        case_id: str,
        merchant_id: str,
        maker_user_id: str,
        risk_tags: list[str],
        remarks: str,
    ) -> dict[str, Any]:
        """Submit a maker review and transition case to PendingCheckerReview."""
        case = await self._case_repo.get_by_case_id(case_id, merchant_id)
        current_state = CaseState(case["currentState"])

        self._transition_guard.validate_transition(current_state, CaseState.PENDING_CHECKER_REVIEW)

        review_id = str(uuid.uuid4())
        now = datetime.now(UTC)

        review_doc = {
            "id": review_id,
            "reviewId": review_id,
            "caseId": case_id,
            "makerUserId": maker_user_id,
            "riskTags": risk_tags,
            "remarks": remarks,
            "submittedForCheckAt": now.isoformat(),
        }

        # Persist review, update case, and write audit event in parallel
        case["currentState"] = CaseState.PENDING_CHECKER_REVIEW
        case["latestReview"] = {
            "makerUserId": maker_user_id,
            "riskTags": risk_tags,
            "remarksSummary": remarks[:500],
            "submittedForCheckAt": now.isoformat(),
        }
        await asyncio.gather(
            self._review_repo.create(review_doc),
            self._case_repo.upsert(case),
            self._audit_writer.write_state_transition(
                case_id=case_id,
                actor_id=maker_user_id,
                actor_type="user",
                from_state=current_state,
                to_state=CaseState.PENDING_CHECKER_REVIEW,
                reason="Maker review submitted",
            ),
        )

        return review_doc
