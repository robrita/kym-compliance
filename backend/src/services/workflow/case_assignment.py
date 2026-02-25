"""Case assignment policy service."""


class CaseAssignmentService:
    """Assign cases to internal users based on policy rules.

    Currently implements round-robin assignment.
    Can be extended with workload-based or risk-tier-based assignment.
    """

    def assign_owner(self, merchant_id: str, trigger_type: str) -> str:
        """Determine the owner user ID for a new case.

        For now, returns a default system assignment. In production,
        this would query the team roster and apply load balancing.
        """
        # Default system assignment — to be replaced with actual roster logic
        return "system-auto-assign"
