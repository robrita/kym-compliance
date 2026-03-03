"""Admin routes for partner workflow configuration."""

from typing import Any

from fastapi import APIRouter, Depends, Query

from src.dependencies import (
    get_access_control_service,
    get_partner_confirmation_service,
    require_admin_role,
    require_capability,
    require_compliance_or_admin_role,
)
from src.middleware.auth_policy import AuthUser, get_current_user
from src.schemas.access_control import (
    EffectiveAccessResponse,
)
from src.schemas.partner_workflow import (
    AccountManagerCreateRequest,
    AccountManagerUpdateRequest,
    PartnersPageLockRequest,
    PartnerWorkflowConfig,
)
from src.services.partners.confirmation_service import PartnerConfirmationService
from src.services.security.access_control import AccessControlService

router = APIRouter(prefix="/configuration", tags=["configuration"])


@router.get("/account-managers")
async def list_account_managers(
    active_only: bool = Query(default=False, alias="activeOnly"),
    user: AuthUser = Depends(require_compliance_or_admin_role),
    service: PartnerConfirmationService = Depends(get_partner_confirmation_service),
) -> list[dict[str, Any]]:
    """List account manager directory entries."""
    return await service.list_account_managers(active_only=active_only)


@router.post("/account-managers", status_code=201)
async def create_account_manager(
    body: AccountManagerCreateRequest,
    user: AuthUser = Depends(require_admin_role),
    service: PartnerConfirmationService = Depends(get_partner_confirmation_service),
) -> dict[str, Any]:
    """Create account manager directory entry."""
    return await service.create_account_manager(body, actor_id=user.user_id)


@router.put("/account-managers/{manager_id}")
async def update_account_manager(
    manager_id: str,
    body: AccountManagerUpdateRequest,
    user: AuthUser = Depends(require_admin_role),
    service: PartnerConfirmationService = Depends(get_partner_confirmation_service),
) -> dict[str, Any]:
    """Update account manager directory entry."""
    return await service.update_account_manager(manager_id, body, actor_id=user.user_id)


@router.delete("/account-managers/{manager_id}", status_code=204)
async def delete_account_manager(
    manager_id: str,
    user: AuthUser = Depends(require_admin_role),
    service: PartnerConfirmationService = Depends(get_partner_confirmation_service),
) -> None:
    """Delete account manager directory entry."""
    await service.delete_account_manager(manager_id, actor_id=user.user_id)


@router.get("/config")
async def get_config(
    user: AuthUser = Depends(require_compliance_or_admin_role),
    service: PartnerConfirmationService = Depends(get_partner_confirmation_service),
) -> PartnerWorkflowConfig:
    """Get workflow configuration."""
    return await service.get_workflow_config()


@router.put("/config")
async def upsert_config(
    body: PartnerWorkflowConfig,
    user: AuthUser = Depends(require_admin_role),
    service: PartnerConfirmationService = Depends(get_partner_confirmation_service),
) -> dict[str, Any]:
    """Update workflow configuration."""
    return await service.upsert_workflow_config(body, actor_id=user.user_id)


@router.put("/partners-page-lock")
async def set_partners_page_lock(
    body: PartnersPageLockRequest,
    user: AuthUser = Depends(require_capability("partners:lock")),
    service: PartnerConfirmationService = Depends(get_partner_confirmation_service),
) -> dict[str, Any]:
    """Lock or unlock the partners page from editing. Requires partners:lock capability."""
    return await service.set_partners_page_lock(body.locked, actor_id=user.user_id)


@router.get("/access-matrix")
async def get_access_matrix(
    user: AuthUser = Depends(require_compliance_or_admin_role),
    access_control: AccessControlService = Depends(get_access_control_service),
) -> dict[str, Any]:
    """Get the code-defined role access matrix (read-only)."""
    return {"payload": access_control.get_matrix_payload()}


@router.get("/access/me", response_model=EffectiveAccessResponse)
async def get_my_effective_access(
    user: AuthUser = Depends(get_current_user),
    access_control: AccessControlService = Depends(get_access_control_service),
) -> dict[str, Any]:
    """Return effective capability grants for current user."""
    capabilities = await access_control.get_effective_capabilities(user.roles)
    return {
        "userId": user.user_id,
        "roles": user.roles,
        "capabilities": capabilities,
    }
