"""Tenant isolation guard middleware (merchantId scope enforcement)."""

from src.exceptions import ForbiddenError
from src.middleware.auth_policy import AuthUser


class TenantScopeGuard:
    """Enforce tenant isolation — merchants can only access their own data."""

    def enforce(self, user: AuthUser, resource_merchant_id: str) -> None:
        """Verify the user has access to the given merchant's resources.

        Internal users have cross-tenant access.
        Merchant users can only access their own merchant_id.
        """
        if user.user_type == "internal":
            return  # Internal users pass tenant check

        if user.merchant_id != resource_merchant_id:
            raise ForbiddenError("Access denied: tenant isolation violation")
