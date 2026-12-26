"""Opt-in real FaceNet upload/worker/photo check; never downloads missing assets."""

import os
import unittest
from unittest.mock import patch

from python import project
from python.project_config import load_config
from python.embedding_artifacts import read_artifacts
from python.embedding_backends import file_hash


@unittest.skipUnless(os.environ.get("FACENET_LOCAL_CONFIG"),
                     "set FACENET_LOCAL_CONFIG to prepared native-128 FaceNet config")
class RealFaceNetTests(unittest.TestCase):
    def test_real_upload_search_and_display_reuse_persisted_gallery(self):
        from tests.asgi_probe import request
        from tests.test_api_search import upload
        config = load_config(os.environ["FACENET_LOCAL_CONFIG"])
        self.assertEqual(config.embedding_backend, "facenet128")
        self.assertTrue(project.doctor(config)["ready_to_run"])
        audit, _ = read_artifacts(config.artifact_dir)
        hashes = {name: file_hash(config.artifact_dir / name)
                  for name in ("audit.json", *audit["files"])}
        row = next(row for row in audit["splits"]["gallery"]["entries"] if row["status"] == "accepted")
        image = config.dataset_root / row["image_ref"]

        def exercise(app, **options):
            self.assertEqual(options["host"], "127.0.0.1")
            self.assertEqual(request(app, "GET", "/").status, 200)
            for mode in (b"EXACT", b"LSH"):
                response = upload(app, image=image.read_bytes(), mode=mode, r=b"5")
                self.assertEqual(response.status, 200, response.body)
                result = response.json()
                self.assertEqual(result["status"], "UNVERIFIED")
                self.assertTrue(result["ranked_candidates"])
                photo = result["ranked_candidates"][0]["photo_url"]
                self.assertEqual(request(app, "GET", photo).status, 200)

        with patch("python.run_api.uvicorn.run", side_effect=exercise):
            project.launch(config)
        self.assertEqual(hashes, {name: file_hash(config.artifact_dir / name) for name in hashes})
