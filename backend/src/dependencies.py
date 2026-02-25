"""FastAPI dependency injection container."""

from functools import lru_cache

from fastapi import Depends, Request

from src.config import get_settings
from src.cosmos.client import CosmosClientManager
from src.integrations.email.provider import EmailProvider
from src.middleware.tenant_scope import TenantScopeGuard
from src.repositories.audit import AuditEventRepository
from src.repositories.case import CaseRepository
from src.repositories.communication import CommunicationEventRepository
from src.repositories.document import DocumentRepository
from src.repositories.exception_resolution import ExceptionResolutionRepository
from src.repositories.merchant_profile import MerchantProfileRepository
from src.repositories.review import ApprovalDecisionRepository, ReviewRecordRepository
from src.services.audit.audit_writer import AuditWriter
from src.services.communications.reminder_scheduler import ReminderScheduler
from src.services.security.mfa_lockout import MfaLockoutService
from src.services.security.rate_limit import RateLimitService
from src.services.workflow.transition_guard import TransitionGuardService

# get_settings is imported from src.config (centralized singleton)


def get_cosmos_manager(request: Request) -> CosmosClientManager:
    manager: CosmosClientManager = request.app.state.cosmos_manager
    return manager


def get_case_repo(cosmos: CosmosClientManager = Depends(get_cosmos_manager)) -> CaseRepository:
    return CaseRepository(cosmos.database)


def get_merchant_repo(
    cosmos: CosmosClientManager = Depends(get_cosmos_manager),
) -> MerchantProfileRepository:
    return MerchantProfileRepository(cosmos.database)


def get_audit_repo(
    cosmos: CosmosClientManager = Depends(get_cosmos_manager),
) -> AuditEventRepository:
    return AuditEventRepository(cosmos.database)


def get_document_repo(
    cosmos: CosmosClientManager = Depends(get_cosmos_manager),
) -> DocumentRepository:
    return DocumentRepository(cosmos.database)


def get_communication_repo(
    cosmos: CosmosClientManager = Depends(get_cosmos_manager),
) -> CommunicationEventRepository:
    return CommunicationEventRepository(cosmos.database)


def get_exception_repo(
    cosmos: CosmosClientManager = Depends(get_cosmos_manager),
) -> ExceptionResolutionRepository:
    return ExceptionResolutionRepository(cosmos.database)


def get_review_repo(
    cosmos: CosmosClientManager = Depends(get_cosmos_manager),
) -> ReviewRecordRepository:
    return ReviewRecordRepository(cosmos.database)


def get_decision_repo(
    cosmos: CosmosClientManager = Depends(get_cosmos_manager),
) -> ApprovalDecisionRepository:
    return ApprovalDecisionRepository(cosmos.database)


def get_audit_writer(
    audit_repo: AuditEventRepository = Depends(get_audit_repo),
) -> AuditWriter:
    return AuditWriter(audit_repo)


def get_reminder_scheduler(
    comm_repo: CommunicationEventRepository = Depends(get_communication_repo),
) -> ReminderScheduler:
    return ReminderScheduler(comm_repo, EmailProvider())


def get_transition_guard() -> TransitionGuardService:
    return TransitionGuardService()


def get_tenant_guard() -> TenantScopeGuard:
    return TenantScopeGuard()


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
