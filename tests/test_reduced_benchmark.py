"""Synthetic complete six-row evidence and corruption regression tests."""

from dataclasses import asdict
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from evaluation import reduced_benchmark as reduced
from python.response_protocol import RankedMatch, RawResult


GALLERY = tuple(f"{i:064x}" for i in range(5))
QUERY_IDS = {s: tuple(f"{1000 + j * 100 + i:064x}" for i in range(100))
             for j, s in enumerate(reduced.SPLITS)}


class FakeClient:
    def __init__(self, **kwargs):
        self.k, self.l = kwargs["k"], kwargs["l"]
        self.path = kwargs["evaluation_output"]
        self.ready = False
        self.request_id = 0

    def start(self):
        self.ready = True
        self.path.write_bytes(f"SFRMEASURE,1\nINDEX,{self.k},{self.l},1,5,200,10,10,10,10,10,10,60,100,80,20,320\n".encode("ascii"))

    def close(self):
        self.ready = False

    def search(self, *, mode, r, embedding):
        self.request_id += 1
        with self.path.open("a", encoding="ascii", newline="\n") as handle:
            handle.write(f"QUERY,{self.request_id},{mode},40\n")
        return RawResult(self.request_id, mode,
                         self.k if mode == "LSH" else 0,
                         self.l if mode == "LSH" else 0,
                         5, 5, 10 if mode == "LSH" else 20,
                         tuple(RankedMatch(face, 1 - i / 10) for i, face in enumerate(GALLERY[:r])), ())


def fixture():
    audit = {"files": {"gallery.csv": "a" * 64}, "model": {}, "slice": {}}
    parsed = {"gallery": (GALLERY, ((1.0,) * 128,) * 5)}
    for split in reduced.SPLITS:
        parsed[split] = QUERY_IDS[split], ((1.0,) * 128,) * 100
    return audit, parsed


class ReducedBenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.patch = patch.object(reduced, "read_artifacts", return_value=fixture())
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.temp = tempfile.TemporaryDirectory(prefix="sfr_reduced_")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.output = self.root / "run"
        self.worker = self.root / "worker.exe"
        self.worker.write_bytes(b"synthetic worker fixture")

    def run_fixture(self):
        with patch.object(reduced, "_command", return_value="synthetic"):
            return reduced.run(self.output, self.root, self.worker,
                               client_factory=FakeClient)

    def test_complete_schedule_recomputation_and_artifacts(self):
        summary = self.run_fixture()
        self.assertEqual(len(summary["rows"]), 6)
        for row in summary["rows"]:
            self.assertEqual(row["speedup"], 2)
            self.assertEqual(row["final_recall_at_5"], 1)
            self.assertEqual(row["candidate_recall_at_5"], 1)
            self.assertEqual(row["mean_candidates"], 5)
        self.assertEqual(reduced.audit(self.output), summary)
        raw = (self.output / "raw.jsonl").read_text().splitlines()
        self.assertEqual(len(raw), 3160)
        self.assertTrue((self.output / "validation.svg").is_file())
        self.assertTrue((self.output / "summary.csv").is_file())

    def test_hash_and_schedule_tampering_rejected(self):
        self.run_fixture()
        path = self.output / "raw.jsonl"
        rows = path.read_text().splitlines()
        first = json.loads(rows[0])
        first["query_id"] = "wrong"
        rows[0] = reduced._json(first)
        path.write_text("\n".join(rows) + "\n", encoding="ascii")
        with self.assertRaisesRegex(reduced.ReducedError, "hash"):
            reduced.audit(self.output)
        manifest_path = self.output / "manifest.json"
        manifest = json.loads(manifest_path.read_text())
        manifest["raw_sha256"] = reduced._hash(path)
        manifest_path.write_text(reduced._json(manifest), encoding="utf-8")
        with self.assertRaisesRegex(reduced.ReducedError, "schedule"):
            reduced.audit(self.output)

    def test_no_overwrite_or_reduced_policy_drift(self):
        self.run_fixture()
        with self.assertRaises(FileExistsError):
            self.run_fixture()
        path = self.output / "manifest.json"
        manifest = json.loads(path.read_text())
        manifest["policy"]["seed"] = 2
        path.write_text(reduced._json(manifest), encoding="utf-8")
        with self.assertRaisesRegex(reduced.ReducedError, "policy"):
            reduced.audit(self.output)


if __name__ == "__main__":
    unittest.main()
