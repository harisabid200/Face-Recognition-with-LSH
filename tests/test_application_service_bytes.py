"""Stage 6 upload-byte staging before the trusted-path service call."""

from concurrent.futures import ThreadPoolExecutor
import shutil
import threading
import unittest
import uuid
from pathlib import Path
from unittest import mock

from python.application_service import SearchService, SearchServiceError
from python.face_embedding import FaceEmbeddingError
from python.gallery_catalog import GalleryPhoto
from python.response_protocol import RankedMatch, RawResult
from python.worker_client import WorkerClientError
from tests.test_embedding_artifacts import DERIVED


FACE_ID = "a" * 64
UNIT = (1.0,) + (0.0,) * 127
LIMIT = 10 * 1024 * 1024


class Catalog:
    face_ids = (FACE_ID,)

    def resolve(self, face_id):
        if face_id != FACE_ID:
            raise AssertionError("unexpected synthetic Face ID")
        return GalleryPhoto(face_id, "gallery/photo.jpg", Path("C:/private/photo.jpg"))


class ReadingEmbedder:
    def __init__(self):
        self.calls = []
        self.failure = None
        self.barrier = None

    def embed_image(self, path):
        content = path.read_bytes()
        self.calls.append((path, content))
        if self.barrier is not None:
            self.barrier.wait(timeout=3)
        if self.failure is not None:
            raise FaceEmbeddingError(self.failure, "synthetic image failure")
        return UNIT


class Worker:
    gallery_face_ids = (FACE_ID,)
    ready = True

    def __init__(self):
        self.calls = []
        self.failure = None

    def search(self, **kwargs):
        self.calls.append(kwargs)
        if self.failure is not None:
            raise WorkerClientError(self.failure, "synthetic worker failure")
        return RawResult(1, kwargs["mode"], 4 if kwargs["mode"] == "LSH" else 0,
                         2 if kwargs["mode"] == "LSH" else 0, 1, 1, 7,
                         (RankedMatch(FACE_ID, 1.0),), ())


class ApplicationServiceBytesTests(unittest.TestCase):
    def setUp(self):
        DERIVED.mkdir(parents=True, exist_ok=True)
        self.temp_dir = DERIVED / ("synthetic_upload_temp_" + uuid.uuid4().hex)
        self.temp_dir.mkdir()
        self.addCleanup(self.cleanup_temp)
        self.embedder = ReadingEmbedder()
        self.worker = Worker()
        self.service = SearchService(self.embedder, self.worker, Catalog(),
                                     query_temp_dir=self.temp_dir)

    def cleanup_temp(self):
        if self.temp_dir.exists():
            if self.temp_dir.resolve().parent != DERIVED.resolve():
                raise RuntimeError("refusing unsafe upload test cleanup")
            shutil.rmtree(self.temp_dir)

    def assert_temp_empty(self):
        self.assertEqual(tuple(self.temp_dir.iterdir()), ())

    def test_upload01_jpeg_png_bytes_are_preserved_and_cleaned(self):
        for media_type, suffix, content in (("image/jpeg", ".jpg", b"jpeg bytes"),
                                             ("image/png", ".png", b"png bytes")):
            with self.subTest(media_type=media_type):
                result = self.service.search_image_bytes(content, media_type=media_type,
                                                         mode="LSH", r=1)
                path, seen = self.embedder.calls[-1]
                self.assertEqual(seen, content)
                self.assertEqual(path.suffix, suffix)
                self.assertEqual(path.parent, self.temp_dir.resolve())
                self.assertFalse(path.exists())
                self.assertEqual(result.ranked[0].photo_url, "/photos/" + FACE_ID)
                self.assertEqual(self.worker.calls[-1],
                                 {"mode": "LSH", "r": 1, "embedding": UNIT})
                self.assert_temp_empty()

    def test_upload02_exact_10_mib_allowed_one_byte_more_rejected(self):
        self.service.search_image_bytes(b"x" * LIMIT, media_type="image/png",
                                        mode="EXACT", r=1)
        self.assertEqual(len(self.embedder.calls[-1][1]), LIMIT)
        before = len(self.embedder.calls)
        with self.assertRaises(SearchServiceError) as caught:
            self.service.search_image_bytes(b"x" * (LIMIT + 1),
                                            media_type="image/png", mode="LSH", r=1)
        self.assertEqual(caught.exception.code, "UPLOAD_TOO_LARGE")
        self.assertEqual(len(self.embedder.calls), before)
        self.assert_temp_empty()

    def test_upload03_invalid_type_media_empty_and_options_fail_before_staging(self):
        cases = (("not bytes", "image/png", "INVALID_QUERY", "LSH", 1),
                 (b"x", "image/gif", "UNSUPPORTED_MEDIA", "LSH", 1),
                 (b"", "image/jpeg", "IMAGE_READ_ERROR", "LSH", 1),
                 (b"x", "image/png", "INVALID_QUERY", "UNKNOWN", 1),
                 (b"x", "image/png", "INVALID_QUERY", "LSH", 0))
        for data, media_type, code, mode, r in cases:
            with self.subTest(code=code, media_type=media_type, mode=mode, r=r):
                with self.assertRaises((SearchServiceError, FaceEmbeddingError)) as caught:
                    self.service.search_image_bytes(data, media_type=media_type,
                                                    mode=mode, r=r)
                self.assertEqual(caught.exception.code, code)
                self.assert_temp_empty()
        self.assertEqual(self.embedder.calls, [])
        self.assertEqual(self.worker.calls, [])

    def test_upload04_missing_temp_root_or_staging_error_is_typed(self):
        missing = SearchService(self.embedder, self.worker, Catalog())
        with self.assertRaises(SearchServiceError) as caught:
            missing.search_image_bytes(b"x", media_type="image/jpeg", mode="LSH", r=1)
        self.assertEqual(caught.exception.code, "TEMP_UNAVAILABLE")
        with mock.patch("python.application_service.tempfile.mkstemp",
                        side_effect=OSError("synthetic disk failure")):
            with self.assertRaises(SearchServiceError) as caught:
                self.service.search_image_bytes(b"x", media_type="image/jpeg",
                                                mode="LSH", r=1)
        self.assertEqual(caught.exception.code, "TEMP_UNAVAILABLE")
        self.assert_temp_empty()
        with mock.patch("python.application_service.os.fdopen",
                        side_effect=OSError("synthetic open failure")):
            with self.assertRaises(SearchServiceError) as caught:
                self.service.search_image_bytes(b"x", media_type="image/jpeg",
                                                mode="LSH", r=1)
        self.assertEqual(caught.exception.code, "TEMP_UNAVAILABLE")
        self.assert_temp_empty()

    def test_upload05_failure_after_staging_still_removes_file(self):
        self.embedder.failure = "NO_FACE"
        with self.assertRaises(FaceEmbeddingError) as caught:
            self.service.search_image_bytes(b"x", media_type="image/jpeg", mode="LSH", r=1)
        self.assertEqual(caught.exception.code, "NO_FACE")
        self.assertFalse(self.embedder.calls[-1][0].exists())
        self.assert_temp_empty()

        self.embedder.failure = None
        self.worker.failure = "TIMEOUT"
        with self.assertRaises(WorkerClientError) as caught:
            self.service.search_image_bytes(b"y", media_type="image/png", mode="LSH", r=1)
        self.assertEqual(caught.exception.code, "TIMEOUT")
        self.assertFalse(self.embedder.calls[-1][0].exists())
        self.assert_temp_empty()

    def test_upload06_concurrent_uploads_use_distinct_cleaned_paths(self):
        self.embedder.barrier = threading.Barrier(2)
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(self.service.search_image_bytes, content,
                                   media_type="image/png", mode="LSH", r=1)
                       for content in (b"first", b"second")]
            results = [future.result(timeout=5) for future in futures]
        self.assertEqual(len(results), 2)
        self.assertEqual(len(self.embedder.calls), 2)
        self.assertEqual(len({path for path, _ in self.embedder.calls}), 2)
        self.assertEqual({data for _, data in self.embedder.calls}, {b"first", b"second"})
        self.assertTrue(all(not path.exists() for path, _ in self.embedder.calls))
        self.assert_temp_empty()


if __name__ == "__main__":
    unittest.main()
