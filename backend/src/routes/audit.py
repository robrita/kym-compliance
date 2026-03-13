"""Audit trail route — timeline retrieval, cursor-based browse, and compliance export."""

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse

from src.dependencies import get_audit_repo, require_capability
from src.middleware.auth_policy import AuthUser
from src.repositories.audit import AuditEventRepository
from src.services.audit.compliance_export import ComplianceExportService

router = APIRouter(tags=["audit"])

# Known action types for filter-options (maintained alongside audit_writer calls)
AUDIT_ACTIONS: list[str] = [
    "partner_created",
    "partner_updated",
    "partner_deleted",
    "partner_nomination_sent",
    "partner_nomination_resent",
    "partner_feedback_submitted",
    "partner_feedback_returned",
    "partner_updates_confirmed",
    "partner_daily_nudge_sent",
    "account_manager_created",
    "account_manager_updated",
    "account_manager_deleted",
    "tracker_review_sent",
    "tracker_checker_feedback_submitted",
    "workflow_config_updated",
    "access_matrix_updated",
]


@router.get("/audit-trail/filter-options")
async def get_filter_options(
    user: AuthUser = Depends(require_capability("audit:view")),
) -> dict[str, Any]:
    """Return static filter option values for audit log browse UI."""
    current_year = datetime.now(UTC).year
    # Provide a sensible range of years for the year filter
    years = list(range(current_year, current_year - 5, -1))
    return {
        "entityTypes": ["partner", "tracker_task"],
        "actions": AUDIT_ACTIONS,
        "actorTypes": ["user", "system_agent"],
        "yearsCreated": years,
    }


@router.get("/audit-trail/browse")
async def browse_audit_events(
    year_created: int | None = Query(default=None, alias="yearCreated", ge=2020, le=2100),
    entity_id: str | None = Query(default=None, alias="entityId"),
    entity_type: str | None = Query(
        default=None,
        alias="entityType",
        pattern="^(partner|tracker_task)$",
    ),
    action: str | None = Query(default=None),
    actor_type: str | None = Query(
        default=None,
        alias="actorType",
        pattern="^(user|system_agent)$",
    ),
    date_from: str | None = Query(default=None, alias="dateFrom"),
    date_to: str | None = Query(default=None, alias="dateTo"),
    entity_name: str | None = Query(default=None, alias="entityName", min_length=2),
    continuation_token: str | None = Query(default=None, alias="continuationToken"),
    limit: int = Query(default=50, ge=1, le=100),
    user: AuthUser = Depends(require_capability("audit:view")),
    audit_repo: AuditEventRepository = Depends(get_audit_repo),
) -> dict[str, Any]:
    """Browse audit events with cursor-based pagination.

    Defaults to the current year partition for fast single-partition reads.
    """
    # Default to current year for single-partition efficiency
    effective_year = year_created if year_created is not None else datetime.now(UTC).year

    items, next_token = await audit_repo.browse_page(
        limit=limit,
        continuation_token=continuation_token,
        year_created=effective_year,
        entity_id=entity_id,
        entity_type=entity_type,
        action=action,
        actor_type=actor_type,
        date_from=date_from,
        date_to=date_to,
        entity_name=entity_name,
    )
    return {
        "items": items,
        "continuationToken": next_token,
        "yearCreated": effective_year,
        "limit": limit,
    }


@router.get("/audit-trail")
async def get_audit_trail(
    entity_id: str = Query(..., alias="entityId"),
    entity_type: str = Query(..., alias="entityType", pattern="^(partner|tracker_task)$"),
    user: AuthUser = Depends(require_capability("audit:view")),
    audit_repo: AuditEventRepository = Depends(get_audit_repo),
) -> list[dict[str, Any]]:
    """Retrieve replayable audit timeline for a partner or tracker task."""
    return await audit_repo.get_timeline(entity_id)


@router.get("/audit-trail/export")
async def export_audit_trail(
    entity_id: str = Query(..., alias="entityId"),
    entity_type: str = Query(..., alias="entityType", pattern="^(partner|tracker_task)$"),
    export_format: str = Query(default="json", pattern="^(json|csv)$"),
    user: AuthUser = Depends(require_capability("audit:export")),
    audit_repo: AuditEventRepository = Depends(get_audit_repo),
) -> Any:
    """Export audit timeline as compliance-ready report (JSON or CSV)."""
    exporter = ComplianceExportService(audit_repo)
    content = await exporter.export_timeline(entity_id, fmt=export_format)

    if export_format == "csv":
        return PlainTextResponse(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=audit-{entity_id}.csv"},
        )

    return PlainTextResponse(
        content=content,
        media_type="application/json",
        headers={"Content-Disposition": f"attachment; filename=audit-{entity_id}.json"},
    )
