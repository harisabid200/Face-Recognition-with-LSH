"""Synthetic Stage 7 API-to-C++ predicted-group integration fixture."""

from dataclasses import replace
import shutil
import unittest
import uuid

from python.api import create_app
from python.application_service import SearchService
from python.embedding_artifacts import publish_artifacts
from python.embedding_batch import EmbeddingBatch
from python.gallery_catalog import GalleryCatalog
from python.worker_client import WorkerClient
from tests.asgi_probe import request
from tests.test_application_service_path import FakeEmbedder, UNIT
from tests.test_embedding_artifacts import DERIVED, MODEL, ROOT, fixture


class LiveAPIGroupTests(unittest.TestCase):
    def test_e2e02_unverified_group_contains_every_cpp_component_photo(self):
        manifest, batches = fixture()
        name = uuid.uuid4().hex
        bundle = DERIVED / ("synthetic_api_group_bundle_" + name)
        image_root = DERIVED / ("synthetic_api_group_images_" + name)
        DERIVED.mkdir(parents=True, exist_ok=True)
        image_root.mkdir()

        def cleanup():
            for path in (bundle, image_root):
                if path.exists():
                    if path.resolve().parent != DERIVED.resolve():
                        raise RuntimeError("refusing unsafe API group fixture cleanup")
                    shutil.rmtree(path)

        self.addCleanup(cleanup)
        safe_batches = tuple(
            EmbeddingBatch(batch.selected_count,
                           tuple(replace(item, values=UNIT) for item in batch.accepted),
                           batch.rejected)
            for batch in batches
        )
        publish_artifacts(manifest, *safe_batches, MODEL, bundle)
        for entry in (manifest.gallery[0], manifest.gallery[2]):
            path = image_root / entry.image_ref
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"synthetic jpeg bytes")

        catalog = GalleryCatalog(bundle, image_root)
        worker = WorkerClient(run_dir=bundle, worker_executable=ROOT / "sfr_worker.exe",
                              k=4, l=2, seed=17, tau="1.0",
                              startup_timeout=2.0, search_timeout=2.0).start()
        try:
            embedder = FakeEmbedder()
            app = create_app(SearchService(embedder, worker, catalog,
                                           query_temp_dir=DERIVED))
            boundary = b"synthetic-group"
            body = (b"--" + boundary + b"\r\n"
                    b'Content-Disposition: form-data; name="image"; filename="query.jpg"\r\n'
                    b"Content-Type: image/jpeg\r\n\r\nsynthetic image\r\n"
                    b"--" + boundary + b"\r\n"
                    b'Content-Disposition: form-data; name="r"\r\n\r\n1\r\n'
                    b"--" + boundary + b"--\r\n")
            response = request(app, "POST", "/search", body=body,
                               headers=((b"content-type",
                                         b"multipart/form-data; boundary=" + boundary),))
            self.assertEqual(response.status, 200)
            result = response.json()
            self.assertEqual(result["status"], "UNVERIFIED")
            self.assertEqual(len(result["ranked_candidates"]), 1)
            self.assertEqual(tuple(photo["face_id"]
                                   for photo in result["candidate_group_unverified"]),
                             catalog.face_ids)
            self.assertEqual(tuple(photo["photo_url"]
                                   for photo in result["candidate_group_unverified"]),
                             tuple("/photos/" + face_id for face_id in catalog.face_ids))
            self.assertIsNone(result["identified_group"])
            self.assertEqual(result["grouping_reason"], "PREDICTED_UNVERIFIED")
            self.assertEqual(len(embedder.calls), 1)
        finally:
            worker.close()


if __name__ == "__main__":
    unittest.main()
