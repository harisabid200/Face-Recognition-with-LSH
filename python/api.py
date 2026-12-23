"""Local FastAPI routes over the existing application service."""

from dataclasses import asdict
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from fastapi.openapi.docs import (get_swagger_ui_html,
                                  get_swagger_ui_oauth2_redirect_html)
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.staticfiles import StaticFiles

from .application_service import SearchService, SearchServiceError
from .face_embedding import FaceEmbeddingError
from .gallery_catalog import GalleryCatalogError
from .service_response import ServiceSearchResponse
from .worker_client import WorkerClientError


_MAX_UPLOAD_BYTES = 10 * 1024 * 1024


class HealthResponse(BaseModel):
    python_ready: bool
    worker_ready: bool
    accepted_gallery_count: int


class ErrorResponse(BaseModel):
    code: str
    message: str


class CandidateResponse(BaseModel):
    face_id: str
    cosine_score: float
    photo_url: str
    confirmed: bool


class GroupPhotoResponse(BaseModel):
    face_id: str
    photo_url: str


class DiagnosticsResponse(BaseModel):
    request_id: int | None
    k: int | None
    l: int | None
    candidate_count: int
    comparison_count: int
    algorithm_ns: int | None


class SearchResponse(BaseModel):
    status: str
    message: str
    requested_mode: str
    actual_mode: str | None
    retrieval_mode: str
    fallback_used: bool
    ranked_candidates: list[CandidateResponse]
    grouping_available: bool
    grouping_reason: str
    candidate_group_unverified: list[GroupPhotoResponse] | None
    identified_group: list[GroupPhotoResponse] | None
    diagnostics: DiagnosticsResponse
    no_candidates_reason: str | None


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"code": code, "message": message})


def _typed_error(error: Exception) -> JSONResponse:
    code = error.code
    if code == "UPLOAD_TOO_LARGE":
        return _error(413, code, "query image exceeds 10 MiB")
    if code == "UNSUPPORTED_MEDIA":
        return _error(415, code, "query image must be JPEG or PNG")
    if code == "INVALID_QUERY":
        return _error(400, code, "invalid request")
    if code in ("IMAGE_READ_ERROR", "NO_FACE", "MULTIPLE_FACES",
                "INVALID_EMBEDDING", "BAD_VECTOR"):
        return _error(422, code, "query image could not produce one valid face embedding")
    if code == "TIMEOUT":
        return _error(504, code, "search worker timed out")
    if code in ("NOT_READY", "STARTUP_FAILED", "ARTIFACT_INVALID",
                "GALLERY_MISMATCH", "MODEL_ERROR"):
        return _error(503, code, "search service is unavailable")
    return _error(500, code, "search request failed")


def create_app(service: SearchService) -> FastAPI:
    """Construct the local API around an already configured service."""
    app = FastAPI(title="Scalable Face Recognition Using Smart Hashing",
                  docs_url=None, redoc_url=None)
    static_dir = Path(__file__).resolve().parent / "static"
    app.mount("/docs-assets", StaticFiles(directory=static_dir / "swagger_ui"),
              name="docs-assets")
    app.mount("/ui-assets", StaticFiles(directory=static_dir / "search_ui"),
              name="ui-assets")

    @app.get("/", include_in_schema=False)
    def visual_search():
        return FileResponse(static_dir / "search_ui" / "index.html")

    @app.get("/docs", include_in_schema=False)
    def swagger_docs():
        return get_swagger_ui_html(
            openapi_url=app.openapi_url,
            title=app.title + " - Swagger UI",
            oauth2_redirect_url=app.swagger_ui_oauth2_redirect_url,
            swagger_js_url="/docs-assets/swagger-ui-bundle.js",
            swagger_css_url="/docs-assets/swagger-ui.css",
            swagger_favicon_url="data:,",
            swagger_ui_parameters={"validatorUrl": None},
        )

    @app.get(app.swagger_ui_oauth2_redirect_url, include_in_schema=False)
    def swagger_oauth_redirect():
        return get_swagger_ui_oauth2_redirect_html()

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_request: Request, _validation_error: RequestValidationError):
        return _error(400, "INVALID_QUERY", "invalid request")

    @app.exception_handler(ResponseValidationError)
    async def invalid_response(_request: Request, _validation_error: ResponseValidationError):
        return _error(500, "INTERNAL_ERROR", "search request failed")

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_request: Request, error: StarletteHTTPException):
        if error.status_code == 400:
            return _error(400, "INVALID_QUERY", "invalid request")
        if error.status_code == 404:
            return _error(404, "NOT_FOUND", "route not found")
        if error.status_code == 405:
            return _error(405, "METHOD_NOT_ALLOWED", "method not allowed")
        return _error(error.status_code, "HTTP_ERROR", "request failed")

    @app.get("/health", response_model=HealthResponse)
    def health() -> dict:
        return service.health()

    @app.post("/search", response_model=SearchResponse,
              responses={400: {"model": ErrorResponse}, 413: {"model": ErrorResponse},
                         415: {"model": ErrorResponse}, 422: {"model": ErrorResponse},
                         503: {"model": ErrorResponse}, 504: {"model": ErrorResponse},
                         500: {"model": ErrorResponse}})
    async def search(image: UploadFile = File(...),
                     mode: Literal["LSH", "EXACT"] = Form("LSH"),
                     r: int = Form(5)):
        try:
            if r < 1 or r > 50:
                return _error(400, "INVALID_QUERY", "result count must be in 1..50")
            if image.content_type not in ("image/jpeg", "image/png"):
                return _error(415, "UNSUPPORTED_MEDIA", "query image must be JPEG or PNG")
            data = await image.read(_MAX_UPLOAD_BYTES + 1)
            if len(data) > _MAX_UPLOAD_BYTES:
                return _error(413, "UPLOAD_TOO_LARGE", "query image exceeds 10 MiB")
            result: ServiceSearchResponse = service.search_unverified_image_bytes(
                data, media_type=image.content_type, mode=mode, r=r)
            return asdict(result)
        except (SearchServiceError, FaceEmbeddingError,
                WorkerClientError, GalleryCatalogError) as error:
            return _typed_error(error)
        except Exception:
            return _error(500, "INTERNAL_ERROR", "search request failed")
        finally:
            await image.close()

    @app.get("/photos/{face_id}",
             responses={404: {"model": ErrorResponse}, 500: {"model": ErrorResponse}})
    def photo(face_id: str):
        try:
            resolved = service.photo(face_id)
        except GalleryCatalogError as error:
            if error.code in ("UNKNOWN_FACE_ID", "PHOTO_UNAVAILABLE"):
                return _error(404, error.code, "gallery photo was not found")
            return _error(500, error.code, "gallery photo could not be served")
        except Exception:
            return _error(500, "INTERNAL_ERROR", "gallery photo could not be served")
        return FileResponse(resolved.file_path)

    return app
