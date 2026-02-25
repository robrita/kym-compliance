"""Maker-checker enforcement policy (self-approval block, identity validation)."""

from src.exceptions import PolicyViolationError


class MakerCheckerPolicy:
    """Enforce maker-checker separation controls."""

    def validate_checker(self, maker_user_id: str, checker_user_id: str) -> None:
        """Ensure checker is not the same person as maker.

        Raises PolicyViolationError if self-approval is attempted.
        """
        if maker_user_id == checker_user_id:
            raise PolicyViolationError(
                "Self-approval is prohibited: checker cannot be the same user as maker"
            )

    def validate_maker(self, case_owner_id: str, maker_user_id: str) -> None:
        """Validate maker identity. Currently allows any internal user."""
        # Future: validate maker is assigned to this case or has appropriate role
        pass
