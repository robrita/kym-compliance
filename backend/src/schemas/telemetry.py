"""Schemas for frontend-to-backend telemetry ingestion."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class FrontendErrorTelemetryRequest(BaseModel):
    """Frontend error telemetry payload."""

    kind: str = Field(min_length=1, max_length=64)
    message: str = Field(min_length=1, max_length=2000)
    stack: str | None = Field(default=None, max_length=8000)
    url: str | None = Field(default=None, max_length=2048)
    component: str | None = Field(default=None, max_length=256)
    occurred_at: datetime | None = Field(default=None, alias="occurredAt")
    metadata: dict[str, Any] = Field(default_factory=dict)

    model_config = {"populate_by_name": True}
