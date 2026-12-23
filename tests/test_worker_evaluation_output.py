"""Live opt-in benchmark sidecar without changes to worker stdout framing."""

import csv
import os
import subprocess
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

from python.embedding_artifacts import read_artifacts
from evaluation.measurement_file import read_measurements


ROOT = Path(__file__).resolve().parents[1]
WORKER = ROOT / "sfr_worker.exe"
OPTIMIZED_WORKER = ROOT / "tests" / "bin" / "sfr_worker_eval_preflight.exe"
REAL_BUNDLE = ROOT / "local_assets" / "derived" / "celeba_d037_dlib2001_v1"
TEMP_ROOT = ROOT / "local_assets" / "test_artifacts"
FACE_ID = "0" * 64


def _gallery():
    values = ["1"] + ["0"] * 127
    return ("SFRGALLERY,1,128,1\n" + FACE_ID + "," +
            ",".join(values) + "\n").encode("ascii")


def _search():
    values = ["1"] + ["0"] * 127
    return ("SEARCH,1,EXACT,1," + ",".join(values) + "\nQUIT\n").encode("ascii")


def _run(gallery, sidecar=None, data=b"QUIT\n", worker=WORKER,
         k="4", l="1"):
    args = [str(worker), "--gallery", str(gallery), "--k", k,
            "--l", l, "--seed", "1"]
    if sidecar is not None:
        args.extend(("--evaluation-output", str(sidecar)))
    return subprocess.run(args, input=data, capture_output=True, timeout=15)


@contextmanager
def _paths():
    with tempfile.NamedTemporaryFile(dir=TEMP_ROOT, suffix=".csv", delete=False) as handle:
        gallery = Path(handle.name)
    with tempfile.NamedTemporaryFile(dir=TEMP_ROOT, suffix=".measure", delete=False) as handle:
        sidecar = Path(handle.name)
    sidecar.unlink()
    try:
        yield gallery, sidecar
    finally:
        gallery.unlink(missing_ok=True)
        sidecar.unlink(missing_ok=True)


class WorkerEvaluationOutputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not WORKER.is_file():
            raise RuntimeError("build with mingw32-make build-worker")
        TEMP_ROOT.mkdir(parents=True, exist_ok=True)

    def test_same_worker_index_and_query_measurements(self):
        with _paths() as (gallery, sidecar):
            gallery.write_bytes(_gallery())
            result = _run(gallery, sidecar, _search())
            self.assertEqual(result.returncode, 0, result.stderr)
            lines = result.stdout.decode("ascii").splitlines()
            self.assertEqual(lines[0], "READY,1,1")
            self.assertTrue(lines[1].startswith("RESULT,1,EXACT,0,0,1,1,"))
            self.assertEqual(lines[2], "MATCH," + FACE_ID + ",1")
            self.assertEqual(lines[3:], ["END,1", "BYE,1"])
            rows = list(csv.reader(sidecar.read_text(encoding="ascii").splitlines()))
            self.assertEqual(rows[0], ["SFRMEASURE", "1"])
            self.assertEqual(len(rows[1]), 17)
            self.assertEqual(rows[1][:5], ["INDEX", "4", "1", "1", "1"])
            numbers = [int(item) for item in rows[1][1:]]
            self.assertGreaterEqual(numbers[4], 0)  # build_ns
            self.assertEqual(numbers[11], sum(numbers[5:11]))
            self.assertEqual(numbers[12], numbers[13] + numbers[14])
            self.assertEqual(numbers[15], 64)
            self.assertEqual(rows[2][:3], ["QUERY", "1", "EXACT"])
            self.assertGreater(int(rows[2][3]), 0)
            self.assertEqual(len(rows), 3)
            joined = read_measurements(sidecar, k=4, l=1, seed=1,
                                       gallery_count=1,
                                       expected_requests=((1, "EXACT"),))
            self.assertEqual(joined.queries[0].scratch_capacity_bytes,
                             int(rows[2][3]))

    def test_existing_measurement_file_is_never_overwritten(self):
        with _paths() as (gallery, sidecar):
            gallery.write_bytes(_gallery())
            sidecar.write_bytes(b"sentinel\n")
            result = _run(gallery, sidecar)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, b"")
            self.assertEqual(sidecar.read_bytes(), b"sentinel\n")

    def test_normal_worker_has_no_measurement_output(self):
        with _paths() as (gallery, sidecar):
            gallery.write_bytes(_gallery())
            result = _run(gallery)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.splitlines(), [b"READY,1,1", b"BYE,1"])
            self.assertFalse(sidecar.exists())

    @unittest.skipUnless(os.environ.get("RUN_CELEBA_ARTIFACT_TESTS") == "1",
                         "requires saved CelebA vectors and optimized worker")
    def test_full_gallery_optimized_worker_sidecar(self):
        if not OPTIMIZED_WORKER.is_file():
            raise RuntimeError("build optimized evaluation worker first")
        _, parsed = read_artifacts(REAL_BUNDLE)
        query = parsed["validation"][1][0]
        values = ",".join(format(value, ".17g") for value in query)
        data = ("SEARCH,1,LSH,5," + values + "\n" +
                "SEARCH,2,EXACT,5," + values + "\nQUIT\n").encode("ascii")
        with _paths() as (_, sidecar):
            result = _run(REAL_BUNDLE / "gallery.csv", sidecar, data,
                          worker=OPTIMIZED_WORKER, k="16", l="16")
            self.assertEqual(result.returncode, 0, result.stderr)
            lines = result.stdout.decode("ascii").splitlines()
            self.assertEqual(lines[0], "READY,1,7750")
            self.assertTrue(any(line.startswith("RESULT,1,LSH,16,16,")
                                for line in lines))
            self.assertTrue(any(line.startswith("RESULT,2,EXACT,0,0,7750,7750,")
                                for line in lines))
            self.assertEqual(lines[-1], "BYE,1")
            rows = list(csv.reader(sidecar.read_text(encoding="ascii").splitlines()))
            self.assertEqual(rows[1][:5], ["INDEX", "16", "16", "1", "7750"])
            self.assertEqual([row[:3] for row in rows[2:]],
                             [["QUERY", "1", "LSH"],
                              ["QUERY", "2", "EXACT"]])
            joined = read_measurements(sidecar, k=16, l=16, seed=1,
                                       gallery_count=7750,
                                       expected_requests=((1, "LSH"),
                                                          (2, "EXACT")))
            self.assertGreater(joined.index.index_total_bytes, 0)


if __name__ == "__main__":
    unittest.main()
