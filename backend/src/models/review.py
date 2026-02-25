"""ReviewRecord and ApprovalDecision Pydantic models."""

from datetime import datetime

from pydantic import BaseModel, Field


class ReviewRecord(BaseModel):
    """Maker review record."""

    id: str = Field(description="Cosmos DB document ID = reviewId")
    review_id: str = Field(alias="reviewId")
    case_id: str = Field(alias="caseId")
    maker_user_id: str = Field(alias="makerUserId")
    risk_tags: list[str] = Field(alias="riskTags")
    remarks: str
    submitted_for_check_at: datetime = Field(alias="submittedForCheckAt")

    model_config = {"populate_by_name": True}


class ApprovalDecision(BaseModel):
    """Checker approval decision record."""

    id: str = Field(description="Cosmos DB document ID = decisionId")
    decision_id: str = Field(alias="decisionId")
    case_id: str = Field(alias="caseId")
    checker_user_id: str = Field(alias="checkerUserId")
    decision: str = Field(description="approve | reject | reject_terminal")
    reason: str
    decided_at: datetime = Field(alias="decidedAt")

    model_config = {"populate_by_name": True}
