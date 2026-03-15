"""Unit tests for application configuration."""

import pytest
from src.config import Settings


class TestSettings:
    def test_defaults(self) -> None:
        settings = Settings(
            _env_file=None,  # type: ignore[call-arg]
            cosmos_endpoint="https://test.documents.azure.com:443/",
        )
        assert settings.cosmos_endpoint == "https://test.documents.azure.com:443/"
        assert settings.cosmos_database == "rekym"
        assert settings.cosmos_auth_mode == "entra"
        assert settings.auth_mode == "header"
        assert settings.dev_persona == "admin"
        assert settings.app_env == "development"
        assert settings.app_debug is True
        assert settings.log_level == "INFO"
        assert settings.log_json is True
        assert settings.correlation_header_name == "X-Request-Id"
        assert settings.rate_limit_tenant_per_min == 120
        assert settings.mfa_max_attempts == 5

    def test_cors_origins_from_string(self) -> None:
        origins = Settings.parse_cors_origins("http://a.com, http://b.com")
        assert origins == ["http://a.com", "http://b.com"]

    def test_cors_origins_from_list(self) -> None:
        origins = Settings.parse_cors_origins(["http://a.com"])
        assert origins == ["http://a.com"]

    def test_cors_origins_empty_string(self) -> None:
        origins = Settings.parse_cors_origins("")
        assert origins == []

    def test_dev_user_roles_from_string(self) -> None:
        roles = Settings.parse_dev_user_roles("admin,maker")
        assert roles == ["admin", "maker"]


class TestStartupValidation:
    """Tests for fail-fast model_validator on Settings."""

    def test_cosmos_endpoint_required(self) -> None:
        with pytest.raises(ValueError, match="COSMOS_ENDPOINT is required"):
            Settings(
                _env_file=None,  # type: ignore[call-arg]
            )

    def test_cosmos_key_required_when_auth_mode_key(self) -> None:
        with pytest.raises(ValueError, match="COSMOS_KEY is required"):
            Settings(
                _env_file=None,  # type: ignore[call-arg]
                cosmos_endpoint="https://test.documents.azure.com:443/",
                cosmos_auth_mode="key",
                cosmos_key="",
            )

    def test_cosmos_key_accepted_when_provided(self) -> None:
        settings = Settings(
            _env_file=None,  # type: ignore[call-arg]
            cosmos_endpoint="https://test.documents.azure.com:443/",
            cosmos_auth_mode="key",
            cosmos_key="test-key-123",
        )
        assert settings.cosmos_key.get_secret_value() == "test-key-123"

    def test_production_rejects_disabled_auth(self) -> None:
        with pytest.raises(ValueError, match="AUTH_MODE='disabled' is not allowed in production"):
            Settings(
                _env_file=None,  # type: ignore[call-arg]
                cosmos_endpoint="https://test.documents.azure.com:443/",
                app_env="production",
                auth_mode="disabled",
                app_debug=False,
            )

    def test_production_rejects_debug_mode(self) -> None:
        with pytest.raises(ValueError, match="APP_DEBUG=true is not allowed in production"):
            Settings(
                _env_file=None,  # type: ignore[call-arg]
                cosmos_endpoint="https://test.documents.azure.com:443/",
                app_env="production",
                app_debug=True,
            )

    def test_production_valid_config_passes(self) -> None:
        settings = Settings(
            _env_file=None,  # type: ignore[call-arg]
            cosmos_endpoint="https://test.documents.azure.com:443/",
            app_env="production",
            app_debug=False,
            auth_mode="header",
            azure_openai_endpoint="https://test.openai.azure.com/",
        )
        assert settings.app_env == "production"
        assert settings.app_debug is False
