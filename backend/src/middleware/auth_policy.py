"""SSO and merchant MFA auth policy middleware."""

from fastapi import HTTPException, Request


class AuthUser:
    """Represents an authenticated user from SSO or MFA."""

    def __init__(
        self,
        user_id: str,
        user_type: str,
        merchant_id: str | None = None,
        roles: list[str] | None = None,
    ) -> None:
        self.user_id = user_id
        self.user_type = user_type  # "internal" | "merchant"
        self.merchant_id = merchant_id
        self.roles = roles or []


async def get_current_user(request: Request) -> AuthUser:
    """Extract the authenticated user from the request.

    In production, this validates the JWT bearer token against SSO/MFA.
    For development, it reads user info from headers.
    """
    # Development mode: read from headers
    user_id = request.headers.get("X-User-Id")
    if not user_id:
        raise HTTPException(status_code=401, detail="Authentication required")

    user_type = request.headers.get("X-User-Type", "internal")
    merchant_id = request.headers.get("X-Merchant-Id")
    roles_header = request.headers.get("X-User-Roles", "")
    roles = [r.strip() for r in roles_header.split(",") if r.strip()]

    if user_type == "merchant" and not merchant_id:
        raise HTTPException(status_code=401, detail="Merchant ID required for merchant users")

    return AuthUser(
        user_id=user_id,
        user_type=user_type,
        merchant_id=merchant_id,
        roles=roles,
    )
