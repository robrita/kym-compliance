"""Merchant MFA lockout policy (5 attempts, 30-min lock, audit events)."""

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta


@dataclass
class LockoutStatus:
    """MFA lockout check result."""

    locked: bool
    remaining_attempts: int = 0
    locked_until: datetime | None = None


@dataclass
class _MfaTracker:
    """Track MFA attempts for a merchant."""

    failed_attempts: int = 0
    locked_until: datetime | None = None
    attempt_timestamps: list[datetime] = field(default_factory=list)


class MfaLockoutService:
    """Enforce MFA lockout policy for merchant portal access."""

    def __init__(self, max_attempts: int = 5, lockout_minutes: int = 30) -> None:
        self._max_attempts = max_attempts
        self._lockout_duration = timedelta(minutes=lockout_minutes)
        self._trackers: dict[str, _MfaTracker] = defaultdict(_MfaTracker)

    def check_lockout(self, merchant_id: str) -> LockoutStatus:
        """Check if a merchant is locked out."""
        tracker = self._trackers[merchant_id]
        now = datetime.now(UTC)

        if tracker.locked_until and now < tracker.locked_until:
            return LockoutStatus(
                locked=True,
                remaining_attempts=0,
                locked_until=tracker.locked_until,
            )

        # Reset if lockout expired
        if tracker.locked_until and now >= tracker.locked_until:
            tracker.failed_attempts = 0
            tracker.locked_until = None
            tracker.attempt_timestamps.clear()

        remaining = self._max_attempts - tracker.failed_attempts
        return LockoutStatus(locked=False, remaining_attempts=max(0, remaining))

    def record_failed_attempt(self, merchant_id: str) -> LockoutStatus:
        """Record a failed MFA attempt. Returns updated lockout status."""
        tracker = self._trackers[merchant_id]
        now = datetime.now(UTC)

        # Check if already locked
        if tracker.locked_until and now < tracker.locked_until:
            return LockoutStatus(
                locked=True,
                remaining_attempts=0,
                locked_until=tracker.locked_until,
            )

        tracker.failed_attempts += 1
        tracker.attempt_timestamps.append(now)

        if tracker.failed_attempts >= self._max_attempts:
            tracker.locked_until = now + self._lockout_duration
            return LockoutStatus(
                locked=True,
                remaining_attempts=0,
                locked_until=tracker.locked_until,
            )

        remaining = self._max_attempts - tracker.failed_attempts
        return LockoutStatus(locked=False, remaining_attempts=remaining)

    def record_success(self, merchant_id: str) -> None:
        """Reset lockout tracker on successful MFA."""
        tracker = self._trackers[merchant_id]
        tracker.failed_attempts = 0
        tracker.locked_until = None
        tracker.attempt_timestamps.clear()
