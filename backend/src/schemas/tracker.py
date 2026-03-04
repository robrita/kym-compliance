"""Tracker request/response schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

TrackerStatus = Literal[
    "pendingCheckerReview",
    "returnedForMaker",
    "reviewed",
    "emailSent",
    "emailReceived",
]
EmailDirection = Literal["sent", "received"]
TrackerSeverity = Literal["critical", "high", "normal"]
CheckerDecision = Literal["needsCorrection", "resolve"]


class TrackerMakerSendRequest(BaseModel):
    """Maker payload to submit tracker review for a partner."""

    partner_id: str = Field(alias="partnerId")
    year_created: str = Field(alias="yearCreated")
    attention_severity: TrackerSeverity = Field(alias="attentionSeverity")
    secondary_tags: list[str] = Field(default_factory=list, alias="secondaryTags")
    risk_tags: list[str] = Field(default_factory=list, alias="riskTags")
    document_validation_comment: str = Field(alias="documentValidationComment", min_length=1)

    model_config = {"populate_by_name": True}


class TrackerCheckerFeedbackRequest(BaseModel):
    """Checker payload for tracker review response."""

    decision: CheckerDecision
    severity_override: TrackerSeverity | None = Field(default=None, alias="severityOverride")
    feedback_comment: str = Field(alias="feedbackComment", min_length=1)

    model_config = {"populate_by_name": True}


class TrackerEmailThreadEntry(BaseModel):
    """Single entry in the email thread timeline."""

    direction: EmailDirection
    from_email: str = Field(alias="fromEmail")
    to_email: str = Field(alias="toEmail")
    subject: str
    body: str
    timestamp: str

    model_config = {"populate_by_name": True}


class TrackerTaskSummaryResponse(BaseModel):
    """Tracker task response for side panel rendering."""

    task_id: str = Field(alias="taskId")
    partner_id: str = Field(alias="partnerId")
    year_created: str = Field(alias="yearCreated")
    partner_name: str = Field(alias="partnerName")
    status: TrackerStatus
    attention_severity: TrackerSeverity = Field(alias="attentionSeverity")
    secondary_tags: list[str] = Field(default_factory=list, alias="secondaryTags")
    risk_tags: list[str] = Field(default_factory=list, alias="riskTags")
    document_validation_comment: str = Field(alias="documentValidationComment")
    maker_user_id: str = Field(alias="makerUserId")
    checker_user_id: str | None = Field(default=None, alias="checkerUserId")
    checker_decision: CheckerDecision | None = Field(default=None, alias="checkerDecision")
    severity_override: TrackerSeverity | None = Field(default=None, alias="severityOverride")
    feedback_comment: str | None = Field(default=None, alias="feedbackComment")
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")
    email_thread: list[TrackerEmailThreadEntry] = Field(default_factory=list, alias="emailThread")
    email_ref_code: str | None = Field(default=None, alias="emailRefCode")

    model_config = {"populate_by_name": True}


class TrackerSendNoticeRequest(BaseModel):
    """Checker payload to send email notice to a partner."""

    partner_id: str = Field(alias="partnerId")
    year_created: str = Field(alias="yearCreated")
    task_id: str = Field(alias="taskId")
    to_email: str = Field(alias="toEmail", min_length=1)
    subject: str = Field(min_length=1)
    body: str = Field(min_length=1)

    model_config = {"populate_by_name": True}


class TrackerEmailWebhookRequest(BaseModel):
    """Payload from email webhook when a partner replies."""

    ref_code: str = Field(alias="refCode", min_length=1)
    from_email: str = Field(alias="fromEmail", min_length=1)
    to_email: str = Field(alias="toEmail", min_length=1)
    subject: str = Field(min_length=1)
    body: str = Field(min_length=1)

    model_config = {"populate_by_name": True}
