"""Label-independent Face ID overlap metrics from complete raw search evidence."""

from dataclasses import dataclass


class MetricError(ValueError):
    """The search evidence cannot support a neighbour metric."""


@dataclass(frozen=True)
class NeighbourMetrics:
    candidate_hits: int
    final_hits: int
    denominator: int
    candidate_recall_at_5: float
    final_recall_at_5: float
    top_1_overlap: int


def _ids(value, name):
    if type(value) is not tuple or any(type(item) is not str or not item for item in value):
        raise MetricError(f"{name} must be a tuple of Face IDs")
    if len(set(value)) != len(value):
        raise MetricError(f"{name} contains duplicate Face IDs")


def compute_neighbour_metrics(*, exact_top: tuple[str, ...],
                              lsh_top: tuple[str, ...],
                              lsh_candidates: tuple[str, ...],
                              reported_candidate_count: int,
                              gallery_face_ids: frozenset[str]) -> NeighbourMetrics:
    """Compute D-042's three r=5 metrics; reject partial candidate evidence."""
    if (type(gallery_face_ids) is not frozenset or not gallery_face_ids or
            any(type(item) is not str or not item for item in gallery_face_ids)):
        raise MetricError("nonempty frozen gallery Face IDs are required")
    if (type(reported_candidate_count) is not int or
            not 0 <= reported_candidate_count <= len(gallery_face_ids)):
        raise MetricError("invalid reported candidate count")

    _ids(exact_top, "exact Top-5")
    _ids(lsh_top, "LSH Top-5")
    _ids(lsh_candidates, "LSH candidates")
    denominator = min(5, len(gallery_face_ids))
    if len(exact_top) != denominator:
        raise MetricError("exact Top-5 is incomplete")
    if (len(lsh_candidates) != reported_candidate_count or
            len(lsh_top) != min(5, reported_candidate_count)):
        raise MetricError("LSH candidate census or Top-5 is incomplete")
    if (not set(exact_top).issubset(gallery_face_ids) or
            not set(lsh_candidates).issubset(gallery_face_ids)):
        raise MetricError("search result contains an unknown gallery Face ID")

    candidate_set = set(lsh_candidates)
    if not set(lsh_top).issubset(candidate_set):
        raise MetricError("LSH Top-5 contains a non-candidate Face ID")
    exact_set = set(exact_top)
    candidate_hits = len(exact_set & candidate_set)
    final_hits = len(exact_set & set(lsh_top))
    return NeighbourMetrics(
        candidate_hits=candidate_hits,
        final_hits=final_hits,
        denominator=denominator,
        candidate_recall_at_5=candidate_hits / denominator,
        final_recall_at_5=final_hits / denominator,
        top_1_overlap=int(bool(lsh_top) and lsh_top[0] == exact_top[0]),
    )
