"""Synthetic Stage 8 D-122 read-only raw result audit checks."""

import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from evaluation.audit_benchmark import AuditError, audit_run
from evaluation.benchmark_records import read_manifest
from evaluation.benchmark_runner import run_benchmark
from python.celeba_manifest import CelebaManifest, ManifestEntry, make_face_id
from python.embedding_artifacts import publish_artifacts
from python.embedding_batch import BatchAccepted, BatchRejected, EmbeddingBatch
from python.response_protocol import RankedMatch, RawResult


ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "local_assets" / "derived"
RUN_ID = "synthetic_stage8_audit"
NS = "celeba-kaggle-29561-37705-v1"
MODEL = {
    "dlib_version": "20.0.1",
    "landmark_sha256": "a" * 64,
    "recognition_sha256": "b" * 64,
}
ENVIRONMENT = {
    "env_id": "synthetic-audit-fixture",
    "compiler": "test-compiler",
    "target": "test-target",
    "build_flags": "-O2 -DNDEBUG",
    "source_commit": "0" * 40,
    "os": "test-os",
    "cpu": "test-cpu",
    "ram_bytes": 1,
}


def _entry(split, name):
    return ManifestEntry(
        split, make_face_id(NS, name), NS, name,
        "img_align_celeba/img_align_celeba/" + name)


def _fixture_manifest_and_batches():
    gallery = tuple(_entry("gallery", f"00000{index}.jpg")
                    for index in range(1, 7))
    validation = tuple(_entry("validation", f"16277{index}.jpg")
                       for index in range(1, 4))
    test = tuple(_entry("test", f"18263{index}.jpg")
                 for index in range(1, 4))
    manifest = CelebaManifest(
        gallery, validation, test, *(letter * 64 for letter in "cdefa"))
    values = (1.0,) + (0.0,) * 127

    def accepted(item):
        return BatchAccepted(item.face_id, item.source_key, item.image_ref,
                             values)

    def rejected(item):
        return BatchRejected(item.face_id, item.source_key, item.image_ref,
                             "NO_FACE")

    batches = (
        EmbeddingBatch(6, tuple(accepted(item) for item in gallery), ()),
        EmbeddingBatch(3, (accepted(validation[0]), accepted(validation[1])),
                       (rejected(validation[2]),)),
        EmbeddingBatch(3, (accepted(test[0]), accepted(test[1])),
                       (rejected(test[2]),)),
    )
    return manifest, batches


class _SmallFakeClient:
    def __init__(self, *, run_dir, worker_executable, k, l, seed, tau,
                 evaluation_output, factory):
        self.k = k
        self.l = l
        self.seed = seed
        self.evaluation_output = Path(evaluation_output)
        self.factory = factory
        self.ready = False
        self.request_id = 0

    def start(self):
        count = len(self.factory.gallery_ids)
        self.ready = True
        self.evaluation_output.write_bytes((
            "SFRMEASURE,1\n"
            f"INDEX,{self.k},{self.l},{self.seed},{count},1000,"
            f"1,2,3,4,5,6,21,10,7,3,{64 * count}\n"
        ).encode("ascii"))
        return self

    def search(self, *, mode, r, embedding):
        self.request_id += 1
        if mode == "EXACT":
            count = len(self.factory.gallery_ids)
            ids = self.factory.gallery_ids[:min(r, count)]
            raw = RawResult(
                self.request_id, "EXACT", 0, 0, count, count,
                1000 + self.request_id,
                tuple(RankedMatch(face_id, 1.0 - index * 0.1)
                      for index, face_id in enumerate(ids)), ())
        elif mode == "LSH":
            count = 1 + ((self.k + self.l + self.seed) %
                         len(self.factory.gallery_ids))
            ids = self.factory.gallery_ids[:count]
            ranked = ids[:min(r, count)]
            raw = RawResult(
                self.request_id, "LSH", self.k, self.l, count, count,
                500 + self.request_id,
                tuple(RankedMatch(face_id, 1.0 - index * 0.1)
                      for index, face_id in enumerate(ranked)), ())
        else:
            raise AssertionError("unexpected mode")
        with self.evaluation_output.open("ab") as handle:
            handle.write(
                f"QUERY,{self.request_id},{mode},"
                f"{64 + self.request_id}\n".encode("ascii"))
        return raw

    def close(self):
        self.ready = False


class _SmallFakeFactory:
    def __init__(self, gallery_ids):
        self.gallery_ids = tuple(gallery_ids)

    def __call__(self, **kwargs):
        return _SmallFakeClient(factory=self, **kwargs)


class Stage8AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle_name = "synthetic_audit_bundle_" + __import__("uuid").uuid4().hex
        cls.bundle = DERIVED / cls.bundle_name
        manifest, batches = _fixture_manifest_and_batches()
        publish_artifacts(manifest, *batches, MODEL, cls.bundle)
        cls.base_root_obj = tempfile.TemporaryDirectory(
            prefix="sfr_audit_base_")
        cls.base_root = Path(cls.base_root_obj.name)
        gallery_ids = tuple(item.face_id for item in batches[0].accepted)
        cls.factory = _SmallFakeFactory(gallery_ids)
        cls.manifest_path = run_benchmark(
            run_id=RUN_ID, artifact_dir=cls.bundle,
            worker_executable=ROOT / "sfr_worker.exe",
            output_root=cls.base_root, environment=ENVIRONMENT,
            client_factory=cls.factory)
        cls.manifest = read_manifest(cls.manifest_path)
        cls.gallery_ids = gallery_ids

    @classmethod
    def tearDownClass(cls):
        cls.base_root_obj.cleanup()
        if cls.bundle.exists():
            shutil.rmtree(cls.bundle.resolve())

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="sfr_audit_case_")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        shutil.copytree(self.base_root, self.root, dirs_exist_ok=True)

    def manifest_path_in(self, root=None):
        return (root or self.root) / "manifests" / (RUN_ID + ".json")

    def read_manifest_raw(self, root=None):
        return json.loads(self.manifest_path_in(root).read_text("utf-8"))

    def write_manifest_raw(self, manifest, root=None):
        data = (json.dumps(manifest, ensure_ascii=True, sort_keys=True,
                           allow_nan=False, separators=(",", ":")) + "\n")
        self.manifest_path_in(root).write_bytes(data.encode("utf-8"))

    def update_output_hash(self, manifest, key):
        names = {"observations": "observations.csv", "census": "census.csv"}
        path = self.root / "raw" / RUN_ID / names[key]
        manifest["outputs"][key]["sha256"] = hashlib.sha256(
            path.read_bytes()).hexdigest()

    def obs_path(self):
        return self.root / "raw" / RUN_ID / "observations.csv"

    def census_path(self):
        return self.root / "raw" / RUN_ID / "census.csv"

    def csv_lines(self, path):
        return path.read_bytes().splitlines()

    def write_lines(self, path, lines):
        path.write_bytes(b"\n".join(lines) + b"\n")

    def audit(self, **kwargs):
        defaults = {"artifact_dir": self.bundle,
                    "worker_executable": ROOT / "sfr_worker.exe"}
        defaults.update(kwargs)
        return audit_run(self.root, RUN_ID, **defaults)

    def test_valid_fixture_audit_passes_with_and_without_optional_checks(self):
        report = self.audit()
        self.assertEqual(report["run_id"], RUN_ID)
        self.assertEqual(
            report["manifest_sha256"],
            hashlib.sha256(self.manifest_path_in().read_bytes()).hexdigest())
        self.assertEqual(report["failures"], [])
        self.assertTrue(report["artifact_dir_verified"])
        self.assertTrue(report["worker_executable_verified"])
        counts = report["counts"]
        self.assertEqual(counts["steps"], 62)
        self.assertEqual(counts["validation_queries"], 2)
        self.assertEqual(counts["test_queries"], 2)
        self.assertEqual(counts["warmups"], {"validation": 2, "test": 2})
        self.assertEqual(counts["observations"]["exact"], 12)
        self.assertEqual(counts["observations"]["lsh"], 720)
        self.assertEqual(counts["observations"]["total"], 732)
        self.assertEqual(counts["census"]["rows"], 240)
        self.assertEqual(counts["sidecars"]["count"], 62)
        self.assertEqual(counts["requests"], {
            "exact_validation": 8, "exact_test": 8,
            "index_step": 20, "total_expected": 1216})
        self.assertEqual(len(report["steps"]), 62)
        self.assertEqual(report["steps"][0]["name"], "00-exact-validation")
        self.assertTrue(report["steps"][0]["index_measurement_verified"] is False)
        self.assertTrue(report["steps"][2]["index_measurement_verified"] is True)
        self.assertEqual(report["files"]["observations"]["sha256"],
                         self.manifest["outputs"]["observations"]["sha256"])
        self.assertEqual(report["files"]["census"]["sha256"],
                         self.manifest["outputs"]["census"]["sha256"])
        report_without_optional = audit_run(self.root, RUN_ID)
        self.assertEqual(report_without_optional["counts"]["steps"], 62)
        self.assertFalse(report_without_optional["artifact_dir_verified"])
        self.assertFalse(report_without_optional["worker_executable_verified"])

    def test_corrupt_manifest_status_and_run_id_fail(self):
        manifest = self.read_manifest_raw()
        manifest["status"] = "failed"
        self.write_manifest_raw(manifest)
        with self.assertRaisesRegex(AuditError, "status"):
            self.audit()
        manifest = self.read_manifest_raw()
        manifest["run_id"] = "other_run"
        self.write_manifest_raw(manifest)
        with self.assertRaisesRegex(AuditError, "run_id"):
            self.audit()

    def test_output_hash_mismatch_fails(self):
        lines = self.csv_lines(self.obs_path())
        fields = lines[1].decode("ascii").split(",")
        fields[15] = "999999"
        lines[1] = ",".join(fields).encode("ascii")
        self.write_lines(self.obs_path(), lines)
        with self.assertRaisesRegex(AuditError, "observations SHA-256"):
            self.audit()

    def test_missing_and_extra_sidecar_fail(self):
        sidecar = (self.root / "raw" / RUN_ID / "sidecars" /
                   "02-lsh-k004-l01-s1.measure")
        sidecar.unlink()
        with self.assertRaisesRegex(AuditError, "sidecar file set"):
            self.audit()
        shutil.copyfile(
            self.base_root / "raw" / RUN_ID / "sidecars" /
            "02-lsh-k004-l01-s1.measure", sidecar)
        extra = sidecar.parent / "extra.measure"
        extra.write_bytes(b"SFRMEASURE,1\n")
        with self.assertRaisesRegex(AuditError, "sidecar file set"):
            self.audit()

    def test_wrong_observation_query_order_fails(self):
        lines = self.csv_lines(self.obs_path())
        header, rows = lines[0], lines[1:]
        # Exact validation has two queries with three repeats each.
        reordered = ([header] + [rows[3], rows[4], rows[5],
                                 rows[0], rows[1], rows[2]] + rows[6:])
        self.write_lines(self.obs_path(), reordered)
        manifest = self.read_manifest_raw()
        self.update_output_hash(manifest, "observations")
        self.write_manifest_raw(manifest)
        with self.assertRaisesRegex(AuditError, "query order"):
            self.audit()

    def test_census_count_mismatch_fails(self):
        lines = self.csv_lines(self.census_path())
        fields = lines[1].decode("ascii").split(",")
        count = int(fields[8])
        fields[8] = str(count + 1)
        fields[9] = str(count + 1)
        lines[1] = ",".join(fields).encode("ascii")
        self.write_lines(self.census_path(), lines)
        manifest = self.read_manifest_raw()
        self.update_output_hash(manifest, "census")
        self.write_manifest_raw(manifest)
        with self.assertRaisesRegex(AuditError, "candidate count differs"):
            self.audit()

    def test_duplicate_candidate_fails(self):
        lines = self.csv_lines(self.census_path())
        target_index = None
        for index, line in enumerate(lines[1:], 1):
            fields = line.decode("ascii").split(",")
            if int(fields[8]) >= 2:
                target_index = index
                break
        self.assertIsNotNone(target_index)
        fields = lines[target_index].decode("ascii").split(",")
        candidates = fields[12].split(";")
        candidates[1] = candidates[0]
        fields[12] = ";".join(candidates)
        lines[target_index] = ",".join(fields).encode("ascii")
        self.write_lines(self.census_path(), lines)
        manifest = self.read_manifest_raw()
        self.update_output_hash(manifest, "census")
        self.write_manifest_raw(manifest)
        with self.assertRaisesRegex(AuditError, "duplicate candidate"):
            self.audit()

    def test_scratch_mismatch_fails(self):
        lines = self.csv_lines(self.obs_path())
        fields = lines[1].decode("ascii").split(",")
        fields[30] = str(int(fields[30]) + 1)
        lines[1] = ",".join(fields).encode("ascii")
        self.write_lines(self.obs_path(), lines)
        manifest = self.read_manifest_raw()
        self.update_output_hash(manifest, "observations")
        self.write_manifest_raw(manifest)
        with self.assertRaisesRegex(AuditError, "peak_query_scratch_bytes"):
            self.audit()

    def test_repeated_results_mismatch_fails(self):
        lines = self.csv_lines(self.obs_path())
        fields = lines[2].decode("ascii").split(",")
        result_ids = fields[10].split(";")
        result_ids[0] = self.gallery_ids[-1]
        fields[10] = ";".join(result_ids)
        lines[2] = ",".join(fields).encode("ascii")
        self.write_lines(self.obs_path(), lines)
        manifest = self.read_manifest_raw()
        self.update_output_hash(manifest, "observations")
        self.write_manifest_raw(manifest)
        with self.assertRaisesRegex(AuditError, "repeated exact results"):
            self.audit()

    def test_corrupt_manifest_sidecar_hash_and_worker_hash_fail(self):
        manifest = self.read_manifest_raw()
        manifest["steps"][0]["sidecar"]["sha256"] = "0" * 64
        self.write_manifest_raw(manifest)
        with self.assertRaisesRegex(AuditError, "sidecar SHA-256"):
            self.audit()
        manifest = self.read_manifest_raw()
        manifest["steps"][0]["sidecar"]["sha256"] = self.manifest[
            "steps"][0]["sidecar"]["sha256"]
        self.write_manifest_raw(manifest)
        with self.assertRaisesRegex(AuditError, "worker executable SHA-256"):
            self.audit(worker_executable=self.obs_path())


if __name__ == "__main__":
    unittest.main()
