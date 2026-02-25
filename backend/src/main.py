"""FastAPI app entry point with lifespan manager, CORS, exception handlers, router registration."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from azure.cosmos.exceptions import CosmosHttpResponseError, CosmosResourceNotFoundError
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from src.config import get_settings
from src.cosmos.client import CosmosClientManager
from src.exceptions import (
    AppError,
    app_error_handler,
    cosmos_error_handler,
    cosmos_not_found_handler,
)
from src.routes import audit, cases, completion, documents, health, merchants, notifications, review

FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan: register Cosmos DB manager (lazy init on first use)."""
    settings = get_settings()
    cosmos_manager = CosmosClientManager(settings)
    app.state.cosmos_manager = cosmos_manager
    app.state.settings = settings
    yield
    await cosmos_manager.close()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    application = FastAPI(
        title="GCash Re-KYM Platform API",
        version="0.1.0",
        lifespan=lifespan,
    )

    # CORS
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Exception handlers
    application.add_exception_handler(AppError, app_error_handler)  # type: ignore[arg-type]
    application.add_exception_handler(CosmosResourceNotFoundError, cosmos_not_found_handler)  # type: ignore[arg-type]
    application.add_exception_handler(CosmosHttpResponseError, cosmos_error_handler)  # type: ignore[arg-type]

    # Routers
    application.include_router(health.router)
    application.include_router(merchants.router)
    application.include_router(cases.router)
    application.include_router(notifications.router)
    application.include_router(documents.router)
    application.include_router(review.router)
    application.include_router(completion.router)
    application.include_router(audit.router)

    # Serve frontend SPA
    if FRONTEND_DIR.is_dir():
        application.mount("/assets", StaticFiles(directory=FRONTEND_DIR / "assets"), name="static")

        @application.get("/{full_path:path}")
        async def serve_spa(full_path: str) -> FileResponse:
            """Serve index.html for all non-API routes (SPA catch-all)."""
            file_path = FRONTEND_DIR / full_path
            if file_path.is_file():
                return FileResponse(file_path)
            return FileResponse(FRONTEND_DIR / "index.html")

    return application


app = create_app()
