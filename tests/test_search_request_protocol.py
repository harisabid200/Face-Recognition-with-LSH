"""Stage 5 Task 8: pure Python SEARCH request encoding and C++ compatibility."""

import math
import sys
import unittest

from python.response_protocol import RawResult, decode_response
from python.search_request_protocol import ProtocolEncodeError, encode_search_request
from tests.test_worker_search import FACE_A, FACE_B, FACE_C, gallery_data, worker
from tests.test_worker_startup import local_gallery


def encode(**changes):
    options = dict(request_id=7, mode="LSH", r=2, gallery_count=3,
                   embedding=[1.0] + [0.0] * 127)
    options.update(changes)
    return encode_search_request(**options)


class SearchRequestProtocolTests(unittest.TestCase):
    def test_pyreq01_ascii_lf_and_exact_field_count(self):
        data = encode()
        self.assertTrue(data.startswith(b"SEARCH,7,LSH,2,1,"))
        self.assertTrue(data.endswith(b"\n"))
        self.assertNotIn(b"\r", data)
        self.assertEqual(len(data[:-1].split(b",")), 132)
        self.assertLessEqual(len(data), 4096)
        self.assertEqual(encode(mode="EXACT", request_id=8, r=0).split(b",", 4)[:4],
                         [b"SEARCH", b"8", b"EXACT", b"0"])

    def test_pyreq02_id_mode_and_result_count_boundaries(self):
        class PretendMode:
            def __eq__(self, other):
                return True

            def __str__(self):
                return "WRONG"

        self.assertIn(b"18446744073709551615", encode(request_id=(1 << 64) - 1))
        self.assertIsInstance(encode(gallery_count=0, r=0), bytes)
        for changes in (dict(request_id=0), dict(request_id=-1),
                        dict(request_id=1 << 64), dict(request_id=True),
                        dict(mode="APPROX"), dict(mode="lsh"),
                        dict(mode=PretendMode()),
                        dict(r=-1), dict(r=4), dict(r=True),
                        dict(gallery_count=-1), dict(gallery_count=True)):
            with self.subTest(changes=changes), self.assertRaises(ProtocolEncodeError):
                encode(**changes)

    def test_pyreq03_invalid_vectors_never_encode(self):
        invalid = (
            [1.0] * 127,
            [1.0] * 129,
            [0.0] * 128,
            [sys.float_info.min * sys.float_info.epsilon] + [0.0] * 127,
            [sys.float_info.max] + [0.0] * 127,
            [math.nan] + [0.0] * 127,
            [math.inf] + [0.0] * 127,
            [True] + [0.0] * 127,
            ["1"] + [0.0] * 127,
        )
        for vector in invalid:
            with self.subTest(first=vector[0], count=len(vector)), self.assertRaises(ProtocolEncodeError):
                encode(embedding=vector)

    def test_pyreq04_binary64_round_trip_and_long_decimal_form(self):
        values = [1.0, 0.1, -0.0, 1.2345678901234567e-100] + [0.0] * 124
        data = encode(embedding=values)
        tokens = data.decode("ascii").rstrip("\n").split(",")[4:]
        self.assertEqual(tuple(map(float, tokens)), tuple(values))
        self.assertEqual(tokens[2], "-0")
        long_values = [1.0] + [-1.2345678901234567e-100] * 127
        long_data = encode(embedding=long_values)
        self.assertLessEqual(len(long_data), 4096)
        self.assertEqual(len(long_data[:-1].split(b",")), 132)

    def test_pyreq05_live_cpp_round_trip_without_process_client(self):
        with local_gallery() as gallery:
            gallery.write_bytes(gallery_data())
            request = encode(mode="EXACT", r=1)
            result = worker(gallery, request + b"QUIT\n")
            self.assertEqual(result.returncode, 0, result.stderr)
            lines = result.stdout.splitlines(keepends=True)
            self.assertEqual(lines[0].strip(), b"READY,1,3")
            self.assertEqual(lines[-1].strip(), b"BYE,1")
            decoded = decode_response(b"".join(lines[1:-1]), request_id=7,
                                      mode="EXACT", r=1, k=4, l=2,
                                      gallery_face_ids=(FACE_A, FACE_B, FACE_C),
                                      tau_supplied=False)
            self.assertIsInstance(decoded, RawResult)
            self.assertEqual(decoded.ranked[0].face_id, FACE_A)
            self.assertEqual(decoded.candidate_count, 3)
            self.assertEqual(result.stderr, b"")


if __name__ == "__main__":
    unittest.main()
