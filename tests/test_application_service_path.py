"""Stage 6 trusted-path service orchestration before upload handling."""

from dataclasses import replace
import shutil
import unittest
import uuid
from pathlib import Path

from python.application_service import SearchService, SearchServiceError
from python.embedding_artifacts import publish_artifacts
from python.embedding_batch import EmbeddingBatch
from python.face_embedding import FaceEmbeddingError
from python.gallery_catalog import GalleryCatalog, GalleryPhoto
from python.response_protocol import RankedMatch, RawResult, WorkerErrorFrame
from python.worker_client import WorkerClient, WorkerClientError
from tests.test_embedding_artifacts import DERIVED, MODEL, ROOT, fixture


FIRST = "a" * 64
SECOND = "b" * 64
UNIT = (1.0,) + (0.0,) * 127
OTHER = (0.0, 1.0) + (0.0,) * 126


class FakeEmbedder:
    def __init__(self, vectors=(UNIT,)):
        self.vectors = vectors
        self.calls = []

    def embed_image(self, image_path):
        self.calls.append(image_path)
        return self.vectors[len(self.calls) - 1]


class FakeCatalog:
    face_ids = (FIRST, SECOND)

    def resolve(self, face_id):
        if face_id not in self.face_ids:
            raise RuntimeError("unknown synthetic photo")
        return GalleryPhoto(face_id, "gallery/" + face_id + ".jpg",
                            Path("C:/private/gallery") / (face_id + ".jpg"))


class FakeWorker:
    gallery_face_ids = (FIRST, SECOND)
    ready = True

    def __init__(self):
        self.calls = []
        self.reply = RawResult(1, "LSH", 4, 2, 2, 2, 123,
                               (RankedMatch(FIRST, 1.0),), (FIRST, SECOND))

    def search(self, **kwargs):
        self.calls.append(kwargs)
        return self.reply


class ApplicationServicePathTests(unittest.TestCase):
    def test_svcpath01_fresh_embedding_then_one_worker_call_and_mapping(self):
        embedder = FakeEmbedder()
        worker = FakeWorker()
        service = SearchService(embedder, worker, FakeCatalog())
        path = Path("trusted_query.jpg")
        mapped = service.search_prepared_path(path, mode="LSH", r=1)
        self.assertEqual(embedder.calls, [path])
        self.assertEqual(worker.calls, [{"mode": "LSH", "r": 1, "embedding": UNIT}])
        self.assertEqual(mapped.ranked[0].photo_url, "/photos/" + FIRST)
        self.assertEqual(tuple(photo.face_id for photo in mapped.group_photos),
                         (FIRST, SECOND))
        self.assertNotIn("private", repr(mapped))

    def test_svcpath02_invalid_mode_count_or_path_fails_before_inference(self):
        embedder = FakeEmbedder()
        worker = FakeWorker()
        service = SearchService(embedder, worker, FakeCatalog())
        for mode, count, path in (("UNKNOWN", 1, Path("query.jpg")),
                                  ("LSH", 0, Path("query.jpg")),
                                  ("LSH", 3, Path("query.jpg")),
                                  ("EXACT", True, Path("query.jpg")),
                                  ("LSH", 1, "query.jpg")):
            with self.subTest(mode=mode, count=count, path=path):
                with self.assertRaises(SearchServiceError):
                    service.search_prepared_path(path, mode=mode, r=count)
        self.assertEqual(embedder.calls, [])
        self.assertEqual(worker.calls, [])

    def test_svcpath03_two_queries_reuse_worker_and_embed_freshly(self):
        embedder = FakeEmbedder((UNIT, OTHER))
        worker = FakeWorker()
        service = SearchService(embedder, worker, FakeCatalog())
        service.search_prepared_path(Path("one.jpg"), mode="LSH", r=1)
        service.search_prepared_path(Path("two.jpg"), mode="LSH", r=1)
        self.assertEqual(embedder.calls, [Path("one.jpg"), Path("two.jpg")])
        self.assertEqual([call["embedding"] for call in worker.calls], [UNIT, OTHER])
        self.assertEqual(len(worker.calls), 2)

    def test_svcpath04_typed_pipeline_and_worker_failures_do_not_map(self):
        embedder = FakeEmbedder()
        worker = FakeWorker()
        service = SearchService(embedder, worker, FakeCatalog())
        worker.reply = WorkerErrorFrame(1, "SEARCH_FAILED")
        with self.assertRaises(WorkerClientError) as caught:
            service.search_prepared_path(Path("query.jpg"), mode="LSH", r=1)
        self.assertEqual(caught.exception.code, "SEARCH_FAILED")
        self.assertEqual(len(worker.calls), 1)

        class BrokenEmbedder:
            def embed_image(self, image_path):
                raise FaceEmbeddingError("NO_FACE", "no face detected")

        worker = FakeWorker()
        service = SearchService(BrokenEmbedder(), worker, FakeCatalog())
        with self.assertRaises(FaceEmbeddingError) as caught:
            service.search_prepared_path(Path("query.jpg"), mode="LSH", r=1)
        self.assertEqual(caught.exception.code, "NO_FACE")
        self.assertEqual(worker.calls, [])

    def test_svcpath05_worker_gallery_mismatch_fails_before_or_after_search(self):
        embedder = FakeEmbedder()
        worker = FakeWorker()
        worker.gallery_face_ids = (SECOND, FIRST)
        with self.assertRaises(SearchServiceError) as caught:
            SearchService(embedder, worker, FakeCatalog())
        self.assertEqual(caught.exception.code, "GALLERY_MISMATCH")
        worker.gallery_face_ids = (FIRST, SECOND)
        service = SearchService(embedder, worker, FakeCatalog())
        worker.gallery_face_ids = (SECOND, FIRST)
        with self.assertRaises(SearchServiceError) as caught:
            service.search_prepared_path(Path("query.jpg"), mode="LSH", r=1)
        self.assertEqual(caught.exception.code, "GALLERY_MISMATCH")
        self.assertEqual(worker.calls, [])

        class ChangingWorker(FakeWorker):
            def search(self, **kwargs):
                result = super().search(**kwargs)
                self.gallery_face_ids = (SECOND, FIRST)
                return result

        changed = ChangingWorker()
        service = SearchService(FakeEmbedder(), changed, FakeCatalog())
        with self.assertRaises(SearchServiceError) as caught:
            service.search_prepared_path(Path("query.jpg"), mode="LSH", r=1)
        self.assertEqual(caught.exception.code, "GALLERY_MISMATCH")
        self.assertEqual(len(changed.calls), 1)

    def test_svcpath07_invalid_vector_or_worker_timeout_is_typed(self):
        embedder = FakeEmbedder(((1.0,) * 127,))
        worker = FakeWorker()
        service = SearchService(embedder, worker, FakeCatalog())
        with self.assertRaises(FaceEmbeddingError) as caught:
            service.search_prepared_path(Path("query.jpg"), mode="LSH", r=1)
        self.assertEqual(caught.exception.code, "INVALID_EMBEDDING")
        self.assertEqual(worker.calls, [])

        class TimedOutWorker(FakeWorker):
            def search(self, **kwargs):
                raise WorkerClientError("TIMEOUT", "synthetic worker timeout")

        service = SearchService(FakeEmbedder(), TimedOutWorker(), FakeCatalog())
        with self.assertRaises(WorkerClientError) as caught:
            service.search_prepared_path(Path("query.jpg"), mode="LSH", r=1)
        self.assertEqual(caught.exception.code, "TIMEOUT")

    def test_svcpath06_real_cpp_worker_receives_one_prepared_vector(self):
        manifest, batches = fixture()
        name = uuid.uuid4().hex
        bundle = DERIVED / ("synthetic_svc_bundle_" + name)
        image_root = DERIVED / ("synthetic_svc_images_" + name)
        DERIVED.mkdir(parents=True, exist_ok=True)
        image_root.mkdir(parents=True, exist_ok=False)

        def cleanup():
            for path in (bundle, image_root):
                if path.exists():
                    if path.resolve().parent != DERIVED.resolve():
                        raise RuntimeError("refusing unsafe service fixture cleanup")
                    shutil.rmtree(path)

        self.addCleanup(cleanup)
        safe = []
        for batch in batches:
            safe.append(EmbeddingBatch(batch.selected_count,
                                       tuple(replace(item, values=UNIT)
                                             for item in batch.accepted),
                                       batch.rejected))
        publish_artifacts(manifest, *safe, MODEL, bundle)
        for entry in (manifest.gallery[0], manifest.gallery[2]):
            path = image_root / entry.image_ref
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"synthetic image")
        catalog = GalleryCatalog(bundle, image_root)
        worker = WorkerClient(run_dir=bundle, worker_executable=ROOT / "sfr_worker.exe",
                              k=4, l=2, seed=17, tau="1.0",
                              startup_timeout=2.0, search_timeout=2.0).start()
        try:
            embedder = FakeEmbedder()
            service = SearchService(embedder, worker, catalog)
            mapped = service.search_prepared_path(Path("synthetic_query.jpg"),
                                                  mode="LSH", r=1)
            self.assertEqual(embedder.calls, [Path("synthetic_query.jpg")])
            self.assertEqual(mapped.ranked[0].face_id, catalog.face_ids[0])
            self.assertEqual(tuple(photo.face_id for photo in mapped.group_photos),
                             catalog.face_ids)
        finally:
            worker.close()


if __name__ == "__main__":
    unittest.main()
