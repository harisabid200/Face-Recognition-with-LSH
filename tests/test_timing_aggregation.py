"""Hand-calculated D-043/D-044 timing and speedup fixtures."""

import unittest

from evaluation.timing_aggregation import (QueryTimes, TimingError,
                                           split_speedup, summarize_times)


class TimingAggregationTests(unittest.TestCase):
    def test_three_repeat_query_medians_and_nearest_rank_p95(self):
        summary = summarize_times((
            QueryTimes("a", (1, 5, 3)),
            QueryTimes("b", (10, 20, 30)),
            QueryTimes("c", (7, 7, 8)),
        ))
        self.assertEqual(summary.query_medians_ns, (("a", 3), ("b", 20), ("c", 7)))
        self.assertEqual(summary.median_ns, 7)
        self.assertEqual(summary.p95_ns, 20)

    def test_even_split_median_and_nearest_rank(self):
        summary = summarize_times((
            QueryTimes("a", (1, 1, 1)),
            QueryTimes("b", (2, 2, 2)),
            QueryTimes("c", (5, 5, 5)),
            QueryTimes("d", (8, 8, 8)),
        ))
        self.assertEqual(summary.median_ns, 3.5)
        self.assertEqual(summary.p95_ns, 8)

    def test_speedup_and_zero_denominator(self):
        exact = summarize_times((QueryTimes("a", (10, 10, 10)),))
        lsh = summarize_times((QueryTimes("a", (5, 5, 5)),))
        zero = summarize_times((QueryTimes("a", (0, 0, 0)),))
        self.assertEqual(split_speedup(exact, lsh), 2.0)
        self.assertIsNone(split_speedup(exact, zero))

    def test_invalid_or_mismatched_raw_records_fail(self):
        valid = summarize_times((QueryTimes("a", (1, 2, 3)),))
        for records in (
            (),
            (QueryTimes("a", (1, 2)),),
            (QueryTimes("a", (1, -1, 3)),),
            (QueryTimes("a", (1, True, 3)),),
            (QueryTimes("a", (1, 2, 3)), QueryTimes("a", (2, 3, 4))),
        ):
            with self.subTest(records=records), self.assertRaises(TimingError):
                summarize_times(records)
        different = summarize_times((QueryTimes("b", (1, 2, 3)),))
        with self.assertRaises(TimingError):
            split_speedup(valid, different)


if __name__ == "__main__":
    unittest.main()
