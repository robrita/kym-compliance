"""Compliance review export service — JSON/CSV."""

import csv
import io
import json
from typing import Any

from src.repositories.audit import AuditEventRepository


class ComplianceExportService:
    """Export audit trail data for compliance review in JSON or CSV format."""

    def __init__(self, audit_repo: AuditEventRepository) -> None:
        self._audit_repo = audit_repo

    async def export_timeline(self, entity_id: str, fmt: str = "json") -> str:
        """Export audit timeline for an entity.

        Args:
            entity_id: The entity to export.
            fmt: Output format - 'json' or 'csv'.

        Returns:
            Formatted string of audit data.
        """
        events = await self._audit_repo.get_timeline(entity_id)

        # Strip Cosmos DB metadata
        clean_events = [self._clean_event(e) for e in events]

        if fmt == "csv":
            return self._to_csv(clean_events)
        return self._to_json(clean_events)

    def _clean_event(self, event: dict[str, Any]) -> dict[str, Any]:
        """Remove Cosmos DB system fields from event."""
        return {
            "auditEventId": event.get("auditEventId", ""),
            "entityId": event.get("entityId", ""),
            "entityType": event.get("entityType", ""),
            "actorType": event.get("actorType", ""),
            "actorId": event.get("actorId", ""),
            "action": event.get("action", ""),
            "fromState": event.get("fromState"),
            "toState": event.get("toState"),
            "reason": event.get("reason"),
            "occurredAt": event.get("occurredAt", ""),
            "hash": event.get("hash", ""),
        }

    def _to_json(self, events: list[dict[str, Any]]) -> str:
        return json.dumps(events, indent=2, default=str)

    def _to_csv(self, events: list[dict[str, Any]]) -> str:
        if not events:
            return ""
        output = io.StringIO()
        fieldnames = [
            "auditEventId",
            "entityId",
            "entityType",
            "actorType",
            "actorId",
            "action",
            "fromState",
            "toState",
            "reason",
            "occurredAt",
            "hash",
        ]
        writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(events)
        return output.getvalue()
