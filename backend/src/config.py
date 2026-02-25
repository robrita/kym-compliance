"""
Application configuration using pydantic-settings.

All configuration is loaded from environment variables with sensible defaults
for local development.

Security: Secrets use SecretStr to prevent accidental logging.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # =========================================================================
    # Cosmos DB
    # =========================================================================
    cosmos_endpoint: str = Field(
        default="https://localhost:8081",
        description="Cosmos DB account endpoint URL",
    )
    cosmos_database: str = Field(
        default="rekym",
        description="Cosmos DB database name",
    )
    cosmos_auth_mode: Literal["entra", "key"] = Field(
        default="entra",
        description="Auth mode: 'entra' (DefaultAzureCredential) or 'key'",
    )
    cosmos_key: SecretStr = Field(
        default=SecretStr(""),
        description="Cosmos DB account key (only used when cosmos_auth_mode='key')",
    )

    # =========================================================================
    # Google Drive
    # =========================================================================
    google_drive_credentials_json: str = Field(
        default="",
        description="Google Drive service-account credentials JSON content",
    )
    google_drive_shared_drive_id: str = Field(
        default="",
        description="Google Drive shared drive ID",
    )

    # =========================================================================
    # SSO / Auth
    # =========================================================================
    sso_issuer: str = Field(
        default="",
        description="SSO token issuer URL",
    )
    sso_audience: str = Field(
        default="",
        description="SSO audience / client ID",
    )

    # =========================================================================
    # Rate Limits
    # =========================================================================
    rate_limit_tenant_per_min: int = Field(
        default=120,
        description="Max requests per tenant per minute",
        ge=1,
    )
    rate_limit_tenant_per_hr: int = Field(
        default=3000,
        description="Max requests per tenant per hour",
        ge=1,
    )
    rate_limit_user_per_min: int = Field(
        default=30,
        description="Max requests per user per minute",
        ge=1,
    )
    rate_limit_user_per_hr: int = Field(
        default=600,
        description="Max requests per user per hour",
        ge=1,
    )

    # =========================================================================
    # MFA Lockout
    # =========================================================================
    mfa_max_attempts: int = Field(
        default=5,
        description="Max MFA attempts before lockout",
        ge=1,
    )
    mfa_lockout_minutes: int = Field(
        default=30,
        description="MFA lockout duration in minutes",
        ge=1,
    )

    # =========================================================================
    # App
    # =========================================================================
    app_env: Literal["development", "staging", "production"] = Field(
        default="development",
        description="Application environment",
    )
    app_debug: bool = Field(
        default=True,
        description="Enable debug mode",
    )
    cors_origins: list[str] = Field(
        default=["http://localhost:5173"],
        description="Allowed CORS origins",
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: object) -> object:
        """Accept comma-separated string or JSON array from env vars."""
        if isinstance(v, str):
            return [s.strip() for s in v.split(",") if s.strip()]
        return v


@lru_cache
def get_settings() -> Settings:
    """Get cached application settings (singleton)."""
    return Settings()
