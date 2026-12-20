"""Bounded real-dlib smoke checks using the approved frozen CelebA slice."""

import math
import os
import tempfile
import unittest
from pathlib import Path

from python.celeba_manifest import build_celeba_manifest
from python.face_embedding import DlibFaceEmbedder, FaceEmbeddingError


@unittest.skipUnless(os.environ.get("RUN_DLIB_REAL_TESTS") == "1", "real dlib assets are opt-in")
class RealDlibEmbeddingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        dataset_root = os.environ.get("CELEBA_DATASET_ROOT")
        if not dataset_root:
            raise RuntimeError("CELEBA_DATASET_ROOT is required for real dlib tests")

        cls.dataset_root = Path(dataset_root)
        cls.manifest = build_celeba_manifest(cls.dataset_root)
        cls.model_root = Path(__file__).resolve().parents[1] / "local_assets" / "models"
        cls.embedder = DlibFaceEmbedder(
            cls.model_root / "shape_predictor_5_face_landmarks.dat",
            cls.model_root / "dlib_face_recognition_resnet_model_v1.dat",
        )

    def test_one_repeatable_real_descriptor_per_frozen_split(self):
        """PY-01/06: identical model path for image-disjoint gallery and queries."""
        for split in ("gallery", "validation", "test"):
            accepted = None
            attempts = []
            for entry in getattr(self.manifest, split)[:10]:
                image_path = self.dataset_root / entry.image_ref
                try:
                    descriptor = self.embedder.embed_image(image_path)
                except FaceEmbeddingError as error:
                    attempts.append((entry.face_id, entry.image_ref, error.code))
                    print(f"REAL_DLIB_PROBE {split} {entry.face_id} {entry.image_ref} {error.code}")
                    continue

                self.assertEqual(len(descriptor), 128)
                self.assertTrue(all(math.isfinite(value) for value in descriptor))
                repeated = self.embedder.embed_image(image_path)
                self.assertEqual(descriptor, repeated)
                accepted = entry
                attempts.append((entry.face_id, entry.image_ref, "ACCEPTED"))
                print(f"REAL_DLIB_PROBE {split} {entry.face_id} {entry.image_ref} ACCEPTED")
                break

            self.assertIsNotNone(accepted, f"{split} had no accepted image in first 10: {attempts}")

    def test_corrupt_local_image_has_typed_read_error(self):
        """PY-04: a bad local file never yields a partial descriptor."""
        artifact_root = self.model_root.parent / "test_artifacts"
        artifact_root.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=artifact_root, suffix=".jpg", delete=False) as handle:
            handle.write(b"corrupt image bytes")
            image_path = Path(handle.name)

        try:
            with self.assertRaises(FaceEmbeddingError) as caught:
                self.embedder.embed_image(image_path)
            self.assertEqual(caught.exception.code, "IMAGE_READ_ERROR")
        finally:
            image_path.unlink()


if __name__ == "__main__":
    unittest.main()
