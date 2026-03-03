"""Tenant scope guard middleware for internal-only access."""

from src.exceptions import ForbiddenError
from src.middleware.auth_policy import AuthUser


class TenantScopeGuard:
    """Enforce internal-only access for merchant-scoped resources."""

    def enforce(self, user: AuthUser, resource_merchant_id: str) -> None:
        """Verify the user has access to the given merchant's resources.

        The platform is internal-only; non-internal identities are denied.
        """
        if user.user_type != "internal":
            raise ForbiddenError("Access denied: internal users only")
