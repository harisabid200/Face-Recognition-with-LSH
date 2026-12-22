"""Resolve accepted gallery Face IDs to safe local photos for the service."""

from dataclasses import dataclass
from pathlib import Path

from .embedding_artifacts import ArtifactError, read_artifacts


class GalleryCatalogError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class GalleryPhoto:
    face_id: str
    image_ref: str
    file_path: Path


class GalleryCatalog:
    """Keep only accepted gallery references from a verified artifact bundle."""

    def __init__(self, run_dir, image_root):
        try:
            root = Path(image_root).resolve(strict=True)
        except (OSError, TypeError, ValueError, RuntimeError) as error:
            raise GalleryCatalogError("INVALID_CATALOG", "gallery image root is invalid") from error
        if not root.is_dir():
            raise GalleryCatalogError("INVALID_CATALOG", "gallery image root is not a directory")

        try:
            audit, parsed = read_artifacts(run_dir)
        except (ArtifactError, OSError, TypeError, ValueError) as error:
            raise GalleryCatalogError("INVALID_CATALOG", "gallery artifact bundle is invalid") from error

        ids = parsed["gallery"][0]
        accepted = tuple(row for row in audit["splits"]["gallery"]["entries"]
                         if row["status"] == "accepted")
        if tuple(row["face_id"] for row in accepted) != ids:
            raise GalleryCatalogError("INVALID_CATALOG", "gallery references differ from vectors")

        self.face_ids = ids
        self._image_root = root
        self._references = {row["face_id"]: row["image_ref"] for row in accepted}

    def resolve(self, face_id: str) -> GalleryPhoto:
        """Check current containment and existence each time a photo is requested."""
        if not isinstance(face_id, str) or face_id not in self._references:
            raise GalleryCatalogError("UNKNOWN_FACE_ID", "gallery Face ID is unknown")

        image_ref = self._references[face_id]
        relative = Path(image_ref)
        if relative.is_absolute() or relative.drive or ".." in relative.parts:
            raise GalleryCatalogError("INVALID_CATALOG", "gallery image reference is unsafe")
        try:
            file_path = (self._image_root / relative).resolve()
        except (OSError, RuntimeError) as error:
            raise GalleryCatalogError("PHOTO_RESOLVE_FAILED", "gallery photo cannot be resolved") from error
        if not file_path.is_relative_to(self._image_root):
            raise GalleryCatalogError("PHOTO_OUTSIDE_ROOT", "gallery photo escapes configured root")
        if not file_path.is_file():
            raise GalleryCatalogError("PHOTO_UNAVAILABLE", "gallery photo is unavailable")
        return GalleryPhoto(face_id, image_ref, file_path)
