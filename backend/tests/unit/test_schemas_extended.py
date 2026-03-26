"""Unit tests for tracker, audit, upload-check, upload-content, and partner-workflow schemas."""

import pytest
from pydantic import ValidationError
from src.schemas.audit import AuditEventResponse
from src.schemas.partner_workflow import (
    AccountManagerCreateRequest,
    AccountManagerUpdateRequest,
    ComplianceConfirmRequest,
    ComplianceReturnRequest,
    PartnerFeedbackItem,
    PartnerNominationRequest,
    PartnerSelection,
    PartnersPageLockRequest,
    PartnerWorkflowConfig,
    RunNudgesResponse,
    SubmitPartnerFeedbackRequest,
)
from src.schemas.tracker import (
    TrackerCheckerFeedbackRequest,
    TrackerEmailWebhookRequest,
    TrackerMakerDirectReviewRequest,
    TrackerMakerSendReviewRequest,
    TrackerSendNoticeRequest,
    TrackerTaskSummaryResponse,
)
from src.schemas.upload_check import (
    FieldReferenceResponse,
    LLMFieldReference,
    LLMValidationFinding,
    LLMValidationResponse,
    UploadCheckBatchRequest,
    UploadCheckResponse,
    ValidationFindingResponse,
)
from src.schemas.upload_content import (
    FieldValue,
    PartnerDocumentResponse,
    PartnerDocumentsListResponse,
)

# ---- Tracker schemas ----


class TestTrackerMakerSendReviewRequest:
    def test_valid(self) -> None:
        req = TrackerMakerSendReviewRequest(
            taskId="t-1",
            attentionSeverity="normal",
            secondaryTags=["tag1"],
            riskTags=[],
            documentValidationComment="All clear",
        )
        assert req.task_id == "t-1"
        assert req.attention_severity == "normal"

    def test_alias_dump(self) -> None:
        req = TrackerMakerSendReviewRequest(
            taskId="t-1",
            attentionSeverity="high",
            documentValidationComment="Review done",
        )
        data = req.model_dump(by_alias=True)
        assert "taskId" in data
        assert "attentionSeverity" in data

    def test_empty_comment_rejected(self) -> None:
        with pytest.raises(ValidationError):
            TrackerMakerSendReviewRequest(
                taskId="t-1",
                attentionSeverity="normal",
                documentValidationComment="",
            )


class TestTrackerMakerDirectReviewRequest:
    def test_valid(self) -> None:
        req = TrackerMakerDirectReviewRequest(
            partnerId="p-1",
            yearCreated="2026",
            attentionSeverity="critical",
            documentValidationComment="Direct submit",
        )
        assert req.partner_id == "p-1"
        assert req.year_created == "2026"

    def test_alias_dump(self) -> None:
        req = TrackerMakerDirectReviewRequest(
            partnerId="p-1",
            yearCreated="2026",
            attentionSeverity="normal",
            documentValidationComment="OK",
        )
        data = req.model_dump(by_alias=True)
        assert "partnerId" in data
        assert "yearCreated" in data


class TestTrackerCheckerFeedbackRequest:
    def test_approve(self) -> None:
        req = TrackerCheckerFeedbackRequest(decision="approve", feedbackComment="Looks good")
        assert req.decision == "approve"

    def test_needs_correction(self) -> None:
        req = TrackerCheckerFeedbackRequest(
            decision="needsCorrection",
            severityOverride="high",
            feedbackComment="Fix docs",
        )
        assert req.severity_override == "high"

    def test_empty_comment_rejected(self) -> None:
        with pytest.raises(ValidationError):
            TrackerCheckerFeedbackRequest(decision="approve", feedbackComment="")


class TestTrackerSendNoticeRequest:
    def test_valid(self) -> None:
        req = TrackerSendNoticeRequest(
            partnerId="p-1",
            yearCreated="2026",
            toEmail="test@example.com",
            subject="Subject",
            body="Body text",
        )
        assert req.task_id is None
        assert req.to_email == "test@example.com"

    def test_with_task_id(self) -> None:
        req = TrackerSendNoticeRequest(
            partnerId="p-1",
            yearCreated="2026",
            taskId="t-1",
            toEmail="test@example.com",
            subject="Subject",
            body="Body text",
        )
        assert req.task_id == "t-1"


class TestTrackerEmailWebhookRequest:
    def test_valid(self) -> None:
        req = TrackerEmailWebhookRequest(
            refCode="ABC123",
            fromEmail="partner@example.com",
            toEmail="kym@gcash.com",
            subject="Re: KYM",
            body="Here are the docs",
        )
        assert req.ref_code == "ABC123"

    def test_missing_ref_code_rejected(self) -> None:
        with pytest.raises(ValidationError):
            TrackerEmailWebhookRequest(
                refCode="",
                fromEmail="a@b.com",
                toEmail="c@d.com",
                subject="S",
                body="B",
            )


class TestTrackerTaskSummaryResponse:
    def test_full_round_trip(self) -> None:
        data = {
            "taskId": "t-1",
            "partnerId": "p-1",
            "yearCreated": "2026",
            "partnerName": "Test Corp",
            "status": "pendingCheckerReview",
            "attentionSeverity": "normal",
            "secondaryTags": [],
            "riskTags": [],
            "documentValidationComment": "OK",
            "makerUserId": "maker-1",
            "createdAt": "2026-01-01T00:00:00+00:00",
            "updatedAt": "2026-01-01T00:00:00+00:00",
        }
        resp = TrackerTaskSummaryResponse(**data)
        assert resp.task_id == "t-1"
        dumped = resp.model_dump(by_alias=True)
        assert dumped["taskId"] == "t-1"


# ---- Audit schema ----


class TestAuditEventResponse:
    def test_valid(self) -> None:
        resp = AuditEventResponse(
            auditEventId="ae-1",
            entityId="e-1",
            entityType="partner",
            actorType="user",
            actorId="u-1",
            action="partner_created",
            occurredAt="2026-01-01T00:00:00Z",
            hash="abc123",
        )
        assert resp.audit_event_id == "ae-1"
        data = resp.model_dump(by_alias=True)
        assert "auditEventId" in data


# ---- Upload check schemas ----


class TestUploadCheckBatchRequest:
    def test_valid(self) -> None:
        req = UploadCheckBatchRequest(partnerIds=["p-1", "p-2"])
        assert len(req.partner_ids) == 2

    def test_empty_list_rejected(self) -> None:
        with pytest.raises(ValidationError):
            UploadCheckBatchRequest(partnerIds=[])

    def test_over_max_rejected(self) -> None:
        with pytest.raises(ValidationError):
            UploadCheckBatchRequest(partnerIds=[f"p-{i}" for i in range(51)])


class TestUploadCheckResponse:
    def test_minimal(self) -> None:
        resp = UploadCheckResponse(partnerId="p-1", status="not_found")
        assert resp.partner_id == "p-1"
        assert resp.overall_verdict is None

    def test_full(self) -> None:
        resp = UploadCheckResponse(
            partnerId="p-1",
            status="completed",
            overallVerdict="consistent",
            findings=[
                ValidationFindingResponse(
                    category="Business / Entity Name",
                    verdict="consistent",
                    explanation="Names match",
                    references=[
                        FieldReferenceResponse(
                            fileName="DTI.pdf",
                            fieldName="BusinessName",
                            fieldValue="Test Corp",
                        )
                    ],
                )
            ],
            summary="All good",
            documentCount=2,
        )
        assert resp.overall_verdict == "consistent"
        assert len(resp.findings) == 1


class TestLLMModels:
    def test_llm_validation_response(self) -> None:
        resp = LLMValidationResponse(
            overall_verdict="inconsistent",
            findings=[
                LLMValidationFinding(
                    category="Business Name",
                    verdict="inconsistent",
                    explanation="Mismatch",
                    references=[
                        LLMFieldReference(
                            file_name="DTI.pdf",
                            field_name="BusinessName",
                            field_value="A Corp",
                        )
                    ],
                )
            ],
            summary="Issues found",
            detailed_analysis="Details here",
        )
        assert resp.overall_verdict == "inconsistent"


# ---- Upload content schemas ----


class TestFieldValue:
    def test_basic(self) -> None:
        fv = FieldValue(value="TESTING", confidence=0.95, type="string")
        assert fv.value == "TESTING"
        assert fv.confidence == 0.95

    def test_none_confidence(self) -> None:
        fv = FieldValue(value=123, type="number")
        assert fv.confidence is None


class TestPartnerDocumentResponse:
    def test_minimal(self) -> None:
        doc = PartnerDocumentResponse(
            fileMetadataId="fm-1",
            originalFileName="DTI.pdf",
            contentType="application/pdf",
            status="completed",
        )
        assert doc.file_metadata_id == "fm-1"
        assert doc.fields == {}

    def test_with_fields(self) -> None:
        doc = PartnerDocumentResponse(
            fileMetadataId="fm-1",
            originalFileName="DTI.pdf",
            contentType="application/pdf",
            status="completed",
            fields={"BusinessName": FieldValue(value="Test", type="string")},
        )
        assert "BusinessName" in doc.fields


class TestPartnerDocumentsListResponse:
    def test_empty(self) -> None:
        resp = PartnerDocumentsListResponse(documents=[])
        assert len(resp.documents) == 0


# ---- Partner workflow schemas ----


class TestPartnerSelection:
    def test_valid(self) -> None:
        ps = PartnerSelection(partnerId="p-1", yearCreated="2026")
        assert ps.partner_id == "p-1"


class TestPartnerNominationRequest:
    def test_valid(self) -> None:
        req = PartnerNominationRequest(
            partners=[PartnerSelection(partnerId="p-1", yearCreated="2026")],
            accountManagerId="am-1",
        )
        assert len(req.partners) == 1

    def test_empty_partners_rejected(self) -> None:
        with pytest.raises(ValidationError):
            PartnerNominationRequest(partners=[], accountManagerId="am-1")


class TestPartnerFeedbackItem:
    def test_valid(self) -> None:
        item = PartnerFeedbackItem(
            partnerId="p-1",
            pocName="John Doe",
            pocEmail="john@example.com",
            feedbackType="confirmed",
        )
        assert item.feedback_type == "confirmed"

    def test_invalid_email_rejected(self) -> None:
        with pytest.raises(ValidationError):
            PartnerFeedbackItem(
                partnerId="p-1",
                pocName="John",
                pocEmail="not-email",
                feedbackType="confirmed",
            )


class TestSubmitPartnerFeedbackRequest:
    def test_valid(self) -> None:
        req = SubmitPartnerFeedbackRequest(
            token="tok-1",  # noqa: S106
            feedbackItems=[
                PartnerFeedbackItem(
                    partnerId="p-1",
                    pocName="John",
                    pocEmail="john@example.com",
                    feedbackType="confirmed",
                )
            ],
        )
        assert len(req.feedback_items) == 1


class TestComplianceRequests:
    def test_return_request(self) -> None:
        req = ComplianceReturnRequest(
            token="tok-1",  # noqa: S106
            partnerIds=["p-1"],
            question="Please clarify the POC",
        )
        assert req.question == "Please clarify the POC"

    def test_confirm_request(self) -> None:
        req = ComplianceConfirmRequest(
            token="tok-1",  # noqa: S106
            partnerIds=["p-1"],
        )
        assert len(req.partner_ids) == 1


class TestAccountManagerSchemas:
    def test_create(self) -> None:
        req = AccountManagerCreateRequest(name="AM 1", email="am1@corp.com", team="Team A")
        assert req.is_active is True

    def test_update_partial(self) -> None:
        req = AccountManagerUpdateRequest(name="AM 1 Updated")
        assert req.email is None
        assert req.name == "AM 1 Updated"


class TestPartnerWorkflowConfig:
    def test_valid(self) -> None:
        cfg = PartnerWorkflowConfig(
            complianceDistributionList=["co@test.com"],
            defaultDueDays=7,
            nudgeIntervalDays=2,
        )
        assert cfg.default_due_days == 7

    def test_due_days_out_of_range(self) -> None:
        with pytest.raises(ValidationError):
            PartnerWorkflowConfig(
                complianceDistributionList=["co@test.com"],
                defaultDueDays=100,
            )


class TestPartnersPageLockRequest:
    def test_valid(self) -> None:
        req = PartnersPageLockRequest(locked=True)
        assert req.locked is True


class TestRunNudgesResponse:
    def test_valid(self) -> None:
        resp = RunNudgesResponse(processedTasks=5, sentEmails=3)
        assert resp.processed_tasks == 5
        data = resp.model_dump(by_alias=True)
        assert "processedTasks" in data
