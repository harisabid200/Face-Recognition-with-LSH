"""D-118 census checks using synthetic raw C++ response fixtures."""

import unittest

from evaluation.candidate_census import CensusError, collect_candidate_census
from python.response_protocol import RankedMatch, RawResult


def raw_result(*, request_id, candidates, ranked_ids, mode="LSH", k=8, l=2,
               algorithm_ns=100):
    return RawResult(
        request_id=request_id, mode=mode, k=k, l=l,
        candidate_count=candidates, comparison_count=candidates,
        algorithm_ns=algorithm_ns,
        ranked=tuple(RankedMatch(face_id, 0.5) for face_id in ranked_ids),
        group_face_ids=(),
    )


class FakeClient:
    ready = True
    k = 8
    l = 2

    def __init__(self, response):
        self.response = response
        self.calls = []

    def search(self, *, mode, r, embedding):
        self.calls.append((mode, r, embedding))
        return self.response


class CandidateCensusTests(unittest.TestCase):
    def test_full_census_is_one_separate_request(self):
        timed = raw_result(request_id=10, candidates=6,
                           ranked_ids=("a", "b", "c", "d", "e"), algorithm_ns=21)
        client = FakeClient(raw_result(request_id=11, candidates=6,
                                       ranked_ids=("a", "b", "c", "d", "e", "f"),
                                       algorithm_ns=91))
        vector = (1.0,) * 128

        census = collect_candidate_census(client, timed_result=timed, embedding=vector)

        self.assertEqual(client.calls, [("LSH", 6, vector)])
        self.assertEqual(census.face_ids, ("a", "b", "c", "d", "e", "f"))
        self.assertEqual(census.request_id, 11)
        self.assertEqual(census.algorithm_ns, 91)
        self.assertEqual(timed.algorithm_ns, 21)

    def test_zero_candidates_still_get_one_r_zero_request(self):
        timed = raw_result(request_id=1, candidates=0, ranked_ids=())
        client = FakeClient(raw_result(request_id=2, candidates=0, ranked_ids=()))
        census = collect_candidate_census(client, timed_result=timed,
                                          embedding=(1.0,) * 128)
        self.assertEqual(census.face_ids, ())
        self.assertEqual(client.calls[0][:2], ("LSH", 0))

    def test_inconsistent_census_is_rejected(self):
        timed = raw_result(request_id=1, candidates=3, ranked_ids=("a", "b", "c"))
        for response in (
            raw_result(request_id=2, candidates=2, ranked_ids=("a", "b")),
            raw_result(request_id=2, candidates=3, ranked_ids=("a", "b")),
            raw_result(request_id=2, candidates=3, ranked_ids=("a", "b", "b")),
            raw_result(request_id=2, candidates=3, ranked_ids=("b", "a", "c")),
            raw_result(request_id=2, candidates=3, ranked_ids=("a", "b", "c"), k=4),
        ):
            with self.subTest(response=response), self.assertRaises(CensusError):
                collect_candidate_census(FakeClient(response), timed_result=timed,
                                         embedding=(1.0,) * 128)

    def test_invalid_timed_result_never_sends_request(self):
        client = FakeClient(raw_result(request_id=2, candidates=1, ranked_ids=("a",)))
        timed = raw_result(request_id=1, candidates=1, ranked_ids=("a",), mode="EXACT")
        with self.assertRaises(CensusError):
            collect_candidate_census(client, timed_result=timed,
                                     embedding=(1.0,) * 128)
        self.assertEqual(client.calls, [])


if __name__ == "__main__":
    unittest.main()
