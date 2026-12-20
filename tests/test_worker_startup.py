"""Stage 5 Task 1: persistent worker startup and READY/QUIT boundary."""

import os
import queue
import subprocess
import tempfile
import threading
import unittest
from contextlib import contextmanager
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKER = ROOT / "sfr_worker.exe"
REAL_GALLERY = ROOT / "local_assets" / "derived" / "celeba_d037_dlib2001_v1" / "gallery.csv"
TEST_TEMP_ROOT = ROOT / "local_assets" / "test_artifacts"


def gallery_bytes(values=None):
    if values is None:
        return b"SFRGALLERY,1,128,0\n"
    row = ",".join(str(value) for value in values)
    return (f"SFRGALLERY,1,128,1\n{'0' * 64},{row}\n").encode("ascii")


def run_worker(path, data=b"QUIT\n", extra=None, timeout=15):
    args = [str(WORKER), "--gallery", str(path), "--k", "4", "--l", "2", "--seed", "1"]
    if extra is not None:
        args = extra
    return subprocess.run(args, input=data, capture_output=True, timeout=timeout)


@contextmanager
def local_gallery():
    with tempfile.NamedTemporaryFile(dir=TEST_TEMP_ROOT, suffix=".csv", delete=False) as handle:
        path = Path(handle.name)
    try:
        yield path
    finally:
        path.unlink(missing_ok=True)


class WorkerStartupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not WORKER.is_file():
            raise RuntimeError("build with mingw32-make build-worker")
        TEST_TEMP_ROOT.mkdir(parents=True, exist_ok=True)

    def test_ready_only_after_valid_import_and_index_then_clean_quit(self):
        with local_gallery() as gallery:
            gallery.write_bytes(gallery_bytes([1] + [0] * 127))
            result = run_worker(gallery)
            self.assertEqual(result.returncode, 0, result.stderr.decode("ascii", errors="replace"))
            self.assertEqual(result.stdout.decode("ascii").splitlines(), ["READY,1,1", "BYE,1"])
            self.assertEqual(result.stderr, b"")

    def test_ready_is_flushed_while_same_process_remains_live(self):
        with local_gallery() as gallery:
            gallery.write_bytes(gallery_bytes([1] + [0] * 127))
            process = subprocess.Popen(
                [str(WORKER), "--gallery", str(gallery), "--k", "4", "--l", "2", "--seed", "1"],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            lines = queue.Queue()
            reader = threading.Thread(target=lambda: lines.put(process.stdout.readline()), daemon=True)
            reader.start()
            try:
                self.assertEqual(lines.get(timeout=10).splitlines(), [b"READY,1,1"])
                self.assertIsNone(process.poll())
                pid = process.pid
                remaining, errors = process.communicate(input=b"QUIT\n", timeout=10)
                self.assertEqual(process.pid, pid)
                self.assertEqual(process.returncode, 0, errors.decode("ascii", errors="replace"))
                self.assertEqual(remaining.splitlines(), [b"BYE,1"])
                self.assertEqual(errors, b"")
            finally:
                if process.poll() is None:
                    process.kill()
                    process.communicate(timeout=10)

    def test_empty_valid_gallery_has_zero_count(self):
        with local_gallery() as gallery:
            gallery.write_bytes(gallery_bytes())
            result = run_worker(gallery)
            self.assertEqual(result.returncode, 0, result.stderr.decode("ascii", errors="replace"))
            self.assertEqual(result.stdout.decode("ascii").splitlines(), ["READY,1,0", "BYE,1"])

    def test_import_or_index_failure_never_sends_ready(self):
        with local_gallery() as gallery:
            for data in (
                b"SFRGALLERY,1,128,1\n",
                gallery_bytes([0] * 128),
                gallery_bytes([1] + [0] * 127).replace(b"\n", b"\r\n"),
            ):
                gallery.write_bytes(data)
                result = run_worker(gallery)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b"")
                self.assertNotEqual(result.stderr, b"")
            result = run_worker(gallery.with_name(gallery.name + ".missing"))
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, b"")

    def test_strict_cli_rejects_missing_duplicate_unknown_and_bad_numbers(self):
        with local_gallery() as gallery:
            gallery.write_bytes(gallery_bytes([1] + [0] * 127))
            base = [str(WORKER), "--gallery", str(gallery), "--k", "4", "--l", "2", "--seed", "1"]
            bad_args = (
                base[:-1],
                base + ["--tau", "0.8"],
                base[:3] + ["--k", "4", "--k", "2", "--seed", "1"],
                base[:4] + ["0"] + base[5:],
                base[:4] + ["-1"] + base[5:],
                base[:4] + ["4.0"] + base[5:],
                base[:4] + ["4294967296"] + base[5:],
                base[:-1] + ["18446744073709551616"],
            )
            for args in bad_args:
                result = run_worker(gallery, extra=args)
                self.assertNotEqual(result.returncode, 0, args)
                self.assertEqual(result.stdout, b"", args)
                self.assertNotEqual(result.stderr, b"", args)
            valid = base[:4] + ["0004"] + base[5:-1] + ["0"]
            result = run_worker(gallery, extra=valid)
            self.assertEqual(result.returncode, 0, result.stderr.decode("ascii", errors="replace"))
            self.assertEqual(result.stdout.decode("ascii").splitlines(), ["READY,1,1", "BYE,1"])

    def test_unsupported_or_oversize_line_is_controlled_and_worker_survives(self):
        with local_gallery() as gallery:
            gallery.write_bytes(gallery_bytes([1] + [0] * 127))
            result = run_worker(
                gallery,
                b"SEARCH,1,LSH\n" + b"x" * 4096 + b"\nQUIT\x00garbage\nQUIT\xff\nQUIT\n",
            )
            self.assertEqual(result.returncode, 0, result.stderr.decode("ascii", errors="replace"))
            self.assertEqual(
                result.stdout.decode("ascii").splitlines(),
                ["READY,1,1", "ERROR,0,BAD_REQUEST", "ERROR,0,BAD_REQUEST",
                 "ERROR,0,BAD_REQUEST", "ERROR,0,BAD_REQUEST", "BYE,1"],
            )

    def test_eof_without_quit_is_failure_after_ready(self):
        with local_gallery() as gallery:
            gallery.write_bytes(gallery_bytes([1] + [0] * 127))
            result = run_worker(gallery, b"QUIT")
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout.decode("ascii").splitlines(), ["READY,1,1"])
            self.assertNotEqual(result.stderr, b"")

    @unittest.skipUnless(os.environ.get("RUN_CELEBA_ARTIFACT_TESTS") == "1", "real gallery is opt-in")
    def test_real_published_gallery_is_imported_once_before_ready(self):
        self.assertTrue(REAL_GALLERY.is_file())
        result = run_worker(REAL_GALLERY, timeout=120)
        self.assertEqual(result.returncode, 0, result.stderr.decode("ascii", errors="replace"))
        self.assertEqual(result.stdout.decode("ascii").splitlines(), ["READY,1,7750", "BYE,1"])
        self.assertEqual(result.stderr, b"")


if __name__ == "__main__":
    unittest.main()
