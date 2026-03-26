"""Tracker routes for in-app maker/checker partner review."""

from typing import Any

from fastapi import APIRouter, Depends, Header, Query

from src.dependencies import get_tracker_service, require_capability
from src.middleware.auth_policy import AuthUser
from src.schemas.tracker import (
    TrackerCheckerFeedbackRequest,
    TrackerEmailWebhookRequest,
    TrackerMakerDirectReviewRequest,
    TrackerMakerSendReviewRequest,
    TrackerSendNoticeRequest,
)
from src.services.partners.tracker_service import TrackerService

router = APIRouter(prefix="/partners/tracker", tags=["tracker"])


@router.get("/tasks")
async def list_tracker_tasks(
    offset: int = 0,
    limit: int = Query(default=50, le=200),
    status: str | None = None,
    maker_user_id: str | None = Query(default=None, alias="makerUserId"),
    user: AuthUser = Depends(require_capability("route:tracker:view")),
    service: TrackerService = Depends(get_tracker_service),
) -> dict[str, Any]:
    """List all tracker tasks with pagination."""
    return await service.list_tasks(
        offset=offset, limit=limit, status=status, maker_user_id=maker_user_id
    )


@router.get("/tasks/latest")
async def get_latest_tracker_task(
    partner_id: str = Query(alias="partnerId"),
    year_created: str = Query(alias="yearCreated"),
    user: AuthUser = Depends(require_capability("route:tracker:view")),
    service: TrackerService = Depends(get_tracker_service),
) -> dict[str, Any]:
    """Get latest tracker task for a partner."""
    return await service.get_latest_task(partner_id=partner_id, year_created=year_created)


@router.get("/prepare-upload-link")
async def prepare_upload_link(
    partner_id: str = Query(alias="partnerId"),
    year_created: str = Query(alias="yearCreated"),
    user: AuthUser = Depends(require_capability("tracker:send-review")),
    service: TrackerService = Depends(get_tracker_service),
) -> dict[str, Any]:
    """Return a ready-to-use upload link, reusing an existing valid one if possible."""
    return await service.prepare_upload_link(partner_id=partner_id, year_created=year_created)


@router.post("/tasks/send-notice")
async def send_tracker_notice(
    body: TrackerSendNoticeRequest,
    user: AuthUser = Depends(require_capability("tracker:send-review")),
    service: TrackerService = Depends(get_tracker_service),
) -> dict[str, Any]:
    """Maker creates a new task and sends email notice to partner."""
    return await service.create_task_and_send_notice(actor_id=user.user_id, body=body)


@router.post("/tasks/{task_id}/send-notice")
async def send_tracker_notice_followup(
    task_id: str,
    body: TrackerSendNoticeRequest,
    user: AuthUser = Depends(require_capability("tracker:send-review")),
    service: TrackerService = Depends(get_tracker_service),
) -> dict[str, Any]:
    """Maker sends follow-up email on an existing tracker task."""
    body.task_id = task_id
    return await service.send_notice(actor_id=user.user_id, body=body)


@router.post("/tasks/send-review")
async def send_tracker_review(
    body: TrackerMakerSendReviewRequest,
    user: AuthUser = Depends(require_capability("tracker:send-review")),
    service: TrackerService = Depends(get_tracker_service),
) -> dict[str, Any]:
    """Maker submits review data for checker approval on an existing task."""
    return await service.submit_maker_review(actor_id=user.user_id, body=body)


@router.post("/tasks/send-review-direct")
async def send_tracker_review_direct(
    body: TrackerMakerDirectReviewRequest,
    user: AuthUser = Depends(require_capability("tracker:send-review")),
    service: TrackerService = Depends(get_tracker_service),
) -> dict[str, Any]:
    """Maker creates a new task and submits directly for checker review (skip email)."""
    return await service.submit_maker_review_direct(actor_id=user.user_id, body=body)


@router.post("/tasks/{task_id}/checker-feedback")
async def submit_tracker_checker_feedback(
    task_id: str,
    body: TrackerCheckerFeedbackRequest,
    user: AuthUser = Depends(require_capability("tracker:checker-action")),
    service: TrackerService = Depends(get_tracker_service),
) -> dict[str, Any]:
    """Checker responds to a tracker task with final approval or rejection."""
    return await service.submit_checker_feedback(task_id=task_id, actor_id=user.user_id, body=body)


@router.post("/tasks/email-webhook")
async def tracker_email_webhook(
    body: TrackerEmailWebhookRequest,
    webhook_secret: str | None = Header(default=None, alias="X-Webhook-Secret"),
    service: TrackerService = Depends(get_tracker_service),
) -> dict[str, Any]:
    """Webhook endpoint called when a partner replies by email."""
    await service.validate_webhook_secret(webhook_secret)
    return await service.receive_email(body=body)
