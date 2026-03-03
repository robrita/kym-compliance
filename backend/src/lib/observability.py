"""Observability helpers: logging formatters, correlation context, and App Insights wiring."""

from __future__ import annotations

import json
import logging
from contextvars import ContextVar, Token
from datetime import UTC, datetime
from typing import Any

from src.config import Settings

_correlation_id_ctx: ContextVar[str] = ContextVar("correlation_id", default="-")
_telemetry_initialized = False


def set_correlation_id(correlation_id: str) -> Token[str]:
    """Set per-request correlation ID in context vars and return reset token."""
    return _correlation_id_ctx.set(correlation_id)


def reset_correlation_id(token: Token[str]) -> None:
    """Reset correlation ID context to previous state."""
    _correlation_id_ctx.reset(token)


def get_correlation_id() -> str:
    """Get the active request correlation ID, if available."""
    return _correlation_id_ctx.get()


class CorrelationIdFilter(logging.Filter):
    """Inject current correlation ID into every log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        if not hasattr(record, "correlationId"):
            record.correlationId = get_correlation_id()
        if not hasattr(record, "method"):
            record.method = "-"
        if not hasattr(record, "path"):
            record.path = "-"
        if not hasattr(record, "status"):
            record.status = 0
        if not hasattr(record, "durationMs"):
            record.durationMs = 0.0
        return True


class JsonLogFormatter(logging.Formatter):
    """Format logs as JSON with a stable schema for production parsing."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "correlationId": getattr(record, "correlationId", get_correlation_id()),
            "method": getattr(record, "method", "-"),
            "path": getattr(record, "path", "-"),
            "status": getattr(record, "status", 0),
            "durationMs": getattr(record, "durationMs", 0.0),
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(settings: Settings) -> None:
    """Configure root logger with project-specific observability defaults."""
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.setLevel(log_level)

    stream_handler = logging.StreamHandler()
    stream_handler.addFilter(CorrelationIdFilter())
    if settings.log_json:
        stream_handler.setFormatter(JsonLogFormatter())
    else:
        stream_handler.setFormatter(
            logging.Formatter(
                "%(asctime)s %(levelname)s %(name)s %(message)s "
                "correlationId=%(correlationId)s method=%(method)s path=%(path)s "
                "status=%(status)s durationMs=%(durationMs)s"
            )
        )

    root_logger.addHandler(stream_handler)

    if not settings.log_include_uvicorn_access:
        uvicorn_access_logger = logging.getLogger("uvicorn.access")
        uvicorn_access_logger.handlers.clear()
        uvicorn_access_logger.propagate = False
        uvicorn_access_logger.disabled = True

    # Suppress noisy Azure SDK HTTP-level loggers (they log every request/response at INFO)
    for azure_logger_name in (
        "azure.cosmos._cosmos_http_logging_policy",
        "azure.core.pipeline.policies.http_logging_policy",
        "azure.identity",
    ):
        logging.getLogger(azure_logger_name).setLevel(logging.WARNING)


def configure_application_insights(settings: Settings) -> None:
    """Initialize Azure Monitor OpenTelemetry exporter when configured."""
    global _telemetry_initialized
    if _telemetry_initialized:
        return

    connection_string = settings.application_insights_connection_string.get_secret_value().strip()
    if not connection_string:
        return

    logger = logging.getLogger(__name__)
    try:
        from azure.monitor.opentelemetry import configure_azure_monitor

        configure_azure_monitor(
            connection_string=connection_string,
            logger_name="src",
        )
        _telemetry_initialized = True
        logger.info("Azure Application Insights telemetry configured")
    except Exception:
        logger.exception("Failed to configure Azure Application Insights telemetry")


def build_log_extra(
    correlation_id: str,
    method: str,
    path: str,
    status: int,
    duration_ms: float,
) -> dict[str, Any]:
    """Build standardized logging extras matching required output fields."""
    return {
        "correlationId": correlation_id,
        "method": method,
        "path": path,
        "status": status,
        "durationMs": round(duration_ms, 2),
    }
