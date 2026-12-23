"""Hand-checkable D-045 validation-only frontier fixtures."""

from dataclasses import replace
import unittest

from evaluation.benchmark_plan import IndexRun, load_plan
from evaluation.validation_frontier import (FrontierError, SeedValidation,
                                            validation_frontier)


def fixture():
    rows = []
    for step in load_plan():
        if not isinstance(step, IndexRun):
            continue
        if (step.k, step.l) == (4, 1):
            recall = (0.5, 0.75, 1.0)[step.seed - 1]
            time_ns = (70, 80, 90)[step.seed - 1]
        elif (step.k, step.l) == (4, 2):
            recall, time_ns = 1.0, 120
        elif (step.k, step.l) == (4, 4):
            recall, time_ns = 0.75, 80
        else:
            recall, time_ns = 0.5, 100
        rows.append(SeedValidation("validation", step.k, step.l,
                                   step.seed, recall, time_ns))
    return tuple(rows)


class ValidationFrontierTests(unittest.TestCase):
    def test_complete_grid_mean_median_and_tied_frontier(self):
        result = validation_frontier(fixture())
        self.assertEqual(len(result), 20)
        self.assertEqual([(row.k, row.l) for row in result if row.on_frontier],
                         [(4, 1), (4, 2), (4, 4)])
        self.assertEqual(result[0].mean_final_recall_at_5, 0.75)
        self.assertEqual(result[0].median_algorithm_ns, 80)
        self.assertEqual([row.seed for row in result[0].seeds], [1, 2, 3])
        self.assertFalse(result[-1].on_frontier)

    def test_test_split_cannot_select_frontier(self):
        rows = list(fixture())
        rows[0] = replace(rows[0], split="test", mean_final_recall_at_5=1.0)
        with self.assertRaises(FrontierError):
            validation_frontier(tuple(rows))

    def test_missing_duplicate_or_invalid_seed_is_rejected(self):
        base = fixture()
        bad_sets = [base[:-1], base[:-1] + (base[0],)]
        bad_sets += [base[:1] + (replace(base[1], median_algorithm_ns=value),) + base[2:]
                     for value in (-1, float("nan"), True)]
        bad_sets += [base[:1] + (replace(base[1], mean_final_recall_at_5=value),) + base[2:]
                     for value in (-0.1, 1.1, float("inf"))]
        for rows in bad_sets:
            with self.subTest(rows=rows[:2]), self.assertRaises(FrontierError):
                validation_frontier(tuple(rows))


if __name__ == "__main__":
    unittest.main()
