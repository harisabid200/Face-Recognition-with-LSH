"""Backend compatibility tests; hashes below describe synthetic fixture bytes only."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from python import embedding_backends as backends
from python.embedding_profile import checked_profile, profile_version, FACENET_PREPROCESSING
from python.project_config import ROOT, ConfigError, load_config


def facenet_profile():
    return {"backend": "facenet128", "model_id": "20170512-110547", "dimension": 128,
            "runtime_version": "2.21.0", "dlib_version": "20.0.1",
            "preprocessing": FACENET_PREPROCESSING,
            "landmark_sha256": "a" * 64, "recognition_sha256": "b" * 64}


class BackendTests(unittest.TestCase):
    def setUp(self):
        pin = patch.object(backends, "FACENET_GRAPH_SHA256", "b" * 64)
        pin.start()
        self.addCleanup(pin.stop)

    def test_legacy_and_native128_profiles_remain_distinct(self):
        legacy = {k: facenet_profile()[k] for k in ("dlib_version", "landmark_sha256", "recognition_sha256")}
        self.assertEqual(profile_version(legacy), 1)
        self.assertEqual(profile_version(facenet_profile()), 2)
        for changes in ({"dimension": 512}, {"dimension": True}, {"backend": "facenet512"},
                        {"preprocessing": "unknown"}, {"recognition_sha256": "not a hash"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                checked_profile({**facenet_profile(), **changes})

    def test_config_accepts_version2_and_defaults_legacy_to_dlib(self):
        self.assertEqual(load_config(ROOT / "project.example.json").embedding_backend, "dlib")
        self.assertEqual(load_config(ROOT / "project.facenet.example.json").embedding_backend, "facenet128")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            values = json.loads((ROOT / "project.facenet.example.json").read_text())
            for invalid in ("facenet512", None, [], True):
                path.write_text(json.dumps({**values, "embedding_backend": invalid}))
                with self.assertRaises(ConfigError):
                    load_config(path)

    def test_same_dimension_wrong_gallery_is_rejected(self):
        legacy = {k: facenet_profile()[k] for k in ("dlib_version", "landmark_sha256", "recognition_sha256")}
        with patch("python.embedding_artifacts.read_artifacts", return_value=({"model": legacy}, {})):
            with self.assertRaisesRegex(ValueError, "do not match"):
                backends.require_gallery_profile(Path("old_dlib_bundle"), facenet_profile())
        with patch("python.embedding_artifacts.read_artifacts", return_value=({"model": facenet_profile()}, {})):
            self.assertEqual(backends.require_gallery_profile(Path("facenet_bundle"), facenet_profile())["model"], facenet_profile())

    def test_weight_changes_and_duplicate_profile_keys_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            model = Path(directory) / "model.pb"
            landmark = Path(directory) / "landmark.dat"
            profile = model.with_suffix(".profile.json")
            profile.write_text(json.dumps(facenet_profile()))
            with patch.object(backends, "MODEL_HASHES", {"shape_predictor_5_face_landmarks.dat": "a" * 64}), \
                    patch.object(backends, "file_hash", side_effect=["a" * 64, "b" * 64]):
                self.assertEqual(backends.model_profile("facenet128", landmark, model, require_runtime=False), facenet_profile())
            with patch.object(backends, "MODEL_HASHES", {"shape_predictor_5_face_landmarks.dat": "a" * 64}), \
                    patch.object(backends, "file_hash", side_effect=["a" * 64, "c" * 64]):
                with self.assertRaisesRegex(ValueError, "weights differ"):
                    backends.model_profile("facenet128", landmark, model, require_runtime=False)
            profile.write_text('{"backend":"facenet128","backend":"dlib"}')
            with patch.object(backends, "MODEL_HASHES", {"shape_predictor_5_face_landmarks.dat": "a" * 64}), \
                    patch.object(backends, "file_hash", side_effect=["a" * 64, "b" * 64]):
                with self.assertRaisesRegex(ValueError, "duplicate"):
                    backends.model_profile("facenet128", landmark, model, require_runtime=False)

    def test_changed_graph_and_matching_sidecar_cannot_replace_pinned_model(self):
        with tempfile.TemporaryDirectory() as directory:
            model = Path(directory) / "model.pb"
            model.with_suffix(".profile.json").write_text(json.dumps(
                {**facenet_profile(), "recognition_sha256": "c" * 64}))
            with patch.object(backends, "MODEL_HASHES", {"shape_predictor_5_face_landmarks.dat": "a" * 64}), \
                    patch.object(backends, "file_hash", side_effect=["a" * 64, "c" * 64]):
                with self.assertRaisesRegex(ValueError, "recorded original graph"):
                    backends.model_profile("facenet128", Path(directory) / "landmark.dat", model,
                                           require_runtime=False)
