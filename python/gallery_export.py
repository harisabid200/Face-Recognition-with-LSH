"""Encode accepted gallery embeddings for the approved offline C++ importer."""

import math
import re
from dataclasses import dataclass
from typing import Sequence

from .celeba_manifest import CelebaManifest


class GalleryExportError(ValueError):
    """The selected gallery cannot be encoded without losing its contract."""


@dataclass(frozen=True)
class AcceptedEmbedding:
    face_id: str
    values: Sequence[float]


@dataclass(frozen=True)
class RejectedImage:
    face_id: str
    reason: str


@dataclass(frozen=True)
class GalleryRejection:
    face_id: str
    source_key: str
    reason: str


@dataclass(frozen=True)
class GalleryExport:
    csv_bytes: bytes
    accepted_face_ids: tuple[str, ...]
    rejections: tuple[GalleryRejection, ...]


_FACE_ID = re.compile(r"[0-9a-f]{64}")


def encode_gallery_csv(
    manifest: CelebaManifest,
    accepted: Sequence[AcceptedEmbedding],
    rejected: Sequence[RejectedImage],
) -> GalleryExport:
    """Validate complete selected-gallery coverage, then encode accepted rows.

    Rejections remain in the Python report. No source key, path or Person ID is
    written to the C++ gallery CSV.
    """
    gallery_by_id = {}
    source_keys = set()
    previous_source_key = None
    for entry in manifest.gallery:
        if entry.split != "gallery" or _FACE_ID.fullmatch(entry.face_id) is None:
            raise GalleryExportError("invalid gallery manifest entry")
        if entry.face_id in gallery_by_id or entry.source_key in source_keys:
            raise GalleryExportError("duplicate gallery manifest entry")
        if previous_source_key is not None and entry.source_key <= previous_source_key:
            raise GalleryExportError("gallery manifest must be in ascending source-key order")
        gallery_by_id[entry.face_id] = entry
        source_keys.add(entry.source_key)
        previous_source_key = entry.source_key

    accepted_by_id = {}
    for record in accepted:
        if record.face_id not in gallery_by_id:
            raise GalleryExportError("accepted Face ID is absent from gallery manifest")
        if record.face_id in accepted_by_id:
            raise GalleryExportError("duplicate accepted Face ID")
        accepted_by_id[record.face_id] = record

    rejected_by_id = {}
    for record in rejected:
        if record.face_id not in gallery_by_id:
            raise GalleryExportError("rejected Face ID is absent from gallery manifest")
        if record.face_id in rejected_by_id or record.face_id in accepted_by_id:
            raise GalleryExportError("duplicate or conflicting rejected Face ID")
        if not isinstance(record.reason, str) or not record.reason.strip():
            raise GalleryExportError("rejected image requires a nonempty reason")
        rejected_by_id[record.face_id] = record

    if len(accepted_by_id) + len(rejected_by_id) != len(manifest.gallery):
        raise GalleryExportError("every selected gallery image needs an embedding or rejection reason")

    rows = []
    accepted_ids = []
    rejection_report = []
    for entry in manifest.gallery:
        if entry.face_id in rejected_by_id:
            rejection_report.append(
                GalleryRejection(entry.face_id, entry.source_key, rejected_by_id[entry.face_id].reason)
            )
            continue

        record = accepted_by_id[entry.face_id]
        try:
            if len(record.values) != 128:
                raise GalleryExportError("embedding must have exactly 128 values")
        except TypeError as error:
            raise GalleryExportError("embedding must be a sized sequence") from error

        decimals = []
        for value in record.values:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise GalleryExportError("embedding values must be numeric binary64 inputs")
            try:
                number = float(value)
            except (OverflowError, ValueError) as error:
                raise GalleryExportError("embedding value cannot be represented as binary64") from error
            if not math.isfinite(number):
                raise GalleryExportError("embedding values must be finite")
            decimals.append(format(number, ".17g"))

        rows.append(entry.face_id + "," + ",".join(decimals) + "\n")
        accepted_ids.append(entry.face_id)

    header = f"SFRGALLERY,1,128,{len(rows)}\n"
    return GalleryExport(
        csv_bytes=(header + "".join(rows)).encode("ascii"),
        accepted_face_ids=tuple(accepted_ids),
        rejections=tuple(rejection_report),
    )
