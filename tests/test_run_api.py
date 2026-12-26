"""Stage 7 API-04/06 startup and loopback policy fixtures."""

import contextlib
import io
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from python import run_api


class FakeWorker:
    instances = []

    def __init__(self, **options):
        self.options = options
        self.ready = True
        self.gallery_face_ids = ("a" * 64,)
        self.closed = False
        self.__class__.instances.append(self)

    def start(self):
        return self

    def close(self):
        self.closed = True


class RunAPITests(unittest.TestCase):
    def setUp(self):
        FakeWorker.instances.clear()
        root = Path("local_assets").resolve()
        self.args = ["--run-dir", str(root), "--image-root", str(root),
                     "--worker", str(root / "worker.exe"),
                     "--landmark-model", str(root / "shape.dat"),
                     "--recognition-model", str(root / "resnet.dat"),
                     "--query-temp-dir", str(root), "--k", "4", "--l", "2",
                     "--seed", "1", "--port", "8765"]
        self.addCleanup(mock.patch.stopall)
        mock.patch.object(run_api, "model_profile", return_value={"fixture": True}).start()
        mock.patch.object(run_api, "require_gallery_profile").start()

    def test_api04_required_configuration_and_no_runtime_kl_default(self):
        parser = run_api.make_parser()
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                parser.parse_args([])
            with self.assertRaises(SystemExit):
                parser.parse_args(self.args[:-1] + ["65536"])
        args = parser.parse_args(self.args)
        self.assertEqual((args.k, args.l, args.seed, args.port), (4, 2, 1, 8765))
        self.assertIsNone(args.tau)
        self.assertEqual((args.startup_timeout, args.search_timeout), (300.0, 60.0))
        self.assertEqual(parser.parse_args(self.args + ["--tau", "0.7"]).tau, "0.7")

    def test_api06_server_is_always_loopback_and_worker_closes(self):
        catalog = SimpleNamespace(face_ids=("a" * 64,))
        with (mock.patch.object(run_api, "GalleryCatalog", return_value=catalog),
              mock.patch.object(run_api, "create_embedder", return_value=object()),
              mock.patch.object(run_api, "WorkerClient", FakeWorker),
              mock.patch.object(run_api.uvicorn, "run") as serve):
            run_api.main(self.args + ["--tau", "0.7"])
        self.assertEqual(len(FakeWorker.instances), 1)
        worker = FakeWorker.instances[0]
        self.assertEqual((worker.options["k"], worker.options["l"],
                          worker.options["seed"], worker.options["tau"],
                          worker.options["startup_timeout"],
                          worker.options["search_timeout"]),
                         (4, 2, 1, "0.7", 300.0, 60.0))
        self.assertTrue(worker.closed)
        self.assertEqual(serve.call_count, 1)
        self.assertEqual(serve.call_args.kwargs["host"], "127.0.0.1")
        self.assertEqual(serve.call_args.kwargs["port"], 8765)
        self.assertFalse(serve.call_args.kwargs["reload"])

    def test_api04_failure_after_worker_start_closes_worker(self):
        catalog = SimpleNamespace(face_ids=("b" * 64,))
        with (mock.patch.object(run_api, "GalleryCatalog", return_value=catalog),
              mock.patch.object(run_api, "create_embedder", return_value=object()),
              mock.patch.object(run_api, "WorkerClient", FakeWorker),
              mock.patch.object(run_api.uvicorn, "run") as serve):
            with self.assertRaises(Exception):
                run_api.main(self.args)
        self.assertTrue(FakeWorker.instances[0].closed)
        serve.assert_not_called()

    def test_facenet_selection_and_shutdown_close_its_session(self):
        embedder = mock.Mock()
        catalog = SimpleNamespace(face_ids=("a" * 64,))
        with (mock.patch.object(run_api, "GalleryCatalog", return_value=catalog),
              mock.patch.object(run_api, "create_embedder", return_value=embedder) as factory,
              mock.patch.object(run_api, "WorkerClient", FakeWorker),
              mock.patch.object(run_api.uvicorn, "run", side_effect=RuntimeError("synthetic server stop"))):
            with self.assertRaises(RuntimeError):
                run_api.main(self.args + ["--embedding-backend", "facenet128"])
        self.assertEqual(factory.call_args.args[0], "facenet128")
        embedder.close.assert_called_once()
        self.assertTrue(FakeWorker.instances[0].closed)

    def test_profile_mismatch_stops_before_worker_or_model_initialization(self):
        with (mock.patch.object(run_api, "require_gallery_profile", side_effect=ValueError("wrong model")),
              mock.patch.object(run_api, "WorkerClient") as worker,
              mock.patch.object(run_api, "create_embedder") as factory,
              contextlib.redirect_stderr(io.StringIO())):
            with self.assertRaises(SystemExit):
                run_api.main(self.args + ["--embedding-backend", "facenet128"])
        worker.assert_not_called()
        factory.assert_not_called()


if __name__ == "__main__":
    unittest.main()
