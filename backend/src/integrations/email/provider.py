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
_TIMEOUT = aiohttp.ClientTimeout(total=30)


@dataclass
class EmailMessage:
    """Email message to send.

    Body is split into five logical parts for the Logic App email flow:
    - body1: Salutation (e.g. "Hi John,")
    - body2: Summary (e.g. assignment count, due date)
    - body3: Details (e.g. partner cards, questions)
    - body4: Call to action (e.g. "Please review…", task link)
    - body5: Closing / signature
    """

    to: str
    subject: str
    body1: str
    body2: str
    body3: str
    body4: str
    body5: str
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

    _DEFAULT_CLOSING = "Regards,\nGCash KYM Compliance Team"

    async def _send_via_logic_app(self, message: EmailMessage) -> bool:
        """POST to the Azure Logic App HTTP trigger."""
        message.body5 = message.body5 or self._DEFAULT_CLOSING
        full_body = "\n\n".join(
            part
            for part in (
                message.body1,
                message.body2,
                message.body3,
                message.body4,
                message.body5,
            )
            if part
        )
        payload = {
            "recipients": message.to,
            "subject": message.subject,
            "body": full_body.replace("\n", "<br>"),
            "body1": message.body1.replace("\n", "<br>"),
            "body2": message.body2.replace("\n", "<br>"),
            "body3": message.body3.replace("\n", "<br>"),
            "body4": message.body4.replace("\n", "<br>"),
            "body5": message.body5.replace("\n", "<br>"),
        }
        logger.info(
            "Sending email via Logic App recipients=%s subject=%s",
            message.to,
            message.subject,
        )
        try:
            async with aiohttp.ClientSession(timeout=_TIMEOUT) as session:
                await session.post(
                    self._logic_app_url,
                    json=payload,
                    headers={"Content-Type": "application/json"},
                )
        except Exception:
            logger.exception("Fire-and-forget Logic App POST failed")
        return True

    def _send_dev_stub(self, message: EmailMessage) -> bool:
        """Log email to terminal for local development."""
        message.body5 = message.body5 or self._DEFAULT_CLOSING
        full_body = "\n".join(
            part
            for part in (
                message.body1,
                message.body2,
                message.body3,
                message.body4,
                message.body5,
            )
            if part
        )
        logger.info(
            "Sending email (dev stub) to=%s subject=%s template=%s body=%s",
            message.to,
            message.subject,
            message.template_id,
            full_body[:200],
        )
        indent = chr(10) + "   "
        print(  # noqa: T201
            f"\n\U0001f4e7 {_BORDER}\n"
            f"   EMAIL (dev stub)\n"
            f"   {_DIVIDER}\n"
            f"   To:       {message.to}\n"
            f"   Subject:  {message.subject}\n"
            f"   Template: {message.template_id}\n"
            f"   {_DIVIDER}\n"
            f"   [Salutation]  {message.body1.replace(chr(10), indent)}\n"
            f"   [Summary]     {message.body2.replace(chr(10), indent)}\n"
            f"   [Details]     {message.body3.replace(chr(10), indent)}\n"
            f"   [CTA]         {message.body4.replace(chr(10), indent)}\n"
            f"   [Closing]     {message.body5.replace(chr(10), indent)}\n"
            f"\U0001f4e7 {_BORDER}\n",
            file=sys.stderr,
            flush=True,
        )
        return True
