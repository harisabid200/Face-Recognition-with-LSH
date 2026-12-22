"""Project a mapped raw result into the approved unlabeled service response."""

from dataclasses import dataclass

from .service_mapping import MappedRawResult


UNVERIFIED_MESSAGE = (
    "No confident match found. We could not confidently identify this person "
    "in the gallery. These are the closest available matches, ranked by "
    "similarity. They are not confirmed to be the same person."
)


class ServiceResponseError(ValueError):
    code = "INVALID_RESULT"


@dataclass(frozen=True)
class ServiceCandidate:
    face_id: str
    cosine_score: float
    photo_url: str
    confirmed: bool


@dataclass(frozen=True)
class ServiceGroupPhoto:
    face_id: str
    photo_url: str


@dataclass(frozen=True)
class ServiceDiagnostics:
    request_id: int | None
    k: int | None
    l: int | None
    candidate_count: int
    comparison_count: int
    algorithm_ns: int | None


@dataclass(frozen=True)
class ServiceSearchResponse:
    status: str
    message: str
    requested_mode: str
    actual_mode: str | None
    retrieval_mode: str
    fallback_used: bool
    ranked_candidates: tuple[ServiceCandidate, ...]
    grouping_available: bool
    grouping_reason: str
    candidate_group_unverified: tuple[ServiceGroupPhoto, ...] | None
    identified_group: tuple[ServiceGroupPhoto, ...] | None
    diagnostics: ServiceDiagnostics
    no_candidates_reason: str | None = None


def empty_gallery_response(requested_mode: str) -> ServiceSearchResponse:
    """Report no accepted photos without inventing a worker observation."""
    if requested_mode not in ("LSH", "EXACT"):
        raise ServiceResponseError("invalid requested mode")
    return ServiceSearchResponse(
        "UNVERIFIED", UNVERIFIED_MESSAGE, requested_mode, None,
        "NO_SEARCH", False, (), False, "EMPTY_GALLERY", None, None,
        ServiceDiagnostics(None, None, None, 0, 0, None), "EMPTY_GALLERY",
    )


def project_unverified(mapped: MappedRawResult, *, requested_mode: str,
                       retrieval_mode: str) -> ServiceSearchResponse:
    """Never turn an unlabeled raw match into an identified person."""
    if not isinstance(mapped, MappedRawResult):
        raise ServiceResponseError("a mapped raw result is required")
    valid = ((requested_mode == "LSH" and retrieval_mode == "LSH" and mapped.mode == "LSH") or
             (requested_mode == "EXACT" and retrieval_mode == "EXACT" and mapped.mode == "EXACT") or
             (requested_mode == "LSH" and retrieval_mode == "EXACT_FALLBACK" and mapped.mode == "EXACT"))
    if not valid or (mapped.group_photos and not mapped.ranked):
        raise ServiceResponseError("retrieval mode or group differs from the raw result")

    ranked = tuple(ServiceCandidate(item.face_id, item.cosine_score,
                                    item.photo_url, False)
                   for item in mapped.ranked)
    if mapped.group_photos:
        group = tuple(ServiceGroupPhoto(item.face_id, item.photo_url)
                      for item in mapped.group_photos)
        reason = "PREDICTED_UNVERIFIED"
    elif mapped.ranked:
        group = None
        reason = "MISSING_TAU"
    else:
        group = None
        reason = "NO_HIT"

    diagnostics = ServiceDiagnostics(mapped.request_id, mapped.k, mapped.l,
                                     mapped.candidate_count, mapped.comparison_count,
                                     mapped.algorithm_ns)
    return ServiceSearchResponse(
        "UNVERIFIED", UNVERIFIED_MESSAGE, requested_mode, mapped.mode,
        retrieval_mode, retrieval_mode == "EXACT_FALLBACK", ranked,
        group is not None, reason, group, None, diagnostics,
    )
