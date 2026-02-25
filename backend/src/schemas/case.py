"""Case API request/response schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class TriggerRequest(BaseModel):
    """Request to trigger a new Re-KYM case."""

    merchant_id: str = Field(alias="merchantId")
    trigger_type: str = Field(alias="triggerType", pattern="^(schedule|data_change)$")

    model_config = {"populate_by_name": True}


class CaseResponse(BaseModel):
    """Case response matching API contract ReKymCase schema."""

    case_id: str = Field(alias="caseId")
    merchant_id: str = Field(alias="merchantId")
    current_state: str = Field(alias="currentState")
    trigger_type: str = Field(alias="triggerType")
    owner_user_id: str = Field(alias="ownerUserId")
    due_at: datetime = Field(alias="dueAt")
    priority: str
    created_at: datetime = Field(alias="createdAt")
    completed_at: datetime | None = Field(default=None, alias="completedAt")

    model_config = {"populate_by_name": True, "from_attributes": True}


class CaseDetailResponse(CaseResponse):
    """Detailed case response with embedded review/decision summaries."""

    communication_status: str | None = Field(default=None, alias="communicationStatus")
    latest_review: dict[str, Any] | None = Field(default=None, alias="latestReview")
    latest_decision: dict[str, Any] | None = Field(default=None, alias="latestDecision")

    model_config = {"populate_by_name": True, "from_attributes": True}
