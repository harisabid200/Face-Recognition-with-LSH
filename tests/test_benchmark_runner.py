"""Synthetic Stage 8 Task 15 raw-record and runner orchestration checks."""

import hashlib
import shutil
import unittest
import uuid
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from evaluation.benchmark_records import (CensusAppender, CensusObservation,
                                          ObservationAppender,
                                          RawObservation, RecordError,
                                          decode_census, decode_observations,
                                          encode_census, encode_observations,
                                          read_census, read_manifest,
                                          read_observations, write_manifest)
from evaluation.benchmark_runner import (BenchmarkRunFailure,
                                         BenchmarkRunnerError, run_benchmark)
from evaluation.candidate_census import CandidateCensus
from evaluation.neighbour_metrics import compute_neighbour_metrics
from evaluation.timing_aggregation import (QueryTimes, split_speedup,
                                           summarize_times)
from evaluation.validation_frontier import SeedValidation, validation_frontier
from python.embedding_artifacts import publish_artifacts
from python.response_protocol import RankedMatch, RawResult
from tests.test_embedding_artifacts import DERIVED, MODEL, ROOT, fixture
from tests.test_embedding_artifacts import EmbeddingBatch


RUN_ID = "synthetic_stage8_task15"
ENVIRONMENT = {
    "env_id": "synthetic-fixture",
    "compiler": "test-compiler",
    "target": "test-target",
    "build_flags": "-O2 -DNDEBUG",
    "source_commit": "0" * 40,
    "os": "test-os",
    "cpu": "test-cpu",
    "ram_bytes": 1,
}


class FakeClient:
    def __init__(self, *, run_dir, worker_executable, k, l, seed, tau,
                 evaluation_output, factory):
        self.run_dir = run_dir
        self.worker_executable = worker_executable
        self.k = k
        self.l = l
        self.seed = seed
        self.tau = tau
        self.evaluation_output = Path(evaluation_output)
        self.factory = factory
        self.ready = False
        self.request_id = 0

    def _index_row(self):
        gallery_count = len(self.factory.gallery_ids)
        return ("SFRMEASURE,1\n" +
                ",".join(("INDEX", str(self.k), str(self.l), str(self.seed),
                          str(gallery_count), "1000", "1", "2", "3", "4", "5",
                          "6", "21", "10", "7", "3", str(64 * gallery_count))) + "\n")

    def start(self):
        self.factory.started += 1
        if self.factory.fail_start_at == self.factory.started:
            raise RuntimeError("injected startup failure")
        self.ready = True
        self.evaluation_output.write_bytes(self._index_row().encode("ascii"))
        return self

    def search(self, *, mode, r, embedding):
        self.factory.calls += 1
        if self.factory.fail_at == self.factory.calls:
            raise RuntimeError("injected search failure")
        self.request_id += 1
        if mode == "EXACT":
            count = len(self.factory.gallery_ids)
            ids = self.factory.gallery_ids[:min(r, count)]
            raw = RawResult(self.request_id, "EXACT", 0, 0, count, count,
                            1000 + self.request_id,
                            tuple(RankedMatch(face_id, 1.0 - position * 0.1)
                                  for position, face_id in enumerate(ids)), ())
        elif mode == "LSH":
            count = 1 + ((self.k + self.l + self.seed) % len(self.factory.gallery_ids))
            ids = self.factory.gallery_ids[:count]
            ranked = ids[:min(r, count)]
            raw = RawResult(self.request_id, "LSH", self.k, self.l, count, count,
                            500 + self.request_id,
                            tuple(RankedMatch(face_id, 1.0 - position * 0.1)
                                  for position, face_id in enumerate(ranked)), ())
        else:
            raise AssertionError("unexpected mode")
        with self.evaluation_output.open("ab") as handle:
            handle.write(f"QUERY,{self.request_id},{mode},{64 + self.request_id}\n".encode("ascii"))
        return raw

    def close(self):
        self.ready = False
        self.factory.closed += 1
        if self.factory.tamper_close_at == self.factory.closed:
            self.evaluation_output.write_bytes(b"tampered\n")


class FakeFactory:
    def __init__(self, gallery_ids, *, fail_at=None, fail_start_at=None,
                 tamper_close_at=None):
        self.gallery_ids = tuple(gallery_ids)
        self.fail_at = fail_at
        self.fail_start_at = fail_start_at
        self.tamper_close_at = tamper_close_at
        self.calls = 0
        self.started = 0
        self.closed = 0
        self.clients = []

    def __call__(self, **kwargs):
        client = FakeClient(factory=self, **kwargs)
        self.clients.append(client)
        return client


class BenchmarkRecordsTests(unittest.TestCase):
    def observation(self, **changes):
        values = dict(
            run_id=RUN_ID, request_id=1, query_id="a" * 64,
            split="validation", mode="LSH", k=4, l=1,
            distribution="gaussian_n0_i128", seed=1, repeat=1,
            result_face_ids=("b" * 64, "c" * 64), recall_candidate_at_5=0.5,
            recall_final_at_5=0.5, top1_neighbor_overlap=1,
            algorithm_ns=100, candidate_count=2, cosine_comparisons=2,
            index_build_ns=10, accounted_index_bytes=21,
            hyperplane_bytes=1, table_object_bytes=2, slot_bytes=3,
            node_bytes=4, key_bytes=5, bucket_bytes=6,
            gallery_storage_bytes=10, gallery_embedding_slot_bytes=7,
            gallery_metadata_slot_bytes=3,
            gallery_logical_face_id_chars=128, peak_query_scratch_bytes=64,
            env_id="synthetic-fixture",
        )
        values.update(changes)
        return RawObservation(**values)

    def census(self, **changes):
        values = dict(
            run_id=RUN_ID, request_id=2, query_id="a" * 64,
            split="validation", k=4, l=1, distribution="gaussian_n0_i128",
            seed=1, candidate_count=2, cosine_comparisons=2,
            algorithm_ns=100, peak_query_scratch_bytes=64,
            candidate_face_ids=("b" * 64, "c" * 64),
        )
        values.update(changes)
        return CensusObservation(**values)

    def test_eval33_canonical_raw_round_trip_and_unavailable_person_field(self):
        rows = (self.observation(), self.observation(
            mode="EXACT", k=0, l=0, seed=0, distribution="not_applicable",
            recall_candidate_at_5=None, recall_final_at_5=None,
            top1_neighbor_overlap=None, index_build_ns=None,
            accounted_index_bytes=None, hyperplane_bytes=None,
            table_object_bytes=None, slot_bytes=None, node_bytes=None,
            key_bytes=None, bucket_bytes=None, gallery_storage_bytes=None,
            gallery_embedding_slot_bytes=None, gallery_metadata_slot_bytes=None,
            gallery_logical_face_id_chars=None, request_id=3))
        data = encode_observations(rows)
        self.assertTrue(data.endswith(b"\n"))
        self.assertNotIn(b"\r", data)
        self.assertTrue(data.startswith(b"run_id,request_id,query_id,split,mode,"))
        self.assertEqual(read_observations_from_bytes(data), rows)
        census_data = encode_census((self.census(),
                                     self.census(request_id=3, candidate_count=0,
                                                 cosine_comparisons=0,
                                                 candidate_face_ids=(),
                                                 k=4, l=2, seed=1)))
        self.assertEqual(read_census_from_bytes(census_data),
                         (self.census(), self.census(
                             request_id=3, candidate_count=0,
                             cosine_comparisons=0, candidate_face_ids=(),
                             k=4, l=2, seed=1)))
        with self.assertRaises(RecordError):
            encode_observations((rows[0], rows[0]))
        with self.assertRaises(RecordError):
            encode_observations((self.observation(mode="EXACT"),))
        with self.assertRaises(RecordError):
            encode_census((self.census(), self.census()))
        with self.assertRaises(RecordError):
            encode_census((self.census(candidate_face_ids=("b" * 64,)),))

    def test_task16_appenders_match_canonical_encoders(self):
        observation_rows = (
            self.observation(),
            self.observation(request_id=3, query_id="d" * 64, repeat=2),
            self.observation(
                request_id=4, query_id="e" * 64, mode="EXACT", k=0, l=0,
                seed=0, distribution="not_applicable",
                recall_candidate_at_5=None, recall_final_at_5=None,
                top1_neighbor_overlap=None, index_build_ns=None,
                accounted_index_bytes=None, hyperplane_bytes=None,
                table_object_bytes=None, slot_bytes=None, node_bytes=None,
                key_bytes=None, bucket_bytes=None,
                gallery_storage_bytes=None,
                gallery_embedding_slot_bytes=None,
                gallery_metadata_slot_bytes=None,
                gallery_logical_face_id_chars=None),
        )
        census_rows = (
            self.census(),
            self.census(request_id=3, query_id="d" * 64, k=4, l=2, seed=1),
        )
        observations_path = DERIVED / ("synthetic_obs_" + uuid.uuid4().hex + ".csv")
        census_path = DERIVED / ("synthetic_census_" + uuid.uuid4().hex + ".csv")
        self.addCleanup(lambda: observations_path.unlink(missing_ok=True))
        self.addCleanup(lambda: census_path.unlink(missing_ok=True))
        with ObservationAppender(observations_path) as appender:
            for row in observation_rows:
                appender.append(row)
        with CensusAppender(census_path) as appender:
            for row in census_rows:
                appender.append(row)
        self.assertEqual(observations_path.read_bytes(),
                         encode_observations(observation_rows))
        self.assertEqual(census_path.read_bytes(), encode_census(census_rows))
        self.assertEqual(decode_observations(observations_path.read_bytes()),
                         observation_rows)
        self.assertEqual(decode_census(census_path.read_bytes()), census_rows)

    def test_task16_appenders_reject_duplicate_and_invalid_rows(self):
        observations_path = DERIVED / ("synthetic_dup_obs_" + uuid.uuid4().hex + ".csv")
        census_path = DERIVED / ("synthetic_dup_census_" + uuid.uuid4().hex + ".csv")
        self.addCleanup(lambda: observations_path.unlink(missing_ok=True))
        self.addCleanup(lambda: census_path.unlink(missing_ok=True))
        observation = self.observation()
        census = self.census()
        with ObservationAppender(observations_path) as appender:
            appender.append(observation)
            with self.assertRaises(RecordError):
                appender.append(observation)
            with self.assertRaises(RecordError):
                appender.append(self.observation(accounted_index_bytes=22))
            with self.assertRaises(RecordError):
                appender.append(self.observation(mode="EXACT"))
        with CensusAppender(census_path) as appender:
            appender.append(census)
            with self.assertRaises(RecordError):
                appender.append(census)
            with self.assertRaises(RecordError):
                appender.append(self.census(candidate_face_ids=("b" * 64,)))
            with self.assertRaises(RecordError):
                appender.append(self.census(distribution="not_applicable"))
        self.assertEqual(observations_path.read_bytes(),
                         encode_observations((observation,)))
        self.assertEqual(census_path.read_bytes(), encode_census((census,)))

    def manifest_fixture(self):
        return {
            "format": "SFRBENCHMARK", "version": 1, "run_id": RUN_ID,
            "status": "completed",
            "dataset": {
                "source": "kaggle:jessicali9530/celeba-dataset",
                "resource_version": "29561/37705",
                "slice_sha256": {key: "f" * 64 for key in (
                    "source_csv_sha256", "gallery_sha256", "validation_sha256",
                    "test_sha256", "combined_sha256")},
                "counts": {split: {"selected": 1, "accepted": 1, "rejected": 0}
                           for split in ("gallery", "validation", "test")},
                "identity_labels": "unavailable"},
            "model": {"dlib_version": "20.0.1", "landmark_sha256": "a" * 64,
                      "recognition_sha256": "b" * 64, "dimension": 128},
            "benchmark": {
                "k_values": [4], "l_values": [1], "seeds": [1], "r": 5,
                "splits": ["validation", "test"],
                "distribution": "gaussian_n0_i128", "warmup_policy": "x",
                "repeats": 3, "timing_boundary": "x", "accounted_storage": "x",
                "candidate_census": "x", "tau": "not_supplied",
                "predicted_group_assessment": "blocked_without_explicit_tau",
                "exact_baseline_startup": {
                    "k": 4, "l": 1, "seed": 1, "decision": "D-121",
                    "excluded_from_lsh_index_measurements": True},
            },
            "environment": dict(ENVIRONMENT),
            "worker": {"executable_name": "sfr_worker.exe", "sha256": "c" * 64},
            "steps": [], "failures": [],
            "outputs": {
                "observations": {"path": "raw/x/observations.csv", "sha256": "d" * 64},
                "census": {"path": "raw/x/census.csv", "sha256": "e" * 64},
            },
        }

    def test_eval33_manifest_helper_is_strict_and_refuses_overwrite(self):
        target = DERIVED / ("synthetic_manifest_" + uuid.uuid4().hex + ".json")
        self.addCleanup(lambda: target.unlink(missing_ok=True))
        manifest = self.manifest_fixture()
        write_manifest(target, manifest)
        self.assertEqual(read_manifest(target), manifest)
        with self.assertRaises(RecordError):
            write_manifest(target, manifest)
        duplicate = (b'{"format":"SFRBENCHMARK","version":1,"run_id":"x",'
                     b'"status":"completed","status":"failed"}\n')
        target.write_bytes(duplicate)
        with self.assertRaises(RecordError):
            read_manifest(target)
        valid_bytes = (b'{"format":"SFRBENCHMARK","version":1,"run_id":"x",'
                       b'"status":"completed"}\r\n')
        target.write_bytes(valid_bytes)
        with self.assertRaises(RecordError):
            read_manifest(target)
        target.write_bytes(b'{"format":"SFRBENCHMARK","version":1,"run_id":"x",'
                           b'"status":"completed","bad":NaN}\n')
        with self.assertRaises(RecordError):
            read_manifest(target)
        target.write_bytes(b'{"format":"SFRBENCHMARK","version":1e400,"run_id":"x",'
                           b'"status":"completed"}\n')
        with self.assertRaises(RecordError):
            read_manifest(target)

    def test_eval33_decode_rejects_noncanonical_and_contradictory_rows(self):
        good = encode_observations((self.observation(),))
        for bad in (
            good.replace(b"\n", b"\r\n"),
            good[:-1],
            good.replace(b"0.5", b"0.50000000000000000", 1),
            good.replace(b",10,21,1,2,3,4,5,6,10,7,3,128,64,",
                         b",10,22,1,2,3,4,5,6,10,7,3,128,64,", 1),
            good.replace(b"synthetic-fixture", b"synthetic-fixtur\xc3\xa9", 1),
        ):
            with self.subTest(bad=bad[:30]), self.assertRaises(RecordError):
                decode_observations(bad)
        with self.assertRaises(RecordError):
            encode_observations((self.observation(accounted_index_bytes=22),))
        with self.assertRaises(RecordError):
            encode_observations((self.observation(recall_final_at_5=0.75),))
        with self.assertRaises(RecordError):
            encode_observations((self.observation(candidate_count=0,
                                                  cosine_comparisons=0,
                                                  result_face_ids=(),
                                                  recall_candidate_at_5=0.0,
                                                  recall_final_at_5=0.0,
                                                  top1_neighbor_overlap=1),))
        fields = [line.split(",") for line in good.decode("ascii").splitlines()]
        fields[1][14] = "1"
        with self.assertRaises(RecordError):
            decode_observations(("\n".join(",".join(row) for row in fields) + "\n").encode("ascii"))


def read_observations_from_bytes(data):
    from evaluation.benchmark_records import decode_observations
    return decode_observations(data)


def read_census_from_bytes(data):
    from evaluation.benchmark_records import decode_census
    return decode_census(data)


class BenchmarkRunnerTests(unittest.TestCase):
    def setUp(self):
        self.manifest, batches = fixture()
        unit = (1.0,) + (0.0,) * 127
        safe = []
        for batch in batches:
            safe.append(EmbeddingBatch(batch.selected_count,
                                       tuple(replace(item, values=unit) for item in batch.accepted),
                                       batch.rejected))
        self.bundle = DERIVED / ("synthetic_bench_bundle_" + uuid.uuid4().hex)
        publish_artifacts(self.manifest, *safe, MODEL, self.bundle)
        self.output_root = DERIVED / ("synthetic_bench_out_" + uuid.uuid4().hex)
        self.addCleanup(self.cleanup)

    def cleanup(self):
        for path in (self.bundle, self.output_root):
            if path.exists():
                shutil.rmtree(path.resolve())

    def run_synthetic(self, factory=None):
        gallery_ids = (self.manifest.gallery[0].face_id,
                       self.manifest.gallery[2].face_id)
        return run_benchmark(
            run_id=RUN_ID, artifact_dir=self.bundle,
            worker_executable=ROOT / "sfr_worker.exe",
            output_root=self.output_root, environment=ENVIRONMENT,
            client_factory=factory or FakeFactory(gallery_ids),
        )

    def test_eval34_full_plan_order_raw_records_and_sidecars(self):
        gallery_ids = (self.manifest.gallery[0].face_id,
                       self.manifest.gallery[2].face_id)
        factory = FakeFactory(gallery_ids)
        manifest_path = self.run_synthetic(factory)
        manifest = read_manifest(manifest_path)
        self.assertEqual(manifest["status"], "completed")
        self.assertEqual(manifest["dataset"]["identity_labels"], "unavailable")
        self.assertEqual(manifest["benchmark"]["exact_baseline_startup"]["k"], 4)
        self.assertEqual(len(manifest["steps"]), 62)
        self.assertEqual(len(factory.clients), 62)
        self.assertEqual(factory.started, 62)
        self.assertEqual(factory.calls, 8 + 60 * 10)
        self.assertEqual([step["name"] for step in manifest["steps"][:3]],
                         ["00-exact-validation", "01-exact-test",
                          "02-lsh-k004-l01-s1"])
        self.assertEqual(manifest["steps"][-1]["startup"],
                         {"k": 16, "l": 16, "seed": 3})
        self.assertEqual(manifest["steps"][0]["index_measurement_role"],
                         "excluded_exact_startup")
        self.assertEqual(manifest["steps"][2]["index_measurement_role"], "lsh_grid")
        self.assertEqual(manifest["steps"][2]["warmups"],
                         {"validation": 1, "test": 1})
        self.assertEqual(manifest["failures"], [])
        for order, step in enumerate(manifest["steps"]):
            sidecar = self.output_root / step["sidecar"]["path"]
            self.assertTrue(sidecar.is_file())
        observations_path = self.output_root / "raw" / RUN_ID / "observations.csv"
        census_path = self.output_root / "raw" / RUN_ID / "census.csv"
        observations = read_observations(observations_path)
        census = read_census(census_path)
        self.assertEqual(len(observations), 6 + 60 * 6)
        self.assertEqual(len(census), 60 * 2)
        self.assertEqual(manifest["outputs"]["observations"]["sha256"],
                         __import__("hashlib").sha256(observations_path.read_bytes()).hexdigest())
        exact_rows = [row for row in observations if row.mode == "EXACT"]
        lsh_rows = [row for row in observations if row.mode == "LSH"]
        self.assertEqual(len(exact_rows), 6)
        self.assertTrue(all(line.split(b",")[14] == b""
                            for line in observations_path.read_bytes().splitlines()[1:]))
        self.assertTrue(all(row.index_build_ns is None for row in exact_rows))
        self.assertTrue(all(row.accounted_index_bytes is None for row in exact_rows))
        self.assertTrue(all(row.index_build_ns is not None for row in lsh_rows))
        self.assertTrue(all(row.candidate_count in (1, 2) for row in lsh_rows))
        self.assertTrue(all(len(row.result_face_ids) == min(5, row.candidate_count)
                            for row in observations))
        self.assertTrue(all(len(row.candidate_face_ids) == row.candidate_count
                            for row in census))

    def test_task16_full_run_streaming_matches_canonical_encoding_and_hashes(self):
        gallery_ids = (self.manifest.gallery[0].face_id,
                       self.manifest.gallery[2].face_id)
        manifest_path = self.run_synthetic(FakeFactory(gallery_ids))
        manifest = read_manifest(manifest_path)
        observations_path = self.output_root / "raw" / RUN_ID / "observations.csv"
        census_path = self.output_root / "raw" / RUN_ID / "census.csv"
        observations = read_observations(observations_path)
        census = read_census(census_path)
        self.assertEqual(len(manifest["steps"]), 62)
        self.assertEqual(len(observations), 6 + 60 * 6)
        self.assertEqual(len(census), 60 * 2)
        self.assertEqual(observations_path.read_bytes(),
                         encode_observations(observations))
        self.assertEqual(census_path.read_bytes(), encode_census(census))
        self.assertEqual(manifest["outputs"]["observations"]["sha256"],
                         hashlib.sha256(observations_path.read_bytes()).hexdigest())
        self.assertEqual(manifest["outputs"]["census"]["sha256"],
                         hashlib.sha256(census_path.read_bytes()).hexdigest())
        self.assertEqual([step["status"] for step in manifest["steps"]],
                         ["completed"] * 62)

    def test_task16_failed_step_truncates_partial_rows_and_keeps_prior_steps(self):
        gallery_ids = (self.manifest.gallery[0].face_id,
                       self.manifest.gallery[2].face_id)
        original = ObservationAppender.append
        calls = {"count": 0}

        def failing_append(appender, row):
            calls["count"] += 1
            if calls["count"] == 8:
                raise RuntimeError("injected row append failure")
            return original(appender, row)

        with patch.object(ObservationAppender, "append", failing_append):
            with self.assertRaises(BenchmarkRunFailure) as caught:
                self.run_synthetic(FakeFactory(gallery_ids))
        manifest = read_manifest(caught.exception.manifest_path)
        self.assertEqual(manifest["status"], "failed")
        self.assertEqual(caught.exception.step_order, 2)
        self.assertEqual(manifest["failures"][0]["stage"], "write")
        self.assertEqual(manifest["failures"][0]["error_code"], "RuntimeError")
        self.assertEqual([step["status"] for step in manifest["steps"]],
                         ["completed", "completed", "failed"])
        failed = manifest["steps"][-1]
        self.assertEqual(failed["warmups"], {"validation": 1, "test": 1})
        self.assertEqual(failed["successful_requests"], 10)
        observations_path = self.output_root / manifest["outputs"]["observations"]["path"]
        census_path = self.output_root / manifest["outputs"]["census"]["path"]
        observations = read_observations(observations_path)
        self.assertEqual(len(observations), 6)
        self.assertTrue(all(row.mode == "EXACT" for row in observations))
        self.assertEqual(read_census(census_path), ())
        self.assertEqual(observations_path.read_bytes(),
                         encode_observations(observations))
        self.assertEqual(census_path.read_bytes(), encode_census(()))
        self.assertEqual(manifest["outputs"]["observations"]["sha256"],
                         hashlib.sha256(observations_path.read_bytes()).hexdigest())
        self.assertEqual(manifest["outputs"]["census"]["sha256"],
                         hashlib.sha256(census_path.read_bytes()).hexdigest())

    def test_eval36_raw_records_recompute_metrics_timing_and_frontier(self):
        manifest_path = self.run_synthetic()
        manifest = read_manifest(manifest_path)
        observations_path = self.output_root / manifest["outputs"]["observations"]["path"]
        census_path = self.output_root / manifest["outputs"]["census"]["path"]
        observations = read_observations(observations_path)
        census = read_census(census_path)
        validation_rows = [row for row in observations if row.split == "validation"]
        query_id = validation_rows[0].query_id
        exact_rows = [row for row in validation_rows
                      if row.mode == "EXACT" and row.query_id == query_id]
        exact_top = exact_rows[0].result_face_ids
        lsh_rows = [row for row in validation_rows
                    if row.mode == "LSH" and row.query_id == query_id]
        self.assertEqual(len(exact_rows), 3)
        for row in exact_rows:
            self.assertEqual(row.result_face_ids, exact_top)
        gallery = frozenset((self.manifest.gallery[0].face_id,
                             self.manifest.gallery[2].face_id))
        by_key = {}
        for row in lsh_rows:
            by_key.setdefault((row.k, row.l, row.seed), []).append(row)
        for key, rows in by_key.items():
            self.assertEqual(len(rows), 3)
            census_row = next(row for row in census
                              if row.query_id == query_id and row.k == key[0]
                              and row.l == key[1] and row.seed == key[2])
            metrics = compute_neighbour_metrics(
                exact_top=exact_top,
                lsh_top=rows[0].result_face_ids,
                lsh_candidates=census_row.candidate_face_ids,
                reported_candidate_count=rows[0].candidate_count,
                gallery_face_ids=gallery)
            self.assertEqual(rows[0].recall_candidate_at_5,
                             metrics.candidate_recall_at_5)
            self.assertEqual(rows[0].recall_final_at_5, metrics.final_recall_at_5)
            self.assertEqual(rows[0].top1_neighbor_overlap, metrics.top_1_overlap)
            exact_summary = summarize_times((
                QueryTimes(query_id, tuple(row.algorithm_ns for row in exact_rows)),
            ))
            lsh_summary = summarize_times((
                QueryTimes(query_id, tuple(row.algorithm_ns for row in rows)),
            ))
            self.assertEqual(exact_summary.p95_ns,
                             sorted(row.algorithm_ns for row in exact_rows)[1])
            self.assertEqual(lsh_summary.p95_ns,
                             sorted(row.algorithm_ns for row in rows)[1])
            self.assertEqual(split_speedup(exact_summary, lsh_summary),
                             exact_summary.median_ns / lsh_summary.median_ns)
        frontier_rows = []
        for k in (4, 8, 12, 16):
            for l in (1, 2, 4, 8, 16):
                for seed in (1, 2, 3):
                    rows = [row for row in validation_rows
                            if row.mode == "LSH" and (row.k, row.l, row.seed) == (k, l, seed)]
                    self.assertEqual(len(rows), 3)
                    summary = summarize_times((
                        QueryTimes(query_id, tuple(row.algorithm_ns for row in rows)),
                    ))
                    frontier_rows.append(SeedValidation(
                        split="validation", k=k, l=l, seed=seed,
                        mean_final_recall_at_5=rows[0].recall_final_at_5,
                        median_algorithm_ns=summary.median_ns))
        frontier = validation_frontier(tuple(frontier_rows))
        self.assertEqual(len(frontier), 20)

    def test_eval35_search_failure_aborts_without_retry_and_preserves_evidence(self):
        gallery_ids = (self.manifest.gallery[0].face_id,
                       self.manifest.gallery[2].face_id)
        factory = FakeFactory(gallery_ids, fail_at=9)
        with self.assertRaises(BenchmarkRunFailure) as caught:
            self.run_synthetic(factory)
        failure = caught.exception
        self.assertEqual(failure.step_order, 2)
        self.assertEqual(factory.calls, 9)
        self.assertEqual(factory.started, 3)
        manifest = read_manifest(failure.manifest_path)
        self.assertEqual(manifest["status"], "failed")
        self.assertEqual(len(manifest["failures"]), 1)
        self.assertEqual(manifest["failures"][0]["stage"], "search")
        self.assertEqual(manifest["failures"][0]["error_code"], "RuntimeError")
        self.assertEqual(manifest["steps"][-1]["status"], "failed")
        observations = read_observations(
            self.output_root / manifest["outputs"]["observations"]["path"])
        self.assertEqual(len(observations), 6)
        self.assertEqual(read_census(
            self.output_root / manifest["outputs"]["census"]["path"]), ())
        self.assertTrue((self.output_root / manifest["steps"][2]["sidecar"]["path"]).exists())

    def test_eval35_partial_failure_startup_and_preflight_conflicts_fail(self):
        gallery_ids = (self.manifest.gallery[0].face_id,
                       self.manifest.gallery[2].face_id)
        factory = FakeFactory(gallery_ids, fail_at=12)
        with self.assertRaises(BenchmarkRunFailure) as caught:
            self.run_synthetic(factory)
        manifest = read_manifest(caught.exception.manifest_path)
        self.assertEqual(manifest["status"], "failed")
        self.assertEqual(manifest["failures"][0]["stage"], "search")
        failed = manifest["steps"][-1]
        self.assertEqual(failed["status"], "failed")
        self.assertEqual(failed["warmups"], {"validation": 1})
        self.assertGreater(failed["successful_requests"], 0)
        self.assertIsNotNone(failed["sidecar"]["sha256"])
        self.assertEqual(factory.calls, 12)

        startup_factory = FakeFactory(gallery_ids, fail_start_at=1)
        startup_root = DERIVED / ("synthetic_startup_" + uuid.uuid4().hex)
        self.addCleanup(lambda: shutil.rmtree(startup_root, ignore_errors=True))
        with self.assertRaises(BenchmarkRunFailure) as caught:
            run_benchmark(
                run_id=RUN_ID, artifact_dir=self.bundle,
                worker_executable=ROOT / "sfr_worker.exe",
                output_root=startup_root, environment=ENVIRONMENT,
                client_factory=startup_factory,
            )
        manifest = read_manifest(caught.exception.manifest_path)
        self.assertEqual(manifest["failures"][0]["stage"], "startup")
        self.assertEqual(len(read_observations(
            startup_root / manifest["outputs"]["observations"]["path"])), 0)

        existing_root = DERIVED / ("synthetic_conflict_" + uuid.uuid4().hex)
        self.addCleanup(lambda: shutil.rmtree(existing_root, ignore_errors=True))
        existing_root.mkdir()
        (existing_root / "manifests").mkdir()
        (existing_root / "manifests" / (RUN_ID + ".json")).write_text("{}", encoding="utf-8")
        with self.assertRaises(BenchmarkRunnerError):
            run_benchmark(
                run_id=RUN_ID, artifact_dir=self.bundle,
                worker_executable=ROOT / "sfr_worker.exe",
                output_root=existing_root, environment=ENVIRONMENT,
                client_factory=FakeFactory(gallery_ids),
            )
        raw_conflict = DERIVED / ("synthetic_raw_conflict_" + uuid.uuid4().hex)
        self.addCleanup(lambda: shutil.rmtree(raw_conflict, ignore_errors=True))
        (raw_conflict / "raw" / RUN_ID).mkdir(parents=True)
        with self.assertRaises(BenchmarkRunnerError):
            run_benchmark(
                run_id=RUN_ID, artifact_dir=self.bundle,
                worker_executable=ROOT / "sfr_worker.exe",
                output_root=raw_conflict, environment=ENVIRONMENT,
                client_factory=FakeFactory(gallery_ids),
            )
        for bad_run_id in ("CON", "nul", "LPT1"):
            with self.assertRaises(BenchmarkRunnerError):
                run_benchmark(
                    run_id=bad_run_id, artifact_dir=self.bundle,
                    worker_executable=ROOT / "sfr_worker.exe",
                    output_root=startup_root, environment=ENVIRONMENT,
                    client_factory=FakeFactory(gallery_ids),
                )
        bad_environment = dict(ENVIRONMENT, env_id="bad env")
        with self.assertRaises(BenchmarkRunnerError):
            run_benchmark(
                run_id=RUN_ID, artifact_dir=self.bundle,
                worker_executable=ROOT / "sfr_worker.exe",
                output_root=startup_root, environment=bad_environment,
                client_factory=FakeFactory(gallery_ids),
            )

    def test_eval35_sidecar_tamper_fails_measurement(self):
        gallery_ids = (self.manifest.gallery[0].face_id,
                       self.manifest.gallery[2].face_id)
        factory = FakeFactory(gallery_ids, tamper_close_at=3)
        with self.assertRaises(BenchmarkRunFailure) as caught:
            self.run_synthetic(factory)
        manifest = read_manifest(caught.exception.manifest_path)
        self.assertEqual(manifest["status"], "failed")
        self.assertEqual(manifest["failures"][0]["stage"], "measurement")
        self.assertEqual(manifest["failures"][0]["error_code"], "MeasurementError")


if __name__ == "__main__":
    unittest.main()
