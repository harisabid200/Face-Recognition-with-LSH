"""Synthetic checks for deterministic pure-stdlib Stage 8 SVG charts."""

import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from evaluation.result_summary import ResultBundle
from evaluation.svg_charts import (ChartError, write_dataset_charts)

RUN_ID = 'run_<&"charts'
ENV_ID = 'env_<&"fixture'
CHART_NAMES = (
    "validation_recall_vs_query_time.svg",
    "test_recall_vs_query_time.svg",
    "validation_recall_heatmap.svg",
    "test_recall_heatmap.svg",
    "validation_query_time_heatmap.svg",
    "test_query_time_heatmap.svg",
)
KS = (4, 8, 12, 16)
LS = (1, 2, 4, 8, 16)


def _recall(k, l):
    return 0.30 + 0.02 * k + 0.01 * l


def _median_ns(k, l, split):
    return 50000 + 10000 * k + 3000 * l + (0 if split == "validation" else 20000)


def make_bundle():
    exact = []
    seeds = []
    settings = []
    frontier = []
    for split in ("validation", "test"):
        exact_median = 350000 if split == "validation" else 500000
        exact_p95 = 500000 if split == "validation" else 700000
        exact.append({
            "split": split, "query_count": 2, "candidate_count": 6,
            "cosine_comparisons": 6, "median_algorithm_ns": exact_median,
            "p95_algorithm_ns": exact_p95, "peak_query_scratch_bytes": 94,
        })
        for k in KS:
            for l in LS:
                base = _recall(k, l)
                median_ns = _median_ns(k, l, split)
                seed_recalls = []
                for seed in (1, 2, 3):
                    recall = base + 0.01 * (seed - 2)
                    seed_recalls.append(recall)
                    seeds.append({
                        "split": split, "k": k, "l": l, "seed": seed,
                        "query_count": 2,
                        "final_recall_at_5": recall,
                        "median_algorithm_ns": median_ns + 1000 * (seed - 2),
                        "p95_algorithm_ns": median_ns + 20000,
                    })
                settings.append({
                    "split": split, "k": k, "l": l, "seed_count": 3,
                    "final_recall_at_5": sum(seed_recalls) / 3.0,
                    "seed_final_recall_min": min(seed_recalls),
                    "seed_final_recall_max": max(seed_recalls),
                    "median_algorithm_ns": median_ns,
                    "p95_algorithm_ns": median_ns + 20000,
                    "exact_median_algorithm_ns": exact_median,
                })
                if split == "validation":
                    on_frontier = (k, l) in ((4, 16), (16, 4))
                    frontier.append({
                        "k": k, "l": l,
                        "mean_final_recall_at_5": base,
                        "median_algorithm_ns": median_ns,
                        "on_frontier": on_frontier,
                    })
    manifest = {
        "run_id": RUN_ID,
        "environment": {"env_id": ENV_ID},
    }
    return ResultBundle(
        run_id=RUN_ID, manifest=manifest, exact=tuple(exact),
        seeds=tuple(seeds), settings=tuple(settings), frontier=tuple(frontier),
        blocked={}, definitions={}, inputs={})


def make_empty_bundle():
    return ResultBundle(
        run_id=RUN_ID, manifest={"run_id": RUN_ID,
                                 "environment": {"env_id": ENV_ID}},
        exact=(), seeds=(), settings=(), frontier=(), blocked={},
        definitions={}, inputs={})


def all_text(root):
    return " ".join(node.text or "" for node in root.iter())


class SvgChartsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def _write(self, bundle, name="charts"):
        output = self.base / name
        paths = write_dataset_charts(bundle, output)
        return output, paths

    def test_writes_exact_six_deterministic_svg_files(self):
        bundle = make_bundle()
        output, paths = self._write(bundle)
        self.assertEqual(tuple(path.name for path in paths), CHART_NAMES)
        self.assertEqual(len(paths), 6)
        first_bytes = [path.read_bytes() for path in paths]
        for path, data in zip(paths, first_bytes):
            self.assertTrue(path.is_file())
            self.assertTrue(data.startswith(b"<svg "))
            root = ET.fromstring(data)
            self.assertTrue(root.tag.endswith("svg"))
            self.assertNotIn("<script", data.decode("utf-8"))
            self.assertNotIn("url(", data.decode("utf-8"))
            self.assertNotIn("<image", data.decode("utf-8"))
            for node in root.iter():
                tag = node.tag.rsplit("}", 1)[-1]
                self.assertNotIn(tag, ("script", "image", "foreignObject"))
                for attribute in node.attrib:
                    self.assertNotEqual(attribute.rsplit("}", 1)[-1], "href")
        with self.assertRaises(ChartError):
            write_dataset_charts(bundle, output)
        # fresh directory gives identical deterministic bytes
        second_output, second_paths = self._write(bundle, name="charts2")
        self.assertEqual(second_output.name, "charts2")
        self.assertEqual(first_bytes,
                         [path.read_bytes() for path in second_paths])

    def test_recall_vs_query_time_charts_have_labels_axes_and_baseline(self):
        output, _ = self._write(make_bundle())
        validation = ET.fromstring(
            (output / "validation_recall_vs_query_time.svg").read_bytes())
        test = ET.fromstring(
            (output / "test_recall_vs_query_time.svg").read_bytes())
        validation_text = all_text(validation)
        test_text = all_text(test)
        for text, split in ((validation_text, "validation"),
                            (test_text, "test")):
            self.assertIn("C++ query time (ms)", text)
            self.assertIn("Final Neighbour Recall@5", text)
            self.assertIn("Run ID: " + RUN_ID, text)
            self.assertIn("Split: " + split, text)
            self.assertIn("Environment: " + ENV_ID, text)
            self.assertIn("min(5,n)", text)
            self.assertIn("median of three repeats", text)
            self.assertIn("ceil(0.95*q)", text)
            self.assertIn("measured once per split and reused", text)
            self.assertIn("Exact median", text)
            self.assertIn("Exact p95", text)
            self.assertIn("p95 = ", text)
            for k in KS:
                for l in LS:
                    self.assertIn(f"K={k},L={l}", text)
        self.assertIn("Frontier settings", validation_text)
        markers = [node for node in validation.iter()
                   if node.attrib.get("class") == "frontier-marker"]
        self.assertEqual(len(markers), 2)
        self.assertIn("seed-dot", [node.attrib.get("class")
                                   for node in validation.iter()])
        self.assertIn("Assessment-only", test_text)
        self.assertIn("no frontier is selected", test_text)
        self.assertNotIn("Frontier settings", test_text)
        self.assertEqual(
            [node for node in test.iter()
             if node.attrib.get("class") == "frontier-marker"], [])

    def test_heatmaps_cover_all_20_cells_with_scales_and_captions(self):
        output, _ = self._write(make_bundle())
        for split in ("validation", "test"):
            recall = ET.fromstring(
                (output / f"{split}_recall_heatmap.svg").read_bytes())
            time_chart = ET.fromstring(
                (output / f"{split}_query_time_heatmap.svg").read_bytes())
            recall_text = all_text(recall)
            time_text = all_text(time_chart)
            for tree, text, kind in ((recall, recall_text, "recall"),
                                     (time_chart, time_text, "time")):
                cells = [node for node in tree.iter()
                         if node.attrib.get("class") == "heatmap-cell"]
                self.assertEqual(len(cells), 20)
                seen = {}
                for cell in cells:
                    seen[(int(cell.attrib["data-k"]),
                          int(cell.attrib["data-l"]))] = cell
                self.assertEqual(set(seen),
                                 {(k, l) for k in KS for l in LS})
                self.assertIn("Run ID: " + RUN_ID, text)
                self.assertIn("Split: " + split, text)
                self.assertIn("Environment: " + ENV_ID, text)
                self.assertIn("Exact baseline: median =", text)
                self.assertIn("p95 = ", text)
                self.assertIn("min(5,n)", text)
                self.assertIn("ceil(0.95*q)", text)
                for k in KS:
                    for l in LS:
                        self.assertIn(f"K={k},L={l}", text)
                self.assertIn("seed min..max=", text)
            self.assertIn("Recall scale (0.0 to 1.0)", recall_text)
            self.assertIn("recall=", recall_text)
            self.assertIn("three-seed mean", recall_text)
            self.assertIn("Query time scale", time_text)
            self.assertIn("time=", time_text)
            self.assertIn("ms", time_text)
            self.assertIn("median of three seed medians", time_text)
        test_recall = ET.fromstring(
            (output / "test_recall_heatmap.svg").read_bytes())
        self.assertIn("Assessment-only", all_text(test_recall))
        self.assertIn("no frontier is selected", all_text(test_recall))

    def test_zero_data_bundles_render_blocked_panels_only(self):
        output, paths = self._write(make_empty_bundle(), name="blocked")
        self.assertEqual(tuple(path.name for path in paths), CHART_NAMES)
        for path in paths:
            root = ET.fromstring(path.read_bytes())
            text = all_text(root)
            self.assertIn("BLOCKED", text)
            self.assertIn("No points, values, seeds or baseline lines are "
                          "invented.", text)
            self.assertIn(RUN_ID, text)
            self.assertIn(ENV_ID, text)
            self.assertEqual(
                [node for node in root.iter()
                 if node.tag.rsplit("}", 1)[-1] in
                 ("circle", "polygon", "line", "path")], [])
            self.assertEqual(
                [node for node in root.iter()
                 if node.attrib.get("class") == "heatmap-cell"], [])
            self.assertEqual(
                [node for node in root.iter()
                 if node.attrib.get("class") == "setting-point"], [])


if __name__ == "__main__":
    unittest.main()
