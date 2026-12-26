"""Opt-in real FaceNet upload/worker/photo check; never downloads missing assets."""

import asyncio
import json
import os
import threading
import time
import unittest
import urllib.request
from unittest.mock import patch

import uvicorn

from python import project
from python.project_config import load_config
from python.embedding_artifacts import read_artifacts
from python.embedding_backends import file_hash


@unittest.skipUnless(os.environ.get("FACENET_LOCAL_CONFIG"),
                     "set FACENET_LOCAL_CONFIG to prepared native-128 FaceNet config")
class RealFaceNetTests(unittest.TestCase):
    def test_real_upload_search_and_display_reuse_persisted_gallery(self):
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
            server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=0,
                                                   log_level="warning"))
            thread = threading.Thread(target=lambda: asyncio.run(server.serve()), daemon=True)
            thread.start()
            try:
                for _ in range(200):
                    if server.started:
                        break
                    time.sleep(0.05)
                self.assertTrue(server.started)
                addresses = [sock.getsockname() for item in server.servers for sock in item.sockets]
                self.assertEqual(len(addresses), 1)
                self.assertEqual(addresses[0][0], "127.0.0.1")
                base = f"http://127.0.0.1:{addresses[0][1]}"
                for route in ("/", "/docs", "/health"):
                    with urllib.request.urlopen(base + route, timeout=20) as response:
                        self.assertEqual(response.status, 200)
                for mode in (b"EXACT", b"LSH"):
                    boundary = b"facenet-real-boundary"
                    body = (b"--" + boundary + b'\r\nContent-Disposition: form-data; name="image"; filename="query.jpg"\r\n'
                            b"Content-Type: image/jpeg\r\n\r\n" + image.read_bytes() + b"\r\n"
                            b"--" + boundary + b'\r\nContent-Disposition: form-data; name="mode"\r\n\r\n' + mode + b"\r\n"
                            b"--" + boundary + b'\r\nContent-Disposition: form-data; name="r"\r\n\r\n5\r\n'
                            b"--" + boundary + b"--\r\n")
                    query = urllib.request.Request(base + "/search", data=body, method="POST",
                        headers={"Content-Type": "multipart/form-data; boundary=" + boundary.decode()})
                    with urllib.request.urlopen(query, timeout=120) as response:
                        self.assertEqual(response.status, 200)
                        result = json.load(response)
                    self.assertEqual(result["status"], "UNVERIFIED")
                    self.assertEqual(result["requested_mode"], mode.decode())
                    self.assertEqual(len(result["ranked_candidates"]), 5)
                    photo = result["ranked_candidates"][0]["photo_url"]
                    with urllib.request.urlopen(base + photo, timeout=20) as response:
                        self.assertEqual(response.status, 200)
                        self.assertTrue(response.read())
            finally:
                server.should_exit = True
                thread.join(timeout=10)
                self.assertFalse(thread.is_alive())

        with patch("python.run_api.uvicorn.run", side_effect=exercise):
            project.launch(config)
        self.assertEqual(hashes, {name: file_hash(config.artifact_dir / name) for name in hashes})
