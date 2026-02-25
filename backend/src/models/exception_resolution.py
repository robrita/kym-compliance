"""ExceptionResolution Pydantic model."""

from datetime import datetime

from pydantic import BaseModel, Field


class ExceptionResolution(BaseModel):
    """Exception recovery resolution requiring checker proposal + supervisor approval."""

    id: str = Field(..., description="Cosmos DB document ID = resolutionId")
    resolution_id: str = Field(..., alias="resolutionId")
    case_id: str = Field(..., alias="caseId")
    proposed_by_checker_user_id: str = Field(..., alias="proposedByCheckerUserId")
    approved_by_supervisor_user_id: str = Field(..., alias="approvedBySupervisorUserId")
    proposal_reason: str = Field(..., alias="proposalReason")
    approved_at: datetime = Field(..., alias="approvedAt")
    target_state: str = Field(..., alias="targetState")

    model_config = {"populate_by_name": True}
