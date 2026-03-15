"""Partners route — full CRUD for partner records. Write ops restricted to admin role."""

from typing import Any

from fastapi import APIRouter, Depends, Query

from src.dependencies import get_partner_document_service, get_partner_service, require_capability
from src.middleware.auth_policy import AuthUser
from src.schemas.partner import (
    DashboardStats,
    PaginatedPartnerList,
    PartnerCreateRequest,
    PartnerResponse,
    PartnerUpdateRequest,
)
from src.schemas.upload_content import PartnerDocumentsListResponse
from src.services.partner_document_service import PartnerDocumentService
from src.services.partners.partner_service import PartnerService

router = APIRouter(prefix="/partners", tags=["partners"])


@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(
    user: AuthUser = Depends(require_capability("partners:view")),
    service: PartnerService = Depends(get_partner_service),
) -> dict[str, Any]:
    """Return aggregate dashboard statistics."""
    return await service.get_dashboard_stats()


@router.get("", response_model=PaginatedPartnerList)
async def list_partners(
    search: str | None = Query(
        default=None,
        description="Text search: name, mobile, business name, email",
    ),
    product: str | None = Query(default=None),
    industry: str | None = Query(default=None, alias="companyIndustry"),
    region: str | None = Query(default=None, alias="businessAddressRegion"),
    confirmation_status: str | None = Query(
        default=None,
        alias="confirmationStatus",
        description="Filter by confirmation status",
    ),
    tracker_status: str | None = Query(
        default=None,
        alias="trackerStatus",
        description="Filter by tracker workflow status",
    ),
    tracker_attention_severity: str | None = Query(
        default=None,
        alias="trackerAttentionSeverity",
        description="Filter by tracker attention severity",
    ),
    year: str | None = Query(default=None, alias="yearCreated"),
    offset: int = Query(default=0, ge=0, description="Number of records to skip"),
    limit: int = Query(default=50, ge=1, le=100, description="Page size (max 100)"),
    user: AuthUser = Depends(require_capability("partners:view")),
    service: PartnerService = Depends(get_partner_service),
) -> dict[str, Any]:
    """List partners with optional search, filters, and pagination."""
    return await service.list_partners_paginated(
        offset=offset,
        limit=limit,
        search=search,
        product=product,
        industry=industry,
        region=region,
        year=year,
        confirmation_status=confirmation_status,
        tracker_status=tracker_status,
        tracker_attention_severity=tracker_attention_severity,
    )


@router.get("/{partner_id}", response_model=PartnerResponse)
async def get_partner(
    partner_id: str,
    year_created: str = Query(alias="yearCreated"),
    user: AuthUser = Depends(require_capability("partners:view")),
    service: PartnerService = Depends(get_partner_service),
) -> dict[str, Any]:
    """Get a single partner by ID. Available to all internal users."""
    return await service.get_partner(partner_id, year_created)


@router.get("/{partner_id}/documents", response_model=PartnerDocumentsListResponse)
async def get_partner_documents(
    partner_id: str,
    user: AuthUser = Depends(require_capability("partners:view")),
    service: PartnerDocumentService = Depends(get_partner_document_service),
) -> dict[str, Any]:
    """Return extracted documents with SAS download URLs for a partner."""
    return await service.get_partner_documents(partner_id)


@router.post("", status_code=201, response_model=PartnerResponse)
async def create_partner(
    body: PartnerCreateRequest,
    user: AuthUser = Depends(require_capability("partners:manage")),
    service: PartnerService = Depends(get_partner_service),
) -> dict[str, Any]:
    """Create a new partner. Admin only."""
    data = body.model_dump(by_alias=True)
    return await service.create_partner(data, actor_id=user.user_id)


@router.put("/{partner_id}", response_model=PartnerResponse)
async def update_partner(
    partner_id: str,
    body: PartnerUpdateRequest,
    year_created: str = Query(alias="yearCreated"),
    user: AuthUser = Depends(require_capability("partners:manage")),
    service: PartnerService = Depends(get_partner_service),
) -> dict[str, Any]:
    """Update an existing partner. Admin only."""
    updates = body.model_dump(by_alias=True, exclude_none=True)
    return await service.update_partner(partner_id, year_created, updates, actor_id=user.user_id)


@router.delete("/{partner_id}", status_code=204)
async def delete_partner(
    partner_id: str,
    year_created: str = Query(alias="yearCreated"),
    user: AuthUser = Depends(require_capability("partners:manage")),
    service: PartnerService = Depends(get_partner_service),
) -> None:
    """Delete a partner. Admin only."""
    await service.delete_partner(partner_id, year_created, actor_id=user.user_id)
