"""Synthetic D-083 checkpoint/resume tests; no dataset images are altered."""

import json
import shutil
import unittest
import uuid
from pathlib import Path

from python.celeba_manifest import CelebaManifest, ManifestEntry, make_face_id
from python.embedding_artifacts import read_artifacts
from python.embedding_run import EmbeddingRunError, run_embeddings
from python.face_embedding import FaceEmbeddingError


ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "local_assets" / "test_artifacts"
DERIVED = ROOT / "local_assets" / "derived"
MODEL = {"dlib_version": "20.0.1", "landmark_sha256": "a" * 64,
         "recognition_sha256": "b" * 64}


class FakeEmbedder:
    def __init__(self):
        self.calls = []

    def embed_image(self, image_path):
        self.calls.append(image_path.name)
        if image_path.name == "bad.jpg":
            raise FaceEmbeddingError("NO_FACE", "synthetic rejection")
        return tuple([float(len(image_path.name))] * 128)


class EmbeddingRunTests(unittest.TestCase):
    def setUp(self):
        self.run_id = "run_" + uuid.uuid4().hex
        self.dataset = ARTIFACTS / self.run_id
        self.dataset.mkdir(parents=True)
        gallery = tuple(self.make_entry("gallery", f"g{i:03d}.jpg") for i in range(101))
        validation = (self.make_entry("validation", "v000.jpg"),
                      self.make_entry("validation", "bad.jpg"))
        test = (self.make_entry("test", "t000.jpg"),)
        for entry in gallery + validation + test:
            (self.dataset / entry.image_ref).parent.mkdir(parents=True, exist_ok=True)
            (self.dataset / entry.image_ref).write_bytes(entry.source_key.encode("ascii"))
        self.manifest = CelebaManifest(gallery, validation, test, *(letter * 64 for letter in "cdefa"))
        self.final = DERIVED / self.run_id
        self.work = DERIVED / (self.run_id + ".work")
        self.addCleanup(self.cleanup_paths)

    def make_entry(self, split, name):
        source = split + "_" + name
        return ManifestEntry(split, make_face_id("fixture", source), "fixture", source,
                             split + "/" + name)

    def cleanup_paths(self):
        for path, parent in ((self.dataset, ARTIFACTS), (self.final, DERIVED), (self.work, DERIVED)):
            if path.exists():
                resolved = path.resolve()
                if resolved.parent != parent.resolve():
                    raise RuntimeError("unsafe synthetic cleanup path")
                shutil.rmtree(resolved)

    def run_job(self, embedder, *, model=MODEL, bound=None):
        return run_embeddings(self.manifest, self.dataset, embedder, model, self.run_id,
                              max_new_chunks=bound)

    def test_facenet_checkpoints_persist_resume_and_reject_dlib_reuse(self):
        from tests.test_embedding_backends import facenet_profile
        model = facenet_profile()
        self.assertIsNone(self.run_job(FakeEmbedder(), model=model, bound=1))
        with self.assertRaises(EmbeddingRunError):
            self.run_job(FakeEmbedder(), model=MODEL)
        second = FakeEmbedder()
        final = self.run_job(second, model=model)
        audit, vectors = read_artifacts(final, self.manifest)
        self.assertEqual(audit["version"], 2)
        self.assertEqual(audit["model"], model)
        self.assertEqual(len(vectors["gallery"][1][0]), 128)
        self.assertEqual(len(second.calls), 4)

    @unittest.skipUnless((ROOT / "sfr_worker.exe").is_file(), "build the local C++ worker for synthetic API integration")
    def test_synthetic_facenet_pipeline_persists_and_searches_through_real_cpp(self):
        import numpy as np
        from unittest.mock import Mock
        from python.api import create_app
        from python.application_service import SearchService
        from python.facenet_embedding import FaceNetFaceEmbedder
        from python.gallery_catalog import GalleryCatalog
        from python.worker_client import WorkerClient
        from tests.asgi_probe import request
        from tests.test_api_search import upload
        from tests.test_embedding_backends import facenet_profile
        from tests.test_face_embedding import FakeDlib
        from tests.test_facenet_embedding import fake_tensorflow

        graph = self.dataset / "synthetic.pb"
        graph.write_bytes(b"synthetic graph")
        dlib = FakeDlib()
        dlib.get_face_chip = Mock(return_value=np.zeros((160, 160, 3), dtype=np.uint8))
        tf = fake_tensorflow()
        embedder = FaceNetFaceEmbedder(graph, graph, dlib_module=dlib, tensorflow_module=tf)
        self.addCleanup(embedder.close)
        final = self.run_job(embedder, model=facenet_profile())
        before = {path.name: path.read_bytes() for path in final.iterdir()}
        worker = WorkerClient(run_dir=final, worker_executable=ROOT / "sfr_worker.exe", k=4, l=1, seed=1)
        self.addCleanup(worker.close)
        worker.start()
        pid = worker.pid
        app = create_app(SearchService(embedder, worker, GalleryCatalog(final, self.dataset),
                                       query_temp_dir=self.dataset))
        count = tf.session.run.call_count
        for mode in (b"LSH", b"EXACT"):
            response = upload(app, image=b"synthetic pixels supplied by FakeDlib", mode=mode, r=b"5")
            self.assertEqual(response.status, 200, response.body)
            result = response.json()
            self.assertEqual(result["status"], "UNVERIFIED")
            self.assertEqual(len(result["ranked_candidates"]), 5)
            photo = result["ranked_candidates"][0]["photo_url"]
            self.assertEqual(request(app, "GET", photo).status, 200)
            self.assertEqual(worker.pid, pid)
        self.assertEqual(tf.session.run.call_count, count + 2)
        self.assertEqual(before, {path.name: path.read_bytes() for path in final.iterdir()})

    def test_resume_skips_valid_chunks_and_publishes_complete_bundle(self):
        first = FakeEmbedder()
        self.assertIsNone(self.run_job(first, bound=1))
        self.assertEqual(len(first.calls), 100)
        self.assertFalse(self.final.exists())
        second = FakeEmbedder()
        published = self.run_job(second)
        self.assertEqual(published, self.final)
        self.assertEqual(second.calls, ["g100.jpg", "v000.jpg", "bad.jpg", "t000.jpg"])
        audit, parsed = read_artifacts(self.final, self.manifest)
        self.assertEqual((audit["splits"]["gallery"]["selected"],
                          audit["splits"]["validation"]["rejected"]), (101, 1))
        self.assertEqual(len(parsed["gallery"][0]), 101)
        self.assertEqual(len(parsed["validation"][0]), 1)
        self.assertEqual(len(parsed["test"][0]), 1)
        self.assertNotIn("person_id", (self.final / "audit.json").read_text().lower())

    def test_changed_image_or_model_blocks_resume_before_new_inference(self):
        self.run_job(FakeEmbedder(), bound=1)
        (self.dataset / "gallery" / "g000.jpg").write_bytes(b"changed")
        fake = FakeEmbedder()
        with self.assertRaises(EmbeddingRunError):
            self.run_job(fake)
        self.assertEqual(fake.calls, [])
        (self.dataset / "gallery" / "g000.jpg").write_bytes(b"gallery_g000.jpg")
        wrong_model = dict(MODEL, landmark_sha256="c" * 64)
        with self.assertRaises(EmbeddingRunError):
            self.run_job(fake, model=wrong_model)
        self.assertEqual(fake.calls, [])
        self.assertFalse(self.final.exists())

    def test_torn_or_out_of_order_checkpoint_blocks_new_inference(self):
        self.run_job(FakeEmbedder(), bound=1)
        fake = FakeEmbedder()
        torn = self.work / "gallery_000100.json.part"
        torn.write_bytes(b"partial")
        with self.assertRaises(EmbeddingRunError):
            self.run_job(fake)
        torn.unlink()
        path = self.work / "gallery_000000.json"
        data = json.loads(path.read_text())
        data["records"][0]["face_id"] = "f" * 64
        path.write_text(json.dumps(data))
        with self.assertRaises(EmbeddingRunError):
            self.run_job(fake)
        self.assertEqual(fake.calls, [])

    def test_changed_finite_vector_or_checkpoint_gap_is_rejected(self):
        self.run_job(FakeEmbedder(), bound=1)
        path = self.work / "gallery_000000.json"
        original = path.read_bytes()
        data = json.loads(original)
        data["records"][0]["values"][0] = 123.0
        path.write_text(json.dumps(data), encoding="utf-8")
        fake = FakeEmbedder()
        with self.assertRaises(EmbeddingRunError):
            self.run_job(fake)
        path.write_bytes(original)
        self.run_job(fake, bound=1)
        path.unlink()
        with self.assertRaises(EmbeddingRunError):
            self.run_job(fake)
        self.assertEqual(fake.calls, ["g100.jpg"])

    def test_incomplete_or_empty_accepted_split_has_no_final(self):
        self.assertIsNone(self.run_job(FakeEmbedder(), bound=2))
        self.assertFalse(self.final.exists())
        only_bad = self.make_entry("test", "bad.jpg")
        (self.dataset / only_bad.image_ref).write_bytes(b"bad")
        reduced = CelebaManifest(self.manifest.gallery, self.manifest.validation, (only_bad,),
                                *(letter * 64 for letter in "cdefa"))
        other_id = "other_" + uuid.uuid4().hex
        with self.assertRaises(EmbeddingRunError):
            run_embeddings(reduced, self.dataset, FakeEmbedder(), MODEL, other_id)
        self.assertFalse((DERIVED / other_id).exists())
        other_work = DERIVED / (other_id + ".work")
        if other_work.exists():
            resolved = other_work.resolve()
            if resolved.parent != DERIVED.resolve():
                raise RuntimeError("unsafe synthetic cleanup path")
            shutil.rmtree(resolved)

        empty_test = CelebaManifest(self.manifest.gallery, self.manifest.validation, (),
                                    *(letter * 64 for letter in "cdefa"))
        empty_id = "empty_" + uuid.uuid4().hex
        with self.assertRaises(EmbeddingRunError):
            run_embeddings(empty_test, self.dataset, FakeEmbedder(), MODEL, empty_id)
        self.assertFalse((DERIVED / empty_id).exists())
        empty_work = DERIVED / (empty_id + ".work")
        if empty_work.exists():
            resolved = empty_work.resolve()
            if resolved.parent != DERIVED.resolve():
                raise RuntimeError("unsafe synthetic cleanup path")
            shutil.rmtree(resolved)


if __name__ == "__main__":
    unittest.main()
