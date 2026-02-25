"""Sales Tracker ingestion scheduler for trigger enrichment."""

import asyncio
import logging
from datetime import UTC, datetime
from typing import Any

logger = logging.getLogger(__name__)


class SalesTrackerScheduler:
    """Ingests merchant data from Sales Tracker to enrich Re-KYM case triggers.

    Provides schedule-based and data-change-based trigger detection
    by querying merchant activity from the Sales Tracker system.
    """

    async def check_upcoming_due_dates(self) -> list[dict[str, Any]]:
        """Check for merchants with upcoming Re-KYM due dates.

        Returns list of merchants needing Re-KYM case creation.
        """
        logger.info("Checking Sales Tracker for upcoming due dates")

        # Stub: In production, query Sales Tracker API for merchants
        # approaching their Re-KYM renewal window
        return []

    async def detect_data_changes(self) -> list[dict[str, Any]]:
        """Detect merchant data changes that trigger Re-KYM review.

        Returns list of merchants with data changes requiring new cases.
        """
        logger.info("Checking Sales Tracker for merchant data changes")

        # Stub: In production, poll or receive webhooks for changes
        # (e.g., ownership change, business type change, risk tier upgrade)
        return []

    async def run_ingestion_cycle(self) -> dict[str, Any]:
        """Execute a full ingestion cycle: check schedules + detect changes in parallel."""
        now = datetime.now(UTC).isoformat()
        schedule_triggers, change_triggers = await asyncio.gather(
            self.check_upcoming_due_dates(),
            self.detect_data_changes(),
        )

        result = {
            "checkedAt": now,
            "scheduleTriggers": len(schedule_triggers),
            "changeTriggers": len(change_triggers),
            "merchants": schedule_triggers + change_triggers,
        }

        logger.info(
            "Ingestion cycle complete: %d schedule, %d change triggers",
            len(schedule_triggers),
            len(change_triggers),
        )
        return result
