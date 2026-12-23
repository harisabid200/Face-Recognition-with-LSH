"""Stage 5 Task 7: strict pure-Python D-039 response decoding."""

import unittest

import python.response_protocol as response_protocol
from python.response_protocol import (ProtocolDecodeError, RawResult,
                                      WorkerErrorFrame, decode_response)


IDS = tuple(f"{number:064x}" for number in range(3))


def valid_frame():
    return (f"RESULT,7,LSH,4,2,2,2,123,2,2\n"
            f"MATCH,{IDS[0]},1\nMATCH,{IDS[1]},1\n"
            f"PHOTO,{IDS[0]}\nPHOTO,{IDS[1]}\nEND,7\n").encode("ascii")


def decode(frame, **changes):
    options = dict(request_id=7, mode="LSH", r=2, k=4, l=2,
                   gallery_face_ids=IDS, tau_supplied=True)
    options.update(changes)
    return decode_response(frame, **options)


class ResponseProtocolTests(unittest.TestCase):
    def test_pyresp01_valid_lsh_and_crlf(self):
        result = decode(valid_frame())
        self.assertIsInstance(result, RawResult)
        self.assertEqual((result.request_id, result.mode, result.k, result.l), (7, "LSH", 4, 2))
        self.assertEqual((result.candidate_count, result.comparison_count, result.algorithm_ns), (2, 2, 123))
        self.assertEqual([(item.face_id, item.cosine_score) for item in result.ranked],
                         [(IDS[0], 1.0), (IDS[1], 1.0)])
        self.assertEqual(result.group_face_ids, IDS[:2])
        self.assertEqual(decode(valid_frame().replace(b"\n", b"\r\n")), result)

    def test_pyresp02_exact_no_tau_and_empty_lsh(self):
        exact = f"RESULT,7,EXACT,0,0,3,3,0,1,0\nMATCH,{IDS[2]},1\nEND,7\n".encode()
        result = decode(exact, mode="EXACT", r=1, tau_supplied=False)
        self.assertEqual(result.ranked[0].face_id, IDS[2])
        self.assertEqual(result.group_face_ids, ())
        empty = b"RESULT,7,LSH,4,2,0,0,5,0,0\nEND,7\n"
        result = decode(empty)
        self.assertEqual((result.ranked, result.group_face_ids), ((), ()))
        zero_r = b"RESULT,7,EXACT,0,0,3,3,5,0,0\nEND,7\n"
        result = decode(zero_r, mode="EXACT", r=0)
        self.assertEqual((result.candidate_count, result.ranked), (3, ()))

    def test_pyresp03_large_group_is_complete(self):
        gallery = tuple(f"{number:064x}" for number in range(1000))
        lines = ["RESULT,7,LSH,4,2,1,1,8,1,1000", f"MATCH,{gallery[0]},1"]
        lines.extend(f"PHOTO,{face_id}" for face_id in gallery)
        lines.append("END,7")
        result = decode(("\n".join(lines) + "\n").encode(),
                        gallery_face_ids=gallery, r=1)
        self.assertEqual(result.group_face_ids, gallery)

    def test_pyresp04_only_correlated_typed_error_completes(self):
        for code in ("BAD_REQUEST", "BAD_VECTOR", "BAD_MODE",
                     "BAD_RESULT_COUNT", "SEARCH_FAILED"):
            self.assertEqual(decode(f"ERROR,7,{code}\n".encode()),
                             WorkerErrorFrame(7, code))
        for bad in (b"ERROR,0,BAD_REQUEST\n", b"ERROR,8,BAD_VECTOR\n",
                    b"ERROR,7,UNKNOWN\n", b"ERROR,7,BAD_VECTOR\nEND,7\n",
                    b"ERROR,7,BAD_VECTOR,extra\n"):
            with self.subTest(bad=bad), self.assertRaises(ProtocolDecodeError):
                decode(bad)

    def test_pyresp05_rejects_bad_frame_and_counts(self):
        good = valid_frame()
        bad_frames = (
            good[:-1], good + b"JUNK\n", good.replace(b"END,7", b"END,8"),
            good.replace(b"RESULT,7", b"RESULT,8"),
            good.replace(b",2,2,123,2,2", b",2,2,123,3,2"),
            good.replace(b",2,2,123,2,2", b",2,3,123,2,2"),
            good.replace(b",2,2,123,2,2", b",2,2,18446744073709551616,2,2"),
            good.replace(b",4,2,", b",8,2,"),
            good.replace(b"MATCH,", b"MATCH\x00,", 1),
            good.replace(b"\n", b"\r\r\n", 1),
            good.replace(b"\n", b"\xff\n", 1),
            b"RESULT,7,LSH,4,2,0,0,0,0,0" + b"x" * 4070 + b"\nEND,7\n",
        )
        for bad in bad_frames:
            with self.subTest(bad=bad[:90]), self.assertRaises(ProtocolDecodeError):
                decode(bad)
        for mode, short in (
            ("LSH", b"RESULT,7,LSH,4,2,1,1,5,0,0\nEND,7\n"),
            ("EXACT", b"RESULT,7,EXACT,0,0,3,3,5,0,0\nEND,7\n"),
        ):
            with self.subTest(mode=mode), self.assertRaises(ProtocolDecodeError):
                decode(short, mode=mode, r=1)

    def test_pyresp06_rejects_bad_matches_and_group(self):
        good = valid_frame()
        bad_frames = (
            good.replace(IDS[1].encode(), f"{99:064x}".encode(), 1),
            good.replace(f"MATCH,{IDS[1]},1".encode(), f"MATCH,{IDS[0]},1".encode()),
            good.replace(f"MATCH,{IDS[1]},1".encode(), f"MATCH,{IDS[1]},nan".encode()),
            good.replace(f"MATCH,{IDS[1]},1".encode(), f"MATCH,{IDS[1]},1.1".encode()),
            good.replace(f"MATCH,{IDS[1]},1".encode(), f"MATCH,{IDS[1]},2e-999".encode()),
            good.replace(f"MATCH,{IDS[1]},1".encode(), f"MATCH,{IDS[1]},0.5".encode())
                 .replace(f"MATCH,{IDS[0]},1".encode(), f"MATCH,{IDS[0]},0".encode()),
            good.replace(f"PHOTO,{IDS[1]}".encode(), f"PHOTO,{IDS[0]}".encode()),
            good.replace(f"PHOTO,{IDS[0]}".encode(), f"PHOTO,{IDS[2]}".encode()),
            good.replace(f"PHOTO,{IDS[1]}".encode(), f"PHOTO,{99:064x}".encode()),
        )
        for bad in bad_frames:
            with self.subTest(bad=bad[:150]), self.assertRaises(ProtocolDecodeError):
                decode(bad)
        with self.assertRaises(ProtocolDecodeError):
            decode(good, tau_supplied=False)

    def test_pyresp07_gallery_map_cache_reuses_same_tuple_only(self):
        cold = decode(valid_frame())
        cached_tuple, cached_positions = response_protocol._GALLERY_CACHE
        self.assertIs(cached_tuple, IDS)
        self.assertEqual(cached_positions, {face_id: position for position, face_id in enumerate(IDS)})

        warm = decode(valid_frame())
        self.assertEqual(warm, cold)
        self.assertIs(response_protocol._GALLERY_CACHE[0], IDS)
        self.assertIs(response_protocol._GALLERY_CACHE[1], cached_positions)

        distinct = tuple(list(IDS))
        self.assertIsNot(distinct, IDS)
        rebuilt = decode(valid_frame(), gallery_face_ids=distinct)
        self.assertEqual(rebuilt, cold)
        self.assertIs(response_protocol._GALLERY_CACHE[0], distinct)
        self.assertIsNot(response_protocol._GALLERY_CACHE[1], cached_positions)

    def test_pyresp08_invalid_distinct_gallery_rejected_and_not_cached(self):
        decode(valid_frame())
        cached_tuple, cached_positions = response_protocol._GALLERY_CACHE
        invalid_gallery = ("not-a-face-id",) + IDS[1:]
        with self.assertRaises(ProtocolDecodeError):
            decode(valid_frame(), gallery_face_ids=invalid_gallery)
        self.assertIs(response_protocol._GALLERY_CACHE[0], cached_tuple)
        self.assertIs(response_protocol._GALLERY_CACHE[1], cached_positions)

        duplicate_gallery = (IDS[0], IDS[0], IDS[2])
        with self.assertRaises(ProtocolDecodeError):
            decode(valid_frame(), gallery_face_ids=duplicate_gallery)
        self.assertIs(response_protocol._GALLERY_CACHE[0], cached_tuple)
        self.assertIs(response_protocol._GALLERY_CACHE[1], cached_positions)


if __name__ == "__main__":
    unittest.main()
