"""Stage 6 raw-result mapping fixtures; no HTTP or confidence policy."""

import unittest
from pathlib import Path

from python.gallery_catalog import GalleryCatalogError, GalleryPhoto
from python.response_protocol import RankedMatch, RawResult, WorkerErrorFrame
from python.service_mapping import map_raw_result


FIRST = "a" * 64
SECOND = "b" * 64
THIRD = "c" * 64


class FakeCatalog:
    def __init__(self, references=None, failure=None):
        self.references = references or {
            FIRST: "gallery/first.jpg",
            SECOND: "gallery/second.jpg",
            THIRD: "gallery/third.jpg",
        }
        self.failure = failure
        self.calls = []

    def resolve(self, face_id):
        self.calls.append(face_id)
        if self.failure is not None and face_id == self.failure[0]:
            raise GalleryCatalogError(self.failure[1], "photo unavailable")
        if face_id not in self.references:
            raise GalleryCatalogError("UNKNOWN_FACE_ID", "unknown gallery Face ID")
        return GalleryPhoto(face_id, self.references[face_id],
                            Path("C:/private/gallery") / face_id)


def raw_result(mode="LSH", ranked=(), group=(), candidates=0):
    return RawResult(7, mode, 4 if mode == "LSH" else 0,
                     2 if mode == "LSH" else 0, candidates,
                     candidates, 12345, ranked, group)


class ServiceMappingTests(unittest.TestCase):
    def test_map01_ranked_order_scores_and_counters_are_preserved(self):
        raw = raw_result(ranked=(RankedMatch(FIRST, 0.75),
                                 RankedMatch(SECOND, 0.75)),
                         group=(FIRST, SECOND, THIRD), candidates=3)
        catalog = FakeCatalog()
        mapped = map_raw_result(raw, catalog)
        self.assertEqual((mapped.request_id, mapped.mode, mapped.k, mapped.l,
                          mapped.candidate_count, mapped.comparison_count,
                          mapped.algorithm_ns), (7, "LSH", 4, 2, 3, 3, 12345))
        self.assertEqual(tuple(item.face_id for item in mapped.ranked), (FIRST, SECOND))
        self.assertEqual(tuple(item.cosine_score for item in mapped.ranked), (0.75, 0.75))
        self.assertEqual(tuple(item.image_ref for item in mapped.ranked),
                         ("gallery/first.jpg", "gallery/second.jpg"))
        self.assertEqual(tuple(item.photo_url for item in mapped.ranked),
                         ("/photos/" + FIRST, "/photos/" + SECOND))
        self.assertEqual(tuple(item.face_id for item in mapped.group_photos),
                         (FIRST, SECOND, THIRD))
        self.assertEqual(len(mapped.group_photos), 3)
        self.assertNotIn("private", repr(mapped))
        self.assertEqual(catalog.calls, [FIRST, SECOND, FIRST, SECOND, THIRD])

    def test_map02_complete_group_is_not_limited_by_ranked_count(self):
        raw = raw_result(ranked=(RankedMatch(FIRST, 0.9),),
                         group=(FIRST, SECOND, THIRD), candidates=3)
        mapped = map_raw_result(raw, FakeCatalog())
        self.assertEqual(len(mapped.ranked), 1)
        self.assertEqual(len(mapped.group_photos), 3)
        self.assertEqual(mapped.group_photos[-1].photo_url, "/photos/" + THIRD)

    def test_map03_exact_without_group_and_empty_lsh(self):
        exact = raw_result(mode="EXACT", ranked=(RankedMatch(FIRST, 0.5),),
                           candidates=1)
        mapped_exact = map_raw_result(exact, FakeCatalog())
        self.assertEqual((mapped_exact.mode, mapped_exact.k, mapped_exact.l),
                         ("EXACT", 0, 0))
        self.assertEqual(mapped_exact.group_photos, ())
        empty = map_raw_result(raw_result(), FakeCatalog())
        self.assertEqual((empty.ranked, empty.group_photos, empty.candidate_count),
                         ((), (), 0))

    def test_map04_error_frame_or_unknown_id_never_maps_as_success(self):
        with self.assertRaises(ValueError):
            map_raw_result(WorkerErrorFrame(7, "SEARCH_FAILED"), FakeCatalog())
        with self.assertRaises(GalleryCatalogError) as caught:
            map_raw_result(raw_result(ranked=(RankedMatch("d" * 64, 0.5),),
                                      candidates=1), FakeCatalog())
        self.assertEqual(caught.exception.code, "UNKNOWN_FACE_ID")

    def test_map05_missing_or_escaping_group_member_fails_whole_mapping(self):
        raw = raw_result(ranked=(RankedMatch(FIRST, 0.9),),
                         group=(FIRST, SECOND), candidates=2)
        for code in ("PHOTO_UNAVAILABLE", "PHOTO_OUTSIDE_ROOT"):
            with self.subTest(code=code):
                catalog = FakeCatalog(failure=(SECOND, code))
                with self.assertRaises(GalleryCatalogError) as caught:
                    map_raw_result(raw, catalog)
                self.assertEqual(caught.exception.code, code)


if __name__ == "__main__":
    unittest.main()
