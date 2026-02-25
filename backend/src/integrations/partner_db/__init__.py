"""Partner DB async client — use aiohttp for HTTP calls in production."""

import logging
from typing import Any

from src.exceptions import ExternalServiceError

logger = logging.getLogger(__name__)


class PartnerDbClient:
    """Async client for Partner DB updates after case approval.

    In production, this would integrate with the actual Partner DB system via aiohttp.
    Currently implements a deterministic stub for development and testing.
    """

    async def sync_case_completion(
        self, merchant_id: str, case_id: str, completed_data: dict[str, Any]
    ) -> dict[str, Any]:
        """Synchronize case completion to Partner DB.

        Args:
            merchant_id: The merchant identifier.
            case_id: The case identifier.
            completed_data: Data payload for Partner DB update.

        Returns:
            Sync result with status and reference ID.

        Raises:
            ExternalServiceError: If Partner DB sync fails.
        """
        logger.info(
            "Syncing case completion to Partner DB: merchant=%s case=%s",
            merchant_id,
            case_id,
        )

        # Deterministic stub: simulate success
        # In production, this would make an HTTP/RPC call to the Partner DB
        try:
            return {
                "status": "synced",
                "partnerDbRef": f"PDB-{case_id[:8]}",
                "merchantId": merchant_id,
                "caseId": case_id,
            }
        except Exception as exc:
            logger.error("Partner DB sync failed: %s", exc)
            raise ExternalServiceError(f"Partner DB sync failed: {exc}") from exc
