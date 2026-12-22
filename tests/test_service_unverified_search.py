"""Stage 6 unlabeled normal-search, exact-fallback and empty-gallery fixtures."""

import shutil
import unittest
import uuid
from pathlib import Path

from python.application_service import SearchService, SearchServiceError
from python.face_embedding import FaceEmbeddingError
from python.gallery_catalog import GalleryPhoto
from python.response_protocol import RankedMatch, RawResult, WorkerErrorFrame
from python.worker_client import WorkerClientError
from tests.test_embedding_artifacts import DERIVED


FACE_ID = "a" * 64
UNIT = (1.0,) + (0.0,) * 127


class Catalog:
    def __init__(self, ids=(FACE_ID,)):
        self.face_ids = ids

    def resolve(self, face_id):
        if face_id not in self.face_ids:
            raise AssertionError("unknown fixture Face ID")
        return GalleryPhoto(face_id, "gallery/photo.jpg", Path("C:/private/photo.jpg"))


class Embedder:
    def __init__(self):
        self.calls = []

    def embed_image(self, path):
        self.calls.append((path, path.read_bytes()))
        return UNIT


class Worker:
    ready = True
    pid = 123

    def __init__(self, replies, ids=(FACE_ID,)):
        self.gallery_face_ids = ids
        self.replies = list(replies)
        self.calls = []

    def search(self, **kwargs):
        self.calls.append(kwargs)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def lsh_hit(score=0.8, group=()):
    return RawResult(1, "LSH", 4, 2, 1, 1, 12,
                     (RankedMatch(FACE_ID, score),), group)


def lsh_empty():
    return RawResult(1, "LSH", 4, 2, 0, 0, 5, (), ())


def exact_hit(group=()):
    return RawResult(2, "EXACT", 0, 0, 1, 1, 13,
                     (RankedMatch(FACE_ID, 0.9),), group)


class UnverifiedSearchTests(unittest.TestCase):
    def setUp(self):
        DERIVED.mkdir(parents=True, exist_ok=True)
        self.temp_dir = DERIVED / ("synthetic_unverified_" + uuid.uuid4().hex)
        self.temp_dir.mkdir()
        self.addCleanup(self.cleanup_temp)

    def cleanup_temp(self):
        if self.temp_dir.exists():
            if self.temp_dir.resolve().parent != DERIVED.resolve():
                raise RuntimeError("refusing unsafe unverified test cleanup")
            shutil.rmtree(self.temp_dir)

    def service(self, replies, ids=(FACE_ID,)):
        embedder = Embedder()
        worker = Worker(replies, ids=ids)
        service = SearchService(embedder, worker, Catalog(ids),
                                query_temp_dir=self.temp_dir)
        return service, embedder, worker

    def test_normal01_lsh_hit_embeds_once_without_fallback(self):
        service, embedder, worker = self.service((lsh_hit(group=(FACE_ID,)),))
        result = service.search_unverified_image_bytes(b"image bytes", media_type="image/jpeg",
                                                       mode="LSH", r=1)
        self.assertEqual((result.status, result.retrieval_mode, result.fallback_used),
                         ("UNVERIFIED", "LSH", False))
        self.assertEqual(len(embedder.calls), 1)
        self.assertEqual(len(worker.calls), 1)
        self.assertEqual(worker.calls[0], {"mode": "LSH", "r": 1, "embedding": UNIT})
        self.assertEqual(result.candidate_group_unverified[0].face_id, FACE_ID)
        self.assertIsNone(result.identified_group)
        self.assertEqual(tuple(self.temp_dir.iterdir()), ())

    def test_normal02_empty_lsh_uses_one_vector_for_exact_fallback(self):
        raw_lsh = lsh_empty()
        service, embedder, worker = self.service((raw_lsh, exact_hit(group=(FACE_ID,))))
        pid = worker.pid
        result = service.search_unverified_image_bytes(b"query", media_type="image/png",
                                                       mode="LSH", r=1)
        self.assertEqual(len(embedder.calls), 1)
        self.assertEqual([call["mode"] for call in worker.calls], ["LSH", "EXACT"])
        self.assertEqual(worker.calls[0]["embedding"], worker.calls[1]["embedding"])
        self.assertEqual(worker.pid, pid)
        self.assertEqual((result.requested_mode, result.actual_mode,
                          result.retrieval_mode, result.fallback_used),
                         ("LSH", "EXACT", "EXACT_FALLBACK", True))
        self.assertEqual(result.ranked_candidates[0].face_id, FACE_ID)
        self.assertEqual(result.candidate_group_unverified[0].face_id, FACE_ID)
        self.assertEqual((raw_lsh.candidate_count, raw_lsh.ranked), (0, ()))
        self.assertEqual(tuple(self.temp_dir.iterdir()), ())

    def test_normal03_direct_exact_and_low_score_lsh_do_not_fallback(self):
        service, embedder, worker = self.service((exact_hit(),))
        exact = service.search_unverified_image_bytes(b"query", media_type="image/jpeg",
                                                      mode="EXACT", r=1)
        self.assertEqual((exact.retrieval_mode, exact.fallback_used), ("EXACT", False))
        self.assertEqual([call["mode"] for call in worker.calls], ["EXACT"])
        self.assertEqual(len(embedder.calls), 1)

        service, embedder, worker = self.service((lsh_hit(score=0.01),))
        low = service.search_unverified_image_bytes(b"query", media_type="image/jpeg",
                                                    mode="LSH", r=1)
        self.assertEqual((low.retrieval_mode, low.fallback_used), ("LSH", False))
        self.assertEqual(len(worker.calls), 1)
        self.assertEqual(len(embedder.calls), 1)

    def test_normal04_fallback_error_or_timeout_fails_whole_call(self):
        for failure in (WorkerErrorFrame(2, "SEARCH_FAILED"),
                        WorkerClientError("TIMEOUT", "synthetic timeout")):
            with self.subTest(failure=failure):
                service, embedder, worker = self.service((lsh_empty(), failure))
                with self.assertRaises(WorkerClientError) as caught:
                    service.search_unverified_image_bytes(b"query",
                                                          media_type="image/jpeg",
                                                          mode="LSH", r=1)
                self.assertEqual(caught.exception.code,
                                 failure.code if isinstance(failure, WorkerErrorFrame)
                                 else "TIMEOUT")
                self.assertEqual(len(embedder.calls), 1)
                self.assertEqual(len(worker.calls), 2)
                self.assertEqual(tuple(self.temp_dir.iterdir()), ())

    def test_normal05_empty_gallery_returns_explicit_no_search_without_inference(self):
        service, embedder, worker = self.service((), ids=())
        result = service.search_unverified_image_bytes(b"query", media_type="image/png")
        self.assertEqual((result.status, result.actual_mode, result.retrieval_mode,
                          result.no_candidates_reason),
                         ("UNVERIFIED", None, "NO_SEARCH", "EMPTY_GALLERY"))
        self.assertEqual((result.ranked_candidates, result.grouping_available,
                          result.grouping_reason, result.candidate_group_unverified,
                          result.identified_group),
                         ((), False, "EMPTY_GALLERY", None, None))
        self.assertEqual((result.diagnostics.candidate_count,
                          result.diagnostics.comparison_count,
                          result.diagnostics.algorithm_ns), (0, 0, None))
        self.assertEqual(embedder.calls, [])
        self.assertEqual(worker.calls, [])
        self.assertEqual(tuple(self.temp_dir.iterdir()), ())

    def test_normal06_empty_gallery_still_validates_upload_and_options(self):
        service, embedder, worker = self.service((), ids=())
        cases = (("not bytes", "image/png", "LSH", 5, SearchServiceError, "INVALID_QUERY"),
                 (b"query", "image/gif", "LSH", 5, SearchServiceError, "UNSUPPORTED_MEDIA"),
                 (b"", "image/jpeg", "LSH", 5, FaceEmbeddingError, "IMAGE_READ_ERROR"),
                 (b"query", "image/png", "BAD", 5, SearchServiceError, "INVALID_QUERY"),
                 (b"query", "image/png", "LSH", 0, SearchServiceError, "INVALID_QUERY"))
        for data, media, mode, r, expected_type, code in cases:
            with self.subTest(code=code, mode=mode, r=r):
                with self.assertRaises(expected_type) as caught:
                    service.search_unverified_image_bytes(data, media_type=media,
                                                          mode=mode, r=r)
                self.assertEqual(caught.exception.code, code)
        self.assertEqual(embedder.calls, [])
        self.assertEqual(worker.calls, [])
        self.assertEqual(tuple(self.temp_dir.iterdir()), ())

    def test_normal07_raw_embedding_path_does_not_apply_fallback(self):
        service, embedder, worker = self.service((lsh_empty(),))
        raw = service.search_image_bytes(b"query", media_type="image/jpeg",
                                         mode="LSH", r=1)
        self.assertEqual((raw.mode, raw.candidate_count, raw.ranked), ("LSH", 0, ()))
        self.assertEqual(len(worker.calls), 1)
        self.assertEqual(len(embedder.calls), 1)


if __name__ == "__main__":
    unittest.main()
