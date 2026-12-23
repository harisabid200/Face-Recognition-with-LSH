"""Stage 5 Task 9: Python ownership of worker startup and clean QUIT."""

from dataclasses import replace
import io
import shutil
import subprocess
import sys
import unittest
import uuid
from unittest import mock

from python.embedding_artifacts import publish_artifacts
from python.embedding_batch import EmbeddingBatch
from python.worker_client import WorkerClient, WorkerClientError
from evaluation.measurement_file import read_measurements
from tests.test_embedding_artifacts import DERIVED, MODEL, ROOT, fixture


WORKER = ROOT / "sfr_worker.exe"


class WorkerClientTests(unittest.TestCase):
    def setUp(self):
        self.manifest, batches = fixture()
        unit = (1.0,) + (0.0,) * 127
        safe = []
        for batch in batches:
            safe.append(EmbeddingBatch(batch.selected_count,
                                       tuple(replace(item, values=unit) for item in batch.accepted),
                                       batch.rejected))
        self.target = DERIVED / ("synthetic_worker_" + uuid.uuid4().hex)
        publish_artifacts(self.manifest, *safe, MODEL, self.target)
        self.addCleanup(self.cleanup_bundle)

    def cleanup_bundle(self):
        if self.target.exists():
            resolved = self.target.resolve()
            if resolved.parent != DERIVED.resolve():
                raise RuntimeError("refusing unsafe test cleanup")
            shutil.rmtree(resolved)

    def client(self, **changes):
        options = dict(run_dir=self.target, worker_executable=WORKER,
                       k=4, l=2, seed=17, startup_timeout=2.0,
                       search_timeout=2.0)
        options.update(changes)
        return WorkerClient(**options)

    def fake(self, code):
        launched = []

        def factory(arguments, **kwargs):
            process = subprocess.Popen([sys.executable, "-u", "-c", code], **kwargs)
            launched.append((arguments, process))
            return process

        return factory, launched

    def test_pystart01_real_worker_ready_and_clean_quit(self):
        self.assertTrue(WORKER.is_file())
        client = self.client().start()
        self.assertTrue(client.ready)
        self.assertIsNotNone(client.pid)
        self.assertEqual(client.gallery_face_ids,
                         (self.manifest.gallery[0].face_id,
                          self.manifest.gallery[2].face_id))
        self.assertEqual(len(client.gallery_digest), 64)
        client.close()
        self.assertFalse(client.ready)
        self.assertIsNone(client.pid)
        self.assertEqual(client.gallery_face_ids, ())
        self.assertIsNone(client.gallery_digest)
        client.close()

    def test_eval32_optional_measurement_file_joins_client_search(self):
        sidecar = DERIVED / ("synthetic_worker_measure_" + uuid.uuid4().hex + ".csv")
        self.addCleanup(lambda: sidecar.unlink(missing_ok=True))
        vector = (1.0,) + (0.0,) * 127
        client = self.client(evaluation_output=sidecar).start()
        try:
            result = client.search(mode="EXACT", r=1, embedding=vector)
        finally:
            client.close()
        self.assertEqual(result.request_id, 1)
        joined = read_measurements(sidecar, k=4, l=2, seed=17,
                                   gallery_count=2,
                                   expected_requests=((result.request_id,
                                                       result.mode),))
        self.assertGreater(joined.index.index_total_bytes, 0)
        self.assertGreater(joined.queries[0].scratch_capacity_bytes, 0)
        with self.assertRaises(WorkerClientError):
            self.client(evaluation_output=sidecar)

    def test_eval32_existing_measurement_path_refused_before_spawn(self):
        def forbidden(*args, **kwargs):
            raise AssertionError("worker must not spawn")

        sidecar = DERIVED / ("synthetic_worker_existing_" + uuid.uuid4().hex + ".csv")
        self.addCleanup(lambda: sidecar.unlink(missing_ok=True))
        client = self.client(evaluation_output=sidecar, _popen_factory=forbidden)
        sidecar.touch()
        with self.assertRaises(WorkerClientError) as caught:
            client.start()
        self.assertEqual(caught.exception.code, "INVALID_CONFIG")

    def test_pystart02_tau_key_and_argv_without_shell(self):
        code = ("import sys\n"
                "print('READY,1,2', flush=True)\n"
                "sys.stdin.buffer.readline()\n"
                "print('BYE,1', flush=True)\n")
        factory, launched = self.fake(code)
        client = self.client(tau="0.75", _popen_factory=factory).start()
        arguments, process = launched[0]
        self.assertEqual(arguments[:3], [str(WORKER), "--gallery", str(self.target / "gallery.csv")])
        self.assertEqual(arguments[-4:], ["--tau", "0.75", "--gallery-key", client.gallery_digest])
        self.assertIsNone(process.poll())
        client.close()
        self.assertEqual(process.returncode, 0)
        real = self.client(tau="1.0").start()
        self.assertTrue(real.ready)
        real.close()

    def test_pystart03_invalid_artifact_or_configuration_never_spawns(self):
        def forbidden(*args, **kwargs):
            raise AssertionError("worker must not spawn")

        gallery = self.target / "gallery.csv"
        gallery.write_bytes(gallery.read_bytes() + b"x")
        with self.assertRaises(WorkerClientError) as caught:
            self.client(_popen_factory=forbidden).start()
        self.assertEqual(caught.exception.code, "ARTIFACT_INVALID")
        for bad in (dict(k=0), dict(seed=-1), dict(tau="1e-2"),
                    dict(tau="1.00000000000000001"),
                    dict(evaluation_output=7),
                    dict(evaluation_output=self.target),
                    dict(evaluation_output=self.target / "missing" / "measure.csv"),
                    dict(evaluation_output="bad\x00path"),
                    dict(startup_timeout=0), dict(search_timeout=float("nan"))):
            with self.subTest(bad=bad), self.assertRaises(WorkerClientError):
                self.client(**bad, _popen_factory=forbidden)

    def test_pystart04_bad_ready_eof_and_stderr_flood_are_controlled(self):
        scripts = (
            "print('READY,2,2', flush=True)",
            "print('READY,1,3', flush=True)",
            "print('READY,1,2,extra', flush=True)",
            "print('READY,1,2' + 'x'*4100, flush=True)",
            "import sys; sys.exit(3)",
        )
        for script in scripts:
            with self.subTest(script=script):
                factory, launched = self.fake(script)
                client = self.client(_popen_factory=factory)
                with self.assertRaises(WorkerClientError):
                    client.start()
                self.assertFalse(client.ready)
                self.assertIsNotNone(launched[0][1].poll())
        class ExitedAfterReady:
            stdin = io.BytesIO()
            stdout = io.BytesIO(b"READY,1,2\n")
            stderr = io.BytesIO()
            pid = 123

            def poll(self):
                return 3

        client = self.client(_popen_factory=lambda *args, **kwargs: ExitedAfterReady())
        with self.assertRaises(WorkerClientError) as caught:
            client.start()
        self.assertEqual(caught.exception.code, "STARTUP_FAILED")
        self.assertFalse(client.ready)
        flood = ("import sys\n"
                 "sys.stderr.write('x'*200000); sys.stderr.flush()\n"
                 "print('READY,1,2', flush=True)\n"
                 "sys.stdin.buffer.readline()\n"
                 "print('BYE,1', flush=True)\n")
        factory, launched = self.fake(flood)
        client = self.client(_popen_factory=factory).start()
        self.assertTrue(client.ready)
        client.close()
        self.assertEqual(launched[0][1].returncode, 0)

    def test_pystart05_startup_deadline_reaps_worker(self):
        factory, launched = self.fake("import time; time.sleep(10)")
        client = self.client(startup_timeout=0.1, _popen_factory=factory)
        with self.assertRaises(WorkerClientError) as caught:
            client.start()
        self.assertEqual(caught.exception.code, "TIMEOUT")
        self.assertIsNotNone(launched[0][1].poll())
        self.assertFalse(client.ready)
        factory, launched = self.fake("import time; time.sleep(10)")
        client = self.client(_popen_factory=factory)
        with mock.patch("python.worker_client.threading.Thread.start",
                        side_effect=RuntimeError("thread unavailable")):
            with self.assertRaises(WorkerClientError) as caught:
                client.start()
        self.assertEqual(caught.exception.code, "STARTUP_FAILED")
        self.assertIsNotNone(launched[0][1].poll())

    def test_pystart06_bad_bye_or_stalled_exit_reaps_worker(self):
        scripts = (
            "import sys; print('READY,1,2', flush=True); sys.stdin.buffer.readline(); print('WRONG', flush=True)",
            "import sys,time; print('READY,1,2', flush=True); sys.stdin.buffer.readline(); print('BYE,1', flush=True); time.sleep(10)",
        )
        for script in scripts:
            with self.subTest(script=script):
                factory, launched = self.fake(script)
                client = self.client(search_timeout=0.1, _popen_factory=factory).start()
                with self.assertRaises(WorkerClientError):
                    client.close()
                self.assertFalse(client.ready)
                self.assertIsNotNone(launched[0][1].poll())


if __name__ == "__main__":
    unittest.main()
