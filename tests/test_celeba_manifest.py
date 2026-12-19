"""DSDATA-02/07/11/12 and DATA-04/09/13/14 for the frozen manifest."""

import hashlib
import os
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

from python.celeba_manifest import (
    ManifestError,
    _SliceSpec,
    _build_manifest,
    build_celeba_manifest,
    make_face_id,
)


SOURCE_ROWS = (
    "image_id,partition\n"
    "000001.jpg,0\n"
    "000002.jpg,0\n"
    "000003.jpg,1\n"
    "000004.jpg,1\n"
    "000005.jpg,2\n"
    "000006.jpg,2\n"
)
SMALL_SPEC = _SliceSpec(
    source_csv_sha256="57a8a9659a2524dd72ef99db191b3f132404a4eff2a431719a52a5804f182751",
    salt=b"celeba-slice-v1\x00",
    counts=(1, 1, 1),
    checksums=(
        "4470d71bc3c0737c6978f6b2ee380401e0273b32ff7f55719e7ca5878387284c",
        "8b45372064bfbf5f666136d6e51934c7d54a106f04cb6713780e9dd312dbffbf",
        "cace83a99e1124f361aaa1f74c9afcfe4170ec31c5fc0fc5080a35263f689f8f",
        "0760227e8c51de2da42373b9cc34093f6ef31765e7f4726d320bc8e1a7ff65e0",
    ),
    namespace="celeba-kaggle-29561-37705-v1",
)


class SyntheticManifestTests(unittest.TestCase):
    def setUp(self):
        self.root = Path("synthetic_manifest_fixture").resolve()
        self.source_bytes = SOURCE_ROWS.encode("ascii")
        self.missing = set()
        self.enterContext(mock.patch.object(Path, "read_bytes", lambda path: self.source_bytes))
        self.enterContext(mock.patch.object(Path, "is_dir", lambda path: path.name == "img_align_celeba"))
        self.enterContext(mock.patch.object(Path, "is_file", lambda path: path.name.endswith(".jpg") and path.name not in self.missing))
        self.enterContext(mock.patch.object(Path, "is_symlink", lambda path: False))

    def changed_csv(self, contents):
        source = contents.encode("ascii")
        self.source_bytes = source
        return replace(SMALL_SPEC, source_csv_sha256=hashlib.sha256(source).hexdigest())

    def test_frozen_selection_and_face_ids(self):
        """DSDATA-02/07, DATA-04/09/14: hand-checked selected names."""
        manifest = _build_manifest(self.root, SMALL_SPEC)
        self.assertEqual([entry.source_key for entry in manifest.gallery], ["000002.jpg"])
        self.assertEqual([entry.source_key for entry in manifest.validation], ["000004.jpg"])
        self.assertEqual([entry.source_key for entry in manifest.test], ["000006.jpg"])
        self.assertEqual(manifest, _build_manifest(self.root, SMALL_SPEC))

        entries = manifest.gallery + manifest.validation + manifest.test
        self.assertEqual(len({entry.source_key for entry in entries}), 3)
        self.assertEqual(len({entry.face_id for entry in entries}), 3)
        self.assertTrue(all(entry.image_ref.startswith("img_align_celeba/") for entry in entries))
        self.assertFalse(any(hasattr(entry, "person_id") for entry in entries))

    def test_source_and_selected_list_drift(self):
        """DSDATA-11: CSV bytes and slice salt cannot silently change."""
        self.source_bytes = SOURCE_ROWS.replace("000001.jpg,0", "000001.jpg,1").encode("ascii")
        with self.assertRaisesRegex(ManifestError, "partition CSV SHA-256"):
            _build_manifest(self.root, SMALL_SPEC)

        self.source_bytes = SOURCE_ROWS.encode("ascii")
        with self.assertRaisesRegex(ManifestError, "selected-list SHA-256"):
            _build_manifest(self.root, replace(SMALL_SPEC, salt=b"different-salt\x00"))

    def test_row_order_does_not_change_frozen_membership(self):
        reordered = (
            "image_id,partition\n"
            "000006.jpg,2\n000004.jpg,1\n000002.jpg,0\n"
            "000005.jpg,2\n000003.jpg,1\n000001.jpg,0\n"
        )
        spec = self.changed_csv(reordered)
        self.assertEqual(_build_manifest(self.root, spec).combined_sha256, SMALL_SPEC.checksums[3])

    def test_missing_selected_image_fails_without_replacement(self):
        """DSDATA-12: the unselected spare does not replace a missing pick."""
        self.missing.add("000002.jpg")
        with self.assertRaisesRegex(ManifestError, "000002.jpg"):
            _build_manifest(self.root, SMALL_SPEC)

    def test_selected_path_escape_fails(self):
        """A selected path cannot escape the approved image root."""
        with mock.patch.object(Path, "is_symlink", lambda path: path.name == "000002.jpg"):
            with self.assertRaisesRegex(ManifestError, "symlink"):
                _build_manifest(self.root, SMALL_SPEC)

        original_resolve = Path.resolve

        def escape_selected(path, *args, **kwargs):
            if path.name == "000002.jpg":
                return self.root.parent / "outside.jpg"
            return original_resolve(path, *args, **kwargs)

        with mock.patch.object(Path, "resolve", escape_selected):
            with self.assertRaisesRegex(ManifestError, "escapes image root"):
                _build_manifest(self.root, SMALL_SPEC)

    def test_duplicate_and_split_leakage_fail(self):
        """DATA-04/09: one source key cannot appear in two partitions."""
        spec = self.changed_csv(SOURCE_ROWS + "000002.jpg,1\n")
        with self.assertRaisesRegex(ManifestError, "duplicate image filename"):
            _build_manifest(self.root, spec)

    def test_malformed_filename_and_partition_fail(self):
        traversal = self.changed_csv(SOURCE_ROWS.replace("000001.jpg", "../outside.jpg"))
        with self.assertRaisesRegex(ManifestError, "invalid image filename"):
            _build_manifest(self.root, traversal)

        wrong_partition = self.changed_csv(SOURCE_ROWS.replace("000001.jpg,0", "000001.jpg,3"))
        with self.assertRaisesRegex(ManifestError, "invalid image partition"):
            _build_manifest(self.root, wrong_partition)

    def test_face_id_contract(self):
        """DATA-13/14: opaque UTF-8 hash, not an inferred Person ID."""
        namespace = SMALL_SPEC.namespace
        expected = "0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d"
        self.assertEqual(make_face_id(namespace, "000001.jpg"), expected)
        self.assertEqual(make_face_id(namespace, "000001.jpg"), expected)
        self.assertNotEqual(make_face_id(namespace, "000002.jpg"), expected)
        self.assertNotEqual(make_face_id(namespace + "-other", "000001.jpg"), expected)
        self.assertRegex(make_face_id("namespace", "é,\"quoted\""), r"^[0-9a-f]{64}$")
        for bad_namespace, bad_key in (("", "key"), ("namespace", ""), ("a\x00b", "key"), ("a", "b\x00c")):
            with self.subTest(namespace=bad_namespace, source_key=bad_key):
                with self.assertRaises(ManifestError):
                    make_face_id(bad_namespace, bad_key)


class RealDatasetManifestTests(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("CELEBA_DATASET_ROOT"), "set CELEBA_DATASET_ROOT for read-only dataset check")
    def test_approved_extracted_dataset(self):
        """DSDATA-02/07: real selected counts, hashes and path existence."""
        manifest = build_celeba_manifest(Path(os.environ["CELEBA_DATASET_ROOT"]))
        self.assertEqual((len(manifest.gallery), len(manifest.validation), len(manifest.test)), (8000, 1000, 1000))
        self.assertEqual(manifest.source_csv_sha256, "62b4e7ba17c331076e4bd867cef693fae43835b5d6de4ef87108ae05cb7e0a95")
        self.assertEqual(manifest.combined_sha256, "22d7d095c7f902d4c9c49a68c699056c8d44e53e15615b9b93227c522f7bdbf3")
        entries = manifest.gallery + manifest.validation + manifest.test
        self.assertEqual(len({entry.source_key for entry in entries}), 10000)
        self.assertEqual(len({entry.face_id for entry in entries}), 10000)


if __name__ == "__main__":
    unittest.main()
