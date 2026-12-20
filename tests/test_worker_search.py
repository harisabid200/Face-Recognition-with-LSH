"""Stage 5 Task 6: live persistent C++ SEARCH pipe behavior."""

import subprocess
import unittest

from tests.test_worker_startup import WORKER, local_gallery


FACE_A = "0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d"
FACE_B = "1a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d"
FACE_C = "2a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d"


def gallery_data():
    rows = ["SFRGALLERY,1,128,3"]
    for face_id, first in ((FACE_A, 1), (FACE_B, 1), (FACE_C, -1)):
        rows.append(f"{face_id},{first}" + ",0" * 127)
    return ("\n".join(rows) + "\n").encode("ascii")


def request(request_id, mode="EXACT", r=1, first="1"):
    return (f"SEARCH,{request_id},{mode},{r},{first}" + ",0" * 127).encode("ascii")


def worker(gallery, data, tau=False):
    args = [str(WORKER), "--gallery", str(gallery), "--k", "4", "--l", "2", "--seed", "17"]
    if tau:
        args += ["--tau", "1.0", "--gallery-key", "a" * 64]
    return subprocess.run(args, input=data, capture_output=True, timeout=15)


class WorkerSearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not WORKER.is_file():
            raise RuntimeError("build with mingw32-make build-worker")

    def test_sequential_lsh_and_exact_in_one_process(self):
        with local_gallery() as gallery:
            gallery.write_bytes(gallery_data())
            data = request(1, "LSH", 3) + b"\n" + request(2, "LSH", 1, "-1") + b"\n"
            data += request(3, "EXACT", 1, "-1") + b"\nQUIT\n"
            result = worker(gallery, data)
            self.assertEqual(result.returncode, 0, result.stderr)
            lines = result.stdout.decode("ascii").splitlines()
            self.assertEqual(lines[0], "READY,1,3")
            self.assertEqual(lines[-1], "BYE,1")
            self.assertEqual([line for line in lines if line.startswith("END,")],
                             ["END,1", "END,2", "END,3"])
            headers = [line.split(",") for line in lines if line.startswith("RESULT,")]
            self.assertEqual([(h[1], h[2], h[3], h[4], h[5], h[6], h[8], h[9])
                              for h in headers],
                             [("1", "LSH", "4", "2", "2", "2", "2", "0"),
                              ("2", "LSH", "4", "2", "1", "1", "1", "0"),
                              ("3", "EXACT", "0", "0", "3", "3", "1", "0")])
            self.assertTrue(all(len(h) == 10 and h[7].isdigit() for h in headers))
            self.assertEqual(result.stderr, b"")

    def test_recoverable_errors_and_strict_session_ids(self):
        with local_gallery() as gallery:
            gallery.write_bytes(gallery_data())
            data = request(1, "WRONG") + b"\n" + request(2, "LSH", 4) + b"\n"
            data += request(3, first="0") + b"\n" + request(3) + b"\n"
            data += request(4) + b"\n" + request(2) + b"\nQUIT\r\n"
            result = worker(gallery, data)
            self.assertEqual(result.returncode, 0, result.stderr)
            lines = result.stdout.decode("ascii").splitlines()
            self.assertEqual([line for line in lines if line.startswith("ERROR,")],
                             ["ERROR,1,BAD_MODE", "ERROR,2,BAD_RESULT_COUNT",
                              "ERROR,3,BAD_VECTOR", "ERROR,3,BAD_REQUEST",
                              "ERROR,2,BAD_REQUEST"])
            self.assertIn("END,4", lines)
            self.assertEqual(lines[-1], "BYE,1")

    def test_physical_line_limit_and_crlf(self):
        with local_gallery() as gallery:
            gallery.write_bytes(gallery_data())
            base = request(1)
            extra = 4095 - len(base) - 1
            self.assertGreater(extra, 0)
            long_valid = base.replace(b",1,0,", b",1." + b"0" * extra + b",0,", 1)
            self.assertEqual(len(long_valid), 4095)
            result = worker(gallery, long_valid + b"\nQUIT\n")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(b"END,1", result.stdout.splitlines())
            result = worker(gallery, long_valid + b"\r\n" + request(2) + b"\nQUIT\n")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(b"ERROR,1,BAD_REQUEST", result.stdout.splitlines())
            self.assertNotIn(b"END,1", result.stdout.splitlines())
            self.assertIn(b"END,2", result.stdout.splitlines())

    def test_truncated_line_is_fatal_without_partial_result(self):
        with local_gallery() as gallery:
            gallery.write_bytes(gallery_data())
            result = worker(gallery, request(1))
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout.splitlines(), [b"READY,1,3"])
            self.assertNotEqual(result.stderr, b"")

    def test_tau_returns_complete_predicted_group(self):
        with local_gallery() as gallery:
            gallery.write_bytes(gallery_data())
            result = worker(gallery, request(1) + b"\nQUIT\n", tau=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            lines = result.stdout.decode("ascii").splitlines()
            header = next(line.split(",") for line in lines if line.startswith("RESULT,"))
            self.assertEqual(header[9], "2")
            self.assertEqual([line for line in lines if line.startswith("PHOTO,")],
                             ["PHOTO," + FACE_A, "PHOTO," + FACE_B])
            self.assertEqual(result.stderr, b"")


if __name__ == "__main__":
    unittest.main()
