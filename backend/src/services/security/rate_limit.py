"""Per-tenant/per-user rate limiting service."""

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass
class RateLimitResult:
    """Result of a rate limit check."""

    allowed: bool
    retry_after: int = 0


@dataclass
class _BucketEntry:
    """Sliding window counter entry."""

    timestamps: list[float] = field(default_factory=list)


class RateLimitService:
    """In-memory sliding window rate limiter.

    For production, replace with Redis or a distributed rate limiter.
    """

    def __init__(
        self,
        tenant_per_min: int = 120,
        tenant_per_hr: int = 3000,
        user_per_min: int = 30,
        user_per_hr: int = 600,
    ) -> None:
        self._tenant_per_min = tenant_per_min
        self._tenant_per_hr = tenant_per_hr
        self._user_per_min = user_per_min
        self._user_per_hr = user_per_hr
        self._tenant_buckets: dict[str, _BucketEntry] = defaultdict(_BucketEntry)
        self._user_buckets: dict[str, _BucketEntry] = defaultdict(_BucketEntry)

    def _check_limit(self, bucket: _BucketEntry, per_min: int, per_hr: int) -> RateLimitResult:
        now = datetime.now(UTC).timestamp()
        one_min_ago = now - 60
        one_hr_ago = now - 3600

        # Clean old entries
        bucket.timestamps = [t for t in bucket.timestamps if t > one_hr_ago]

        # Count within windows
        count_min = sum(1 for t in bucket.timestamps if t > one_min_ago)
        count_hr = len(bucket.timestamps)

        if count_min >= per_min:
            return RateLimitResult(allowed=False, retry_after=60)
        if count_hr >= per_hr:
            return RateLimitResult(allowed=False, retry_after=3600)

        bucket.timestamps.append(now)
        return RateLimitResult(allowed=True)

    async def check_tenant_limit(self, tenant_id: str) -> RateLimitResult:
        """Check rate limit for a tenant."""
        bucket = self._tenant_buckets[tenant_id]
        return self._check_limit(bucket, self._tenant_per_min, self._tenant_per_hr)

    async def check_user_limit(self, user_id: str) -> RateLimitResult:
        """Check rate limit for a user."""
        bucket = self._user_buckets[user_id]
        return self._check_limit(bucket, self._user_per_min, self._user_per_hr)
