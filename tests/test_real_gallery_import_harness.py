"""One-shot Stage 4 check of the production C++ gallery importer."""

import subprocess
import unittest
from pathlib import Path


EXECUTABLE = Path(__file__).resolve().parents[1] / "tests" / "bin" / "check_real_gallery_import.exe"


class RealGalleryImportHarnessTests(unittest.TestCase):
    def test_count_and_endpoint_ids_from_valid_csv(self):
        self.assertTrue(EXECUTABLE.is_file(), "build with mingw32-make build-real-gallery-import")
        first = "0" * 64
        last = "f" * 64
        row = ",".join(["1"] * 128)
        csv_bytes = (f"SFRGALLERY,1,128,2\n{first},{row}\n{last},{row}\n").encode("ascii")
        result = subprocess.run([str(EXECUTABLE)], input=csv_bytes, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr.decode("ascii", errors="replace"))
        self.assertEqual(result.stdout.decode("ascii").splitlines(), [f"SFRIMPORT,2,{first},{last}"])

    def test_malformed_csv_does_not_report_success(self):
        self.assertTrue(EXECUTABLE.is_file(), "build with mingw32-make build-real-gallery-import")
        result = subprocess.run(
            [str(EXECUTABLE)], input=b"SFRGALLERY,1,128,1\n", capture_output=True, timeout=10
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")


if __name__ == "__main__":
    unittest.main()
