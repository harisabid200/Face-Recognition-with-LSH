"""Synthetic D-038 gallery exporter and C++ importer round-trip tests."""

import math
import subprocess
import sys
import unittest
from pathlib import Path

from python.celeba_manifest import CelebaManifest, ManifestEntry, make_face_id
from python.gallery_export import (
    AcceptedEmbedding,
    GalleryExportError,
    RejectedImage,
    encode_gallery_csv,
)


NAMESPACE = "celeba-kaggle-29561-37705-v1"


def fixture_manifest():
    entries = tuple(
        ManifestEntry(
            "gallery",
            make_face_id(NAMESPACE, filename),
            NAMESPACE,
            filename,
            "img_align_celeba/img_align_celeba/" + filename,
        )
        for filename in ("000001.jpg", "000002.jpg", "000003.jpg")
    )
    return CelebaManifest(entries, (), (), "fixture", "fixture", "fixture", "fixture", "fixture")


def fixture_records(manifest):
    first = [0.0] * 128
    first[0] = sys.float_info.max
    first[1] = math.ulp(0.0)
    first[2] = -0.0
    first[3] = math.pi
    third = [1.0] * 128
    third[0] = -1e-300
    return (
        AcceptedEmbedding(manifest.gallery[2].face_id, third),
        AcceptedEmbedding(manifest.gallery[0].face_id, first),
    )


class GalleryExportTests(unittest.TestCase):
    def setUp(self):
        self.manifest = fixture_manifest()
        self.accepted = fixture_records(self.manifest)
        self.rejected = (RejectedImage(self.manifest.gallery[1].face_id, "NO_FACE"),)

    def test_ascii_lf_order_and_actual_count(self):
        """DATA-01: the selected order controls output, not input order."""
        result = encode_gallery_csv(self.manifest, self.accepted, self.rejected)
        self.assertEqual(result.accepted_face_ids, (self.manifest.gallery[0].face_id, self.manifest.gallery[2].face_id))
        self.assertEqual(result.rejections[0].source_key, "000002.jpg")
        self.assertEqual(result.rejections[0].reason, "NO_FACE")
        self.assertEqual(result.csv_bytes.count(b"\n"), 3)
        self.assertNotIn(b"\r", result.csv_bytes)
        self.assertTrue(result.csv_bytes.startswith(b"SFRGALLERY,1,128,2\n"))
        self.assertNotIn(b"000001.jpg", result.csv_bytes)
        self.assertNotIn(b"NO_FACE", result.csv_bytes)
        self.assertNotIn(b"person_id", result.csv_bytes)
        lines = result.csv_bytes.decode("ascii").splitlines()
        self.assertEqual([line.split(",", 1)[0] for line in lines[1:]], list(result.accepted_face_ids))
        self.assertTrue(all(len(line.split(",")) == 129 for line in lines[1:]))

    def test_binary64_values_round_trip_in_python(self):
        """DATA-08: .17g preserves both normal and subnormal binary64 values."""
        lines = encode_gallery_csv(self.manifest, self.accepted, self.rejected).csv_bytes.decode("ascii").splitlines()
        first = [float(token) for token in lines[1].split(",")[1:]]
        third = [float(token) for token in lines[2].split(",")[1:]]
        self.assertEqual(first, list(self.accepted[1].values))
        self.assertEqual(third, list(self.accepted[0].values))
        self.assertLess(math.copysign(1.0, first[2]), 0)

    def test_wrong_dimension_and_nonfinite_fail(self):
        """DATA-02/03/07: never pad, truncate or encode NaN/infinity."""
        for values in ([0.0] * 127, [0.0] * 129, [math.nan] + [0.0] * 127, [math.inf] + [0.0] * 127):
            bad = (AcceptedEmbedding(self.manifest.gallery[0].face_id, values), self.accepted[0])
            with self.subTest(values=len(values), first=values[0]):
                with self.assertRaises(GalleryExportError):
                    encode_gallery_csv(self.manifest, bad, self.rejected)

    def test_duplicate_unknown_missing_and_conflicting_ids_fail(self):
        """DATA-04/05: each selected gallery Face ID is accounted once."""
        first = self.accepted[1]
        unknown = AcceptedEmbedding("f" * 64, [0.0] * 128)
        cases = (
            (self.accepted + (first,), self.rejected),
            (self.accepted + (unknown,), self.rejected),
            ((first,), self.rejected),
            (self.accepted, self.rejected + (RejectedImage(first.face_id, "NO_FACE"),)),
            (self.accepted, self.rejected + self.rejected),
            (self.accepted, (RejectedImage(self.rejected[0].face_id, ""),)),
        )
        for accepted, rejected in cases:
            with self.subTest(accepted=len(accepted), rejected=len(rejected)):
                with self.assertRaises(GalleryExportError):
                    encode_gallery_csv(self.manifest, accepted, rejected)

    def test_duplicate_manifest_and_all_rejected(self):
        duplicate = self.manifest.gallery[0]
        bad_manifest = CelebaManifest((duplicate, duplicate), (), (), "", "", "", "", "")
        with self.assertRaisesRegex(GalleryExportError, "duplicate gallery manifest"):
            encode_gallery_csv(bad_manifest, (), ())

        reversed_manifest = CelebaManifest(tuple(reversed(self.manifest.gallery)), (), (), "", "", "", "", "")
        with self.assertRaisesRegex(GalleryExportError, "ascending source-key order"):
            encode_gallery_csv(reversed_manifest, (), ())

        all_rejected = tuple(RejectedImage(entry.face_id, "NO_FACE") for entry in self.manifest.gallery)
        result = encode_gallery_csv(self.manifest, (), all_rejected)
        self.assertEqual(result.csv_bytes, b"SFRGALLERY,1,128,0\n")
        self.assertEqual(len(result.rejections), 3)

    def test_cpp_importer_exact_round_trip(self):
        """DATA-08: test-only one-shot harness reads Python-produced CSV."""
        executable = Path(__file__).resolve().parents[1] / "tests" / "bin" / "test_gallery_export_roundtrip.exe"
        self.assertTrue(executable.is_file(), "build with mingw32-make build-gallery-export-roundtrip")
        result = subprocess.run(
            [str(executable)],
            input=encode_gallery_csv(self.manifest, self.accepted, self.rejected).csv_bytes,
            capture_output=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode("ascii", errors="replace"))
        self.assertEqual(result.stdout.decode("ascii").splitlines(), ["DATA-08 C++ importer round trip passed"])


if __name__ == "__main__":
    unittest.main()
