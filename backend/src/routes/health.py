"""Health check route."""

import logging
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/health")
async def health_check(request: Request) -> Any:
    """Return backward-compatible health summary with dependency readiness detail."""
    cosmos_ready = await request.app.state.cosmos_manager.ping()
    status = "healthy" if cosmos_ready else "degraded"
    payload: dict[str, Any] = {
        "status": status,
        "dependencies": {
            "cosmos": "up" if cosmos_ready else "down",
        },
    }
    if cosmos_ready:
        return payload
    logger.warning("Health summary indicates degraded dependency state")
    return JSONResponse(status_code=503, content=payload)


@router.get("/health/live")
async def health_live() -> dict[str, str]:
    """Return process liveness status."""
    return {"status": "alive"}


@router.get("/health/ready")
async def health_ready(request: Request) -> Any:
    """Return strict readiness state. Fails closed if Cosmos DB is unreachable."""
    cosmos_ready = await request.app.state.cosmos_manager.ping()
    if cosmos_ready:
        return {
            "status": "ready",
            "dependencies": {
                "cosmos": "up",
            },
        }

    logger.warning("Readiness probe failed because Cosmos DB is unreachable")
    return JSONResponse(
        status_code=503,
        content={
            "status": "not_ready",
            "dependencies": {
                "cosmos": "down",
            },
        },
    )
