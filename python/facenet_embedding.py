"""Optional native-128 FaceNet graph adapter; all weights are supplied locally."""

import importlib
from pathlib import Path

from .embedding_validation import validate_embedding
from .face_embedding import FaceEmbeddingError


def _compatible_input_shape(tensor, expected):
    """Legacy input/phase tensors may omit rank; concrete feeds remain fixed."""
    try:
        declared = tensor.shape.as_list()
    except ValueError:
        return True
    return len(declared) == len(expected) and all(
        actual is None or actual == wanted for actual, wanted in zip(declared, expected))


class FaceNetFaceEmbedder:
    """Use dlib five-point alignment and a frozen TensorFlow inference graph."""

    def __init__(self, landmark_model_path, recognition_model_path, *,
                 dlib_module=None, tensorflow_module=None):
        self._session = None
        try:
            self._np = importlib.import_module("numpy")
            self._dlib = dlib_module if dlib_module is not None else importlib.import_module("dlib")
            tf = tensorflow_module if tensorflow_module is not None else importlib.import_module("tensorflow")
            self._detector = self._dlib.get_frontal_face_detector()
            self._predictor = self._dlib.shape_predictor(str(landmark_model_path))
            graph_def = tf.compat.v1.GraphDef()
            graph_def.ParseFromString(Path(recognition_model_path).read_bytes())
            graph = tf.Graph()
            with graph.as_default():
                tf.import_graph_def(graph_def, name="")
            self._input = graph.get_tensor_by_name("input:0")
            self._output = graph.get_tensor_by_name("embeddings:0")
            self._phase = graph.get_tensor_by_name("phase_train:0")
            if (not _compatible_input_shape(self._input, [1, 160, 160, 3]) or
                    self._output.shape.as_list() != [None, 128] or
                    not _compatible_input_shape(self._phase, []) or self._phase.dtype != tf.bool):
                raise ValueError("FaceNet graph must natively accept RGB160 and output 128 values")
            if self._input.dtype != tf.float32 or self._output.dtype != tf.float32:
                raise ValueError("FaceNet graph has unexpected tensor types")
            self._session = tf.compat.v1.Session(
                graph=graph, config=tf.compat.v1.ConfigProto(device_count={"GPU": 0}))
        except Exception as error:
            self.close()
            raise FaceEmbeddingError("MODEL_ERROR", "local native-128 FaceNet initialization failed") from error

    def embed_image(self, image_path):
        if self._session is None:
            raise FaceEmbeddingError("MODEL_ERROR", "FaceNet session is closed")
        try:
            image = self._dlib.load_rgb_image(str(image_path))
        except Exception as error:
            raise FaceEmbeddingError("IMAGE_READ_ERROR", "image could not be read as RGB") from error
        try:
            detections = self._detector(image, 1)
        except Exception as error:
            raise FaceEmbeddingError("MODEL_ERROR", "face detection failed") from error
        if len(detections) == 0:
            raise FaceEmbeddingError("NO_FACE", "no face detected")
        if len(detections) != 1:
            raise FaceEmbeddingError("MULTIPLE_FACES", "more than one face detected")
        try:
            shape = self._predictor(image, detections[0])
            chip = self._dlib.get_face_chip(image, shape, size=160, padding=0.25)
            pixels = self._np.asarray(chip, dtype=self._np.float32)
            if pixels.shape != (160, 160, 3) or not self._np.isfinite(pixels).all():
                raise ValueError("invalid aligned RGB chip")
            # Per-image prewhitening, shared exactly by gallery and runtime queries.
            scale = max(float(pixels.std()), 1.0 / self._np.sqrt(pixels.size))
            standardized = (pixels - pixels.mean()) / scale
            result = self._session.run(self._output, feed_dict={
                self._input: standardized[self._np.newaxis, ...], self._phase: False})
        except Exception as error:
            raise FaceEmbeddingError("MODEL_ERROR", "FaceNet alignment or inference failed") from error
        try:
            if self._np.shape(result) != (1, 128):
                raise ValueError("unexpected FaceNet output shape")
            values = validate_embedding(result[0])
            if not any(values):
                raise ValueError("zero FaceNet descriptor")
            return values
        except (TypeError, ValueError) as error:
            raise FaceEmbeddingError("INVALID_EMBEDDING", "FaceNet descriptor is not 128 finite nonzero values") from error

    def close(self):
        if self._session is not None:
            session, self._session = self._session, None
            session.close()
