"""Opt-in Stage 7 live loopback upload with frozen local artifacts."""

import asyncio
import json
import os
import threading
import time
import unittest
import urllib.request
from pathlib import Path

import uvicorn

from python.api import create_app
from python.application_service import SearchService
from python.embedding_artifacts import read_artifacts
from python.face_embedding import DlibFaceEmbedder
from python.gallery_catalog import GalleryCatalog
from python.worker_client import WorkerClient


@unittest.skipUnless(os.environ.get("RUN_API_REAL_TESTS") == "1", "real API assets are opt-in")
class RealAPITests(unittest.TestCase):
    def test_e2e01_loopback_swagger_and_fresh_upload(self):
        root = Path(__file__).resolve().parents[1]
        image_root_value = os.environ.get("CELEBA_DATASET_ROOT")
        if not image_root_value:
            raise RuntimeError("CELEBA_DATASET_ROOT is required for real API test")
        image_root = Path(image_root_value)
        run_dir = root / "local_assets" / "derived" / "celeba_d037_dlib2001_v1"
        model_dir = root / "local_assets" / "models"
        audit, _ = read_artifacts(run_dir)
        accepted = next(entry for entry in audit["splits"]["validation"]["entries"]
                        if entry["status"] == "accepted")
        image = (image_root / accepted["image_ref"]).read_bytes()
        catalog = GalleryCatalog(run_dir, image_root)
        embedder = DlibFaceEmbedder(
            model_dir / "shape_predictor_5_face_landmarks.dat",
            model_dir / "dlib_face_recognition_resnet_model_v1.dat",
        )
        worker = WorkerClient(run_dir=run_dir, worker_executable=root / "sfr_worker.exe",
                              k=4, l=1, seed=1).start()
        server = None
        thread = None
        try:
            app = create_app(SearchService(embedder, worker, catalog,
                                           query_temp_dir=root / "local_assets"))
            server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=0,
                                                   log_level="warning"))
            thread = threading.Thread(target=lambda: asyncio.run(server.serve()), daemon=True)
            thread.start()
            for _ in range(200):
                if server.started:
                    break
                time.sleep(0.05)
            self.assertTrue(server.started)
            addresses = [sock.getsockname() for item in server.servers
                         for sock in item.sockets]
            self.assertEqual(len(addresses), 1)
            self.assertEqual(addresses[0][0], "127.0.0.1")
            base = f"http://127.0.0.1:{addresses[0][1]}"
            with urllib.request.urlopen(base + "/health", timeout=20) as response:
                health = json.load(response)
                self.assertEqual(response.status, 200)
                self.assertEqual(health["accepted_gallery_count"], len(catalog.face_ids))
                self.assertTrue(health["worker_ready"])
            with urllib.request.urlopen(base + "/docs", timeout=20) as response:
                self.assertIn(b"Swagger UI", response.read())

            boundary = b"sfr-live-smoke"
            body = (b"--" + boundary + b"\r\n"
                    b'Content-Disposition: form-data; name="image"; filename="query.jpg"\r\n'
                    b"Content-Type: image/jpeg\r\n\r\n" + image + b"\r\n"
                    b"--" + boundary + b"--\r\n")
            request = urllib.request.Request(
                base + "/search", data=body,
                headers={"Content-Type": "multipart/form-data; boundary=" + boundary.decode()},
                method="POST",
            )
            first_pid = worker.pid
            with urllib.request.urlopen(request, timeout=120) as response:
                result = json.load(response)
                self.assertEqual(response.status, 200)
            self.assertEqual(result["status"], "UNVERIFIED")
            self.assertEqual(result["requested_mode"], "LSH")
            self.assertIsNone(result["identified_group"])
            self.assertEqual(len(result["ranked_candidates"]), 5)
            candidate = result["ranked_candidates"][0]
            with urllib.request.urlopen(base + candidate["photo_url"], timeout=20) as response:
                photo_bytes = response.read()
                self.assertEqual(response.status, 200)
                self.assertEqual(response.headers["content-type"], "image/jpeg")
            self.assertEqual(photo_bytes,
                             catalog.resolve(candidate["face_id"]).file_path.read_bytes())
            with urllib.request.urlopen(request, timeout=120) as response:
                repeated = json.load(response)
                self.assertEqual(response.status, 200)
            self.assertIsNotNone(first_pid)
            self.assertEqual(worker.pid, first_pid)
            self.assertEqual(repeated["ranked_candidates"], result["ranked_candidates"])
        finally:
            if server is not None:
                server.should_exit = True
            if thread is not None:
                thread.join(timeout=20)
            worker.close()


if __name__ == "__main__":
    unittest.main()
