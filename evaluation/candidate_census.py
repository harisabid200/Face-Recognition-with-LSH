"""Obtain D-118's complete LSH candidate set outside timed r=5 passes."""

from dataclasses import dataclass

from python.response_protocol import RawResult


class CensusError(ValueError):
    """A raw result cannot establish a complete, consistent candidate set."""


@dataclass(frozen=True)
class CandidateCensus:
    face_ids: tuple[str, ...]
    request_id: int
    candidate_count: int
    comparison_count: int
    algorithm_ns: int


def collect_candidate_census(client, *, timed_result: RawResult,
                             embedding) -> CandidateCensus:
    """Send exactly one extra raw LSH request with r=reported candidate count.

    Its algorithm time is retained only as census work, never a D-043 timed sample.
    """
    if (not isinstance(timed_result, RawResult) or timed_result.mode != "LSH" or
            not client.ready or timed_result.k != client.k or timed_result.l != client.l):
        raise CensusError("timed LSH result does not match the ready worker")
    count = timed_result.candidate_count
    if (type(count) is not int or count < 0 or
            timed_result.comparison_count != count or
            len(timed_result.ranked) != min(5, count)):
        raise CensusError("invalid timed LSH candidate evidence")
    timed_ids = tuple(match.face_id for match in timed_result.ranked)
    if len(set(timed_ids)) != len(timed_ids):
        raise CensusError("timed LSH ranking contains duplicate Face IDs")

    raw = client.search(mode="LSH", r=count, embedding=embedding)
    if (not isinstance(raw, RawResult) or raw.mode != "LSH" or
            raw.k != timed_result.k or raw.l != timed_result.l or
            raw.candidate_count != count or raw.comparison_count != count or
            len(raw.ranked) != count):
        raise CensusError("candidate census differs from the timed LSH result")
    ids = tuple(match.face_id for match in raw.ranked)
    if len(set(ids)) != count or ids[:len(timed_ids)] != timed_ids:
        raise CensusError("candidate census is duplicate or changes Top-5 order")
    return CandidateCensus(
        face_ids=ids,
        request_id=raw.request_id,
        candidate_count=count,
        comparison_count=raw.comparison_count,
        algorithm_ns=raw.algorithm_ns,
    )
