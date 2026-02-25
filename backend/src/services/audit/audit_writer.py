"""Append-only audit event writer with hash chain integrity."""

import hashlib
import uuid
from datetime import UTC, datetime
from typing import Any

from src.repositories.audit import AuditEventRepository


class AuditWriter:
    """Write append-only audit events with sequential hash chain."""

    def __init__(self, audit_repo: AuditEventRepository) -> None:
        self._audit_repo = audit_repo

    async def write_event(
        self,
        case_id: str,
        actor_id: str,
        actor_type: str,
        action: str,
        from_state: str | None = None,
        to_state: str | None = None,
        reason: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Append a new audit event with hash chain integrity."""
        event_id = str(uuid.uuid4())
        occurred_at = datetime.now(UTC).isoformat()

        # Get previous event hash for chain
        latest = await self._audit_repo.get_latest_event(case_id)
        previous_hash = latest["hash"] if latest else "GENESIS"

        # Compute hash: SHA-256 of (previousHash + eventId + caseId + action + occurredAt)
        hash_input = f"{previous_hash}|{event_id}|{case_id}|{action}|{occurred_at}"
        event_hash = hashlib.sha256(hash_input.encode()).hexdigest()

        event = {
            "id": event_id,
            "auditEventId": event_id,
            "caseId": case_id,
            "actorType": actor_type,
            "actorId": actor_id,
            "action": action,
            "fromState": from_state,
            "toState": to_state,
            "reason": reason,
            "metadata": metadata,
            "occurredAt": occurred_at,
            "hash": event_hash,
        }

        return await self._audit_repo.append_event(event)

    async def write_state_transition(
        self,
        case_id: str,
        actor_id: str,
        actor_type: str,
        from_state: str,
        to_state: str,
        reason: str | None = None,
    ) -> dict[str, Any]:
        """Write a state transition audit event."""
        return await self.write_event(
            case_id=case_id,
            actor_id=actor_id,
            actor_type=actor_type,
            action=f"state_transition:{from_state}->{to_state}",
            from_state=from_state,
            to_state=to_state,
            reason=reason,
        )

    async def write_policy_violation(
        self,
        case_id: str,
        actor_id: str,
        violation_type: str,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Write a policy violation audit event."""
        return await self.write_event(
            case_id=case_id,
            actor_id=actor_id,
            actor_type="user",
            action=f"policy_violation:{violation_type}",
            metadata=details,
        )
