"""Workflow state enum and transition map with guard rules."""

from enum import StrEnum


class CaseState(StrEnum):
    """Re-KYM case workflow states."""

    DUE = "Due"
    NOTIFIED = "Notified"
    AWAITING_SUBMISSION = "AwaitingSubmission"
    UNDER_MAKER_REVIEW = "UnderMakerReview"
    PENDING_CHECKER_REVIEW = "PendingCheckerReview"
    NEEDS_CORRECTION = "NeedsCorrection"
    APPROVED = "Approved"
    REJECTED = "Rejected"  # Terminal state
    COMPLETED = "Completed"
    EXCEPTION = "Exception"


# States from which no further transitions are allowed (except Exception recovery)
TERMINAL_STATES: frozenset[CaseState] = frozenset({CaseState.REJECTED})

# Allowed transitions: from_state -> set of valid to_states
TRANSITION_MAP: dict[CaseState, set[CaseState]] = {
    CaseState.DUE: {CaseState.NOTIFIED, CaseState.EXCEPTION},
    CaseState.NOTIFIED: {CaseState.AWAITING_SUBMISSION, CaseState.EXCEPTION},
    CaseState.AWAITING_SUBMISSION: {CaseState.UNDER_MAKER_REVIEW, CaseState.EXCEPTION},
    CaseState.UNDER_MAKER_REVIEW: {CaseState.PENDING_CHECKER_REVIEW, CaseState.EXCEPTION},
    CaseState.PENDING_CHECKER_REVIEW: {
        CaseState.APPROVED,
        CaseState.NEEDS_CORRECTION,
        CaseState.REJECTED,
        CaseState.EXCEPTION,
    },
    CaseState.NEEDS_CORRECTION: {CaseState.UNDER_MAKER_REVIEW, CaseState.EXCEPTION},
    CaseState.APPROVED: {CaseState.COMPLETED, CaseState.EXCEPTION},
    CaseState.REJECTED: set(),  # Terminal — no transitions out
    CaseState.COMPLETED: set(),  # Final — no transitions out
    CaseState.EXCEPTION: set(),  # Recovery handled separately via exception_recovery service
}

# States that can transition to Exception
EXCEPTION_ELIGIBLE_STATES: frozenset[CaseState] = frozenset(
    state for state, targets in TRANSITION_MAP.items() if CaseState.EXCEPTION in targets
)

# Valid restoration targets from Exception state (prior valid states)
EXCEPTION_RESTORE_TARGETS: frozenset[CaseState] = frozenset(
    {
        CaseState.DUE,
        CaseState.NOTIFIED,
        CaseState.AWAITING_SUBMISSION,
        CaseState.UNDER_MAKER_REVIEW,
        CaseState.PENDING_CHECKER_REVIEW,
        CaseState.NEEDS_CORRECTION,
        CaseState.APPROVED,
    }
)
