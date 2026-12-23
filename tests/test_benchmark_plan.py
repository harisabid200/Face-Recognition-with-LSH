"""Stage 8 checks for the approved, deterministic benchmark run schedule."""

import json
from pathlib import Path
import unittest
from unittest.mock import patch

from evaluation.benchmark_plan import ExactBaseline, IndexRun, PlanError, load_plan


class BenchmarkPlanTests(unittest.TestCase):
    def test_approved_grid_and_order(self):
        plan = load_plan()

        self.assertEqual(len(plan), 62)
        self.assertEqual(plan[:2], (
            ExactBaseline("validation"),
            ExactBaseline("test"),
        ))

        expected = tuple(
            (k, l, seed)
            for k in (4, 8, 12, 16)
            for l in (1, 2, 4, 8, 16)
            for seed in (1, 2, 3)
        )
        indexes = plan[2:]
        self.assertTrue(all(isinstance(step, IndexRun) for step in indexes))
        self.assertEqual(tuple((step.k, step.l, step.seed) for step in indexes), expected)
        self.assertEqual(len(set(expected)), 60)
        self.assertTrue(all(step.splits == ("validation", "test") for step in indexes))
        self.assertTrue(all(step.r == 5 for step in indexes))

    def test_modified_grid_is_rejected(self):
        path = Path(__file__).resolve().parents[1] / "evaluation" / "benchmark_grid.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["seeds"] = [1, 2, 4]

        with patch.object(Path, "read_text", return_value=json.dumps(data)):
            with self.assertRaises(PlanError):
                load_plan()

    def test_duplicate_json_key_is_rejected(self):
        with patch.object(Path, "read_text", return_value='{"version":1,"version":1}'):
            with self.assertRaises(PlanError):
                load_plan()


if __name__ == "__main__":
    unittest.main()
