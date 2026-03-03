"""Capability-based authorization service using a code-defined access matrix."""

from __future__ import annotations

import logging
from typing import Any

from src.middleware.auth_policy import AuthUser
from src.schemas.access_control import RoleAccessMatrixPayload

logger = logging.getLogger(__name__)


DEFAULT_ACCESS_MATRIX_PAYLOAD: dict[str, Any] = {
    "roles": [
        {
            "role": "admin",
            "capabilities": [
                "configuration:view",
                "configuration:manage",
                "partners:view",
                "partners:manage",
                "partners:lock",
                "audit:view",
                "audit:export",
                "tracker:send-review",
                "tracker:checker-action",
                "route:dashboard:view",
                "route:partners:view",
                "route:tracker:view",
                "route:configuration:view",
                "route:audit:view",
            ],
        },
        {
            "role": "compliance_officer",
            "capabilities": [
                "configuration:view",
                "partners:view",
                "partners:manage",
                "route:dashboard:view",
                "route:partners:view",
                "route:tracker:view",
            ],
        },
        {
            "role": "account_manager",
            "capabilities": [
                "partners:view",
                "route:dashboard:view",
                "route:partners:view",
            ],
        },
        {
            "role": "maker",
            "capabilities": [
                "partners:view",
                "tracker:send-review",
                "route:dashboard:view",
                "route:partners:view",
                "route:tracker:view",
            ],
        },
        {
            "role": "checker",
            "capabilities": [
                "partners:view",
                "tracker:checker-action",
                "route:dashboard:view",
                "route:partners:view",
                "route:tracker:view",
            ],
        },
        {
            "role": "supervisor",
            "capabilities": [
                "configuration:view",
                "partners:view",
                "partners:lock",
                "audit:view",
                "route:dashboard:view",
                "route:partners:view",
                "route:tracker:view",
                "route:configuration:view",
                "route:audit:view",
            ],
        },
        {
            "role": "scheduler",
            "capabilities": [
                "route:dashboard:view",
                "route:tracker:view",
            ],
        },
    ]
}


class AccessControlService:
    """Evaluate role capability grants from the code-defined access matrix."""

    def __init__(self) -> None:
        payload = RoleAccessMatrixPayload.model_validate(DEFAULT_ACCESS_MATRIX_PAYLOAD)
        self._grants_by_role: dict[str, list[str]] = {
            item.role: item.capabilities for item in payload.roles
        }

    def get_matrix_payload(self) -> dict[str, Any]:
        """Return the hardcoded access matrix payload."""
        return dict(DEFAULT_ACCESS_MATRIX_PAYLOAD)

    async def get_effective_capabilities(self, roles: list[str]) -> list[str]:
        """Resolve and deduplicate capabilities for user roles."""
        effective: set[str] = set()
        normalized_roles = [role.strip().lower() for role in roles if role.strip()]

        for role in normalized_roles:
            effective.update(self._grants_by_role.get(role, []))

        return sorted(effective)

    async def is_allowed(self, user: AuthUser, capability: str) -> bool:
        """Check whether user has the requested capability."""
        effective = await self.get_effective_capabilities(user.roles)
        allowed = capability in effective
        logger.info(
            "Authorization decision computed",
            extra={
                "correlationId": "-",
                "method": "-",
                "path": "authorization",
                "status": 200 if allowed else 403,
                "durationMs": 0.0,
                "userId": user.user_id,
                "roles": user.roles,
                "capability": capability,
                "decision": "allow" if allowed else "deny",
            },
        )
        return allowed
