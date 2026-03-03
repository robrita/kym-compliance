"""Partner POC confirmation workflow schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class PartnerSelection(BaseModel):
    """Visible-row partner selection payload."""

    partner_id: str = Field(alias="partnerId")
    year_created: str = Field(alias="yearCreated")

    model_config = {"populate_by_name": True}


class PartnerNominationRequest(BaseModel):
    """Batch nomination request from compliance team."""

    partners: list[PartnerSelection] = Field(min_length=1)
    account_manager_id: str = Field(alias="accountManagerId")

    model_config = {"populate_by_name": True}


class PartnerNominationResponse(BaseModel):
    """Nomination summary response."""

    selected_count: int = Field(alias="selectedCount")
    due_at: datetime = Field(alias="dueAt")
    account_manager_email: EmailStr = Field(alias="accountManagerEmail")
    task_ids: list[str] = Field(alias="taskIds")

    model_config = {"populate_by_name": True}


class PartnerFeedbackItem(BaseModel):
    """Per-partner account manager feedback."""

    partner_id: str = Field(alias="partnerId")
    poc_name: str = Field(alias="pocName", min_length=1)
    poc_email: EmailStr = Field(alias="pocEmail")
    feedback_type: Literal["confirmed", "corrected"] = Field(alias="feedbackType")
    comment: str | None = None

    model_config = {"populate_by_name": True}


class SubmitPartnerFeedbackRequest(BaseModel):
    """Submit granular AM feedback for one task."""

    token: str
    feedback_items: list[PartnerFeedbackItem] = Field(alias="feedbackItems", min_length=1)

    model_config = {"populate_by_name": True}


class ComplianceReturnRequest(BaseModel):
    """Return task to account manager with questions."""

    token: str
    partner_ids: list[str] = Field(alias="partnerIds", min_length=1)
    question: str = Field(min_length=1)

    model_config = {"populate_by_name": True}


class ComplianceConfirmRequest(BaseModel):
    """Confirm and apply partner POC updates."""

    token: str
    partner_ids: list[str] = Field(alias="partnerIds", min_length=1)

    model_config = {"populate_by_name": True}


class AccountManagerEntry(BaseModel):
    """Admin-managed account manager directory entry."""

    id: str
    name: str
    email: EmailStr
    team: str
    is_active: bool = Field(default=True, alias="isActive")
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")

    model_config = {"populate_by_name": True}


class AccountManagerCreateRequest(BaseModel):
    """Create account manager request."""

    name: str
    email: EmailStr
    team: str
    is_active: bool = Field(default=True, alias="isActive")

    model_config = {"populate_by_name": True}


class AccountManagerUpdateRequest(BaseModel):
    """Update account manager request."""

    name: str | None = None
    email: EmailStr | None = None
    team: str | None = None
    is_active: bool | None = Field(default=None, alias="isActive")

    model_config = {"populate_by_name": True}


class PartnerWorkflowConfig(BaseModel):
    """Admin workflow configuration."""

    compliance_distribution_list: list[EmailStr] = Field(alias="complianceDistributionList")
    default_due_days: int = Field(default=7, alias="defaultDueDays", ge=1, le=60)
    nudge_interval_days: int = Field(default=1, alias="nudgeIntervalDays", ge=1, le=30)
    partners_page_locked: bool = Field(default=False, alias="partnersPageLocked")

    model_config = {"populate_by_name": True}


class PartnersPageLockRequest(BaseModel):
    """Toggle lock on partners page editing."""

    locked: bool

    model_config = {"populate_by_name": True}


class RunNudgesResponse(BaseModel):
    """Scheduler run response."""

    processed_tasks: int = Field(alias="processedTasks")
    sent_emails: int = Field(alias="sentEmails")

    model_config = {"populate_by_name": True}
