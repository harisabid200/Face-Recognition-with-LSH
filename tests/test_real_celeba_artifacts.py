"""Opt-in PY-14 verification of the published frozen CelebA artifact bundle."""

import os
import subprocess
import unittest
from pathlib import Path

from python.celeba_manifest import build_celeba_manifest
from python.embedding_artifacts import read_artifacts


ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "local_assets" / "derived" / "celeba_d037_dlib2001_v1"
IMPORTER = ROOT / "tests" / "bin" / "check_real_gallery_import.exe"


@unittest.skipUnless(os.environ.get("RUN_CELEBA_ARTIFACT_TESTS") == "1", "real artifacts are opt-in")
class RealCelebaArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        dataset_root = os.environ.get("CELEBA_DATASET_ROOT")
        if not dataset_root:
            raise RuntimeError("CELEBA_DATASET_ROOT is required for real artifact tests")
        cls.manifest = build_celeba_manifest(Path(dataset_root))
        cls.audit, cls.parsed = read_artifacts(RUN, cls.manifest)

    def test_complete_frozen_selection_and_persisted_vectors(self):
        self.assertEqual(
            tuple(self.audit["splits"][split]["selected"] for split in ("gallery", "validation", "test")),
            (8000, 1000, 1000),
        )
        self.assertEqual(
            sum(self.audit["splits"][split]["accepted"] for split in ("gallery", "validation", "test")),
            9688,
        )
        for split in ("gallery", "validation", "test"):
            block = self.audit["splits"][split]
            self.assertEqual(block["accepted"] + block["rejected"], block["selected"])
            self.assertEqual(len(self.parsed[split][0]), block["accepted"])
            self.assertGreater(block["accepted"], 0)

    def test_production_cpp_importer_reads_real_gallery(self):
        self.assertTrue(IMPORTER.is_file(), "build with mingw32-make build-real-gallery-import")
        ids = self.parsed["gallery"][0]
        result = subprocess.run(
            [str(IMPORTER)], input=(RUN / "gallery.csv").read_bytes(), capture_output=True, timeout=120
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode("ascii", errors="replace"))
        self.assertEqual(
            result.stdout.decode("ascii").splitlines(),
            [f"SFRIMPORT,{len(ids)},{ids[0]},{ids[-1]}"],
        )


if __name__ == "__main__":
    unittest.main()
