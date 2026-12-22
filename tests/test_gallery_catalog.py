"""Stage 6 catalog tests on a synthetic, verified artifact bundle."""

import json
import os
import shutil
import unittest
import uuid
from pathlib import Path
from unittest import mock

from python.embedding_artifacts import publish_artifacts
from python.gallery_catalog import GalleryCatalog, GalleryCatalogError
from tests.test_embedding_artifacts import DERIVED, MODEL, fixture


class GalleryCatalogTests(unittest.TestCase):
    def setUp(self):
        DERIVED.mkdir(parents=True, exist_ok=True)
        name = uuid.uuid4().hex
        self.work = DERIVED / ("synthetic_catalog_images_" + name)
        self.bundle = DERIVED / ("synthetic_catalog_bundle_" + name)
        self.work.mkdir()
        self.addCleanup(self.cleanup_work)
        self.image_root = self.work / "images"
        self.image_root.mkdir()
        self.manifest, batches = fixture()
        publish_artifacts(self.manifest, *batches, MODEL, self.bundle)
        for entry in (self.manifest.gallery[0], self.manifest.gallery[2]):
            path = self.image_root / entry.image_ref
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"synthetic image")

    def cleanup_work(self):
        for path in (self.work, self.bundle):
            if not path.exists():
                continue
            if path.resolve().parent != DERIVED.resolve():
                raise RuntimeError("refusing unsafe catalog test cleanup")
            shutil.rmtree(path)

    def test_cat01_accepted_gallery_ids_resolve_in_frozen_order(self):
        catalog = GalleryCatalog(self.bundle, self.image_root)
        expected = (self.manifest.gallery[0], self.manifest.gallery[2])
        self.assertEqual(catalog.face_ids, tuple(entry.face_id for entry in expected))
        photos = tuple(catalog.resolve(face_id) for face_id in catalog.face_ids)
        self.assertEqual(tuple(photo.image_ref for photo in photos),
                         tuple(entry.image_ref for entry in expected))
        self.assertEqual(tuple(photo.face_id for photo in photos), catalog.face_ids)
        self.assertTrue(all(photo.file_path.is_file() for photo in photos))
        self.assertTrue(all(photo.file_path.is_relative_to(self.image_root.resolve())
                            for photo in photos))

    def test_cat02_rejected_unknown_and_query_ids_are_not_gallery_photos(self):
        catalog = GalleryCatalog(self.bundle, self.image_root)
        for face_id in (self.manifest.gallery[1].face_id,
                        self.manifest.validation[0].face_id, "0" * 64, None, []):
            with self.subTest(face_id=face_id), self.assertRaises(GalleryCatalogError) as caught:
                catalog.resolve(face_id)
            self.assertEqual(caught.exception.code, "UNKNOWN_FACE_ID")

    def test_cat03_deleted_file_fails_at_resolve_time(self):
        catalog = GalleryCatalog(self.bundle, self.image_root)
        entry = self.manifest.gallery[0]
        (self.image_root / entry.image_ref).unlink()
        with self.assertRaises(GalleryCatalogError) as caught:
            catalog.resolve(entry.face_id)
        self.assertEqual(caught.exception.code, "PHOTO_UNAVAILABLE")

    def test_cat04_symlink_escape_is_rejected(self):
        catalog = GalleryCatalog(self.bundle, self.image_root)
        entry = self.manifest.gallery[0]
        link = self.image_root / entry.image_ref
        link.unlink()
        outside = self.work / "outside.jpg"
        outside.write_bytes(b"synthetic image")
        try:
            os.symlink(outside, link)
        except (OSError, NotImplementedError):
            # Windows without symlink privilege still exercises containment.
            with mock.patch.object(Path, "resolve", return_value=outside.resolve()):
                with self.assertRaises(GalleryCatalogError) as caught:
                    catalog.resolve(entry.face_id)
        else:
            with self.assertRaises(GalleryCatalogError) as caught:
                catalog.resolve(entry.face_id)
        self.assertEqual(caught.exception.code, "PHOTO_OUTSIDE_ROOT")

    def test_cat05_tampered_bundle_or_invalid_root_fails_before_lookup(self):
        with self.assertRaises(GalleryCatalogError) as caught:
            GalleryCatalog(self.bundle, self.work / "missing")
        self.assertEqual(caught.exception.code, "INVALID_CATALOG")
        gallery = self.bundle / "gallery.csv"
        gallery.write_bytes(gallery.read_bytes() + b"x")
        with self.assertRaises(GalleryCatalogError) as caught:
            GalleryCatalog(self.bundle, self.image_root)
        self.assertEqual(caught.exception.code, "INVALID_CATALOG")

    def test_cat06_unsafe_audit_reference_is_rejected(self):
        audit_path = self.bundle / "audit.json"
        audit = json.loads(audit_path.read_text(encoding="utf-8"))
        audit["splits"]["gallery"]["entries"][0]["image_ref"] = "../outside.jpg"
        audit_path.write_text(json.dumps(audit), encoding="utf-8")
        with self.assertRaises(GalleryCatalogError) as caught:
            GalleryCatalog(self.bundle, self.image_root)
        self.assertEqual(caught.exception.code, "INVALID_CATALOG")

    def test_cat07_resolution_io_error_is_not_reported_as_missing_file(self):
        catalog = GalleryCatalog(self.bundle, self.image_root)
        with mock.patch.object(Path, "resolve", side_effect=OSError("hidden local path")):
            with self.assertRaises(GalleryCatalogError) as caught:
                catalog.resolve(self.manifest.gallery[0].face_id)
        self.assertEqual(caught.exception.code, "PHOTO_RESOLVE_FAILED")


if __name__ == "__main__":
    unittest.main()
