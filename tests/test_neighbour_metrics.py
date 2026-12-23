"""Hand-checkable Face ID metrics for the approved label-independent evaluation."""

import unittest

from evaluation.neighbour_metrics import MetricError, compute_neighbour_metrics


class NeighbourMetricTests(unittest.TestCase):
    def test_denominator_uses_smaller_gallery(self):
        result = compute_neighbour_metrics(
            exact_top=("a", "b", "c"),
            lsh_top=("c", "b"),
            lsh_candidates=("b", "c"),
            reported_candidate_count=2,
            gallery_face_ids=frozenset(("a", "b", "c")),
        )
        self.assertEqual((result.candidate_hits, result.final_hits, result.denominator),
                         (2, 2, 3))
        self.assertAlmostEqual(result.candidate_recall_at_5, 2 / 3)
        self.assertAlmostEqual(result.final_recall_at_5, 2 / 3)
        self.assertEqual(result.top_1_overlap, 0)

    def test_synthetic_inputs_keep_both_formulas_separate(self):
        # This checks the formulas independently; the rank order is synthetic.
        result = compute_neighbour_metrics(
            exact_top=("a", "b", "c", "d", "e"),
            lsh_top=("a", "f", "c", "g", "h"),
            lsh_candidates=("a", "c", "e", "f", "g", "h"),
            reported_candidate_count=6,
            gallery_face_ids=frozenset(("a", "b", "c", "d", "e", "f", "g", "h")),
        )
        self.assertEqual((result.candidate_hits, result.final_hits, result.denominator),
                         (3, 2, 5))
        self.assertEqual(result.candidate_recall_at_5, 0.6)
        self.assertEqual(result.final_recall_at_5, 0.4)
        self.assertEqual(result.top_1_overlap, 1)

    def test_empty_lsh_result_has_zero_overlap(self):
        result = compute_neighbour_metrics(
            exact_top=("a", "b", "c"), lsh_top=(), lsh_candidates=(),
            reported_candidate_count=0, gallery_face_ids=frozenset(("a", "b", "c")),
        )
        self.assertEqual((result.candidate_hits, result.final_hits, result.top_1_overlap),
                         (0, 0, 0))

    def test_incomplete_or_inconsistent_census_fails(self):
        base = dict(exact_top=("a", "b", "c"), lsh_top=("b", "c"),
                    lsh_candidates=("b", "c"), reported_candidate_count=2,
                    gallery_face_ids=frozenset(("a", "b", "c")))
        for changed in (
            {"reported_candidate_count": 3},
            {"lsh_candidates": ("b", "b")},
            {"lsh_top": ("a", "b")},
            {"lsh_candidates": ("b", "x")},
            {"gallery_face_ids": frozenset()},
        ):
            with self.subTest(changed=changed), self.assertRaises(MetricError):
                compute_neighbour_metrics(**(base | changed))


if __name__ == "__main__":
    unittest.main()
