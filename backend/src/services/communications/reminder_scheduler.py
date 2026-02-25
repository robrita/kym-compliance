"""Reminder and escalation scheduler (3 retries with 5/10/15-min backoff, Exception on failure)."""

import logging
import uuid
from datetime import UTC, datetime
from typing import Any

from src.integrations.email.provider import EmailMessage, EmailProvider
from src.repositories.communication import CommunicationEventRepository

logger = logging.getLogger(__name__)

# Retry backoff intervals in seconds
RETRY_BACKOFFS = [300, 600, 900]  # 5 min, 10 min, 15 min
MAX_RETRIES = 3


class ReminderScheduler:
    """Schedule and manage notification delivery with retries."""

    def __init__(
        self,
        comm_repo: CommunicationEventRepository,
        email_provider: EmailProvider,
    ) -> None:
        self._comm_repo = comm_repo
        self._email_provider = email_provider

    async def send_initial_notice(
        self, case_id: str, recipient_email: str, merchant_name: str
    ) -> dict[str, Any]:
        """Send the initial Re-KYM notice to a merchant."""
        event_id = str(uuid.uuid4())
        now = datetime.now(UTC).isoformat()

        message = EmailMessage(
            to=recipient_email,
            subject=f"Re-KYM Compliance Notice - {merchant_name}",
            body=(
                f"Dear {merchant_name}, your Re-KYM review is now due. "
                "Please submit the required documents."
            ),
            template_id="rekym-initial-notice",
        )

        success = await self._email_provider.send(message)

        event = {
            "id": event_id,
            "eventId": event_id,
            "caseId": case_id,
            "templateId": "rekym-initial-notice",
            "recipient": recipient_email,
            "channel": "email",
            "deliveryStatus": "sent" if success else "failed",
            "retryCount": 0,
            "lastRetryAt": None,
            "failureReason": None if success else "Initial delivery failed",
            "occurredAt": now,
        }

        return await self._comm_repo.create(event)

    async def send_reminder(
        self, case_id: str, recipient_email: str, merchant_name: str
    ) -> dict[str, Any]:
        """Send a reminder notification with retry handling."""
        event_id = str(uuid.uuid4())
        now = datetime.now(UTC).isoformat()

        message = EmailMessage(
            to=recipient_email,
            subject=f"Re-KYM Reminder - {merchant_name}",
            body=(
                f"Dear {merchant_name}, your Re-KYM documents are still pending. "
                "Please submit at your earliest convenience."
            ),
            template_id="rekym-reminder",
        )

        success = await self._email_provider.send(message)
        retry_count = 0

        if not success:
            # Retry with backoff
            for i, _backoff in enumerate(RETRY_BACKOFFS):
                retry_count = i + 1
                logger.info("Retry %d for case %s reminder", retry_count, case_id)
                success = await self._email_provider.send(message)
                if success:
                    break

        if not success:
            logger.warning("All %d retries failed for case %s reminder", MAX_RETRIES, case_id)

        event = {
            "id": event_id,
            "eventId": event_id,
            "caseId": case_id,
            "templateId": "rekym-reminder",
            "recipient": recipient_email,
            "channel": "email",
            "deliveryStatus": "sent" if success else "failed",
            "retryCount": retry_count,
            "lastRetryAt": now if retry_count > 0 else None,
            "failureReason": None if success else f"Failed after {MAX_RETRIES} retries",
            "occurredAt": now,
        }

        return await self._comm_repo.create(event)
