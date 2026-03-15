"""FastAPI dependency injection container."""

from collections.abc import Awaitable, Callable
from functools import lru_cache

from fastapi import Depends, Request

from src.config import get_settings
from src.cosmos.client import CosmosClientManager
from src.exceptions import ForbiddenError
from src.integrations.email.provider import EmailProvider
from src.lib.blob_storage import BlobStorageClient
from src.middleware.auth_policy import AuthUser, get_current_user
from src.middleware.tenant_scope import TenantScopeGuard
from src.repositories.account_manager import AccountManagerRepository
from src.repositories.audit import AuditEventRepository
from src.repositories.partner import PartnerRepository
from src.repositories.tracker_task import TrackerTaskRepository
from src.repositories.upload import UploadRepository
from src.repositories.upload_check import UploadCheckRepository
from src.repositories.upload_content import UploadContentRepository
from src.repositories.workflow_config import WorkflowConfigRepository
from src.services.audit.audit_writer import AuditWriter
from src.services.partner_document_service import PartnerDocumentService
from src.services.partners.confirmation_service import PartnerConfirmationService
from src.services.partners.partner_service import PartnerService
from src.services.partners.tracker_service import TrackerService
from src.services.security.access_control import AccessControlService
from src.services.security.mfa_lockout import MfaLockoutService
from src.services.security.rate_limit import RateLimitService
from src.services.upload_check.upload_check_service import UploadCheckService

# get_settings is imported from src.config (centralized singleton)


def get_cosmos_manager(request: Request) -> CosmosClientManager:
    manager: CosmosClientManager = request.app.state.cosmos_manager
    return manager


def get_blob_storage(request: Request) -> BlobStorageClient:
    client: BlobStorageClient = request.app.state.blob_storage
    return client


def get_audit_repo(
    cosmos: CosmosClientManager = Depends(get_cosmos_manager),
) -> AuditEventRepository:
    return AuditEventRepository(cosmos.database)


def get_audit_writer(
    audit_repo: AuditEventRepository = Depends(get_audit_repo),
) -> AuditWriter:
    return AuditWriter(audit_repo)


def get_tenant_guard() -> TenantScopeGuard:
    return TenantScopeGuard()


def get_partner_repo(
    cosmos: CosmosClientManager = Depends(get_cosmos_manager),
) -> PartnerRepository:
    return PartnerRepository(cosmos.database)


def get_partner_service(
    repo: PartnerRepository = Depends(get_partner_repo),
    audit_writer: AuditWriter = Depends(get_audit_writer),
) -> PartnerService:
    return PartnerService(repo, audit_writer)


def get_account_manager_repo(
    cosmos: CosmosClientManager = Depends(get_cosmos_manager),
) -> AccountManagerRepository:
    return AccountManagerRepository(cosmos.database)


def get_workflow_config_repo(
    cosmos: CosmosClientManager = Depends(get_cosmos_manager),
) -> WorkflowConfigRepository:
    return WorkflowConfigRepository(cosmos.database)


def get_access_control_service() -> AccessControlService:
    return AccessControlService()


def get_tracker_task_repo(
    cosmos: CosmosClientManager = Depends(get_cosmos_manager),
) -> TrackerTaskRepository:
    return TrackerTaskRepository(cosmos.database)


def get_partner_confirmation_service(
    partner_repo: PartnerRepository = Depends(get_partner_repo),
    account_manager_repo: AccountManagerRepository = Depends(get_account_manager_repo),
    config_repo: WorkflowConfigRepository = Depends(get_workflow_config_repo),
    audit_writer: AuditWriter = Depends(get_audit_writer),
) -> PartnerConfirmationService:
    return PartnerConfirmationService(
        partner_repo=partner_repo,
        task_repo=None,
        account_manager_repo=account_manager_repo,
        config_repo=config_repo,
        audit_writer=audit_writer,
        email_provider=EmailProvider(settings=get_settings()),
        settings=get_settings(),
    )


def get_upload_repo(
    cosmos: CosmosClientManager = Depends(get_cosmos_manager),
) -> UploadRepository:
    return UploadRepository(cosmos.database)


def get_tracker_service(
    partner_repo: PartnerRepository = Depends(get_partner_repo),
    task_repo: TrackerTaskRepository = Depends(get_tracker_task_repo),
    upload_repo: UploadRepository = Depends(get_upload_repo),
    audit_writer: AuditWriter = Depends(get_audit_writer),
) -> TrackerService:
    return TrackerService(
        partner_repo=partner_repo,
        task_repo=task_repo,
        upload_repo=upload_repo,
        audit_writer=audit_writer,
        email_provider=EmailProvider(settings=get_settings()),
        settings=get_settings(),
    )


async def require_admin_role(
    user: AuthUser = Depends(get_current_user),
    access_control: AccessControlService = Depends(get_access_control_service),
) -> AuthUser:
    """Dependency that enforces admin role. Returns the user if authorized."""
    if not await access_control.is_allowed(user, "configuration:manage"):
        raise ForbiddenError("Admin role required")
    return user


async def require_compliance_or_admin_role(
    user: AuthUser = Depends(get_current_user),
    access_control: AccessControlService = Depends(get_access_control_service),
) -> AuthUser:
    """Dependency that enforces compliance_officer or admin role."""
    if not await access_control.is_allowed(user, "configuration:view"):
        raise ForbiddenError("Compliance officer or admin role required")
    return user


def require_capability(capability: str) -> Callable[..., Awaitable[AuthUser]]:
    """Build a dependency that enforces a specific capability."""

    async def _dependency(
        user: AuthUser = Depends(get_current_user),
        access_control: AccessControlService = Depends(get_access_control_service),
    ) -> AuthUser:
        if not await access_control.is_allowed(user, capability):
            raise ForbiddenError(f"Missing capability: {capability}")
        return user

    return _dependency


@lru_cache
def get_rate_limit_service() -> RateLimitService:
    settings = get_settings()
    return RateLimitService(
        tenant_per_min=settings.rate_limit_tenant_per_min,
        tenant_per_hr=settings.rate_limit_tenant_per_hr,
        user_per_min=settings.rate_limit_user_per_min,
        user_per_hr=settings.rate_limit_user_per_hr,
    )


@lru_cache
def get_mfa_lockout_service() -> MfaLockoutService:
    settings = get_settings()
    return MfaLockoutService(
        max_attempts=settings.mfa_max_attempts,
        lockout_minutes=settings.mfa_lockout_minutes,
    )


def get_upload_check_repo(
    cosmos: CosmosClientManager = Depends(get_cosmos_manager),
) -> UploadCheckRepository:
    return UploadCheckRepository(cosmos.database)


def get_upload_content_repo(
    cosmos: CosmosClientManager = Depends(get_cosmos_manager),
) -> UploadContentRepository:
    return UploadContentRepository(cosmos.database)


def get_partner_document_service(
    content_repo: UploadContentRepository = Depends(get_upload_content_repo),
    blob_storage: BlobStorageClient = Depends(get_blob_storage),
) -> PartnerDocumentService:
    return PartnerDocumentService(
        content_repo=content_repo,
        blob_storage=blob_storage,
    )


def get_upload_check_service(
    check_repo: UploadCheckRepository = Depends(get_upload_check_repo),
    content_repo: UploadContentRepository = Depends(get_upload_content_repo),
    audit_writer: AuditWriter = Depends(get_audit_writer),
) -> UploadCheckService:
    return UploadCheckService(
        check_repo=check_repo,
        content_repo=content_repo,
        audit_writer=audit_writer,
        settings=get_settings(),
    )
