"""Partner Pydantic model — represents a GCash partner record in the partners container."""

from datetime import datetime

from pydantic import BaseModel, Field


class DocumentAttachment(BaseModel):
    """Embedded document with link and parsed content."""

    document_link: str = Field(alias="documentLink")
    parsed_content: str = Field(alias="parsedContent")

    model_config = {"populate_by_name": True}


class Partner(BaseModel):
    """Partner document stored in the partners container (partition key: /yearCreated)."""

    id: str = Field(description="Cosmos DB document ID (UUID)")
    year_created: str = Field(
        alias="yearCreated",
        description="Partition key — year the record was created",
    )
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
    business_registration_dti_or_sec: DocumentAttachment = Field(
        alias="businessRegistrationDtiOrSec",
    )
    bir_registration_form_2303: DocumentAttachment = Field(
        alias="birRegistrationForm2303",
    )
    valid_id_with_specimen_signature: DocumentAttachment = Field(
        alias="validIdWithSpecimenSignature",
    )
    proof_of_bank_account: DocumentAttachment = Field(alias="proofOfBankAccount")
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
    confirmation_nudge_interval_days: int | None = Field(
        default=None,
        alias="confirmationNudgeIntervalDays",
    )
    confirmation_next_nudge_at: datetime | None = Field(
        default=None,
        alias="confirmationNextNudgeAt",
    )
    confirmation_nudge_count: int = Field(default=0, alias="confirmationNudgeCount")
    confirmation_last_nudged_at: datetime | None = Field(
        default=None,
        alias="confirmationLastNudgedAt",
    )
    confirmation_iteration_count: int = Field(default=0, alias="confirmationIterationCount")
    confirmation_manager_id: str | None = Field(default=None, alias="confirmationManagerId")
    confirmation_manager_name: str | None = Field(default=None, alias="confirmationManagerName")
    confirmation_manager_email: str | None = Field(default=None, alias="confirmationManagerEmail")
    confirmation_feedback: dict[str, str | None] | None = Field(
        default=None,
        alias="confirmationFeedback",
    )
    confirmation_question_history: list[dict[str, str | list[str]]] = Field(
        default_factory=list,
        alias="confirmationQuestionHistory",
    )
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")

    model_config = {"populate_by_name": True}
