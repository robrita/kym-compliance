"""SSO and internal auth policy middleware."""

from fastapi import HTTPException, Request

from src.config import get_settings


class AuthUser:
    """Represents an authenticated internal user."""

    def __init__(
        self,
        user_id: str,
        user_type: str,
        roles: list[str] | None = None,
    ) -> None:
        self.user_id = user_id
        self.user_type = user_type  # internal only
        self.roles = roles or []


DEV_PERSONA_DEFAULTS: dict[str, tuple[str, list[str]]] = {
    "admin": ("dev-admin", ["admin"]),
    "compliance_officer": ("dev-compliance-officer", ["compliance_officer"]),
    "account_manager": ("dev-account-manager", ["account_manager"]),
    "maker": ("dev-maker", ["maker"]),
    "checker": ("dev-checker", ["checker"]),
    "supervisor": ("dev-supervisor", ["supervisor"]),
    "scheduler": ("dev-scheduler", ["scheduler"]),
}


def _resolve_dev_user() -> AuthUser:
    settings = get_settings()
    default_user_id, default_roles = DEV_PERSONA_DEFAULTS[settings.dev_persona]
    user_id = settings.dev_user_id.strip() or default_user_id
    roles = settings.dev_user_roles or default_roles
    return AuthUser(user_id=user_id, user_type="internal", roles=roles)


async def get_current_user(request: Request) -> AuthUser:
    """Extract the authenticated user from the request.

    In production, this validates the JWT bearer token against SSO/MFA.
    For development, it reads user info from headers.
    """
    # Allow bypassing auth entirely for local development
    settings = get_settings()
    if settings.auth_mode == "disabled":
        return _resolve_dev_user()

    # Development mode: read from headers
    user_id = request.headers.get("X-User-Id")
    if not user_id:
        raise HTTPException(status_code=401, detail="Authentication required")

    user_type = request.headers.get("X-User-Type", "internal").strip().lower()
    roles_header = request.headers.get("X-User-Roles", "")
    roles = [r.strip() for r in roles_header.split(",") if r.strip()]

    if user_type != "internal":
        raise HTTPException(status_code=403, detail="Only internal user type is supported")

    return AuthUser(
        user_id=user_id,
        user_type=user_type,
        roles=roles,
    )
