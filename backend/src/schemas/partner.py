"""Partner API request/response schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class PartnerCreateRequest(BaseModel):
    """Request body for creating a new partner."""

    product: str
    name: str
    mobile_number: str = Field(alias="mobileNumber")
    business_registered_name: str = Field(alias="businessRegisteredName")
    monthly_income_range: str = Field(alias="monthlyIncomeRange")
    business_email_address: str = Field(alias="businessEmailAddress")
    business_structure: str = Field(alias="businessStructure")
    company_industry: str = Field(alias="companyIndustry")
    industry_subcategory: str = Field(alias="industrySubcategory")
    number_of_employees: str = Field(alias="numberOfEmployees")
    business_address_region: str = Field(alias="businessAddressRegion")
    business_address_province: str = Field(alias="businessAddressProvince")
    business_address_city: str = Field(alias="businessAddressCity")
    business_registration_dti_or_sec: dict[str, Any] = Field(alias="businessRegistrationDtiOrSec")
    bir_registration_form_2303: dict[str, Any] = Field(alias="birRegistrationForm2303")
    valid_id_with_specimen_signature: dict[str, Any] = Field(alias="validIdWithSpecimenSignature")
    proof_of_bank_account: dict[str, Any] = Field(alias="proofOfBankAccount")

    model_config = {"populate_by_name": True}


class PartnerUpdateRequest(BaseModel):
    """Request body for updating a partner (all fields optional)."""

    product: str | None = None
    name: str | None = None
    mobile_number: str | None = Field(default=None, alias="mobileNumber")
    business_registered_name: str | None = Field(default=None, alias="businessRegisteredName")
    monthly_income_range: str | None = Field(default=None, alias="monthlyIncomeRange")
    business_email_address: str | None = Field(default=None, alias="businessEmailAddress")
    business_structure: str | None = Field(default=None, alias="businessStructure")
    company_industry: str | None = Field(default=None, alias="companyIndustry")
    industry_subcategory: str | None = Field(default=None, alias="industrySubcategory")
    number_of_employees: str | None = Field(default=None, alias="numberOfEmployees")
    business_address_region: str | None = Field(default=None, alias="businessAddressRegion")
    business_address_province: str | None = Field(default=None, alias="businessAddressProvince")
    business_address_city: str | None = Field(default=None, alias="businessAddressCity")
    business_registration_dti_or_sec: dict[str, Any] | None = Field(
        default=None, alias="businessRegistrationDtiOrSec"
    )
    bir_registration_form_2303: dict[str, Any] | None = Field(
        default=None, alias="birRegistrationForm2303"
    )
    valid_id_with_specimen_signature: dict[str, Any] | None = Field(
        default=None, alias="validIdWithSpecimenSignature"
    )
    proof_of_bank_account: dict[str, Any] | None = Field(default=None, alias="proofOfBankAccount")

    model_config = {"populate_by_name": True}


class PartnerResponse(BaseModel):
    """Full partner response."""

    id: str
    year_created: str = Field(alias="yearCreated")
    product: str
    name: str
    mobile_number: str = Field(alias="mobileNumber")
    business_registered_name: str = Field(alias="businessRegisteredName")
    monthly_income_range: str = Field(alias="monthlyIncomeRange")
    business_email_address: str = Field(alias="businessEmailAddress")
    business_structure: str = Field(alias="businessStructure")
    company_industry: str = Field(alias="companyIndustry")
    industry_subcategory: str = Field(alias="industrySubcategory")
    number_of_employees: str = Field(alias="numberOfEmployees")
    business_address_region: str = Field(alias="businessAddressRegion")
    business_address_province: str = Field(alias="businessAddressProvince")
    business_address_city: str = Field(alias="businessAddressCity")
    business_registration_dti_or_sec: dict[str, Any] = Field(alias="businessRegistrationDtiOrSec")
    bir_registration_form_2303: dict[str, Any] = Field(alias="birRegistrationForm2303")
    valid_id_with_specimen_signature: dict[str, Any] = Field(alias="validIdWithSpecimenSignature")
    proof_of_bank_account: dict[str, Any] = Field(alias="proofOfBankAccount")
    point_of_contact_name: str | None = Field(default=None, alias="pointOfContactName")
    point_of_contact_email: str | None = Field(default=None, alias="pointOfContactEmail")
    confirmation_status: str | None = Field(default=None, alias="confirmationStatus")
    confirmation_locked: bool = Field(default=False, alias="confirmationLocked")
    confirmation_task_id: str | None = Field(default=None, alias="confirmationTaskId")
    confirmation_token: str | None = Field(default=None, alias="confirmationToken")
    confirmation_token_revoked_at: datetime | None = Field(
        default=None,
        alias="confirmationTokenRevokedAt",
    )
    confirmation_due_at: datetime | None = Field(default=None, alias="confirmationDueAt")
    confirmation_manager_name: str | None = Field(default=None, alias="confirmationManagerName")
    confirmation_manager_email: str | None = Field(default=None, alias="confirmationManagerEmail")
    confirmation_next_nudge_at: datetime | None = Field(
        default=None,
        alias="confirmationNextNudgeAt",
    )
    confirmation_iteration_count: int = Field(default=0, alias="confirmationIterationCount")
    confirmation_feedback: dict[str, Any] | None = Field(default=None, alias="confirmationFeedback")
    confirmation_question_history: list[dict[str, Any]] = Field(
        default_factory=list,
        alias="confirmationQuestionHistory",
    )
    workflow_b_status: str | None = Field(default=None, alias="trackerStatus")
    workflow_b_attention_severity: str | None = Field(
        default=None,
        alias="trackerAttentionSeverity",
    )
    workflow_b_secondary_tags: list[str] = Field(
        default_factory=list,
        alias="trackerSecondaryTags",
    )
    workflow_b_pending_checker: bool = Field(default=False, alias="trackerPendingChecker")
    workflow_b_updated_at: datetime | None = Field(default=None, alias="trackerUpdatedAt")
    workflow_b_last_task_id: str | None = Field(default=None, alias="trackerLastTaskId")
    workflow_b_checker_decision: str | None = Field(default=None, alias="trackerCheckerDecision")
    workflow_b_feedback_comment: str | None = Field(default=None, alias="trackerFeedbackComment")
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")

    model_config = {"populate_by_name": True, "from_attributes": True}


class PartnerListItem(BaseModel):
    """Lightweight partner projection for list view."""

    id: str
    year_created: str = Field(alias="yearCreated")
    product: str
    name: str
    mobile_number: str = Field(alias="mobileNumber")
    business_registered_name: str = Field(alias="businessRegisteredName")
    business_email_address: str = Field(alias="businessEmailAddress")
    company_industry: str = Field(alias="companyIndustry")
    business_address_region: str = Field(alias="businessAddressRegion")
    confirmation_status: str | None = Field(default=None, alias="confirmationStatus")
    confirmation_locked: bool = Field(default=False, alias="confirmationLocked")
    confirmation_task_id: str | None = Field(default=None, alias="confirmationTaskId")
    confirmation_token: str | None = Field(default=None, alias="confirmationToken")
    confirmation_manager_name: str | None = Field(default=None, alias="confirmationManagerName")
    confirmation_due_at: datetime | None = Field(default=None, alias="confirmationDueAt")
    workflow_b_status: str | None = Field(default=None, alias="trackerStatus")
    workflow_b_attention_severity: str | None = Field(
        default=None,
        alias="trackerAttentionSeverity",
    )
    workflow_b_secondary_tags: list[str] = Field(
        default_factory=list,
        alias="trackerSecondaryTags",
    )
    workflow_b_pending_checker: bool = Field(default=False, alias="trackerPendingChecker")
    workflow_b_updated_at: datetime | None = Field(default=None, alias="trackerUpdatedAt")

    model_config = {"populate_by_name": True, "from_attributes": True}


class DashboardStats(BaseModel):
    """Aggregate dashboard statistics."""

    total: int
    open: int = Field(alias="open")
    awaiting_account_manager: int = Field(alias="awaitingAccountManager")
    feedback_submitted: int = Field(alias="feedbackSubmitted")
    returned_for_clarification: int = Field(alias="returnedForClarification")
    confirmed: int
    tracker_open: int = Field(alias="trackerOpen")
    tracker_pending_review: int = Field(alias="trackerPendingReview")
    tracker_returned_for_maker: int = Field(alias="trackerReturnedForMaker")
    tracker_reviewed: int = Field(alias="trackerReviewed")

    model_config = {"populate_by_name": True, "from_attributes": True}


class PaginatedPartnerList(BaseModel):
    """Paginated list response for partners."""

    items: list[PartnerListItem]
    total: int
    offset: int
    limit: int
