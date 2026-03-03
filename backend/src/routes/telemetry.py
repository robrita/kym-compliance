"""Telemetry ingestion endpoints."""

import logging
from typing import Any

from fastapi import APIRouter, Request

from src.lib.observability import get_correlation_id
from src.schemas.telemetry import FrontendErrorTelemetryRequest

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/telemetry", tags=["telemetry"])


@router.post("/frontend-error", status_code=202)
async def ingest_frontend_error(
    payload: FrontendErrorTelemetryRequest,
    request: Request,
) -> dict[str, Any]:
    """Accept sanitized frontend error events and emit them through backend telemetry pipeline."""
    correlation_id = getattr(request.state, "correlation_id", get_correlation_id())

    logger.warning(
        "Frontend error telemetry ingested: %s",
        payload.message,
        extra={
            "correlationId": correlation_id,
            "method": request.method,
            "path": request.url.path,
            "status": 202,
            "durationMs": 0.0,
        },
    )

    return {
        "status": "accepted",
        "correlationId": correlation_id,
        "kind": payload.kind,
    }
