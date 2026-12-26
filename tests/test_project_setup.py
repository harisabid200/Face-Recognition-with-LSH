"""Portable config/launcher boundaries without downloads or model inference."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from python import project
from python.project_config import ROOT, ConfigError, initialize, load_config


class PortableSetupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="sfr_setup_")
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.config_path = self.folder / "project.local.json"
        initialize(self.config_path)

    def test_relative_paths_and_existing_configuration_are_preserved(self):
        config = load_config(self.config_path)
        self.assertEqual(config.dataset_root, self.folder / "local_assets" / "datasets" / "celeba")
        self.assertEqual(config.worker, self.folder / "sfr_worker.exe")
        with self.assertRaises(FileExistsError):
            initialize(self.config_path)

    def test_invalid_or_secret_config_fields_are_rejected(self):
        original = json.loads(self.config_path.read_text())
        for change in ({"k": 0}, {"port": 65536}, {"seed": True},
                       {"dataset_root": "\x00"}, {"kaggle_token": "never store this"}):
            with self.subTest(change=list(change)):
                self.config_path.write_text(json.dumps({**original, **change}))
                with self.assertRaises(ConfigError):
                    load_config(self.config_path)

    def test_run_delegates_configured_paths_and_explicit_demo_settings(self):
        config = load_config(self.config_path)
        with patch.object(project, "doctor", return_value={"ready_to_run": True}), \
                patch("python.run_api.main") as run:
            project.launch(config)
        arguments = run.call_args.args[0]
        self.assertEqual(arguments[arguments.index("--image-root") + 1], str(config.dataset_root))
        self.assertEqual(arguments[arguments.index("--k") + 1], "4")
        self.assertEqual(arguments[arguments.index("--port") + 1], "8000")
        self.assertNotIn("--host", arguments)
        self.assertTrue(config.query_temp_dir.is_dir())

    def test_prepare_reuses_verified_bundle_without_inference(self):
        config = load_config(self.config_path)
        config.artifact_dir.mkdir(parents=True)
        model = {"dlib_version": "20.0.1", "landmark_sha256": "a" * 64,
                 "recognition_sha256": "b" * 64}
        with patch("python.embedding_artifacts.read_artifacts", return_value=({"model": model}, {})) as read, \
                patch.object(project, "configured_profile", return_value=model), \
                patch.object(project.subprocess, "run") as spawn:
            project.prepare(config)
        read.assert_called_once_with(config.artifact_dir)
        spawn.assert_not_called()

    def test_prepare_rejects_a_different_models_existing_bundle(self):
        config = load_config(self.config_path)
        config.artifact_dir.mkdir(parents=True)
        with patch("python.embedding_artifacts.read_artifacts", return_value=({"model": {}}, {})), \
                patch.object(project, "configured_profile", return_value={"backend": "facenet128"}), \
                patch.object(project.subprocess, "run") as spawn:
            with self.assertRaisesRegex(ConfigError, "different embedding"):
                project.prepare(config)
        spawn.assert_not_called()

    def test_example_contains_no_machine_specific_path(self):
        values = json.loads((ROOT / "project.example.json").read_text())
        self.assertTrue(all(not Path(values[k]).is_absolute()
                            for k in ("dataset_root", "artifact_dir", "model_dir", "worker", "query_temp_dir")))


if __name__ == "__main__":
    unittest.main()
