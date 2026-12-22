"""Local FastAPI routes over the existing application service."""

from fastapi import FastAPI
from pydantic import BaseModel

from .application_service import SearchService


class HealthResponse(BaseModel):
    python_ready: bool
    worker_ready: bool
    accepted_gallery_count: int


def create_app(service: SearchService) -> FastAPI:
    """Construct the local API around an already configured service."""
    app = FastAPI(title="Scalable Face Recognition Using Smart Hashing")

    @app.get("/health", response_model=HealthResponse)
    def health() -> dict:
        return service.health()

    return app
