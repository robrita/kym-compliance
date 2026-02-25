"""Audit trail route — timeline retrieval and compliance export."""

from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse

from src.dependencies import get_audit_repo, get_case_repo, get_tenant_guard
from src.exceptions import NotFoundError
from src.middleware.auth_policy import AuthUser, get_current_user
from src.middleware.tenant_scope import TenantScopeGuard
from src.repositories.audit import AuditEventRepository
from src.repositories.case import CaseRepository
from src.services.audit.compliance_export import ComplianceExportService

router = APIRouter(prefix="/cases/{case_id}", tags=["audit"])


@router.get("/audit-trail")
async def get_audit_trail(
    case_id: str,
    user: AuthUser = Depends(get_current_user),
    case_repo: CaseRepository = Depends(get_case_repo),
    tenant_guard: TenantScopeGuard = Depends(get_tenant_guard),
    audit_repo: AuditEventRepository = Depends(get_audit_repo),
) -> list[dict[str, Any]]:
    """Retrieve replayable audit timeline for a case."""
    # Verify case exists and enforce tenant isolation
    results = await case_repo.query(
        "SELECT * FROM c WHERE c.caseId = @caseId",
        parameters=[{"name": "@caseId", "value": case_id}],
    )
    if not results:
        raise NotFoundError(f"Case {case_id} not found")

    tenant_guard.enforce(user, results[0]["merchantId"])

    return await audit_repo.get_timeline(case_id)


@router.get("/audit-trail/export")
async def export_audit_trail(
    case_id: str,
    export_format: str = Query(default="json", pattern="^(json|csv)$"),
    user: AuthUser = Depends(get_current_user),
    case_repo: CaseRepository = Depends(get_case_repo),
    tenant_guard: TenantScopeGuard = Depends(get_tenant_guard),
    audit_repo: AuditEventRepository = Depends(get_audit_repo),
) -> Any:
    """Export audit timeline as compliance-ready report (JSON or CSV)."""
    results = await case_repo.query(
        "SELECT * FROM c WHERE c.caseId = @caseId",
        parameters=[{"name": "@caseId", "value": case_id}],
    )
    if not results:
        raise NotFoundError(f"Case {case_id} not found")

    tenant_guard.enforce(user, results[0]["merchantId"])

    exporter = ComplianceExportService(audit_repo)
    content = await exporter.export_timeline(case_id, fmt=export_format)

    if export_format == "csv":
        return PlainTextResponse(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=audit-{case_id}.csv"},
        )

    return PlainTextResponse(
        content=content,
        media_type="application/json",
        headers={"Content-Disposition": f"attachment; filename=audit-{case_id}.json"},
    )
