"""Review API request/response schemas."""

from pydantic import BaseModel, Field


class MakerReviewRequest(BaseModel):
    """Request body for maker review submission."""

    risk_tags: list[str] = Field(alias="riskTags")
    remarks: str

    model_config = {"populate_by_name": True}


class CheckerDecisionRequest(BaseModel):
    """Request body for checker decision."""

    decision: str = Field(
        description="approve | reject | reject_terminal",
        pattern="^(approve|reject|reject_terminal)$",
    )
    reason: str

    model_config = {"populate_by_name": True}
