"""The approved D-035 image-to-128-D path shared by gallery and query images."""

import importlib
from pathlib import Path

from .embedding_validation import EmbeddingValidationError, validate_embedding


class FaceEmbeddingError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


class DlibFaceEmbedder:
    """Load the approved dlib models once; generate a fresh vector per image path."""

    def __init__(self, landmark_model_path: Path, recognition_model_path: Path, *, dlib_module=None):
        try:
            module = dlib_module if dlib_module is not None else importlib.import_module("dlib")
            detector = module.get_frontal_face_detector()
            predictor = module.shape_predictor(str(landmark_model_path))
            recognizer = module.face_recognition_model_v1(str(recognition_model_path))
        except Exception as error:
            raise FaceEmbeddingError("MODEL_ERROR", "face model initialization failed") from error

        self._module = module
        self._detector = detector
        self._predictor = predictor
        self._recognizer = recognizer

    def embed_image(self, image_path: Path) -> tuple[float, ...]:
        """Return one descriptor or a typed D-035 image/model failure."""
        try:
            image = self._module.load_rgb_image(str(image_path))
        except Exception as error:
            raise FaceEmbeddingError("IMAGE_READ_ERROR", "image could not be read as RGB") from error

        try:
            detections = self._detector(image, 1)
            face_count = len(detections)
        except Exception as error:
            raise FaceEmbeddingError("MODEL_ERROR", "face detection failed") from error

        if face_count == 0:
            raise FaceEmbeddingError("NO_FACE", "no face detected")
        if face_count != 1:
            raise FaceEmbeddingError("MULTIPLE_FACES", "more than one face detected")

        try:
            shape = self._predictor(image, detections[0])
            chip = self._module.get_face_chip(image, shape, size=150, padding=0.25)
            descriptor = self._recognizer.compute_face_descriptor(chip, 0)
        except Exception as error:
            raise FaceEmbeddingError("MODEL_ERROR", "face alignment or recognition failed") from error

        try:
            return validate_embedding(descriptor)
        except EmbeddingValidationError as error:
            raise FaceEmbeddingError("INVALID_EMBEDDING", "face descriptor is not 128 finite values") from error
