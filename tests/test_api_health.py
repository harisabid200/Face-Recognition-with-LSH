"""Stage 7 API-01 health route and app-factory fixtures."""

import unittest

from python.api import create_app
from python.application_service import SearchService
from tests.asgi_probe import request


FACE_ID = "a" * 64


class FakeWorker:
    def __init__(self, *, ready, face_ids):
        self.ready = ready
        self.gallery_face_ids = face_ids


class FakeCatalog:
    def __init__(self, face_ids):
        self.face_ids = face_ids


class APIHealthTests(unittest.TestCase):
    def test_api01_ready_worker_reports_only_readiness_and_count(self):
        worker = FakeWorker(ready=True, face_ids=(FACE_ID,))
        service = SearchService(None, worker, FakeCatalog((FACE_ID,)))
        response = request(create_app(service), "GET", "/health")
        self.assertEqual(response.status, 200)
        self.assertEqual(response.json(), {
            "python_ready": True, "worker_ready": True,
            "accepted_gallery_count": 1,
        })
        self.assertNotIn("C:\\", response.body.decode("utf-8"))

    def test_api01_unavailable_or_mismatched_worker_stays_unready(self):
        worker = FakeWorker(ready=False, face_ids=())
        service = SearchService(None, worker, FakeCatalog((FACE_ID,)))
        app = create_app(service)
        self.assertEqual(request(app, "GET", "/health").json(), {
            "python_ready": True, "worker_ready": False,
            "accepted_gallery_count": 1,
        })
        worker.ready = True
        self.assertEqual(request(app, "GET", "/health").json()["worker_ready"], False)

    def test_api01_health_schema_is_visible_without_search_routes(self):
        worker = FakeWorker(ready=False, face_ids=())
        service = SearchService(None, worker, FakeCatalog(()))
        app = create_app(service)
        schema = request(app, "GET", "/openapi.json")
        self.assertEqual(schema.status, 200)
        self.assertIn("/health", schema.json()["paths"])
        self.assertNotIn("/search", schema.json()["paths"])
        self.assertEqual(request(app, "GET", "/docs").status, 200)


if __name__ == "__main__":
    unittest.main()
