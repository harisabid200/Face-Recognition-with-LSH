"""Synthetic D-081 accepted/rejected accounting and batch boundaries."""

import math
import unittest
from dataclasses import replace
from pathlib import Path

from python.celeba_manifest import ManifestEntry, make_face_id
from python.embedding_batch import EmbeddingBatchError, embed_entries
from python.face_embedding import FaceEmbeddingError


def entry(split: str, name: str) -> ManifestEntry:
    return ManifestEntry(split, make_face_id("test-namespace", name), "test-namespace", name, f"images/{name}")


class FakeEmbedder:
    def __init__(self, outcomes):
        self.outcomes = outcomes
        self.calls = []

    def embed_image(self, path):
        self.calls.append(path)
        outcome = self.outcomes[path.name]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class EmbeddingBatchTests(unittest.TestCase):
    def setUp(self):
        self.root = Path.cwd()

    def test_mixed_outcomes_keep_frozen_order_and_full_count(self):
        """PY-11: one accepted or D-035 rejection per selected Face ID."""
        names = ("a.jpg", "b.jpg", "c.jpg", "d.jpg", "e.jpg", "f.jpg")
        entries = tuple(entry("gallery", name) for name in names)
        outcomes = {
            "a.jpg": [0.25] * 128,
            "b.jpg": FaceEmbeddingError("NO_FACE", "none"),
            "c.jpg": FaceEmbeddingError("MULTIPLE_FACES", "many"),
            "d.jpg": FaceEmbeddingError("IMAGE_READ_ERROR", "bad"),
            "e.jpg": FaceEmbeddingError("MODEL_ERROR", "model"),
            "f.jpg": [math.nan] + [0.0] * 127,
        }
        fake = FakeEmbedder(outcomes)

        result = embed_entries(entries, self.root, fake)

        self.assertEqual(result.selected_count, 6)
        self.assertEqual([record.face_id for record in result.accepted], [entries[0].face_id])
        self.assertEqual(result.accepted[0].values, tuple([0.25] * 128))
        self.assertEqual(
            [record.reason for record in result.rejected],
            ["NO_FACE", "MULTIPLE_FACES", "IMAGE_READ_ERROR", "MODEL_ERROR", "INVALID_EMBEDDING"],
        )
        self.assertEqual([record.source_key for record in result.rejected], list(names[1:]))
        self.assertEqual([path.name for path in fake.calls], list(names))

    def test_preflight_rejects_duplicates_and_unsafe_paths_before_inference(self):
        """PY-11: structural failures cannot publish a partial batch."""
        first = entry("gallery", "a.jpg")
        bad_batches = (
            (first, first),
            (first, replace(entry("gallery", "b.jpg"), source_key=first.source_key)),
            (first, replace(entry("gallery", "b.jpg"), image_ref=first.image_ref)),
            (first, entry("validation", "b.jpg")),
            (replace(first, image_ref="../outside.jpg"),),
            (replace(first, image_ref="C:/outside.jpg"),),
            (replace(first, face_id="not-a-face-id"),),
        )
        for entries in bad_batches:
            fake = FakeEmbedder({"a.jpg": [0.1] * 128})
            with self.subTest(entries=entries):
                with self.assertRaises(EmbeddingBatchError):
                    embed_entries(entries, self.root, fake)
                self.assertEqual(fake.calls, [])

    def test_unknown_code_and_unexpected_exception_abort(self):
        """PY-11: only approved per-image errors are recorded rejections."""
        entries = (entry("gallery", "a.jpg"), entry("gallery", "b.jpg"))
        for error, expected in (
            (FaceEmbeddingError("UNKNOWN", "bad code"), EmbeddingBatchError),
            (RuntimeError("unexpected"), RuntimeError),
        ):
            fake = FakeEmbedder({"a.jpg": [0.1] * 128, "b.jpg": error})
            with self.subTest(error=type(error).__name__):
                with self.assertRaises(expected):
                    embed_entries(entries, self.root, fake)
                self.assertEqual([path.name for path in fake.calls], ["a.jpg", "b.jpg"])

    def test_gallery_and_query_splits_use_same_path_and_empty_batch_is_valid(self):
        """PY-11: batch logic does not depend on split or Person ID."""
        fake = FakeEmbedder({"a.jpg": [0.2] * 128, "b.jpg": [0.3] * 128})
        gallery = embed_entries((entry("gallery", "a.jpg"),), self.root, fake)
        validation = embed_entries((entry("validation", "b.jpg"),), self.root, fake)
        empty = embed_entries((), self.root, fake)

        self.assertEqual((gallery.selected_count, validation.selected_count, empty.selected_count), (1, 1, 0))
        self.assertEqual((len(gallery.accepted), len(validation.accepted), len(empty.accepted)), (1, 1, 0))
        self.assertEqual([path.name for path in fake.calls], ["a.jpg", "b.jpg"])
        self.assertFalse(hasattr(gallery, "person_id"))


if __name__ == "__main__":
    unittest.main()
