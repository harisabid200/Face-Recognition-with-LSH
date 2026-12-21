"""Map validated raw C++ results to safe gallery photo references."""

from dataclasses import dataclass

from .response_protocol import RawResult


@dataclass(frozen=True)
class MappedCandidate:
    face_id: str
    cosine_score: float
    image_ref: str
    photo_url: str


@dataclass(frozen=True)
class MappedPhoto:
    face_id: str
    image_ref: str
    photo_url: str


@dataclass(frozen=True)
class MappedRawResult:
    request_id: int
    mode: str
    k: int
    l: int
    candidate_count: int
    comparison_count: int
    algorithm_ns: int
    ranked: tuple[MappedCandidate, ...]
    group_photos: tuple[MappedPhoto, ...]


def map_raw_result(raw: RawResult, catalog) -> MappedRawResult:
    """Resolve every returned ID before publishing one complete mapped value."""
    if not isinstance(raw, RawResult):
        raise ValueError("a successful raw search result is required")

    ranked = []
    for match in raw.ranked:
        photo = catalog.resolve(match.face_id)
        ranked.append(MappedCandidate(match.face_id, match.cosine_score,
                                      photo.image_ref, "/photos/" + match.face_id))

    group_photos = []
    for face_id in raw.group_face_ids:
        photo = catalog.resolve(face_id)
        group_photos.append(MappedPhoto(face_id, photo.image_ref,
                                        "/photos/" + face_id))

    return MappedRawResult(raw.request_id, raw.mode, raw.k, raw.l,
                           raw.candidate_count, raw.comparison_count,
                           raw.algorithm_ns, tuple(ranked), tuple(group_photos))
