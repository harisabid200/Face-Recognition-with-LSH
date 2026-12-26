"""Native-128 adapter tests using synthetic pixels and a fake TensorFlow graph."""

from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import Mock

import numpy as np

from python.facenet_embedding import FaceNetFaceEmbedder
from python.face_embedding import FaceEmbeddingError
from tests.test_face_embedding import FakeDlib


class FakeTensor:
    def __init__(self, shape, dtype="float32"):
        self.shape = SimpleNamespace(as_list=lambda: shape)
        self.dtype = dtype


def fake_tensorflow(dimension=128):
    tensors = {"input:0": FakeTensor([None, 160, 160, 3]),
               "embeddings:0": FakeTensor([None, dimension]),
               "phase_train:0": FakeTensor([], "bool")}
    graph = SimpleNamespace(as_default=lambda: nullcontext(),
                            get_tensor_by_name=lambda name: tensors[name])
    session = Mock()
    session.run.return_value = np.ones((1, 128), dtype=np.float32) / np.sqrt(128)
    return SimpleNamespace(
        Graph=lambda: graph, import_graph_def=Mock(), bool="bool", float32="float32",
        compat=SimpleNamespace(v1=SimpleNamespace(
            GraphDef=lambda: SimpleNamespace(ParseFromString=Mock()),
            Session=Mock(return_value=session), ConfigProto=Mock())),
        tensors=tensors, session=session)


class FaceNetAdapterTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="sfr_facenet_")
        self.addCleanup(self.directory.cleanup)
        self.model = Path(self.directory.name) / "model.pb"
        self.model.write_bytes(b"synthetic graph, not real model weights")
        self.dlib = FakeDlib()
        self.chip = np.arange(160 * 160 * 3, dtype=np.float32).reshape(160, 160, 3) % 255
        self.dlib.get_face_chip = Mock(return_value=self.chip)
        self.tf = fake_tensorflow()

    def embedder(self):
        instance = FaceNetFaceEmbedder(Path("landmark.dat"), self.model,
                                      dlib_module=self.dlib, tensorflow_module=self.tf)
        self.addCleanup(instance.close)
        return instance

    def test_fresh_gallery_and_query_inference_share_one_cpu_session(self):
        instance = self.embedder()
        first = instance.embed_image(Path("gallery.jpg"))
        second = instance.embed_image(Path("query.jpg"))
        self.assertEqual(len(first), 128)
        self.assertEqual(first, second)
        self.assertEqual(self.tf.session.run.call_count, 2)
        self.tf.compat.v1.Session.assert_called_once()
        self.tf.compat.v1.ConfigProto.assert_called_once_with(device_count={"GPU": 0})
        self.dlib.get_face_chip.assert_called_with("rgb_image", "five_points", size=160, padding=0.25)
        feed = self.tf.session.run.call_args.kwargs["feed_dict"]
        pixels = feed[self.tf.tensors["input:0"]]
        self.assertEqual(pixels.shape, (1, 160, 160, 3))
        self.assertAlmostEqual(float(pixels.mean()), 0, places=6)
        self.assertAlmostEqual(float(pixels.std()), 1, places=6)
        self.assertIs(feed[self.tf.tensors["phase_train:0"]], False)
        instance.close()
        instance.close()
        self.tf.session.close.assert_called_once()
        with self.assertRaises(FaceEmbeddingError):
            instance.embed_image(Path("closed.jpg"))

    def test_constant_pixels_prewhiten_without_dividing_by_zero(self):
        self.dlib.get_face_chip.return_value = np.zeros((160, 160, 3), dtype=np.uint8)
        self.embedder().embed_image(Path("constant.jpg"))
        pixels = self.tf.session.run.call_args.kwargs["feed_dict"][self.tf.tensors["input:0"]]
        self.assertTrue(np.isfinite(pixels).all())
        self.assertTrue((pixels == 0).all())

    def test_rejects_512_graph_before_creating_session(self):
        self.tf = fake_tensorflow(dimension=512)
        with self.assertRaises(FaceEmbeddingError) as caught:
            self.embedder()
        self.assertEqual(caught.exception.code, "MODEL_ERROR")
        self.tf.compat.v1.Session.assert_not_called()

    def test_legacy_unknown_input_and_phase_rank_preserve_native_output_check(self):
        self.tf.tensors["input:0"].shape.as_list = Mock(side_effect=ValueError("unknown rank"))
        self.tf.tensors["phase_train:0"].shape.as_list = Mock(side_effect=ValueError("unknown rank"))
        self.assertEqual(len(self.embedder().embed_image(Path("legacy.jpg"))), 128)

    def test_known_incompatible_rgb_input_is_rejected(self):
        self.tf.tensors["input:0"].shape.as_list = lambda: [None, 512, 512, 3]
        with self.assertRaises(FaceEmbeddingError):
            self.embedder()
        self.tf.compat.v1.Session.assert_not_called()

    def test_rejects_invalid_output_without_truncation(self):
        instance = self.embedder()
        for output in (np.ones((1, 512)), np.zeros((1, 128)),
                       np.full((1, 128), np.nan), np.full((1, 128), np.inf)):
            with self.subTest(shape=output.shape):
                self.tf.session.run.return_value = output
                with self.assertRaises(FaceEmbeddingError) as caught:
                    instance.embed_image(Path("invalid.jpg"))
                self.assertEqual(caught.exception.code, "INVALID_EMBEDDING")

    def test_image_policy_rejects_before_inference(self):
        instance = self.embedder()
        for count, expected in ((0, "NO_FACE"), (2, "MULTIPLE_FACES")):
            self.dlib.face_count = count
            with self.assertRaises(FaceEmbeddingError) as caught:
                instance.embed_image(Path("faces.jpg"))
            self.assertEqual(caught.exception.code, expected)
        self.dlib.fail_at = "load_rgb"
        with self.assertRaises(FaceEmbeddingError) as caught:
            instance.embed_image(Path("corrupt.jpg"))
        self.assertEqual(caught.exception.code, "IMAGE_READ_ERROR")
        self.tf.session.run.assert_not_called()

    def test_inference_failure_has_typed_error_and_session_can_close(self):
        instance = self.embedder()
        self.tf.session.run.side_effect = RuntimeError("synthetic inference failure")
        with self.assertRaises(FaceEmbeddingError) as caught:
            instance.embed_image(Path("query.jpg"))
        self.assertEqual(caught.exception.code, "MODEL_ERROR")
        instance.close()
        self.tf.session.close.assert_called_once()
