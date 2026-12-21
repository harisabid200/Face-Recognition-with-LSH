"""Synthetic D-082 local bundle publication and strict readback checks."""

import hashlib
import json
import math
import shutil
import subprocess
import sys
import unittest
import uuid
from pathlib import Path
from unittest import mock

from python.celeba_manifest import CelebaManifest, ManifestEntry, make_face_id
from python.embedding_artifacts import ArtifactError, publish_artifacts, read_artifacts
from python.embedding_batch import BatchAccepted, BatchRejected, EmbeddingBatch
from python.gallery_export import AcceptedEmbedding, RejectedImage, encode_gallery_csv


ROOT = Path(__file__).resolve().parents[1]
DERIVED = ROOT / "local_assets" / "derived"
NS = "celeba-kaggle-29561-37705-v1"
MODEL = {"dlib_version": "20.0.1", "landmark_sha256": "a" * 64,
         "recognition_sha256": "b" * 64}


def entry(split, name):
    return ManifestEntry(split, make_face_id(NS, name), NS, name,
                         "img_align_celeba/img_align_celeba/" + name)


def fixture():
    gallery = tuple(entry("gallery", name) for name in ("000001.jpg", "000002.jpg", "000003.jpg"))
    validation = tuple(entry("validation", name) for name in ("162771.jpg", "162772.jpg"))
    test = (entry("test", "182638.jpg"),)
    manifest = CelebaManifest(gallery, validation, test, *(letter * 64 for letter in "cdefa"))
    first = [0.0] * 128
    first[0], first[1], first[2], first[3] = sys.float_info.max, math.ulp(0.0), -0.0, math.pi
    third = [1.0] * 128
    third[0] = -1e-300

    def accepted(item, values):
        return BatchAccepted(item.face_id, item.source_key, item.image_ref, tuple(values))

    def rejected(item, reason):
        return BatchRejected(item.face_id, item.source_key, item.image_ref, reason)

    batches = (
        EmbeddingBatch(3, (accepted(gallery[0], first), accepted(gallery[2], third)),
                       (rejected(gallery[1], "NO_FACE"),)),
        EmbeddingBatch(2, (accepted(validation[0], first),),
                       (rejected(validation[1], "MULTIPLE_FACES"),)),
        EmbeddingBatch(1, (accepted(test[0], third),), ()),
    )
    return manifest, batches


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        self.manifest, self.batches = fixture()
        self.name = "synthetic_" + uuid.uuid4().hex
        self.target = DERIVED / self.name
        self.addCleanup(self.cleanup_artifacts)

    def cleanup_artifacts(self):
        if not DERIVED.exists():
            return
        root = DERIVED.resolve()
        for path in (self.target, *DERIVED.glob("." + self.name + ".*.staging")):
            if path.exists():
                resolved = path.resolve()
                if resolved.parent != root:
                    raise RuntimeError("refusing unsafe test cleanup")
                shutil.rmtree(resolved)

    def publish(self, batches=None):
        gallery, validation, test = batches or self.batches
        return publish_artifacts(self.manifest, gallery, validation, test, MODEL, self.target)

    def test_published_bundle_round_trips_and_gallery_importer_accepts_it(self):
        self.publish()
        audit, parsed = read_artifacts(self.target, self.manifest)
        expected = encode_gallery_csv(
            self.manifest,
            tuple(AcceptedEmbedding(item.face_id, item.values) for item in self.batches[0].accepted),
            tuple(RejectedImage(item.face_id, item.reason) for item in self.batches[0].rejected),
        ).csv_bytes
        self.assertEqual((self.target / "gallery.csv").read_bytes(), expected)
        self.assertEqual(parsed["validation"][0], (self.manifest.validation[0].face_id,))
        self.assertEqual(parsed["validation"][1][0], self.batches[1].accepted[0].values)
        self.assertLess(math.copysign(1.0, parsed["validation"][1][0][2]), 0)
        self.assertEqual((audit["splits"]["gallery"]["selected"], audit["splits"]["gallery"]["rejected"]), (3, 1))
        self.assertNotIn("person_id", (self.target / "audit.json").read_text().lower())
        self.assertNotIn("C:\\", (self.target / "audit.json").read_text())
        executable = ROOT / "tests" / "bin" / "test_gallery_export_roundtrip.exe"
        self.assertTrue(executable.is_file(), "build with mingw32-make build-gallery-export-roundtrip")
        result = subprocess.run([str(executable)], input=expected, capture_output=True, timeout=10, check=False)
        self.assertEqual(result.returncode, 0, result.stderr.decode("ascii", errors="replace"))

    def test_zero_accepted_query_has_counted_empty_file(self):
        _, rejected = self.batches[1].accepted, self.batches[1].rejected
        all_rejected = EmbeddingBatch(2, (), (
            BatchRejected(self.manifest.validation[0].face_id, self.manifest.validation[0].source_key,
                          self.manifest.validation[0].image_ref, "NO_FACE"), rejected[0]))
        self.publish((self.batches[0], all_rejected, self.batches[2]))
        self.assertEqual((self.target / "validation_queries.csv").read_bytes(),
                         b"SFRQUERY,1,128,validation,0\n")
        self.assertEqual(read_artifacts(self.target, self.manifest)[1]["validation"], ((), ()))

    def test_tampered_csv_and_audit_order_are_rejected(self):
        self.publish()
        path = self.target / "validation_queries.csv"
        original = path.read_bytes()
        path.write_bytes(original.replace(b"SFRQUERY", b"SFRQUERX", 1))
        with self.assertRaises(ArtifactError):
            read_artifacts(self.target, self.manifest)
        path.write_bytes(original)
        audit_path = self.target / "audit.json"
        audit = json.loads(audit_path.read_text(encoding="utf-8"))
        audit["splits"]["gallery"]["entries"].reverse()
        audit_path.write_text(json.dumps(audit), encoding="utf-8")
        with self.assertRaises(ArtifactError):
            read_artifacts(self.target, self.manifest)

    def test_nonfinite_query_is_rejected_even_with_updated_digest(self):
        self.publish()
        path = self.target / "validation_queries.csv"
        lines = path.read_bytes().splitlines()
        fields = lines[1].decode("ascii").split(",")
        fields[1] = "nan"
        changed = lines[0] + b"\n" + ",".join(fields).encode("ascii") + b"\n"
        path.write_bytes(changed)
        audit_path = self.target / "audit.json"
        audit = json.loads(audit_path.read_text(encoding="utf-8"))
        audit["files"]["validation_queries.csv"] = hashlib.sha256(changed).hexdigest()
        audit_path.write_text(json.dumps(audit), encoding="utf-8")
        with self.assertRaises(ArtifactError):
            read_artifacts(self.target, self.manifest)

    def test_blank_csv_header_is_typed_error_even_with_updated_digest(self):
        self.publish()
        path = self.target / "validation_queries.csv"
        path.write_bytes(b"\n")
        audit_path = self.target / "audit.json"
        audit = json.loads(audit_path.read_text(encoding="utf-8"))
        audit["files"]["validation_queries.csv"] = hashlib.sha256(b"\n").hexdigest()
        audit_path.write_text(json.dumps(audit), encoding="utf-8")
        with self.assertRaisesRegex(ArtifactError, "CSV header is empty"):
            read_artifacts(self.target, self.manifest)

    def test_failed_write_does_not_publish_final_bundle(self):
        original = Path.write_bytes

        def fail_audit(path, data):
            if path.name == "audit.json":
                raise OSError("synthetic write failure")
            return original(path, data)

        with mock.patch.object(Path, "write_bytes", fail_audit):
            with self.assertRaises(OSError):
                self.publish()
        self.assertFalse(self.target.exists())

    def test_existing_run_is_never_overwritten(self):
        self.publish()
        before = (self.target / "audit.json").read_bytes()
        with self.assertRaises(ArtifactError):
            self.publish()
        self.assertEqual((self.target / "audit.json").read_bytes(), before)

    def test_invalid_batch_metadata_fails_before_staging(self):
        gallery = self.batches[0]
        wrong = BatchAccepted(gallery.accepted[0].face_id, "wrong.jpg",
                              gallery.accepted[0].image_ref, gallery.accepted[0].values)
        bad = EmbeddingBatch(3, (wrong, gallery.accepted[1]), gallery.rejected)
        with self.assertRaises(ArtifactError):
            self.publish((bad, self.batches[1], self.batches[2]))
        self.assertFalse(self.target.exists())
        self.assertEqual(list(DERIVED.glob("." + self.name + ".*.staging")), [])


if __name__ == "__main__":
    unittest.main()
