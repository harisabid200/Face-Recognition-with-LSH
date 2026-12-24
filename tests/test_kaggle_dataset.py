"""Offline acquisition and archive boundary tests; no Kaggle credentials/network."""

from pathlib import Path
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

from python import kaggle_dataset as setup


class KaggleSetupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="sfr_kaggle_")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def archive(self, name="archive.zip", entries=None):
        path = self.root / name
        with zipfile.ZipFile(path, "w") as archive:
            for filename, value in (entries or {"list_eval_partition.csv": "fixture"}).items():
                archive.writestr(filename, value)
        return path

    def manifest(self):
        return SimpleNamespace(source_csv_sha256="a" * 64, combined_sha256="b" * 64,
                               gallery=(1, 2), validation=(3,), test=(4,))

    def test_explicit_consent_and_no_overwrite_before_network(self):
        with self.assertRaises(setup.DatasetSetupError):
            setup.acquire(self.root / "new")
        with self.assertRaises(setup.DatasetSetupError):
            setup.acquire(self.root, accept_terms=True)

    def test_local_zip_validated_then_published_with_receipt(self):
        archive = self.archive(entries={"list_eval_partition.csv": "fixture", "images/a.jpg": "image"})
        target = self.root / "dataset"
        with patch.object(setup, "build_celeba_manifest", return_value=self.manifest()) as check:
            self.assertEqual(setup.acquire(target, accept_terms=True, archive=archive), target)
        check.assert_called_once()
        self.assertEqual((target / "images/a.jpg").read_text(), "image")
        self.assertTrue((target / "sfr_download_receipt.json").is_file())
        self.assertTrue(archive.is_file())

    def test_provider_failure_does_not_publish_or_expose_credentials(self):
        with patch.object(setup, "kaggle_executable", return_value="kaggle"):
            with self.assertRaises(setup.DatasetSetupError) as error:
                setup.acquire(self.root / "dataset", accept_terms=True,
                              runner=lambda *a, **k: SimpleNamespace(returncode=1, stderr=b"secret"))
        self.assertNotIn("secret", str(error.exception))
        self.assertFalse((self.root / "dataset").exists())

    def test_download_uses_selected_source_and_no_shell(self):
        def fake_run(arguments, **options):
            folder = Path(arguments[-1])
            with zipfile.ZipFile(folder / "celeba.zip", "w") as zipped:
                zipped.writestr("list_eval_partition.csv", "fixture")
            self.assertIn(setup.DATASET, arguments)
            self.assertNotIn("shell", options)
            return SimpleNamespace(returncode=0)
        with patch.object(setup, "kaggle_executable", return_value="kaggle"), \
                patch.object(setup, "build_celeba_manifest", return_value=self.manifest()):
            setup.acquire(self.root / "dataset", accept_terms=True, runner=fake_run)

    def test_traversal_absolute_and_symlink_entries_are_rejected(self):
        for i, name in enumerate(("../escape", "/absolute", "C:/drive", "..\\escape", "CON", "a/../b", "file. ")):
            with self.subTest(name=name), self.assertRaises(setup.DatasetSetupError):
                setup.extract_checked(self.archive(str(i) + ".zip", {name: "bad"}), self.root / str(i))
        path = self.root / "symlink.zip"
        with zipfile.ZipFile(path, "w") as zipped:
            info = zipfile.ZipInfo("link")
            info.create_system = 3
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
            zipped.writestr(info, "target")
        with self.assertRaises(setup.DatasetSetupError):
            setup.extract_checked(path, self.root / "symlink")

    def test_invalid_frozen_source_never_published(self):
        with patch.object(setup, "build_celeba_manifest", side_effect=ValueError("wrong version")):
            with self.assertRaises(setup.DatasetSetupError):
                setup.acquire(self.root / "dataset", accept_terms=True, archive=self.archive())
        self.assertFalse((self.root / "dataset").exists())

    def test_missing_cli_fails_before_creating_download_directory(self):
        with patch.object(setup, "kaggle_executable", return_value=None):
            with self.assertRaisesRegex(setup.DatasetSetupError, "CLI is missing"):
                setup.acquire(self.root / "nested" / "dataset", accept_terms=True)
        self.assertFalse((self.root / "nested").exists())


if __name__ == "__main__":
    unittest.main()
