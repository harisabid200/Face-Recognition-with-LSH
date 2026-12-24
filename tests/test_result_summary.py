"""Synthetic Stage 8 result summary checks for D-122 raw runs."""

from dataclasses import replace
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from evaluation.benchmark_plan import load_plan
from unittest import mock

from evaluation import result_summary as summary_module
from evaluation.benchmark_records import (
    CensusObservation, RawObservation, RecordError, encode_census,
    encode_observations, iter_census, read_census, read_manifest,
    read_observations, write_manifest)
from evaluation.neighbour_metrics import compute_neighbour_metrics
from evaluation.result_summary import (SummaryError, build_result_bundle,
                                       main, write_summary_tables)

RUN_ID = "synthetic_result_summary"
ENV_ID = "synthetic-summary-fixture"
GALLERY = tuple(f"{index:064x}" for index in range(1, 7))
QUERY_IDS = {
    "validation": tuple(f"{100 + index:064x}" for index in range(2)),
    "test": tuple(f"{200 + index:064x}" for index in range(2)),
}
EXACT_TOP = {
    "validation": {QUERY_IDS["validation"][0]: GALLERY[0:5],
                   QUERY_IDS["validation"][1]: GALLERY[1:6]},
    "test": {QUERY_IDS["test"][0]: GALLERY[0:5],
             QUERY_IDS["test"][1]: GALLERY[1:6]},
}


def _index_measurement(k, l, seed):
    hyperplane = 10 * k * l
    table = 5 * l
    slot, node, key, bucket = 7, 11, 13, 17
    total = hyperplane + table + slot + node + key + bucket
    gallery_embed = 100
    gallery_meta = 20
    return {
        "build_ns": 1000 + 10 * k + l + seed,
        "hyperplane_bytes": hyperplane,
        "table_object_bytes": table,
        "slot_bytes": slot,
        "node_bytes": node,
        "key_bytes": key,
        "bucket_bytes": bucket,
        "index_total_bytes": total,
        "gallery_record_slot_bytes": gallery_embed + gallery_meta,
        "gallery_embedding_slot_bytes": gallery_embed,
        "gallery_metadata_slot_bytes": gallery_meta,
        "gallery_logical_face_id_chars": 64 * len(GALLERY),
    }


def _manifest(observations_sha, census_sha):
    steps = []
    for order, step in enumerate(load_plan()):
        if hasattr(step, "split"):
            name = f"{order:02d}-exact-{step.split}"
            entry = {
                "order": order, "name": name, "type": "exact",
                "status": "completed", "splits": [step.split], "r": 5,
                "startup": {"k": 4, "l": 1, "seed": 1},
                "warmups": {"validation": 2, "test": 2},
                "timed_repeats": 3, "successful_requests": 8,
                "sidecar": {
                    "path": f"raw/{RUN_ID}/sidecars/{name}.measure",
                    "sha256": "a" * 64,
                },
                "index_measurement_role": "excluded_exact_startup",
            }
        else:
            name = (f"{order:02d}-lsh-k{step.k:03d}-l{step.l:02d}"
                    f"-s{step.seed}")
            entry = {
                "order": order, "name": name, "type": "index",
                "status": "completed", "splits": list(step.splits), "r": 5,
                "startup": {"k": step.k, "l": step.l, "seed": step.seed},
                "warmups": {"validation": 2, "test": 2},
                "timed_repeats": 3, "successful_requests": 20,
                "sidecar": {
                    "path": f"raw/{RUN_ID}/sidecars/{name}.measure",
                    "sha256": "b" * 64,
                },
                "index_measurement_role": "lsh_grid",
                "index_measurement": _index_measurement(
                    step.k, step.l, step.seed),
            }
        steps.append(entry)
    return {
        "format": "SFRBENCHMARK", "version": 1, "run_id": RUN_ID,
        "status": "completed",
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
            "dlib_version": "20.0.1",
            "landmark_sha256": "6" * 64,
            "recognition_sha256": "7" * 64,
            "dimension": 128,
        },
        "benchmark": {
            "k_values": [4, 8, 12, 16],
            "l_values": [1, 2, 4, 8, 16],
            "seeds": [1, 2, 3], "r": 5,
            "splits": ["validation", "test"],
            "distribution": "gaussian_n0_i128",
            "warmup_policy": "synthetic fixture",
            "repeats": 3,
            "timing_boundary": "D-043 synthetic fixture",
            "accounted_storage": "D-044 synthetic fixture",
            "candidate_census": "D-118 synthetic fixture",
            "exact_baseline_startup": {
                "k": 4, "l": 1, "seed": 1, "decision": "D-121",
                "excluded_from_lsh_index_measurements": True,
            },
            "tau": "not_supplied",
            "predicted_group_assessment":
                "blocked_without_explicit_tau",
        },
        "environment": {
            "env_id": ENV_ID, "compiler": "test-compiler",
            "target": "test-target", "build_flags": "-O2 -DNDEBUG",
            "source_commit": "0" * 40, "os": "test-os", "cpu": "test-cpu",
            "ram_bytes": 1,
        },
        "worker": {
            "executable_name": "sfr_worker.exe", "sha256": "c" * 64,
        },
        "steps": steps, "failures": [],
        "outputs": {
            "observations": {
                "path": f"raw/{RUN_ID}/observations.csv",
                "sha256": observations_sha,
            },
            "census": {
                "path": f"raw/{RUN_ID}/census.csv",
                "sha256": census_sha,
            },
        },
    }


def make_fixture(parent, *, test_variant=False, name="results"):
    root = Path(parent) / name
    (root / "manifests").mkdir(parents=True)
    raw_dir = root / "raw" / RUN_ID
    raw_dir.mkdir(parents=True)
    request_id = 0
    observations = []

    def next_id():
        nonlocal request_id
        request_id += 1
        return request_id

    for split in ("validation", "test"):
        for query_index, query_id in enumerate(QUERY_IDS[split]):
            if split == "validation":
                base = 100 + 300 * query_index
            else:
                base = 200 + 400 * query_index
                if test_variant:
                    base += 10000
            for repeat in (1, 2, 3):
                observations.append(RawObservation(
                    RUN_ID, next_id(), query_id, split, "EXACT", 0, 0,
                    "not_applicable", 0, repeat, EXACT_TOP[split][query_id],
                    None, None, None, base + 100 * (repeat - 1),
                    len(GALLERY), len(GALLERY),
                    None, None, None, None, None, None,
                    None, None, None, None, None, None,
                    90 + query_index + repeat, ENV_ID))

    census_rows = []
    index_steps = [(k, l, seed) for k in (4, 8, 12, 16)
                   for l in (1, 2, 4, 8, 16) for seed in (1, 2, 3)]
    for k, l, seed in index_steps:
        index = _index_measurement(k, l, seed)
        for split_index, split in enumerate(("validation", "test")):
            for query_index, query_id in enumerate(QUERY_IDS[split]):
                shift = (k + l + seed) % len(GALLERY)
                if test_variant and split == "test":
                    shift = (shift + 3) % len(GALLERY)
                candidates = tuple(
                    GALLERY[(shift + offset) % len(GALLERY)]
                    for offset in range(len(GALLERY)))
                lsh_top = candidates[:min(5, len(candidates))]
                metrics = compute_neighbour_metrics(
                    exact_top=EXACT_TOP[split][query_id], lsh_top=lsh_top,
                    lsh_candidates=candidates,
                    reported_candidate_count=len(candidates),
                    gallery_face_ids=frozenset(GALLERY))
                base = 50 + 10 * (k + l + seed) + 20 * split_index + 7 * query_index
                if test_variant and split == "test":
                    base += 5000
                for repeat in (1, 2, 3):
                    observations.append(RawObservation(
                        RUN_ID, next_id(), query_id, split, "LSH", k, l,
                        "gaussian_n0_i128", seed, repeat, lsh_top,
                        metrics.candidate_recall_at_5,
                        metrics.final_recall_at_5, metrics.top_1_overlap,
                        base + 10 * (repeat - 1), len(candidates),
                        len(candidates), index["build_ns"],
                        index["index_total_bytes"],
                        index["hyperplane_bytes"],
                        index["table_object_bytes"], index["slot_bytes"],
                        index["node_bytes"], index["key_bytes"],
                        index["bucket_bytes"],
                        index["gallery_record_slot_bytes"],
                        index["gallery_embedding_slot_bytes"],
                        index["gallery_metadata_slot_bytes"],
                        index["gallery_logical_face_id_chars"],
                        64 + query_index + repeat, ENV_ID))
                census_rows.append(CensusObservation(
                    RUN_ID, next_id(), query_id, split, k, l,
                    "gaussian_n0_i128", seed, len(candidates),
                    len(candidates), 700 + query_index,
                    80 + query_index, candidates))

    observations_bytes = encode_observations(tuple(observations))
    census_bytes = encode_census(tuple(census_rows))
    (raw_dir / "observations.csv").write_bytes(observations_bytes)
    (raw_dir / "census.csv").write_bytes(census_bytes)
    manifest = _manifest(
        hashlib.sha256(observations_bytes).hexdigest(),
        hashlib.sha256(census_bytes).hexdigest())
    write_manifest(root / "manifests" / (RUN_ID + ".json"), manifest)
    expected = {
        "exact_validation": {
            "split": "validation", "query_count": 2, "candidate_count": 6,
            "cosine_comparisons": 6, "median_algorithm_ns": 350.0,
            "p95_algorithm_ns": 500, "peak_query_scratch_bytes": 94,
        },
        "exact_test": {
            "split": "test", "query_count": 2, "candidate_count": 6,
            "cosine_comparisons": 6, "median_algorithm_ns": 500.0,
            "p95_algorithm_ns": 700, "peak_query_scratch_bytes": 94,
        },
        "first_seed_validation": {
            "split": "validation", "k": 4, "l": 1, "seed": 1,
            "query_count": 2, "candidate_recall_at_5": 1.0,
            "final_recall_at_5": 0.9, "top1_neighbor_overlap": 0.5,
            "mean_candidate_count": 6.0, "mean_cosine_comparisons": 6.0,
            "median_algorithm_ns": 123.5, "p95_algorithm_ns": 127,
            "exact_median_algorithm_ns": 350.0,
            "speedup_vs_exact": 350.0 / 123.5,
        },
    }
    return root, expected


def rewrite_manifest(path, manifest):
    Path(path).unlink()
    write_manifest(Path(path), manifest)


class ResultSummaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="sfr_summary_")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)

    def test_bundle_tables_and_cli_from_synthetic_fixture(self):
        root, expected = make_fixture(self.base)
        bundle = build_result_bundle(root, RUN_ID)
        self.assertEqual(bundle.run_id, RUN_ID)
        self.assertEqual(len(bundle.exact), 2)
        self.assertEqual(len(bundle.seeds), 120)
        self.assertEqual(len(bundle.settings), 40)
        self.assertEqual(len(bundle.frontier), 20)
        exact_validation = {row["split"]: row for row in bundle.exact}[
            "validation"]
        self.assertEqual(exact_validation, expected["exact_validation"])
        exact_test = {row["split"]: row for row in bundle.exact}["test"]
        self.assertEqual(exact_test, expected["exact_test"])

        first = next(row for row in bundle.seeds
                     if (row["split"], row["k"], row["l"], row["seed"]) ==
                     ("validation", 4, 1, 1))
        for key, value in expected["first_seed_validation"].items():
            if isinstance(value, float):
                self.assertAlmostEqual(first[key], value)
            else:
                self.assertEqual(first[key], value)
        self.assertIsNone(first["top1_person_correct_if_verified"])
        self.assertEqual(first["top1_person_accuracy_status"], "blocked")

        setting = next(row for row in bundle.settings
                       if (row["split"], row["k"], row["l"]) ==
                       ("validation", 4, 1))
        frontier_setting = next(row for row in bundle.frontier
                                if (row["k"], row["l"]) == (4, 1))
        self.assertAlmostEqual(setting["final_recall_at_5"], 2.6 / 3)
        self.assertEqual(setting["seed_final_recall_min"], 0.8)
        self.assertEqual(setting["seed_final_recall_max"], 0.9)
        self.assertEqual(setting["median_algorithm_ns"],
                         frontier_setting["median_algorithm_ns"])
        self.assertAlmostEqual(setting["final_recall_at_5"],
                               frontier_setting["mean_final_recall_at_5"])
        self.assertEqual(frontier_setting["seed_1_final_recall_at_5"], 0.9)
        self.assertEqual(frontier_setting["seed_3_final_recall_at_5"], 0.8)

        blocked = bundle.blocked
        self.assertEqual(blocked["person_accuracy"]["status"], "blocked")
        self.assertIsNone(
            blocked["person_accuracy"]["top1_person_correct_if_verified"])
        grouping = blocked["grouping"]
        self.assertEqual(grouping["status"],
                         "blocked_without_explicit_tau")
        for key in ("tau", "component_count", "singleton_count",
                    "largest_component", "size_distribution", "pairwise_tp",
                    "pairwise_fp", "pairwise_fn", "pairwise_precision",
                    "pairwise_recall", "pairwise_f1",
                    "mixed_identity_component_count"):
            self.assertIsNone(grouping[key], key)

        output = self.base / "out1"
        paths = write_summary_tables(bundle, output)
        self.assertEqual(len(paths), 5)
        self.assertEqual([path.name for path in paths], [
            "settings_by_seed.csv", "settings.csv", "exact_baselines.csv",
            "validation_frontier.csv", "summary.json"])
        expected_lines = {
            "settings_by_seed.csv": 121, "settings.csv": 41,
            "exact_baselines.csv": 3, "validation_frontier.csv": 21,
        }
        for name, line_count in expected_lines.items():
            data = (output / name).read_bytes()
            self.assertTrue(data.endswith(b"\n"))
            self.assertNotIn(b"\r", data)
            data.decode("ascii")
            self.assertEqual(len(data.splitlines()), line_count)
        seed_lines = (output / "settings_by_seed.csv").read_text(
            "ascii").splitlines()
        header = seed_lines[0].split(",")
        person_index = header.index("top1_person_correct_if_verified")
        status_index = header.index("top1_person_accuracy_status")
        for line in seed_lines[1:]:
            fields = line.split(",")
            self.assertEqual(fields[person_index], "")
            self.assertEqual(fields[status_index], "blocked")
        summary = json.loads((output / "summary.json").read_text("ascii"))
        self.assertEqual(summary["run_id"], RUN_ID)
        self.assertEqual(len(summary["seeds"]), 120)
        self.assertEqual(len(summary["frontier"]), 20)
        self.assertIsNone(summary["blocked"]["grouping"]["tau"])
        self.assertEqual(summary["inputs"]["counts"]["index_configurations"], 60)

        output2 = self.base / "out2"
        paths2 = write_summary_tables(bundle, output2)
        for first_path, second_path in zip(paths, paths2):
            self.assertEqual(first_path.read_bytes(), second_path.read_bytes())
        before = {path.name: path.read_bytes() for path in paths}
        with self.assertRaises(SummaryError):
            write_summary_tables(bundle, output)
        for path in paths:
            self.assertEqual(path.read_bytes(), before[path.name])

        output3 = self.base / "out3"
        self.assertEqual(main([str(root), RUN_ID, str(output3)]), 0)
        self.assertTrue((output3 / "summary.json").is_file())

    def test_validation_frontier_ignores_final_test_rows(self):
        base_root, _ = make_fixture(self.base, name="normal")
        variant_root, _ = make_fixture(
            self.base, test_variant=True, name="variant")
        normal = build_result_bundle(base_root, RUN_ID)
        variant = build_result_bundle(variant_root, RUN_ID)
        self.assertEqual(normal.frontier, variant.frontier)
        normal_validation = [row for row in normal.seeds
                             if row["split"] == "validation"]
        variant_validation = [row for row in variant.seeds
                              if row["split"] == "validation"]
        self.assertEqual(normal_validation, variant_validation)
        normal_test = [row for row in normal.seeds if row["split"] == "test"]
        variant_test = [row for row in variant.seeds if row["split"] == "test"]
        self.assertNotEqual(normal_test, variant_test)
        normal_settings_test = [row for row in normal.settings
                                if row["split"] == "test"]
        variant_settings_test = [row for row in variant.settings
                                 if row["split"] == "test"]
        self.assertNotEqual(normal_settings_test, variant_settings_test)

    def test_streaming_census_path_is_used_and_validated_incrementally(self):
        root, _ = make_fixture(self.base)
        original = summary_module.iter_census
        streamed = []

        def tracking(path, **kwargs):
            for row in original(path, **kwargs):
                streamed.append(row.query_id)
                yield row

        with mock.patch.object(summary_module, "iter_census", side_effect=tracking):
            bundle = build_result_bundle(root, RUN_ID)
        self.assertEqual(len(streamed), 60 * (2 + 2))
        self.assertEqual(bundle.inputs["counts"]["census_rows"], len(streamed))

        census_path = root / "raw" / RUN_ID / "census.csv"
        self.assertEqual(sum(1 for _ in iter_census(census_path)), len(streamed))
        with census_path.open("ab") as handle:
            handle.write(b"malformed-tail\n")
        with self.assertRaises(RecordError):
            for _ in iter_census(census_path):
                pass

    def test_iter_census_matches_decode_and_rejects_corrupt_variants(self):
        root, _ = make_fixture(self.base)
        census_path = root / "raw" / RUN_ID / "census.csv"
        data = census_path.read_bytes()
        self.assertEqual(tuple(iter_census(census_path)), read_census(census_path))
        lines = data.split(b"\n")
        header, first = lines[0], lines[1]
        fields = first.split(b",")
        bad_k = list(fields)
        bad_k[4] = b"04"
        bad_count = list(fields)
        bad_count[8] = b"9" * 5000
        variants = (
            data.replace(b"\n", b"\r\n"),
            data[:-1],
            data.replace(header, b"wrong,header"),
            header + b"\n" + first + b"\n" + first + b"\n",
            header + b"\n" + b",".join(bad_k) + b"\n",
            header + b"\n" + b",".join(bad_count) + b"\n",
            header + b"\n" + first.replace(b"gaussian_n0_i128", b"\xff", 1) + b"\n",
        )
        for index, variant in enumerate(variants):
            path = self.base / f"bad_census_{index}.csv"
            path.write_bytes(variant)
            with self.subTest(index=index), self.assertRaises(RecordError):
                for _ in iter_census(path):
                    pass

    def test_corrupt_manifest_and_raw_evidence_rejected(self):
        root, _ = make_fixture(self.base)
        manifest_path = root / "manifests" / (RUN_ID + ".json")
        obs_path = root / "raw" / RUN_ID / "observations.csv"
        census_path = root / "raw" / RUN_ID / "census.csv"

        failed_root = self.base / "failed"
        shutil.copytree(root, failed_root)
        failed_path = failed_root / "manifests" / (RUN_ID + ".json")
        manifest = read_manifest(failed_path)
        manifest["status"] = "failed"
        rewrite_manifest(failed_path, manifest)
        with self.assertRaises(SummaryError):
            build_result_bundle(failed_root, RUN_ID)

        failures_root = self.base / "failures"
        shutil.copytree(root, failures_root)
        failures_path = failures_root / "manifests" / (RUN_ID + ".json")
        manifest = read_manifest(failures_path)
        manifest["failures"] = [{
            "step_order": 0, "step": "00-exact-validation",
            "stage": "synthetic", "error_code": "E", "message": "failed",
        }]
        rewrite_manifest(failures_path, manifest)
        with self.assertRaises(SummaryError):
            build_result_bundle(failures_root, RUN_ID)

        id_root = self.base / "run_id"
        shutil.copytree(root, id_root)
        id_path = id_root / "manifests" / (RUN_ID + ".json")
        manifest = read_manifest(id_path)
        manifest["run_id"] = "different_run"
        rewrite_manifest(id_path, manifest)
        with self.assertRaises(SummaryError):
            build_result_bundle(id_root, RUN_ID)

        hash_root = self.base / "hash"
        shutil.copytree(root, hash_root)
        hash_obs = hash_root / "raw" / RUN_ID / "observations.csv"
        hash_obs.write_bytes(hash_obs.read_bytes() + b"\n")
        with self.assertRaises(SummaryError):
            build_result_bundle(hash_root, RUN_ID)

        metric_root = self.base / "metric"
        shutil.copytree(root, metric_root)
        metric_obs = metric_root / "raw" / RUN_ID / "observations.csv"
        rows = list(read_observations(metric_obs))
        for index, row in enumerate(rows):
            if row.mode == "LSH":
                rows[index] = replace(
                    row, recall_candidate_at_5=0.5, recall_final_at_5=0.5)
                break
        metric_obs.write_bytes(encode_observations(tuple(rows)))
        manifest = read_manifest(
            metric_root / "manifests" / (RUN_ID + ".json"))
        manifest["outputs"]["observations"]["sha256"] = hashlib.sha256(
            metric_obs.read_bytes()).hexdigest()
        rewrite_manifest(metric_root / "manifests" / (RUN_ID + ".json"),
                         manifest)
        with self.assertRaises(SummaryError):
            build_result_bundle(metric_root, RUN_ID)

        missing_root = self.base / "missing"
        shutil.copytree(root, missing_root)
        missing_obs = missing_root / "raw" / RUN_ID / "observations.csv"
        rows = list(read_observations(missing_obs))
        rows = [row for index, row in enumerate(rows)
                if not (row.mode == "EXACT" and index == 0)]
        missing_obs.write_bytes(encode_observations(tuple(rows)))
        manifest = read_manifest(
            missing_root / "manifests" / (RUN_ID + ".json"))
        manifest["outputs"]["observations"]["sha256"] = hashlib.sha256(
            missing_obs.read_bytes()).hexdigest()
        rewrite_manifest(missing_root / "manifests" / (RUN_ID + ".json"),
                         manifest)
        with self.assertRaises(SummaryError):
            build_result_bundle(missing_root, RUN_ID)

        census_root = self.base / "census"
        shutil.copytree(root, census_root)
        census_path_bad = census_root / "raw" / RUN_ID / "census.csv"
        census_rows = list(read_census(census_path_bad))[1:]
        census_path_bad.write_bytes(encode_census(tuple(census_rows)))
        manifest = read_manifest(
            census_root / "manifests" / (RUN_ID + ".json"))
        manifest["outputs"]["census"]["sha256"] = hashlib.sha256(
            census_path_bad.read_bytes()).hexdigest()
        rewrite_manifest(census_root / "manifests" / (RUN_ID + ".json"),
                         manifest)
        with self.assertRaises(SummaryError):
            build_result_bundle(census_root, RUN_ID)

        index_root = self.base / "index"
        shutil.copytree(root, index_root)
        index_path = index_root / "manifests" / (RUN_ID + ".json")
        manifest = read_manifest(index_path)
        manifest["steps"][2]["index_measurement"]["build_ns"] += 1
        rewrite_manifest(index_path, manifest)
        with self.assertRaises(SummaryError):
            build_result_bundle(index_root, RUN_ID)

        path_root = self.base / "path"
        shutil.copytree(root, path_root)
        path_manifest = path_root / "manifests" / (RUN_ID + ".json")
        manifest = read_manifest(path_manifest)
        manifest["outputs"]["observations"]["path"] = "raw/other/obs.csv"
        rewrite_manifest(path_manifest, manifest)
        with self.assertRaises(SummaryError):
            build_result_bundle(path_root, RUN_ID)


if __name__ == "__main__":
    unittest.main()
