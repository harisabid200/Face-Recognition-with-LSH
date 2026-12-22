"""Stage 6 internal query orchestration over the approved Python/C++ boundary."""

import os
import tempfile
from pathlib import Path

from .embedding_validation import EmbeddingValidationError, validate_embedding
from .face_embedding import FaceEmbeddingError
from .response_protocol import RawResult, WorkerErrorFrame
from .service_mapping import MappedRawResult, map_raw_result
from .service_response import (ServiceSearchResponse, empty_gallery_response,
                               project_unverified)
from .worker_client import WorkerClientError


class SearchServiceError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


class SearchService:
    """Coordinate a trusted image path, fresh embedding and one raw search."""

    def __init__(self, embedder, worker, catalog, *, query_temp_dir: Path | None = None):
        self._embedder = embedder
        self._worker = worker
        self._catalog = catalog
        self._query_temp_dir = query_temp_dir
        if worker.ready and worker.gallery_face_ids != catalog.face_ids:
            raise SearchServiceError("GALLERY_MISMATCH", "worker gallery differs from photo catalog")

    def health(self) -> dict:
        """Return the small public readiness snapshot without exposing local paths."""
        return {
            "python_ready": True,
            "worker_ready": bool(self._worker.ready and
                                 self._worker.gallery_face_ids == self._catalog.face_ids),
            "accepted_gallery_count": len(self._catalog.face_ids),
        }

    def photo(self, face_id: str):
        """Resolve a gallery photo through the verified catalog at request time."""
        return self._catalog.resolve(face_id)

    def _validate_search_options(self, mode: str, r: int, *, allow_empty_gallery=False):
        if mode not in ("LSH", "EXACT") or type(r) is not int or r < 1 or r > 50:
            raise SearchServiceError("INVALID_QUERY", "invalid prepared image search parameters")
        if r > len(self._catalog.face_ids) and not (allow_empty_gallery and
                                                   not self._catalog.face_ids):
            raise SearchServiceError("INVALID_QUERY", "result count exceeds gallery count")

    def _validate_image_bytes(self, data: bytes, media_type: str):
        if type(data) is not bytes:
            raise SearchServiceError("INVALID_QUERY", "query image must be bytes")
        if len(data) > 10 * 1024 * 1024:
            raise SearchServiceError("UPLOAD_TOO_LARGE", "query image exceeds 10 MiB")
        if media_type not in ("image/jpeg", "image/png"):
            raise SearchServiceError("UNSUPPORTED_MEDIA", "query image media type is unsupported")
        if not data:
            raise FaceEmbeddingError("IMAGE_READ_ERROR", "query image is empty")

    def _embed_prepared_path(self, image_path: Path):
        vector = self._embedder.embed_image(image_path)
        try:
            return validate_embedding(vector)
        except (EmbeddingValidationError, TypeError) as error:
            raise FaceEmbeddingError("INVALID_EMBEDDING", "face descriptor is not 128 finite values") from error

    def _search_raw_vector(self, vector, *, mode: str, r: int) -> RawResult:
        if self._worker.ready and self._worker.gallery_face_ids != self._catalog.face_ids:
            raise SearchServiceError("GALLERY_MISMATCH", "worker gallery differs from photo catalog")
        raw = self._worker.search(mode=mode, r=r, embedding=vector)
        if isinstance(raw, WorkerErrorFrame):
            raise WorkerClientError(raw.code, "worker rejected the search request")
        if not isinstance(raw, RawResult):
            raise SearchServiceError("INVALID_WORKER_RESULT", "worker returned no valid raw result")
        if self._worker.gallery_face_ids != self._catalog.face_ids:
            raise SearchServiceError("GALLERY_MISMATCH", "worker gallery differs from photo catalog")
        return raw

    def search_prepared_path(self, image_path: Path, *, mode: str, r: int) -> MappedRawResult:
        """Search one trusted local image path; upload/status policy comes later."""
        if not isinstance(image_path, Path):
            raise SearchServiceError("INVALID_QUERY", "prepared image path must be a Path")
        self._validate_search_options(mode, r)
        if self._worker.ready and self._worker.gallery_face_ids != self._catalog.face_ids:
            raise SearchServiceError("GALLERY_MISMATCH", "worker gallery differs from photo catalog")
        vector = self._embed_prepared_path(image_path)
        return map_raw_result(self._search_raw_vector(vector, mode=mode, r=r),
                              self._catalog)

    def search_image_bytes(self, data: bytes, *, media_type: str,
                           mode: str, r: int) -> MappedRawResult:
        """Stage a bounded image for the existing path-based dlib pipeline."""
        self._validate_image_bytes(data, media_type)
        self._validate_search_options(mode, r)
        vector = self._embed_bytes_once(data, media_type)
        return map_raw_result(self._search_raw_vector(vector, mode=mode, r=r),
                              self._catalog)

    def search_unverified_image_bytes(self, data: bytes, *, media_type: str,
                                      mode: str = "LSH", r: int = 5) -> ServiceSearchResponse:
        """Normal unlabeled search with one-vector exact fallback on empty LSH."""
        self._validate_image_bytes(data, media_type)
        self._validate_search_options(mode, r, allow_empty_gallery=True)
        if not self._catalog.face_ids:
            return empty_gallery_response(mode)

        vector = self._embed_bytes_once(data, media_type)
        raw = self._search_raw_vector(vector, mode=mode, r=r)
        if mode == "LSH" and raw.candidate_count == 0:
            exact = self._search_raw_vector(vector, mode="EXACT", r=r)
            mapped = map_raw_result(exact, self._catalog)
            return project_unverified(mapped, requested_mode="LSH",
                                      retrieval_mode="EXACT_FALLBACK")
        mapped = map_raw_result(raw, self._catalog)
        return project_unverified(mapped, requested_mode=mode, retrieval_mode=mode)

    def _embed_bytes_once(self, data: bytes, media_type: str):
        """Stage bytes only until fresh path-based inference completes."""

        if not isinstance(self._query_temp_dir, Path):
            raise SearchServiceError("TEMP_UNAVAILABLE", "query temp directory is not configured")
        try:
            temp_root = self._query_temp_dir.resolve(strict=True)
        except (OSError, RuntimeError) as error:
            raise SearchServiceError("TEMP_UNAVAILABLE", "query temp directory is unavailable") from error
        if not temp_root.is_dir():
            raise SearchServiceError("TEMP_UNAVAILABLE", "query temp root is not a directory")

        suffix = ".jpg" if media_type == "image/jpeg" else ".png"
        descriptor = None
        image_path = None
        try:
            descriptor, name = tempfile.mkstemp(prefix="sfr_query_", suffix=suffix,
                                                dir=temp_root)
            image_path = Path(name)
            with os.fdopen(descriptor, "wb") as stream:
                descriptor = None
                stream.write(data)
            return self._embed_prepared_path(image_path)
        except OSError as error:
            raise SearchServiceError("TEMP_UNAVAILABLE", "query image staging failed") from error
        finally:
            cleanup_error = None
            if descriptor is not None:
                try:
                    os.close(descriptor)
                except OSError as error:
                    cleanup_error = error
            if image_path is not None:
                try:
                    image_path.unlink(missing_ok=True)
                except OSError as error:
                    cleanup_error = error
            if cleanup_error is not None:
                raise SearchServiceError("TEMP_UNAVAILABLE", "query temp cleanup failed") from cleanup_error
