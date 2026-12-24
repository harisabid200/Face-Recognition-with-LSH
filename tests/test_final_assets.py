"""Opt-in final accepted-photo integrity after the approved dataset quarantine."""

import os
from pathlib import Path
import unittest

from python.embedding_artifacts import read_artifacts


@unittest.skipUnless(os.environ.get("RUN_FINAL_ASSET_TESTS") == "1",
                     "final local accepted-photo inventory is opt-in")
class FinalAssetTests(unittest.TestCase):
    def test_all_persisted_accepted_photos_remain_present_and_contained(self):
        root = Path(__file__).resolve().parents[1]
        image_root = Path(os.environ["CELEBA_DATASET_ROOT"]).resolve(strict=True)
        audit, parsed = read_artifacts(
            root / "local_assets" / "derived" / "celeba_d037_dlib2001_v1")
        count = 0
        seen = set()
        for split, expected in (("gallery", 7750), ("validation", 967), ("test", 971)):
            self.assertEqual(len(parsed[split][0]), expected)
            for row in audit["splits"][split]["entries"]:
                if row["status"] != "accepted":
                    continue
                path = (image_root / row["image_ref"]).resolve(strict=True)
                self.assertTrue(path.is_relative_to(image_root))
                self.assertTrue(path.is_file())
                self.assertNotIn(row["face_id"], seen)
                seen.add(row["face_id"])
                count += 1
        self.assertEqual(count, 9688)


if __name__ == "__main__":
    unittest.main()
