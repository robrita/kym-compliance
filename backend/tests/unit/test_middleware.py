"""Unit tests for middleware — auth policy, tenant scope, rate limit."""

from unittest.mock import patch

import pytest
from src.exceptions import ForbiddenError
from src.middleware.auth_policy import AuthUser
from src.middleware.tenant_scope import TenantScopeGuard
from starlette.testclient import TestClient


# ---------------------------------------------------------------------------
# AuthUser
# ---------------------------------------------------------------------------
class TestAuthUser:
    def test_internal_user(self) -> None:
        user = AuthUser(user_id="u-1", user_type="internal", roles=["admin", "maker"])
        assert user.user_id == "u-1"
        assert user.user_type == "internal"
        assert "admin" in user.roles

    def test_scheduler_user(self) -> None:
        user = AuthUser(user_id="u-2", user_type="internal", roles=["scheduler"])
        assert user.user_type == "internal"
        assert user.roles == ["scheduler"]

    def test_default_roles(self) -> None:
        user = AuthUser(user_id="u-3", user_type="internal")
        assert user.roles == []


# ---------------------------------------------------------------------------
# Tenant Scope Guard
# ---------------------------------------------------------------------------
class TestTenantScopeGuard:
    def setup_method(self) -> None:
        self.guard = TenantScopeGuard()

    def test_internal_user_passes(self) -> None:
        user = AuthUser(user_id="u-1", user_type="internal")
        self.guard.enforce(user, "any-merchant")

    def test_non_internal_blocked(self) -> None:
        user = AuthUser(user_id="u-2", user_type="external")
        with pytest.raises(ForbiddenError, match="internal users only"):
            self.guard.enforce(user, "any-merchant")


# ---------------------------------------------------------------------------
# get_current_user (requires FastAPI test app)
# ---------------------------------------------------------------------------
class TestGetCurrentUser:
    """Test get_current_user via a minimal FastAPI app.

    Patches get_settings so auth_mode='header' regardless of .env.
    """

    def _make_app(self):  # noqa: ANN202
        from fastapi import Depends, FastAPI
        from src.middleware.auth_policy import get_current_user

        app = FastAPI()

        @app.get("/test-auth")
        async def test_route(user: AuthUser = Depends(get_current_user)):  # noqa: B008
            return {
                "userId": user.user_id,
                "userType": user.user_type,
                "roles": user.roles,
            }

        return app

    def _patch_auth_enabled(self):  # noqa: ANN202
        """Return a context manager that forces auth_mode='header'."""
        from src.config import Settings

        mock_settings = Settings(
            _env_file=None,
            auth_mode="header",
            cosmos_endpoint="https://test.documents.azure.com:443/",
        )  # type: ignore[call-arg]
        return patch("src.middleware.auth_policy.get_settings", return_value=mock_settings)

    def test_missing_user_id_returns_401(self) -> None:
        with self._patch_auth_enabled():
            client = TestClient(self._make_app())
            resp = client.get("/test-auth")
            assert resp.status_code == 401

    def test_internal_user(self) -> None:
        with self._patch_auth_enabled():
            client = TestClient(self._make_app())
            resp = client.get(
                "/test-auth",
                headers={
                    "X-User-Id": "user-1",
                    "X-User-Type": "internal",
                    "X-User-Roles": "admin,maker",
                },
            )
            assert resp.status_code == 200
            data = resp.json()
            assert data["userId"] == "user-1"
            assert data["userType"] == "internal"
            assert "admin" in data["roles"]

    def test_non_internal_user_type_is_rejected(self) -> None:
        with self._patch_auth_enabled():
            client = TestClient(self._make_app())
            resp = client.get(
                "/test-auth",
                headers={
                    "X-User-Id": "user-2",
                    "X-User-Type": "merchant",
                },
            )
            assert resp.status_code == 403

    def test_dev_bypass_persona(self) -> None:
        from src.config import Settings

        mock_settings = Settings(
            _env_file=None,
            cosmos_endpoint="https://test.documents.azure.com:443/",
            auth_mode="disabled",
            dev_persona="scheduler",
            dev_user_id="",
            dev_user_roles=[],
        )  # type: ignore[call-arg]
        with patch("src.middleware.auth_policy.get_settings", return_value=mock_settings):
            client = TestClient(self._make_app())
            resp = client.get("/test-auth")
            assert resp.status_code == 200
            data = resp.json()
            assert data["userId"] == "dev-scheduler"
            assert data["roles"] == ["scheduler"]
