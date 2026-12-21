"""Stage 5 Task 2: requested predicted groups gate worker readiness."""

import subprocess
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKER = ROOT / "sfr_worker.exe"
FAILURE_WORKER = ROOT / "tests" / "bin" / "test_worker_group_failure.exe"
TEST_TEMP_ROOT = ROOT / "local_assets" / "test_artifacts"
KEY = "a" * 64


@contextmanager
def two_face_gallery():
    TEST_TEMP_ROOT.mkdir(parents=True, exist_ok=True)
    vector = ",".join(["1"] + ["0"] * 127)
    data = (f"SFRGALLERY,1,128,2\n{'0' * 64},{vector}\n{'1' * 64},{vector}\n").encode("ascii")
    with tempfile.NamedTemporaryFile(dir=TEST_TEMP_ROOT, suffix=".csv", delete=False) as handle:
        handle.write(data)
        path = Path(handle.name)
    try:
        yield path
    finally:
        path.unlink(missing_ok=True)


def worker_args(executable, gallery):
    return [str(executable), "--gallery", str(gallery), "--k", "4", "--l", "2", "--seed", "1"]


class WorkerTauTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not WORKER.is_file() or not FAILURE_WORKER.is_file():
            raise RuntimeError("build-worker and build-worker-group-failure are required")

    def test_valid_tau_boundaries_build_before_ready(self):
        with two_face_gallery() as gallery:
            for tau in ("-1", "0", "1", "0.5", "-0.5", "00.500"):
                args = worker_args(WORKER, gallery) + ["--tau", tau, "--gallery-key", KEY]
                result = subprocess.run(args, input=b"QUIT\n", capture_output=True, timeout=15)
                self.assertEqual(result.returncode, 0, (tau, result.stderr))
                self.assertEqual(result.stdout.decode("ascii").splitlines(), ["READY,1,2", "BYE,1"])
                self.assertEqual(result.stderr, b"")

    def test_invalid_tau_grammar_or_range_never_sends_ready(self):
        with two_face_gallery() as gallery:
            for tau in ("NaN", "inf", "1.1", "-1.1", "+0.5", ".5", "0.",
                        "1e-2", " 0.5", "0,5", "", "-", "2", "0.5x",
                        "1.000000000000000000000000000001",
                        "-1.000000000000000000000000000001",
                        "0." + "0" * 400 + "1"):
                args = worker_args(WORKER, gallery) + ["--tau", tau, "--gallery-key", KEY]
                result = subprocess.run(args, input=b"QUIT\n", capture_output=True, timeout=15)
                self.assertNotEqual(result.returncode, 0, tau)
                self.assertEqual(result.stdout, b"", tau)
                self.assertNotEqual(result.stderr, b"", tau)

    def test_missing_duplicate_or_malformed_key_is_rejected(self):
        with two_face_gallery() as gallery:
            base = worker_args(WORKER, gallery)
            bad_suffixes = (
                ["--tau", "0.5"],
                ["--gallery-key", KEY],
                ["--tau", "0.5", "--gallery-key", ""],
                ["--tau", "0.5", "--gallery-key", KEY[:-1]],
                ["--tau", "0.5", "--gallery-key", "A" + KEY[1:]],
                ["--tau", "0.5", "--gallery-key", KEY + "a"],
                ["--tau", "0.5", "--tau", "0.6"],
                ["--gallery-key", KEY, "--gallery-key", KEY],
            )
            for suffix in bad_suffixes:
                result = subprocess.run(base + suffix, input=b"QUIT\n", capture_output=True, timeout=15)
                self.assertNotEqual(result.returncode, 0, suffix)
                self.assertEqual(result.stdout, b"", suffix)
                self.assertNotEqual(result.stderr, b"", suffix)

    def test_requested_component_build_failure_prevents_ready(self):
        with two_face_gallery() as gallery:
            args = worker_args(FAILURE_WORKER, gallery) + ["--tau", "1", "--gallery-key", KEY]
            result = subprocess.run(args, input=b"QUIT\n", capture_output=True, timeout=15)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, b"")
            self.assertIn(b"component build failed", result.stderr)


if __name__ == "__main__":
    unittest.main()
