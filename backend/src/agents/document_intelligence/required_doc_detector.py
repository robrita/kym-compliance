"""Document Intelligence — required document detector agent."""

import logging
from typing import Any

logger = logging.getLogger(__name__)


class RequiredDocDetector:
    """AI-assistive agent that identifies required documents for Re-KYM compliance.

    Analyzes merchant profile and risk tier to determine which documents
    are required for a Re-KYM case. Provides recommendations only —
    final compliance decisions require human Checker approval.
    """

    # Default required documents by risk tier
    REQUIRED_BY_TIER: dict[str, list[str]] = {
        "low": [
            "valid_government_id",
            "business_registration",
        ],
        "medium": [
            "valid_government_id",
            "business_registration",
            "proof_of_address",
            "financial_statement",
        ],
        "high": [
            "valid_government_id",
            "business_registration",
            "proof_of_address",
            "financial_statement",
            "source_of_funds",
            "beneficial_ownership",
        ],
    }

    def detect_required_documents(self, risk_tier: str, trigger_type: str) -> list[dict[str, Any]]:
        """Identify required documents based on merchant risk tier and trigger type.

        Args:
            risk_tier: Merchant risk tier (low, medium, high).
            trigger_type: Case trigger type (schedule, data_change).

        Returns:
            List of required document descriptors with name and priority.
        """
        tier = risk_tier.lower()
        required = self.REQUIRED_BY_TIER.get(tier, self.REQUIRED_BY_TIER["medium"])

        documents = []
        for doc_type in required:
            documents.append(
                {
                    "documentType": doc_type,
                    "required": True,
                    "priority": "critical" if tier == "high" else "standard",
                    "description": doc_type.replace("_", " ").title(),
                }
            )

        # Data change triggers may require additional supporting evidence
        if trigger_type == "data_change":
            documents.append(
                {
                    "documentType": "change_evidence",
                    "required": True,
                    "priority": "critical",
                    "description": "Evidence of Data Change",
                }
            )

        logger.info(
            "Detected %d required documents for tier=%s trigger=%s",
            len(documents),
            risk_tier,
            trigger_type,
        )

        return documents
