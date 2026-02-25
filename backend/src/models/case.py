"""MerchantProfile and ReKymCase Pydantic models with embedded latestReview/latestDecision."""

from datetime import datetime

from pydantic import BaseModel, Field


class MerchantProfile(BaseModel):
    """Merchant profile document."""

    id: str = Field(description="Cosmos DB document ID = merchantId")
    merchant_id: str = Field(alias="merchantId")
    legal_name: str = Field(alias="legalName")
    contact_email: str = Field(alias="contactEmail")
    status: str = Field(description="active | suspended | closed")
    risk_tier: str = Field(alias="riskTier", description="low | medium | high")
    last_rekym_completed_at: datetime | None = Field(default=None, alias="lastReKymCompletedAt")

    model_config = {"populate_by_name": True}


class ReviewSummary(BaseModel):
    """Denormalized review summary embedded in case."""

    maker_user_id: str = Field(alias="makerUserId")
    risk_tags: list[str] = Field(alias="riskTags")
    remarks_summary: str = Field(alias="remarksSummary")
    submitted_for_check_at: datetime = Field(alias="submittedForCheckAt")

    model_config = {"populate_by_name": True}


class DecisionSummary(BaseModel):
    """Denormalized decision summary embedded in case."""

    checker_user_id: str = Field(alias="checkerUserId")
    decision: str = Field(description="approve | reject | reject_terminal")
    reason: str
    decided_at: datetime = Field(alias="decidedAt")

    model_config = {"populate_by_name": True}


class ReKymCase(BaseModel):
    """Re-KYM case workflow document."""

    id: str = Field(description="Cosmos DB document ID = caseId")
    case_id: str = Field(alias="caseId")
    merchant_id: str = Field(alias="merchantId")
    trigger_type: str = Field(alias="triggerType", description="schedule | data_change")
    current_state: str = Field(alias="currentState")
    owner_user_id: str = Field(alias="ownerUserId")
    due_at: datetime = Field(alias="dueAt")
    priority: str = Field(default="normal", description="normal | elevated | critical")
    created_at: datetime = Field(alias="createdAt")
    completed_at: datetime | None = Field(default=None, alias="completedAt")
    latest_review: ReviewSummary | None = Field(default=None, alias="latestReview")
    latest_decision: DecisionSummary | None = Field(default=None, alias="latestDecision")
    communication_status: str | None = Field(default=None, alias="communicationStatus")

    model_config = {"populate_by_name": True}
