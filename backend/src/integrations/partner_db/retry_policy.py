"""Partner DB retry policy — 2 retries within 10 min, Exception on terminal failure."""

import asyncio
import logging
from typing import Any

from src.exceptions import ExternalServiceError
from src.integrations.partner_db.client import PartnerDbClient

logger = logging.getLogger(__name__)

MAX_RETRIES = 2
RETRY_DELAYS_SECONDS = [60, 300]  # 1 min, 5 min (within 10 min window)


class PartnerDbRetryPolicy:
    """Retry policy for Partner DB sync with deterministic backoff.

    Attempts up to 2 retries within a 10-minute window.
    Returns terminal failure if all retries exhausted.
    """

    def __init__(self, client: PartnerDbClient) -> None:
        self._client = client

    async def sync_with_retry(
        self, merchant_id: str, case_id: str, completed_data: dict[str, Any]
    ) -> dict[str, Any]:
        """Attempt Partner DB sync with retry policy.

        Returns sync result on success.
        Raises ExternalServiceError after all retries exhausted.
        """
        last_error: Exception | None = None

        for attempt in range(1 + MAX_RETRIES):
            try:
                result = await self._client.sync_case_completion(
                    merchant_id, case_id, completed_data
                )
                if attempt > 0:
                    logger.info(
                        "Partner DB sync succeeded on retry %d for case %s",
                        attempt,
                        case_id,
                    )
                return result
            except ExternalServiceError as exc:
                last_error = exc
                if attempt < MAX_RETRIES:
                    delay = RETRY_DELAYS_SECONDS[attempt]
                    logger.warning(
                        "Partner DB sync attempt %d failed for case %s, retrying in %ds: %s",
                        attempt + 1,
                        case_id,
                        delay,
                        exc,
                    )
                    await asyncio.sleep(delay)

        raise ExternalServiceError(
            f"Partner DB sync failed after {MAX_RETRIES + 1} attempts for case {case_id}: "
            f"{last_error}"
        )
