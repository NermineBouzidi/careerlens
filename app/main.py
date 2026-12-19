from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import cv, generation, health, search
from app.api.errors import register_exception_handlers
from app.core.config import get_settings
from app.services.retrieval import get_retrieval_service


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    # Load the embedding model and open ChromaDB at startup, not on the first upload.
    get_retrieval_service()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="RAG-powered CV matcher: tailored cover letters and interview prep grounded in your real experience.",
        lifespan=lifespan,
    )
    app.include_router(health.router)
    app.include_router(cv.router, prefix="/api/v1")
    app.include_router(search.router, prefix="/api/v1")
    app.include_router(generation.router, prefix="/api/v1")
    register_exception_handlers(app)
    return app


app = create_app()
