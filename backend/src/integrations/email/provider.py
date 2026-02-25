"""Email provider adapter."""

import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class EmailMessage:
    """Email message to send."""

    to: str
    subject: str
    body: str
    template_id: str


class EmailProvider:
    """Email provider adapter.

    In production, integrates with an email service (e.g., SendGrid, SES).
    For development, logs email content.
    """

    async def send(self, message: EmailMessage) -> bool:
        """Send an email message. Returns True on success."""
        logger.info(
            "Sending email to=%s subject=%s template=%s",
            message.to,
            message.subject,
            message.template_id,
        )
        # In production, call the actual email service here
        return True
