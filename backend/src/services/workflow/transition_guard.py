"""Transition guard service — validates transitions, rejects invalid, blocks bypasses."""

from src.exceptions import InvalidTransitionError
from src.services.workflow.state_machine import (
    TERMINAL_STATES,
    TRANSITION_MAP,
    CaseState,
)


class TransitionGuardService:
    """Enforces valid state transitions per the workflow transition map."""

    def validate_transition(self, from_state: CaseState, to_state: CaseState) -> None:
        """Validate that a transition from from_state to to_state is allowed.

        Raises InvalidTransitionError if transition is not permitted.
        """
        if from_state in TERMINAL_STATES:
            raise InvalidTransitionError(f"Cannot transition from terminal state '{from_state}'")

        allowed = TRANSITION_MAP.get(from_state, set())
        if to_state not in allowed:
            raise InvalidTransitionError(
                f"Transition from '{from_state}' to '{to_state}' is not allowed"
            )

    def can_transition(self, from_state: CaseState, to_state: CaseState) -> bool:
        """Check if transition is allowed without raising."""
        if from_state in TERMINAL_STATES:
            return False
        return to_state in TRANSITION_MAP.get(from_state, set())

    def get_allowed_transitions(self, from_state: CaseState) -> set[CaseState]:
        """Return the set of states reachable from the given state."""
        if from_state in TERMINAL_STATES:
            return set()
        return TRANSITION_MAP.get(from_state, set())
