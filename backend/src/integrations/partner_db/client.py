"""Partner DB async client — use aiohttp for HTTP calls in production."""

import logging
from typing import Any

from src.exceptions import ExternalServiceError

logger = logging.getLogger(__name__)


class PartnerDbClient:
    """Async client for Partner DB updates after case approval.

    In production, this integrates with the actual Partner DB system via aiohttp.
    Currently provides a deterministic stub for development.
    """

    async def sync_case_completion(
        self, merchant_id: str, case_id: str, completed_data: dict[str, Any]
    ) -> dict[str, Any]:
        """Synchronize case completion to Partner DB.

        Returns sync result with status and reference ID.
        Raises ExternalServiceError if sync fails.
        """
        logger.info(
            "Syncing case completion to Partner DB: merchant=%s case=%s",
            merchant_id,
            case_id,
        )

        try:
            # Stub: simulate successful sync
            return {
                "status": "synced",
                "partnerDbRef": f"PDB-{case_id[:8]}",
                "merchantId": merchant_id,
                "caseId": case_id,
            }
        except Exception as exc:
            logger.error("Partner DB sync failed: %s", exc)
            raise ExternalServiceError(f"Partner DB sync failed: {exc}") from exc
