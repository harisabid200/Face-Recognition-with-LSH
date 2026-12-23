"""D-043/D-044 timing summaries derived only from raw C++ nanoseconds."""

from dataclasses import dataclass


_MAX_U64 = (1 << 64) - 1


class TimingError(ValueError):
    """Raw timing records cannot support the approved summary."""


@dataclass(frozen=True)
class QueryTimes:
    face_id: str
    samples_ns: tuple[int, int, int]


@dataclass(frozen=True)
class TimingSummary:
    query_medians_ns: tuple[tuple[str, int], ...]
    median_ns: int | float
    p95_ns: int


def summarize_times(records: tuple[QueryTimes, ...]) -> TimingSummary:
    """Take three-repeat query medians, then split median and nearest-rank p95."""
    if type(records) is not tuple or not records:
        raise TimingError("at least one accepted query timing is required")

    seen = set()
    query_medians = []
    for record in records:
        if (not isinstance(record, QueryTimes) or
                type(record.face_id) is not str or not record.face_id or
                record.face_id in seen or
                type(record.samples_ns) is not tuple or len(record.samples_ns) != 3 or
                any(type(value) is not int or not 0 <= value <= _MAX_U64
                    for value in record.samples_ns)):
            raise TimingError("invalid or duplicate three-repeat query timing")
        seen.add(record.face_id)
        query_medians.append((record.face_id, sorted(record.samples_ns)[1]))

    values = sorted(value for _, value in query_medians)
    count = len(values)
    middle = count // 2
    if count % 2:
        split_median = values[middle]
    else:
        split_median = (values[middle - 1] + values[middle]) / 2
    p95_rank = (95 * count + 99) // 100
    return TimingSummary(tuple(query_medians), split_median, values[p95_rank - 1])


def split_speedup(exact: TimingSummary, lsh: TimingSummary) -> float | None:
    """Exact split median / LSH split median; None means zero denominator."""
    if (not isinstance(exact, TimingSummary) or not isinstance(lsh, TimingSummary) or
            tuple(face_id for face_id, _ in exact.query_medians_ns) !=
            tuple(face_id for face_id, _ in lsh.query_medians_ns)):
        raise TimingError("exact and LSH query sets or order differ")
    if lsh.median_ns == 0:
        return None
    return exact.median_ns / lsh.median_ns
