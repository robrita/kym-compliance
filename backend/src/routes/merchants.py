"""Merchant profile minimal CRUD route."""

from typing import Any

from fastapi import APIRouter, Depends

from src.dependencies import get_merchant_repo, get_tenant_guard
from src.middleware.auth_policy import AuthUser, get_current_user
from src.middleware.tenant_scope import TenantScopeGuard
from src.repositories.merchant_profile import MerchantProfileRepository

router = APIRouter(prefix="/merchants", tags=["merchants"])


@router.get("")
async def list_merchants(
    status: str | None = None,
    user: AuthUser = Depends(get_current_user),
    repo: MerchantProfileRepository = Depends(get_merchant_repo),
) -> list[dict[str, Any]]:
    """List merchant profiles. Merchant users see only their own."""
    if user.user_type == "merchant" and user.merchant_id:
        merchant = await repo.get_by_merchant_id(user.merchant_id)
        return [merchant]

    if status:
        return await repo.list_by_status(status)
    return await repo.list_all()


@router.get("/{merchant_id}")
async def get_merchant(
    merchant_id: str,
    user: AuthUser = Depends(get_current_user),
    repo: MerchantProfileRepository = Depends(get_merchant_repo),
    tenant_guard: TenantScopeGuard = Depends(get_tenant_guard),
) -> dict[str, Any]:
    """Get a merchant profile by ID."""
    tenant_guard.enforce(user, merchant_id)
    return await repo.get_by_merchant_id(merchant_id)
