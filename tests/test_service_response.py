"""Stage 6 unlabeled public-response projection from mapped raw results."""

from dataclasses import asdict, replace
import unittest

from python.service_mapping import MappedCandidate, MappedPhoto, MappedRawResult
from python.service_response import ServiceResponseError, project_unverified


FIRST = "a" * 64
SECOND = "b" * 64
THIRD = "c" * 64
MESSAGE = ("No confident match found. We could not confidently identify this person "
           "in the gallery. These are the closest available matches, ranked by "
           "similarity. They are not confirmed to be the same person.")


def mapped(mode="LSH", ranked=True, group=True):
    candidates = (MappedCandidate(FIRST, 0.8, "gallery/first.jpg",
                                  "/photos/" + FIRST),
                  MappedCandidate(SECOND, 0.7, "gallery/second.jpg",
                                  "/photos/" + SECOND)) if ranked else ()
    members = (MappedPhoto(FIRST, "gallery/first.jpg", "/photos/" + FIRST),
               MappedPhoto(SECOND, "gallery/second.jpg", "/photos/" + SECOND)) if group else ()
    count = 2 if ranked else 0
    return MappedRawResult(9, mode, 4 if mode == "LSH" else 0,
                           2 if mode == "LSH" else 0,
                           count, count, 1234, candidates, members)


class ServiceResponseTests(unittest.TestCase):
    def test_response01_unverified_exact_message_and_candidates(self):
        response = project_unverified(mapped(group=False),
                                      requested_mode="LSH", retrieval_mode="LSH")
        self.assertEqual((response.status, response.message), ("UNVERIFIED", MESSAGE))
        self.assertEqual((response.requested_mode, response.actual_mode,
                          response.retrieval_mode, response.fallback_used),
                         ("LSH", "LSH", "LSH", False))
        self.assertEqual(tuple(item.face_id for item in response.ranked_candidates),
                         (FIRST, SECOND))
        self.assertEqual(tuple(item.cosine_score for item in response.ranked_candidates),
                         (0.8, 0.7))
        self.assertTrue(all(item.confirmed is False for item in response.ranked_candidates))
        self.assertIsNone(response.identified_group)
        self.assertEqual((response.diagnostics.candidate_count,
                          response.diagnostics.comparison_count,
                          response.diagnostics.algorithm_ns), (2, 2, 1234))
        rendered = str(asdict(response)).lower()
        for forbidden in ("image_ref", "file_path", "person_id", "probability"):
            self.assertNotIn(forbidden, rendered)

    def test_response02_full_predicted_group_is_separate_and_unverified(self):
        raw = mapped()
        raw = replace(raw, group_photos=raw.group_photos +
                      (MappedPhoto(THIRD, "gallery/third.jpg", "/photos/" + THIRD),))
        response = project_unverified(raw, requested_mode="LSH",
                                      retrieval_mode="LSH")
        self.assertTrue(response.grouping_available)
        self.assertEqual(response.grouping_reason, "PREDICTED_UNVERIFIED")
        self.assertEqual(tuple(item.face_id for item in response.candidate_group_unverified),
                         (FIRST, SECOND, THIRD))
        self.assertIsNone(response.identified_group)
        self.assertFalse(hasattr(response.candidate_group_unverified[0], "confirmed"))

    def test_response03_missing_tau_and_no_hit_have_distinct_reasons(self):
        no_tau = project_unverified(mapped(group=False), requested_mode="LSH",
                                    retrieval_mode="LSH")
        self.assertFalse(no_tau.grouping_available)
        self.assertEqual(no_tau.grouping_reason, "MISSING_TAU")
        self.assertIsNone(no_tau.candidate_group_unverified)
        no_hit = project_unverified(mapped(ranked=False, group=False),
                                    requested_mode="LSH", retrieval_mode="LSH")
        self.assertFalse(no_hit.grouping_available)
        self.assertEqual(no_hit.grouping_reason, "NO_HIT")
        self.assertEqual(no_hit.ranked_candidates, ())

    def test_response04_direct_exact_and_explicit_fallback_metadata(self):
        exact = project_unverified(mapped(mode="EXACT", group=False),
                                   requested_mode="EXACT", retrieval_mode="EXACT")
        self.assertEqual((exact.actual_mode, exact.fallback_used), ("EXACT", False))
        fallback = project_unverified(mapped(mode="EXACT", group=False),
                                      requested_mode="LSH",
                                      retrieval_mode="EXACT_FALLBACK")
        self.assertEqual((fallback.requested_mode, fallback.actual_mode,
                          fallback.retrieval_mode, fallback.fallback_used),
                         ("LSH", "EXACT", "EXACT_FALLBACK", True))
        self.assertEqual((fallback.diagnostics.k, fallback.diagnostics.l), (0, 0))

    def test_response05_invalid_mode_combinations_are_rejected(self):
        combinations = ((mapped(), "EXACT", "LSH"),
                        (mapped(), "LSH", "EXACT_FALLBACK"),
                        (mapped(mode="EXACT"), "LSH", "LSH"),
                        (mapped(mode="EXACT"), "EXACT", "EXACT_FALLBACK"))
        for result, requested, retrieval in combinations:
            with self.subTest(requested=requested, retrieval=retrieval):
                with self.assertRaises(ServiceResponseError) as caught:
                    project_unverified(result, requested_mode=requested,
                                       retrieval_mode=retrieval)
                self.assertEqual(caught.exception.code, "INVALID_RESULT")


if __name__ == "__main__":
    unittest.main()
