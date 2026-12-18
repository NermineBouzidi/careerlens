from fastapi import FastAPI

from app.api import health
from app.core.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="RAG-powered CV matcher: tailored cover letters and interview prep grounded in your real experience.",
    )
    app.include_router(health.router)
    return app


app = create_app()
