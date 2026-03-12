"""FastAPI application factory."""

from fastapi import FastAPI

from autoorder.api.routes import router
from autoorder.gchat.routes import router as gchat_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="AutoOrder — AI Food Ordering Agent",
        description="An AI Agent-driven food ordering service powered by Claude.",
        version="0.1.0",
    )
    app.include_router(router, prefix="/api/v1")
    app.include_router(gchat_router, prefix="/api/v1")
    return app


app = create_app()
