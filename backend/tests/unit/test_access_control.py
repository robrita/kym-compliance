"""Unit tests for AccessControlService — role-to-capability resolution."""

from __future__ import annotations

import pytest
from src.middleware.auth_policy import AuthUser
from src.services.security.access_control import AccessControlService


def _make_service() -> AccessControlService:
    """Create an AccessControlService (code-defined matrix, no DB)."""
    return AccessControlService()


def _make_user(roles: list[str]) -> AuthUser:
    return AuthUser(user_id="test-user", user_type="internal", roles=roles)


class TestGetEffectiveCapabilities:
    @pytest.mark.asyncio
    async def test_admin_has_configuration_manage(self) -> None:
        svc = _make_service()
        caps = await svc.get_effective_capabilities(["admin"])
        assert "configuration:manage" in caps
        assert "audit:export" in caps

    @pytest.mark.asyncio
    async def test_admin_has_all_route_views(self) -> None:
        svc = _make_service()
        caps = await svc.get_effective_capabilities(["admin"])
        assert "route:tracker:view" in caps
        assert "route:partners:view" in caps
        assert "route:configuration:view" in caps
        assert "route:audit:view" in caps
        assert "tracker:send-review" in caps
        assert "tracker:checker-action" in caps

    @pytest.mark.asyncio
    async def test_maker_has_tracker_review(self) -> None:
        svc = _make_service()
        caps = await svc.get_effective_capabilities(["maker"])
        assert "tracker:send-review" in caps
        assert "partners:view" in caps
        assert "route:tracker:view" in caps

    @pytest.mark.asyncio
    async def test_maker_lacks_checker_capabilities(self) -> None:
        svc = _make_service()
        caps = await svc.get_effective_capabilities(["maker"])
        assert "tracker:checker-action" not in caps

    @pytest.mark.asyncio
    async def test_checker_has_checker_action(self) -> None:
        svc = _make_service()
        caps = await svc.get_effective_capabilities(["checker"])
        assert "tracker:checker-action" in caps
        assert "partners:view" in caps
        assert "route:tracker:view" in caps

    @pytest.mark.asyncio
    async def test_checker_lacks_maker_capabilities(self) -> None:
        svc = _make_service()
        caps = await svc.get_effective_capabilities(["checker"])
        assert "tracker:send-review" not in caps

    @pytest.mark.asyncio
    async def test_supervisor_has_audit_view(self) -> None:
        svc = _make_service()
        caps = await svc.get_effective_capabilities(["supervisor"])
        assert "audit:view" in caps
        assert "partners:view" in caps
        assert "partners:lock" in caps

    @pytest.mark.asyncio
    async def test_scheduler_minimal_capabilities(self) -> None:
        svc = _make_service()
        caps = await svc.get_effective_capabilities(["scheduler"])
        assert "route:dashboard:view" in caps
        assert "route:tracker:view" in caps
        assert "partners:view" not in caps
        assert "audit:view" not in caps

    @pytest.mark.asyncio
    async def test_account_manager_no_tracker(self) -> None:
        svc = _make_service()
        caps = await svc.get_effective_capabilities(["account_manager"])
        assert "route:tracker:view" not in caps

    @pytest.mark.asyncio
    async def test_compliance_officer_lacks_audit(self) -> None:
        svc = _make_service()
        caps = await svc.get_effective_capabilities(["compliance_officer"])
        assert "audit:view" not in caps
        assert "audit:export" not in caps
        assert "route:audit:view" not in caps
        assert "partners:manage" in caps

    @pytest.mark.asyncio
    async def test_multi_role_union(self) -> None:
        svc = _make_service()
        caps = await svc.get_effective_capabilities(["maker", "checker"])
        assert "tracker:send-review" in caps
        assert "tracker:checker-action" in caps

    @pytest.mark.asyncio
    async def test_unknown_role_returns_empty(self) -> None:
        svc = _make_service()
        caps = await svc.get_effective_capabilities(["nonexistent_role"])
        assert caps == []

    @pytest.mark.asyncio
    async def test_empty_roles_returns_empty(self) -> None:
        svc = _make_service()
        caps = await svc.get_effective_capabilities([])
        assert caps == []

    @pytest.mark.asyncio
    async def test_results_are_sorted(self) -> None:
        svc = _make_service()
        caps = await svc.get_effective_capabilities(["admin"])
        assert caps == sorted(caps)


class TestIsAllowed:
    @pytest.mark.asyncio
    async def test_allowed_capability(self) -> None:
        svc = _make_service()
        user = _make_user(["maker"])
        assert await svc.is_allowed(user, "tracker:send-review") is True

    @pytest.mark.asyncio
    async def test_denied_capability(self) -> None:
        svc = _make_service()
        user = _make_user(["maker"])
        assert await svc.is_allowed(user, "tracker:checker-action") is False

    @pytest.mark.asyncio
    async def test_admin_can_manage_config(self) -> None:
        svc = _make_service()
        user = _make_user(["admin"])
        assert await svc.is_allowed(user, "configuration:manage") is True

    @pytest.mark.asyncio
    async def test_checker_cannot_manage_config(self) -> None:
        svc = _make_service()
        user = _make_user(["checker"])
        assert await svc.is_allowed(user, "configuration:manage") is False
