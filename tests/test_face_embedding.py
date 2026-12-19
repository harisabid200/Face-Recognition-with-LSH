"""Synthetic D-035 control-flow and rejection tests; no real model is used."""

import math
import unittest
from pathlib import Path
from unittest import mock

from python.face_embedding import DlibFaceEmbedder, FaceEmbeddingError


class FakeDlib:
    def __init__(self):
        self.calls = []
        self.fail_at = None
        self.face_count = 1
        self.descriptor = [0.25] * 128

    def fail(self, stage):
        if self.fail_at == stage:
            raise RuntimeError("synthetic " + stage + " failure")

    def get_frontal_face_detector(self):
        self.calls.append(("init_detector",))
        self.fail("init_detector")
        return self.detect

    def shape_predictor(self, path):
        self.calls.append(("init_predictor", path))
        self.fail("init_predictor")
        return self.predict

    def face_recognition_model_v1(self, path):
        self.calls.append(("init_recognizer", path))
        self.fail("init_recognizer")
        return self

    def load_rgb_image(self, path):
        self.calls.append(("load_rgb", path))
        self.fail("load_rgb")
        return "rgb_image"

    def detect(self, image, upsample):
        self.calls.append(("detect", image, upsample))
        self.fail("detect")
        return ["face"] * self.face_count

    def predict(self, image, detection):
        self.calls.append(("predict", image, detection))
        self.fail("predict")
        return "five_points"

    def get_face_chip(self, image, shape, *, size, padding):
        self.calls.append(("chip", image, shape, size, padding))
        self.fail("chip")
        return "aligned_150_rgb"

    def compute_face_descriptor(self, chip, num_jitters):
        self.calls.append(("descriptor", chip, num_jitters))
        self.fail("descriptor")
        return self.descriptor


class DlibAdapterTests(unittest.TestCase):
    def make_embedder(self, fake):
        return DlibFaceEmbedder(Path("five_point.dat"), Path("resnet.dat"), dlib_module=fake)

    def test_exact_approved_pipeline_and_model_reuse(self):
        """PY-02/06 synthetic control flow: same fresh path for gallery/query."""
        fake = FakeDlib()
        embedder = self.make_embedder(fake)
        gallery = embedder.embed_image(Path("gallery.jpg"))
        query = embedder.embed_image(Path("query.jpg"))
        self.assertEqual(gallery, tuple([0.25] * 128))
        self.assertEqual(query, gallery)
        self.assertEqual(
            fake.calls,
            [
                ("init_detector",),
                ("init_predictor", "five_point.dat"),
                ("init_recognizer", "resnet.dat"),
                ("load_rgb", "gallery.jpg"),
                ("detect", "rgb_image", 1),
                ("predict", "rgb_image", "face"),
                ("chip", "rgb_image", "five_points", 150, 0.25),
                ("descriptor", "aligned_150_rgb", 0),
                ("load_rgb", "query.jpg"),
                ("detect", "rgb_image", 1),
                ("predict", "rgb_image", "face"),
                ("chip", "rgb_image", "five_points", 150, 0.25),
                ("descriptor", "aligned_150_rgb", 0),
            ],
        )
        self.assertFalse(hasattr(embedder, "person_id"))

    def test_no_face_and_multiple_faces_stop_before_alignment(self):
        """PY-02/03: no arbitrary face is chosen."""
        for count, expected in ((0, "NO_FACE"), (2, "MULTIPLE_FACES")):
            fake = FakeDlib()
            fake.face_count = count
            embedder = self.make_embedder(fake)
            with self.subTest(count=count):
                with self.assertRaises(FaceEmbeddingError) as caught:
                    embedder.embed_image(Path("input.jpg"))
                self.assertEqual(caught.exception.code, expected)
                self.assertEqual([call[0] for call in fake.calls[-2:]], ["load_rgb", "detect"])

    def test_corrupt_image_is_a_read_error(self):
        """PY-04: no partial descriptor is returned on load failure."""
        fake = FakeDlib()
        fake.fail_at = "load_rgb"
        embedder = self.make_embedder(fake)
        with self.assertRaises(FaceEmbeddingError) as caught:
            embedder.embed_image(Path("corrupt.jpg"))
        self.assertEqual(caught.exception.code, "IMAGE_READ_ERROR")
        self.assertEqual(fake.calls[-1], ("load_rgb", "corrupt.jpg"))

    def test_model_pipeline_failures_are_typed(self):
        """PY-04: detector, landmarks, alignment and network failures."""
        for stage in ("detect", "predict", "chip", "descriptor"):
            fake = FakeDlib()
            fake.fail_at = stage
            embedder = self.make_embedder(fake)
            with self.subTest(stage=stage):
                with self.assertRaises(FaceEmbeddingError) as caught:
                    embedder.embed_image(Path("input.jpg"))
                self.assertEqual(caught.exception.code, "MODEL_ERROR")
                self.assertEqual(fake.calls[-1][0], stage)

    def test_invalid_descriptor_is_rejected(self):
        """PY-05: no 127/129/nonfinite vector becomes a search record."""
        for values in ([0.0] * 127, [0.0] * 129, [math.nan] + [0.0] * 127, [math.inf] + [0.0] * 127):
            fake = FakeDlib()
            fake.descriptor = values
            embedder = self.make_embedder(fake)
            with self.subTest(length=len(values), first=values[0]):
                with self.assertRaises(FaceEmbeddingError) as caught:
                    embedder.embed_image(Path("input.jpg"))
                self.assertEqual(caught.exception.code, "INVALID_EMBEDDING")

    def test_model_initialization_failure_publishes_no_embedder(self):
        for stage in ("init_detector", "init_predictor", "init_recognizer"):
            fake = FakeDlib()
            fake.fail_at = stage
            with self.subTest(stage=stage):
                with self.assertRaises(FaceEmbeddingError) as caught:
                    self.make_embedder(fake)
                self.assertEqual(caught.exception.code, "MODEL_ERROR")

        with mock.patch("python.face_embedding.importlib.import_module", side_effect=ImportError("dlib absent")):
            with self.assertRaises(FaceEmbeddingError) as caught:
                DlibFaceEmbedder(Path("five_point.dat"), Path("resnet.dat"))
            self.assertEqual(caught.exception.code, "MODEL_ERROR")


if __name__ == "__main__":
    unittest.main()
