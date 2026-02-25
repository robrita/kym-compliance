"""7-year archive retention policy enforcement."""

import logging
from datetime import UTC, datetime
from typing import Any

from src.repositories.archive import ArchiveRepository

logger = logging.getLogger(__name__)


class ArchiveRetentionService:
    """Enforces 7-year retention policy for archive packages.

    Identifies expired archives and prevents premature deletion.
    Actual deletion is deferred to an authorized administrative process.
    """

    def __init__(self, archive_repo: ArchiveRepository) -> None:
        self._archive_repo = archive_repo

    async def check_retention(self, case_id: str) -> dict[str, Any]:
        """Check retention status for a case's archive package."""
        package = await self._archive_repo.get_by_case_id(case_id)
        if not package:
            return {"archived": False, "caseId": case_id}

        retention_until = package.get("retentionUntil", "")
        now = datetime.now(UTC)

        is_retained = retention_until > now.isoformat() if retention_until else True

        return {
            "archived": True,
            "caseId": case_id,
            "lockedAt": package["lockedAt"],
            "retentionUntil": retention_until,
            "isRetained": is_retained,
            "auditEventCount": package.get("auditEventCount", 0),
            "documentVersionCount": package.get("documentVersionCount", 0),
        }

    async def list_expired_archives(self) -> list[dict[str, Any]]:
        """List archives that have passed their retention date."""
        now = datetime.now(UTC).isoformat()
        expired = await self._archive_repo.list_expired(now)
        logger.info("Found %d expired archive packages", len(expired))
        return expired
