"""Stage 7 API-02/03/08 upload and typed-response tests."""

import unittest

from python.api import create_app
from python.application_service import SearchServiceError
from python.face_embedding import FaceEmbeddingError
from python.gallery_catalog import GalleryCatalogError
from python.service_response import (ServiceCandidate, ServiceDiagnostics,
                                     ServiceGroupPhoto, ServiceSearchResponse,
                                     UNVERIFIED_MESSAGE, empty_gallery_response)
from python.worker_client import WorkerClientError
from tests.asgi_probe import request


def upload(app, *, image=b"image", media=b"image/jpeg", mode=None, r=None):
    boundary = b"test-boundary"
    parts = [b"--" + boundary + b"\r\n"
             b'Content-Disposition: form-data; name="image"; filename="query.jpg"\r\n'
             b"Content-Type: " + media + b"\r\n\r\n" + image + b"\r\n"]
    for key, value in ((b"mode", mode), (b"r", r)):
        if value is not None:
            parts.append(b"--" + boundary + b"\r\n"
                         b'Content-Disposition: form-data; name="' + key + b'"\r\n\r\n'
                         + value + b"\r\n")
    body = b"".join(parts) + b"--" + boundary + b"--\r\n"
    return request(app, "POST", "/search", body=body,
                   headers=((b"content-type", b"multipart/form-data; boundary=" + boundary),))


class FakeService:
    def __init__(self):
        self.calls = []
        self.error = None
        self.result = None

    def search_unverified_image_bytes(self, data, *, media_type, mode, r):
        self.calls.append((data, media_type, mode, r))
        if self.error:
            raise self.error
        return self.result or empty_gallery_response(mode)

    def health(self):
        return {"python_ready": True, "worker_ready": False, "accepted_gallery_count": 0}


class APISearchTests(unittest.TestCase):
    def setUp(self):
        self.service = FakeService()
        self.app = create_app(self.service)

    def test_api02_default_and_explicit_upload_values(self):
        response = upload(self.app)
        self.assertEqual(response.status, 200)
        self.assertEqual(self.service.calls, [(b"image", "image/jpeg", "LSH", 5)])
        self.assertEqual(response.json()["status"], "UNVERIFIED")
        self.assertEqual(response.json()["identified_group"], None)
        self.assertIn("diagnostics", response.json())
        self.assertEqual(upload(self.app, image=b"png", media=b"image/png",
                                mode=b"EXACT", r=b"1").status, 200)
        self.assertEqual(self.service.calls[-1], (b"png", "image/png", "EXACT", 1))
        schema = request(self.app, "GET", "/openapi.json").json()
        self.assertIn("/search", schema["paths"])
        self.assertIn("multipart/form-data", schema["paths"]["/search"]["post"]
                      ["requestBody"]["content"])

    def test_api03_rejects_bad_input_before_service(self):
        cases = [
            (dict(media=b"text/plain"), 415, "UNSUPPORTED_MEDIA"),
            (dict(image=b"x" * (10 * 1024 * 1024 + 1)), 413, "UPLOAD_TOO_LARGE"),
            (dict(mode=b"OTHER"), 400, "INVALID_QUERY"),
            (dict(r=b"0"), 400, "INVALID_QUERY"),
            (dict(r=b"51"), 400, "INVALID_QUERY"),
            (dict(r=b"five"), 400, "INVALID_QUERY"),
        ]
        for options, status, code in cases:
            with self.subTest(options={k: len(v) if k == "image" else v
                                       for k, v in options.items()}):
                response = upload(self.app, **options)
                self.assertEqual(response.status, status)
                self.assertEqual(response.json()["code"], code)
                self.assertEqual(set(response.json()), {"code", "message"})
        self.assertEqual(self.service.calls, [])

    def test_api03_missing_image_and_malformed_multipart_have_stable_error(self):
        missing = request(self.app, "POST", "/search", body=b"",
                          headers=((b"content-type", b"multipart/form-data; boundary=x"),))
        self.assertEqual(missing.status, 400)
        self.assertEqual(set(missing.json()), {"code", "message"})
        malformed = request(self.app, "POST", "/search", body=b"not multipart",
                            headers=((b"content-type", b"multipart/form-data; boundary=x"),))
        self.assertEqual(malformed.status, 400)
        self.assertEqual(set(malformed.json()), {"code", "message"})
        self.assertEqual(self.service.calls, [])

    def test_api03_maps_typed_service_image_and_worker_failures(self):
        cases = [
            (SearchServiceError("INVALID_QUERY", "hidden C:\\private"), 400),
            (SearchServiceError("TEMP_UNAVAILABLE", "hidden C:\\private"), 500),
            (FaceEmbeddingError("IMAGE_READ_ERROR", "hidden C:\\private"), 422),
            (FaceEmbeddingError("NO_FACE", "hidden C:\\private"), 422),
            (FaceEmbeddingError("MULTIPLE_FACES", "hidden C:\\private"), 422),
            (FaceEmbeddingError("INVALID_EMBEDDING", "hidden C:\\private"), 422),
            (FaceEmbeddingError("MODEL_ERROR", "hidden C:\\private"), 503),
            (WorkerClientError("NOT_READY", "hidden C:\\private"), 503),
            (WorkerClientError("TIMEOUT", "hidden C:\\private"), 504),
            (WorkerClientError("PROTOCOL_ERROR", "hidden C:\\private"), 500),
            (GalleryCatalogError("UNKNOWN_FACE_ID", "hidden C:\\private"), 500),
        ]
        for error, status in cases:
            with self.subTest(code=error.code):
                self.service.error = error
                response = upload(self.app)
                self.assertEqual(response.status, status)
                self.assertEqual(response.json()["code"], error.code)
                self.assertEqual(set(response.json()), {"code", "message"})
                self.assertNotIn("C:\\private", response.body.decode())

    def test_api08_full_predicted_group_is_not_limited_by_rank_count(self):
        ids = tuple(f"{index:064x}" for index in range(61))
        self.service.result = ServiceSearchResponse(
            "UNVERIFIED", UNVERIFIED_MESSAGE, "LSH", "LSH", "LSH", False,
            (ServiceCandidate(ids[0], 0.9, "/photos/" + ids[0], False),),
            True, "PREDICTED_UNVERIFIED",
            tuple(ServiceGroupPhoto(face_id, "/photos/" + face_id)
                  for face_id in ids), None,
            ServiceDiagnostics(1, 4, 2, 5, 5, 1200), None,
        )
        response = upload(self.app, r=b"1")
        self.assertEqual(response.status, 200)
        body = response.json()
        self.assertEqual(len(body["ranked_candidates"]), 1)
        self.assertEqual(len(body["candidate_group_unverified"]), 61)
        self.assertEqual(body["candidate_group_unverified"][-1]["face_id"], ids[-1])
        self.assertIsNone(body["identified_group"])
        self.assertFalse(body["ranked_candidates"][0]["confirmed"])
        self.assertEqual(body["diagnostics"]["algorithm_ns"], 1200)
        self.assertEqual(body["message"], UNVERIFIED_MESSAGE)

    def test_api08_approved_future_confident_group_shape_is_serializable(self):
        ids = tuple(f"{index:064x}" for index in range(3))
        self.service.result = ServiceSearchResponse(
            "CONFIDENT", "Synthetic validated fixture", "LSH", "LSH", "LSH", False,
            (ServiceCandidate(ids[0], 0.92, "/photos/" + ids[0], True),),
            True, "AVAILABLE", None,
            tuple(ServiceGroupPhoto(face_id, "/photos/" + face_id)
                  for face_id in ids),
            ServiceDiagnostics(7, 4, 2, 3, 3, 900), None,
        )
        response = upload(self.app, r=b"1")
        self.assertEqual(response.status, 200)
        body = response.json()
        self.assertEqual(body["status"], "CONFIDENT")
        self.assertEqual(len(body["ranked_candidates"]), 1)
        self.assertEqual(len(body["identified_group"]), 3)
        self.assertEqual(body["identified_group"][-1]["photo_url"], "/photos/" + ids[-1])
        self.assertIsNone(body["candidate_group_unverified"])
        self.assertNotIn("probability", body)

    def test_api08_approved_rejected_shape_keeps_unconfirmed_candidates(self):
        face_id = "b" * 64
        self.service.result = ServiceSearchResponse(
            "REJECTED", UNVERIFIED_MESSAGE, "LSH", "EXACT", "EXACT_FALLBACK", True,
            (ServiceCandidate(face_id, 0.44, "/photos/" + face_id, False),),
            False, "NO_HIT", None, None,
            ServiceDiagnostics(8, 0, 0, 1, 1, 1100), None,
        )
        response = upload(self.app)
        self.assertEqual(response.status, 200)
        body = response.json()
        self.assertEqual(body["message"], UNVERIFIED_MESSAGE)
        self.assertEqual(body["retrieval_mode"], "EXACT_FALLBACK")
        self.assertTrue(body["fallback_used"])
        self.assertFalse(body["ranked_candidates"][0]["confirmed"])
        self.assertIsNone(body["identified_group"])

    def test_api03_invalid_service_response_has_stable_internal_error(self):
        self.service.result = ServiceSearchResponse(
            "UNVERIFIED", UNVERIFIED_MESSAGE, "LSH", "LSH", "LSH", False,
            (), False, "NO_HIT", None, None,
            "hidden C:\\private", None,
        )
        response = upload(self.app)
        self.assertEqual(response.status, 500)
        self.assertEqual(response.json(),
                         {"code": "INTERNAL_ERROR", "message": "search request failed"})
        self.assertNotIn("C:\\private", response.body.decode())


if __name__ == "__main__":
    unittest.main()
