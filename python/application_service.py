"""Stage 6 internal query orchestration over the approved Python/C++ boundary."""

from pathlib import Path

from .embedding_validation import EmbeddingValidationError, validate_embedding
from .face_embedding import FaceEmbeddingError
from .response_protocol import RawResult, WorkerErrorFrame
from .service_mapping import MappedRawResult, map_raw_result
from .worker_client import WorkerClientError


class SearchServiceError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


class SearchService:
    """Coordinate a trusted image path, fresh embedding and one raw search."""

    def __init__(self, embedder, worker, catalog):
        self._embedder = embedder
        self._worker = worker
        self._catalog = catalog
        if worker.ready and worker.gallery_face_ids != catalog.face_ids:
            raise SearchServiceError("GALLERY_MISMATCH", "worker gallery differs from photo catalog")

    def search_prepared_path(self, image_path: Path, *, mode: str, r: int) -> MappedRawResult:
        """Search one trusted local image path; upload/status policy comes later."""
        if (not isinstance(image_path, Path) or mode not in ("LSH", "EXACT") or
                type(r) is not int or r < 1 or r > 50 or
                r > len(self._catalog.face_ids)):
            raise SearchServiceError("INVALID_QUERY", "invalid prepared image search parameters")
        if self._worker.ready and self._worker.gallery_face_ids != self._catalog.face_ids:
            raise SearchServiceError("GALLERY_MISMATCH", "worker gallery differs from photo catalog")

        vector = self._embedder.embed_image(image_path)
        try:
            vector = validate_embedding(vector)
        except (EmbeddingValidationError, TypeError) as error:
            raise FaceEmbeddingError("INVALID_EMBEDDING", "face descriptor is not 128 finite values") from error

        raw = self._worker.search(mode=mode, r=r, embedding=vector)
        if isinstance(raw, WorkerErrorFrame):
            raise WorkerClientError(raw.code, "worker rejected the search request")
        if not isinstance(raw, RawResult):
            raise SearchServiceError("INVALID_WORKER_RESULT", "worker returned no valid raw result")
        if self._worker.gallery_face_ids != self._catalog.face_ids:
            raise SearchServiceError("GALLERY_MISMATCH", "worker gallery differs from photo catalog")
        return map_raw_result(raw, self._catalog)
