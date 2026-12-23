"""D-120 sidecar parser checks from hand-built complete frames."""

import unittest

from evaluation.measurement_file import MeasurementError, parse_measurements


INDEX = "INDEX,4,1,1,2,123,40,8,16,32,2,16,114,2200,2048,152,128\n"
VALID = ("SFRMEASURE,1\n" + INDEX +
         "QUERY,1,LSH,48\nQUERY,2,EXACT,64\n").encode("ascii")
EXPECTED = ((1, "LSH"), (2, "EXACT"))


def parse(data=VALID, requests=EXPECTED, **changes):
    arguments = {"k": 4, "l": 1, "seed": 1, "gallery_count": 2,
                 "expected_requests": requests}
    arguments.update(changes)
    return parse_measurements(data, **arguments)


class MeasurementFileTests(unittest.TestCase):
    def test_complete_index_and_query_join(self):
        result = parse()
        self.assertEqual(result.index.build_ns, 123)
        self.assertEqual(result.index.index_total_bytes, 114)
        self.assertEqual(result.index.gallery_record_slot_bytes, 2200)
        self.assertEqual([(row.request_id, row.mode, row.scratch_capacity_bytes)
                          for row in result.queries],
                         [(1, "LSH", 48), (2, "EXACT", 64)])

    def test_malformed_or_incomplete_rows_are_rejected(self):
        bad = (
            VALID[:-1], VALID.replace(b"\n", b"\r\n"),
            VALID.replace(b"SFRMEASURE,1", b"SFRMEASURE,2"),
            VALID.replace(b"INDEX,4", b"INDEX,04"),
            VALID.replace(b",114,", b",115,"),
            VALID.replace(b",2200,2048,152", b",2201,2048,152"),
            VALID.replace(b",128\n", b",127\n"),
            VALID.replace(b"QUERY,2,EXACT,64\n", b""),
            VALID.replace(b"QUERY,2,EXACT,64", b"QUERY,1,EXACT,64"),
            VALID.replace(b"QUERY,2,EXACT,64", b"QUERY,2,LSH,64"),
            VALID + b"QUERY,3,LSH,0\n",
            VALID.replace(b"QUERY,1", b"QUERY,\xff"),
            VALID.replace(b",48\n", b",18446744073709551616\n"),
        )
        for data in bad:
            with self.subTest(data=data[:50]), self.assertRaises(MeasurementError):
                parse(data)

    def test_wrong_startup_or_request_order_is_rejected(self):
        for arguments in ({"k": 8}, {"l": 2}, {"seed": 2},
                          {"gallery_count": 3},
                          {"requests": ((2, "EXACT"), (1, "LSH"))},
                          {"requests": ((1, "LSH"), (1, "EXACT"))}):
            with self.subTest(arguments=arguments), self.assertRaises(MeasurementError):
                parse(**arguments)


if __name__ == "__main__":
    unittest.main()
