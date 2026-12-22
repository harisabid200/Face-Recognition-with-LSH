"""Stage 7 API-07 manifest-backed local photo serving fixtures."""

import tempfile
import unittest
from pathlib import Path

from python.api import create_app
from python.application_service import SearchService
from python.gallery_catalog import GalleryCatalogError, GalleryPhoto
from tests.asgi_probe import request


FACE_ID = "a" * 64


class FakeWorker:
    ready = False
    gallery_face_ids = ()


class FakeCatalog:
    face_ids = (FACE_ID,)

    def __init__(self, path, failure=None):
        self.path = path
        self.failure = failure

    def resolve(self, face_id):
        if face_id != FACE_ID:
            raise GalleryCatalogError("UNKNOWN_FACE_ID", "hidden local path")
        if self.failure:
            raise GalleryCatalogError(self.failure, "hidden local path")
        return GalleryPhoto(FACE_ID, "photo.jpg", self.path)


class APIPhotoTests(unittest.TestCase):
    def test_api07_known_manifest_photo_is_served_as_image(self):
        artifact_root = Path("local_assets/test_artifacts")
        artifact_root.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=artifact_root, suffix=".jpg",
                                         delete=False) as handle:
            handle.write(b"synthetic jpeg bytes")
            path = Path(handle.name)
        self.addCleanup(path.unlink, missing_ok=True)
        service = SearchService(None, FakeWorker(), FakeCatalog(path))
        response = request(create_app(service), "GET", "/photos/" + FACE_ID)
        self.assertEqual(response.status, 200)
        self.assertEqual(response.body, b"synthetic jpeg bytes")
        self.assertEqual(response.headers["content-type"], "image/jpeg")
        self.assertNotIn(str(path), response.body.decode())
        self.assertNotIn(str(path), str(response.headers))
        schema = request(create_app(service), "GET", "/openapi.json").json()
        photo_route = schema["paths"]["/photos/{face_id}"]["get"]
        self.assertIn("404", photo_route["responses"])
        self.assertIn("500", photo_route["responses"])

    def test_api07_failure_codes_do_not_disclose_local_paths(self):
        cases = [
            ("unknown", None, 404, "UNKNOWN_FACE_ID"),
            (FACE_ID, "PHOTO_UNAVAILABLE", 404, "PHOTO_UNAVAILABLE"),
            (FACE_ID, "PHOTO_OUTSIDE_ROOT", 500, "PHOTO_OUTSIDE_ROOT"),
            (FACE_ID, "INVALID_CATALOG", 500, "INVALID_CATALOG"),
            (FACE_ID, "PHOTO_RESOLVE_FAILED", 500, "PHOTO_RESOLVE_FAILED"),
        ]
        for face_id, failure, status, code in cases:
            with self.subTest(code=code):
                catalog = FakeCatalog(Path("unused.jpg"), failure=failure)
                service = SearchService(None, FakeWorker(), catalog)
                response = request(create_app(service), "GET", "/photos/" + face_id)
                self.assertEqual(response.status, status)
                self.assertEqual(set(response.json()), {"code", "message"})
                self.assertEqual(response.json()["code"], code)
                self.assertNotIn("local path", response.body.decode())


if __name__ == "__main__":
    unittest.main()
