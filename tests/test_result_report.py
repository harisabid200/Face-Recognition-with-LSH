"""Synthetic Stage 8 report generation checks for ResultBundle rendering."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from evaluation.result_report import (ReportError, main,
                                      render_blocked_grouping_markdown,
                                      render_interpretation_markdown,
                                      write_reports)
from evaluation.result_summary import ResultBundle

RUN_ID = "synthetic_result_report"
ENV_ID = "synthetic-report-fixture"
STORAGE = {
    "accounted_index_bytes": 163,
    "hyperplane_bytes": 40,
    "table_object_bytes": 5,
    "slot_bytes": 7,
    "node_bytes": 11,
    "key_bytes": 13,
    "bucket_bytes": 87,
    "gallery_storage_bytes": 120,
    "gallery_embedding_slot_bytes": 100,
    "gallery_metadata_slot_bytes": 20,
    "gallery_logical_face_id_chars": 384,
}


def _exact_row(split, median, p95):
    return {
        "split": split, "query_count": 2, "candidate_count": 6,
        "cosine_comparisons": 6, "median_algorithm_ns": median,
        "p95_algorithm_ns": p95, "peak_query_scratch_bytes": 94,
    }


def _setting_row(split, k, l, speedup, median, exact_median, final_recall,
                 seed_min, seed_max):
    row = {
        "split": split, "k": k, "l": l, "seed_count": 3,
        "candidate_recall_at_5": 1.0, "final_recall_at_5": final_recall,
        "top1_neighbor_overlap": 0.5, "seed_final_recall_min": seed_min,
        "seed_final_recall_max": seed_max, "mean_candidate_count": 4.0,
        "mean_cosine_comparisons": 4.0, "median_algorithm_ns": median,
        "p95_algorithm_ns": median + 20,
        "exact_median_algorithm_ns": exact_median,
        "speedup_vs_exact": speedup, "index_build_ns": 1000,
        "peak_query_scratch_bytes": 96,
        "top1_person_correct_if_verified": None,
        "top1_person_accuracy_status": "blocked",
    }
    row.update(STORAGE)
    return row


def _seed_row(split, k, l, seed, speedup, median, exact_median, final_recall):
    row = {
        "split": split, "k": k, "l": l, "seed": seed, "query_count": 2,
        "candidate_recall_at_5": 1.0, "final_recall_at_5": final_recall,
        "top1_neighbor_overlap": 0.5, "mean_candidate_count": 4.0,
        "mean_cosine_comparisons": 4.0, "median_algorithm_ns": median,
        "p95_algorithm_ns": median + 20,
        "exact_median_algorithm_ns": exact_median,
        "speedup_vs_exact": speedup, "index_build_ns": 1000,
        "peak_query_scratch_bytes": 96,
        "top1_person_correct_if_verified": None,
        "top1_person_accuracy_status": "blocked",
    }
    row.update(STORAGE)
    return row


def _frontier_row(k, l, mean_recall, median, seed_recalls, seed_medians):
    row = {
        "k": k, "l": l, "mean_final_recall_at_5": mean_recall,
        "mean_candidate_recall_at_5": 1.0, "mean_top1_neighbor_overlap": 0.5,
        "median_algorithm_ns": median, "on_frontier": True,
    }
    for index in (1, 2, 3):
        row[f"seed_{index}_final_recall_at_5"] = seed_recalls[index - 1]
        row[f"seed_{index}_median_algorithm_ns"] = seed_medians[index - 1]
    return row


def make_bundle():
    manifest = {
        "run_id": RUN_ID, "status": "completed",
        "dataset": {
            "source": "kaggle:jessicali9530/celeba-dataset",
            "resource_version": "29561/37705",
            "slice_sha256": {
                "source_csv_sha256": "1" * 64,
                "gallery_sha256": "2" * 64,
                "validation_sha256": "3" * 64,
                "test_sha256": "4" * 64,
                "combined_sha256": "5" * 64,
            },
            "counts": {
                "gallery": {"selected": 8, "accepted": 6, "rejected": 2},
                "validation": {"selected": 3, "accepted": 2, "rejected": 1},
                "test": {"selected": 3, "accepted": 2, "rejected": 1},
            },
            "identity_labels": "unavailable",
        },
        "model": {
            "dlib_version": "20.0.1", "landmark_sha256": "6" * 64,
            "recognition_sha256": "7" * 64, "dimension": 128,
        },
        "environment": {
            "env_id": ENV_ID, "compiler": "test-compiler",
            "target": "test-target", "build_flags": "-O2 -DNDEBUG",
            "source_commit": "0" * 40, "os": "test-os", "cpu": "test-cpu",
            "ram_bytes": 1,
        },
        "worker": {"executable_name": "sfr_worker.exe", "sha256": "c" * 64},
        "benchmark": {
            "k_values": [4, 8], "l_values": [1], "seeds": [1, 2, 3],
            "r": 5, "splits": ["validation", "test"],
            "distribution": "gaussian_n0_i128",
            "warmup_policy": "synthetic fixture", "repeats": 3,
            "tau": "not_supplied",
            "predicted_group_assessment": "blocked_without_explicit_tau",
        },
    }
    exact = (
        _exact_row("validation", 200.0, 260),
        _exact_row("test", 180.0, 220),
    )
    settings = (
        _setting_row("validation", 4, 1, 2.0, 100, 200.0, 0.8, 0.7, 0.9),
        _setting_row("validation", 8, 1, 0.5, 400, 200.0, 0.9, 0.85, 0.95),
        _setting_row("test", 4, 1, 1.5, 120, 180.0, 0.7, 0.6, 0.8),
        _setting_row("test", 8, 1, 0.25, 720, 180.0, 0.85, 0.8, 0.9),
    )
    seeds = (
        _seed_row("validation", 4, 1, 1, 2.5, 80, 200.0, 0.7),
        _seed_row("validation", 4, 1, 2, 2.0, 100, 200.0, 0.8),
        _seed_row("validation", 4, 1, 3, 1.5, 133, 200.0, 0.9),
        _seed_row("validation", 8, 1, 1, 0.6, 333, 200.0, 0.85),
        _seed_row("validation", 8, 1, 2, 0.5, 400, 200.0, 0.9),
        _seed_row("validation", 8, 1, 3, 0.4, 500, 200.0, 0.95),
        _seed_row("test", 4, 1, 1, 1.8, 100, 180.0, 0.6),
        _seed_row("test", 4, 1, 2, 1.5, 120, 180.0, 0.7),
        _seed_row("test", 4, 1, 3, 0.9, 200, 180.0, 0.8),
        _seed_row("test", 8, 1, 1, 0.3, 600, 180.0, 0.8),
        _seed_row("test", 8, 1, 2, 0.25, 720, 180.0, 0.85),
        _seed_row("test", 8, 1, 3, 0.2, 900, 180.0, 0.9),
    )
    frontier = (
        _frontier_row(4, 1, 0.8, 100, (0.7, 0.8, 0.9), (80, 100, 133)),
        _frontier_row(8, 1, 0.9, 400, (0.85, 0.9, 0.95), (333, 400, 500)),
    )
    blocked = {
        "person_accuracy": {
            "status": "blocked",
            "reason": "verified identity labels unavailable",
            "top1_person_correct_if_verified": None, "value": None},
        "unknown_person_validation": {
            "status": "blocked",
            "reason": "verified identity labels unavailable",
            "threshold": None, "false_identifications": None,
            "rejections": None},
        "grouping": {
            "status": "blocked_without_explicit_tau", "decision": "D-119",
            "reason": "explicit grouping threshold tau not supplied and "
                      "verified identity labels unavailable",
            "tau": None, "component_count": None, "singleton_count": None,
            "largest_component": None, "size_distribution": None,
            "pairwise_tp": None, "pairwise_fp": None, "pairwise_fn": None,
            "pairwise_precision": None, "pairwise_recall": None,
            "pairwise_f1": None, "mixed_identity_component_count": None},
    }
    definitions = {
        "candidate_recall_at_5":
            "D-042: |exact Top-5 intersect LSH candidate census| / min(5,n)",
        "final_recall_at_5":
            "D-042: |exact Top-5 intersect LSH Top-5| / min(5,n)",
        "top1_neighbor_overlap":
            "D-042: 1 when LSH and exact first-ranked Face IDs match, else "
            "0; never person accuracy",
        "timing": "D-043: per-query median of three C++ algorithm_ns samples, "
                  "split median and one-based nearest-rank ceil(0.95*q) p95",
        "speedup_vs_exact": "D-044: exact split median / LSH split median; "
                            "null when LSH median is zero",
        "accounted_storage":
            "D-044/D-120 owned capacity bytes; allocator overhead, opaque "
            "std::string allocations, process/OS memory and transient "
            "reallocations excluded",
        "validation_frontier":
            "D-045: three-seed mean validation Final Neighbour Recall@5 vs "
            "median of seed validation medians; test rows excluded",
        "person_accuracy": "blocked: verified identity labels unavailable",
        "grouping": "blocked: D-119 defers explicit tau",
    }
    inputs = {
        "run_id": RUN_ID,
        "manifest": {"path": f"manifests/{RUN_ID}.json",
                     "sha256": "a" * 64},
        "observations": {"path": f"raw/{RUN_ID}/observations.csv",
                         "sha256": "b" * 64},
        "census": {"path": f"raw/{RUN_ID}/census.csv",
                   "sha256": "d" * 64},
        "counts": {
            "gallery": 6, "validation_queries": 2, "test_queries": 2,
            "index_configurations": 2, "observations": 40, "census_rows": 8,
        },
    }
    return ResultBundle(
        run_id=RUN_ID, manifest=manifest, exact=exact, seeds=seeds,
        settings=settings, frontier=frontier, blocked=blocked,
        definitions=definitions, inputs=inputs)


class ResultReportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="sfr_report_")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)

    def test_interpretation_matches_bundle_measured_values(self):
        bundle = make_bundle()
        text = render_interpretation_markdown(bundle)
        self.assertIn(f"# Stage 8 Result Interpretation - {RUN_ID}", text)
        self.assertIn(f"manifests/{RUN_ID}.json", text)
        self.assertIn("a" * 64, text)
        self.assertIn("b" * 64, text)
        self.assertIn("d" * 64, text)
        self.assertIn("input.counts.gallery: 6", text)
        self.assertIn("manifest.dataset.identity_labels: unavailable", text)
        self.assertIn("Candidate Recall@5", text)
        self.assertIn("Final Neighbour Recall@5", text)
        self.assertIn("Top-1 Neighbour Overlap", text)
        self.assertIn("nearest-rank", text)
        self.assertIn("unavailable when the LSH median denominator is zero",
                      text)
        self.assertIn("allocator overhead", text)
        self.assertIn("transient reallocations are excluded", text)

        self.assertIn("| validation | 2 | 6 | 6 | 200.0 | 260 | 94 |", text)
        self.assertIn("| test | 2 | 6 | 6 | 180.0 | 220 | 94 |", text)
        self.assertIn("| 4 | 1 | 3 | 1.0 | 0.8 | 0.5 |", text)
        self.assertIn("| 8 | 1 | 3 | 1.0 | 0.9 | 0.5 |", text)
        self.assertIn("| 4 | 1.0 | 0.8 | 0.5 | 100.0 | 2.0 | 1 |", text)
        self.assertIn("| 8 | 1.0 | 0.9 | 0.5 | 400.0 | 0.5 | 1 |", text)
        self.assertIn("Frontier setting count: 2 of 2 validation settings",
                      text)
        self.assertIn("| validation | 8 | 1 | 0.5 | 400 | 200.0 |", text)
        self.assertIn("| test | 8 | 1 | 0.25 | 720 | 180.0 |", text)
        self.assertIn("Setting cases with speedup < 1: 2", text)
        self.assertIn("Seed cases with speedup < 1: 7", text)
        self.assertIn("index_build_ns", text)
        self.assertIn("gallery_logical_face_id_chars", text)
        self.assertIn("| 4 | 1 | 1000 | 163 |", text)
        self.assertIn("## Final-test assessment-only results", text)
        self.assertIn("not used for parameter selection", text)
        self.assertIn("No universal-best K/L setting and no runtime default "
                      "is claimed", text)
        self.assertEqual(text.lower().count("universal-best"), 1)
        self.assertIn("D-119", text)
        self.assertIn("blocked.grouping.status: "
                      "blocked_without_explicit_tau", text)
        self.assertIn("blocked.grouping.tau: unavailable", text)
        self.assertIn("no Person IDs are inferred", text)

    def test_interpretation_reports_no_slow_cases_when_absent(self):
        bundle = make_bundle()
        fast_settings = tuple(
            {**row, "speedup_vs_exact": 2.0}
            for row in bundle.settings)
        fast_seeds = tuple(
            {**row, "speedup_vs_exact": 2.0} for row in bundle.seeds)
        fast = ResultBundle(
            run_id=bundle.run_id, manifest=bundle.manifest,
            exact=bundle.exact, seeds=fast_seeds, settings=fast_settings,
            frontier=bundle.frontier, blocked=bundle.blocked,
            definitions=bundle.definitions, inputs=bundle.inputs)
        text = render_interpretation_markdown(fast)
        self.assertIn("Setting cases with speedup < 1: 0", text)
        self.assertIn("Setting cases with speedup < 1: none observed.", text)
        self.assertIn("Seed cases with speedup < 1: none observed.", text)

    def test_blocked_grouping_report_has_no_component_values(self):
        bundle = make_bundle()
        text = render_blocked_grouping_markdown(bundle)
        self.assertIn("Status: BLOCKED", text)
        self.assertIn("D-119", text)
        self.assertIn("Explicit grouping threshold tau: missing", text)
        self.assertIn("Manifest tau: not_supplied", text)
        self.assertIn(
            "Manifest predicted_group_assessment: "
            "blocked_without_explicit_tau", text)
        self.assertIn("Identity labels: unavailable", text)
        self.assertIn("not zero", text)
        self.assertIn("No Person IDs are inferred", text)
        self.assertIn("Synthetic Union-Find", text)
        self.assertIn("synthetic fixtures only", text)
        self.assertIn("Manifest and run provenance counts", text)
        self.assertIn(f"manifests/{RUN_ID}.json", text)
        self.assertIn("a" * 64, text)
        self.assertIn("input.counts.gallery: 6", text)
        self.assertIn("result.setting_rows: 4", text)
        lines = text.splitlines()
        for field in (
                "component_count", "singleton_count", "largest_component",
                "size_distribution", "pairwise_tp", "pairwise_fp",
                "pairwise_fn", "pairwise_precision", "pairwise_recall",
                "pairwise_f1", "mixed_identity_component_count"):
            line = next(item for item in lines
                        if item.startswith(f"- {field}: "))
            self.assertIn("BLOCKED", line)
            value_text = line.split(": ", 1)[1]
            self.assertFalse(any(char.isdigit() for char in value_text), line)
        for field in ("component_count", "singleton_count", "largest_component",
                      "size_distribution"):
            self.assertNotIn(f"- {field}: 0", text)

    def test_write_reports_deterministic_and_refuses_overwrite(self):
        bundle = make_bundle()
        output1 = self.base / "out1"
        paths = write_reports(bundle, output1)
        self.assertEqual([path.name for path in paths],
                         ["interpretation.md", "blocked_grouping.md"])
        self.assertEqual(paths[0].read_text("ascii"),
                         render_interpretation_markdown(bundle))
        self.assertEqual(paths[1].read_text("ascii"),
                         render_blocked_grouping_markdown(bundle))
        for path in paths:
            data = path.read_bytes()
            self.assertTrue(data.endswith(b"\n"))
            self.assertNotIn(b"\r", data)

        output2 = self.base / "out2"
        paths2 = write_reports(bundle, output2)
        for first, second in zip(paths, paths2):
            self.assertEqual(first.read_bytes(), second.read_bytes())

        before = {path.name: path.read_bytes() for path in paths}
        with self.assertRaises(ReportError):
            write_reports(bundle, output1)
        for path in paths:
            self.assertEqual(path.read_bytes(), before[path.name])

        not_dir = self.base / "file"
        not_dir.write_text("x", encoding="ascii")
        with self.assertRaises(ReportError):
            write_reports(bundle, not_dir)

    def test_cli_default_output_and_overwrite_refusal(self):
        bundle = make_bundle()
        results_root = self.base / "results"
        results_root.mkdir()
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch("evaluation.result_report.build_result_bundle",
                   return_value=bundle):
            with contextlib.redirect_stdout(stdout), \
                    contextlib.redirect_stderr(stderr):
                self.assertEqual(main([str(results_root), RUN_ID]), 0)
        default = results_root / "reports" / RUN_ID
        self.assertTrue((default / "interpretation.md").is_file())
        self.assertTrue((default / "blocked_grouping.md").is_file())
        self.assertIn(RUN_ID, stdout.getvalue())

        snapshot = {
            "interpretation.md": (default / "interpretation.md").read_bytes(),
            "blocked_grouping.md": (default / "blocked_grouping.md").read_bytes()}
        with patch("evaluation.result_report.build_result_bundle",
                   return_value=bundle):
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main([str(results_root), RUN_ID]), 1)
        for name, data in snapshot.items():
            self.assertEqual((default / name).read_bytes(), data)

    def test_invalid_bundle_rejected(self):
        with self.assertRaises(ReportError):
            render_interpretation_markdown(SimpleNamespace(run_id=RUN_ID))
        with self.assertRaises(ReportError):
            write_reports(SimpleNamespace(run_id=RUN_ID), self.base / "out")


if __name__ == "__main__":
    unittest.main()
