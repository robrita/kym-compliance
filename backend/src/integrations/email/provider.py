"""Email provider adapter — Azure Logic App integration."""

from __future__ import annotations

import logging
import sys
from dataclasses import dataclass
from typing import TYPE_CHECKING

import aiohttp

if TYPE_CHECKING:
    from src.config import Settings

logger = logging.getLogger(__name__)

_BORDER = "\u2550" * 52
_DIVIDER = "\u2500" * 52
_TIMEOUT = aiohttp.ClientTimeout(total=10)


@dataclass
class EmailMessage:
    """Email message to send."""

    to: str
    subject: str
    body: str
    template_id: str


class EmailProvider:
    """Email provider adapter.

    When ``email_logic_app_url`` is configured, sends a POST request to the
    Azure Logic App HTTP trigger.  Otherwise falls back to a dev-stub that
    logs email content to the terminal.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self._logic_app_url: str = ""
        if settings:
            self._logic_app_url = settings.email_logic_app_url.get_secret_value()

    async def send(self, message: EmailMessage) -> bool:
        """Send an email message. Returns True on success."""
        if self._logic_app_url:
            return await self._send_via_logic_app(message)
        return self._send_dev_stub(message)

    async def _send_via_logic_app(self, message: EmailMessage) -> bool:
        """POST to the Azure Logic App HTTP trigger."""
        payload = {
            "recipients": message.to,
            "subject": message.subject,
            "body": message.body,
        }
        logger.info(
            "Sending email via Logic App recipients=%s subject=%s",
            message.to,
            message.subject,
        )
        async with aiohttp.ClientSession(timeout=_TIMEOUT) as session:
            async with session.post(
                self._logic_app_url,
                json=payload,
                headers={"Content-Type": "application/json"},
            ) as resp:
                if resp.status < 300:  # noqa: PLR2004
                    logger.info("Logic App accepted email (HTTP %s)", resp.status)
                    return True
                body = await resp.text()
                logger.error(
                    "Logic App email failed HTTP %s: %s",
                    resp.status,
                    body[:500],
                )
                return False

    def _send_dev_stub(self, message: EmailMessage) -> bool:
        """Log email to terminal for local development."""
        logger.info(
            "Sending email (dev stub) to=%s subject=%s template=%s body=%s",
            message.to,
            message.subject,
            message.template_id,
            message.body[:200],
        )
        print(  # noqa: T201
            f"\n\U0001f4e7 {_BORDER}\n"
            f"   EMAIL (dev stub)\n"
            f"   {_DIVIDER}\n"
            f"   To:       {message.to}\n"
            f"   Subject:  {message.subject}\n"
            f"   Template: {message.template_id}\n"
            f"   {_DIVIDER}\n"
            f"   {message.body.replace(chr(10), chr(10) + '   ')}\n"
            f"\U0001f4e7 {_BORDER}\n",
            file=sys.stderr,
            flush=True,
        )
        return True
