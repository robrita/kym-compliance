"""CommunicationEvent Pydantic model."""

from datetime import datetime

from pydantic import BaseModel, Field


class CommunicationEvent(BaseModel):
    """Communication event for tracking notifications."""

    id: str = Field(description="Cosmos DB document ID = eventId")
    event_id: str = Field(alias="eventId")
    case_id: str = Field(alias="caseId")
    template_id: str = Field(alias="templateId")
    recipient: str
    channel: str = Field(default="email", description="email")
    delivery_status: str = Field(
        alias="deliveryStatus", description="queued | sent | delivered | failed"
    )
    retry_count: int = Field(default=0, alias="retryCount")
    last_retry_at: datetime | None = Field(default=None, alias="lastRetryAt")
    failure_reason: str | None = Field(default=None, alias="failureReason")
    occurred_at: datetime = Field(alias="occurredAt")

    model_config = {"populate_by_name": True}
