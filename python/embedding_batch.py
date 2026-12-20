"""Account for every selected image before persistent Stage 4 output."""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from .celeba_manifest import ManifestEntry
from .embedding_validation import EmbeddingValidationError, validate_embedding
from .face_embedding import FaceEmbeddingError


class EmbeddingBatchError(ValueError):
    """A batch is structurally invalid or cannot complete safely."""


@dataclass(frozen=True)
class BatchAccepted:
    face_id: str
    source_key: str
    image_ref: str
    values: tuple[float, ...]


@dataclass(frozen=True)
class BatchRejected:
    face_id: str
    source_key: str
    image_ref: str
    reason: str


@dataclass(frozen=True)
class EmbeddingBatch:
    selected_count: int
    accepted: tuple[BatchAccepted, ...]
    rejected: tuple[BatchRejected, ...]


_FACE_ID = re.compile(r"[0-9a-f]{64}")
_REJECTION_CODES = frozenset(
    {"IMAGE_READ_ERROR", "NO_FACE", "MULTIPLE_FACES", "MODEL_ERROR", "INVALID_EMBEDDING"}
)


def embed_entries(
    entries: Sequence[ManifestEntry], dataset_root: Path, embedder
) -> EmbeddingBatch:
    """Embed one split in manifest order, recording every typed image rejection."""
    root = Path(dataset_root).resolve()
    if not root.is_dir():
        raise EmbeddingBatchError("dataset root is not a directory")

    prepared = []
    seen_ids = set()
    seen_sources = set()
    seen_refs = set()
    split = None
    for entry in entries:
        if not isinstance(entry, ManifestEntry):
            raise EmbeddingBatchError("batch entry is not a manifest entry")
        if entry.split not in ("gallery", "validation", "test"):
            raise EmbeddingBatchError("invalid split")
        if split is None:
            split = entry.split
        elif entry.split != split:
            raise EmbeddingBatchError("batch mixes splits")
        if not isinstance(entry.face_id, str) or _FACE_ID.fullmatch(entry.face_id) is None:
            raise EmbeddingBatchError("invalid Face ID")
        if not isinstance(entry.source_key, str) or not entry.source_key:
            raise EmbeddingBatchError("invalid source key")
        if not isinstance(entry.image_ref, str) or not entry.image_ref:
            raise EmbeddingBatchError("invalid image reference")
        if entry.face_id in seen_ids or entry.source_key in seen_sources or entry.image_ref in seen_refs:
            raise EmbeddingBatchError("duplicate selected image or Face ID")

        relative = Path(entry.image_ref)
        if relative.is_absolute() or relative.drive or ".." in relative.parts:
            raise EmbeddingBatchError("unsafe image reference")
        image_path = (root / relative).resolve()
        if not image_path.is_relative_to(root):
            raise EmbeddingBatchError("image reference escapes dataset root")

        seen_ids.add(entry.face_id)
        seen_sources.add(entry.source_key)
        seen_refs.add(entry.image_ref)
        prepared.append((entry, image_path))

    accepted = []
    rejected = []
    for entry, image_path in prepared:
        try:
            values = embedder.embed_image(image_path)
        except FaceEmbeddingError as error:
            if error.code not in _REJECTION_CODES:
                raise EmbeddingBatchError("unknown embedding rejection code") from error
            rejected.append(
                BatchRejected(entry.face_id, entry.source_key, entry.image_ref, error.code)
            )
            continue

        try:
            vector = validate_embedding(values)
        except EmbeddingValidationError:
            rejected.append(
                BatchRejected(entry.face_id, entry.source_key, entry.image_ref, "INVALID_EMBEDDING")
            )
            continue
        accepted.append(BatchAccepted(entry.face_id, entry.source_key, entry.image_ref, vector))

    return EmbeddingBatch(len(prepared), tuple(accepted), tuple(rejected))
