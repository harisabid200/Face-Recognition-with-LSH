"""Stage 5 Task 10: locked persistent Python SEARCH transactions."""

from concurrent.futures import ThreadPoolExecutor
import shutil
import subprocess
import sys
import threading
import time
import unittest
import uuid

from python.celeba_manifest import CelebaManifest, ManifestEntry, make_face_id
from python.embedding_artifacts import publish_artifacts
from python.embedding_batch import BatchAccepted, EmbeddingBatch
from python.response_protocol import RawResult, WorkerErrorFrame
from python.worker_client import WorkerClient, WorkerClientError
from tests.test_embedding_artifacts import DERIVED, MODEL, ROOT


WORKER = ROOT / "sfr_worker.exe"
NS = "synthetic-worker-search-v1"
UNIT = (1.0,) + (0.0,) * 127


class WorkerSearchClientTests(unittest.TestCase):
    def setUp(self):
        self.target = DERIVED / ("synthetic_client_search_" + uuid.uuid4().hex)
        self.addCleanup(self.cleanup_bundle)
        self.ids = self.publish(2)

    def cleanup_bundle(self):
        if self.target.exists():
            resolved = self.target.resolve()
            if resolved.parent != DERIVED.resolve():
                raise RuntimeError("refusing unsafe test cleanup")
            shutil.rmtree(resolved)

    def publish(self, count):
        gallery = []
        accepted = []
        for index in range(count):
            name = f"{index + 1:06d}.jpg"
            face_id = make_face_id(NS, name)
            image_ref = "images/" + name
            gallery.append(ManifestEntry("gallery", face_id, NS, name, image_ref))
            accepted.append(BatchAccepted(face_id, name, image_ref, UNIT))
        manifest = CelebaManifest(tuple(gallery), (), (),
                                  *(letter * 64 for letter in "cdefa"))
        batch = EmbeddingBatch(count, tuple(accepted), ())
        empty = EmbeddingBatch(0, (), ())
        publish_artifacts(manifest, batch, empty, empty, MODEL, self.target)
        return tuple(item.face_id for item in gallery)

    def client(self, **changes):
        options = dict(run_dir=self.target, worker_executable=WORKER,
                       k=4, l=2, seed=17, startup_timeout=2.0,
                       search_timeout=2.0)
        options.update(changes)
        return WorkerClient(**options)

    def fake(self, code):
        launched = []

        def factory(arguments, **kwargs):
            process = subprocess.Popen([sys.executable, "-u", "-c", code,
                                        arguments[2]], **kwargs)
            launched.append(process)
            return process

        return factory, launched

    def fake_sequence(self, codes):
        launched = []
        arguments_seen = []

        def factory(arguments, **kwargs):
            process = subprocess.Popen([sys.executable, "-u", "-c",
                                        codes[len(launched)], arguments[2]], **kwargs)
            launched.append(process)
            arguments_seen.append(arguments)
            return process

        return factory, launched, arguments_seen

    def test_pysearch01_sequential_lsh_exact_same_process(self):
        client = self.client().start()
        pid = client.pid
        lsh = client.search(mode="LSH", r=2, embedding=UNIT)
        exact = client.search(mode="EXACT", r=1, embedding=UNIT)
        self.assertEqual(client.pid, pid)
        self.assertIsInstance(lsh, RawResult)
        self.assertIsInstance(exact, RawResult)
        self.assertEqual((lsh.request_id, exact.request_id), (1, 2))
        self.assertEqual((lsh.mode, lsh.k, lsh.l, lsh.candidate_count),
                         ("LSH", 4, 2, 2))
        self.assertEqual((exact.mode, exact.k, exact.l, exact.candidate_count),
                         ("EXACT", 0, 0, 2))
        self.assertEqual(tuple(item.face_id for item in lsh.ranked), self.ids)
        self.assertEqual(exact.ranked[0].face_id, self.ids[0])
        self.assertEqual(lsh.group_face_ids, ())
        client.close()

    def test_pysearch02_tau_group_and_local_validation(self):
        client = self.client(tau="1.0").start()
        with self.assertRaises(WorkerClientError) as caught:
            client.search(mode="LSH", r=3, embedding=UNIT)
        self.assertEqual(caught.exception.code, "INVALID_QUERY")
        self.assertTrue(client.ready)
        result = client.search(mode="LSH", r=1, embedding=UNIT)
        self.assertEqual(result.request_id, 1)
        self.assertEqual(result.group_face_ids, self.ids)
        self.assertEqual(len(result.ranked), 1)
        client.close()

    def test_pysearch03_concurrent_callers_serialize_one_worker(self):
        client = self.client().start()
        pid = client.pid
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(client.search, mode="EXACT", r=1,
                                   embedding=UNIT) for _ in range(2)]
            replies = [future.result(timeout=5) for future in futures]
        self.assertEqual({item.request_id for item in replies}, {1, 2})
        self.assertEqual(client.pid, pid)
        client.close()

    def test_pysearch04_correlated_worker_error_keeps_session(self):
        code = ("import sys\n"
                "print('READY,1,2', flush=True)\n"
                "sys.stdin.buffer.readline()\n"
                "print('ERROR,1,SEARCH_FAILED', flush=True)\n"
                "sys.stdin.buffer.readline()\n"
                "print('BYE,1', flush=True)\n")
        factory, launched = self.fake(code)
        client = self.client(_popen_factory=factory).start()
        reply = client.search(mode="LSH", r=1, embedding=UNIT)
        self.assertEqual(reply, WorkerErrorFrame(1, "SEARCH_FAILED"))
        self.assertTrue(client.ready)
        client.close()
        self.assertEqual(launched[0].returncode, 0)

    def test_pysearch05_malformed_eof_or_timeout_discards_no_retry(self):
        scripts = (
            ("print('READY,1,2', flush=True)\n"
             "import sys; sys.stdin.buffer.readline()\n"
             "print('RESULT,1,LSH,4,2,2,2,5,100,0', flush=True)\n", "PROTOCOL_ERROR"),
            ("print('READY,1,2', flush=True)\n"
             "import sys; sys.stdin.buffer.readline()\n", "PROTOCOL_ERROR"),
            ("print('READY,1,2', flush=True)\n"
             "import sys; sys.stdin.buffer.readline()\n"
             "print('RESULT,1,LSH,4,2,2,2,5,1,0', flush=True)\n", "PROTOCOL_ERROR"),
            ("print('READY,1,2', flush=True)\n"
             "import sys; sys.stdin.buffer.readline()\n"
             "print('ERROR,2,SEARCH_FAILED', flush=True)\n", "PROTOCOL_ERROR"),
            ("print('READY,1,2', flush=True)\n"
             "import sys,time; sys.stdin.buffer.readline(); time.sleep(10)\n", "TIMEOUT"),
        )
        for code, expected in scripts:
            with self.subTest(expected=expected):
                factory, launched = self.fake(code)
                client = self.client(search_timeout=0.1,
                                     _popen_factory=factory).start()
                with self.assertRaises(WorkerClientError) as caught:
                    client.search(mode="LSH", r=1, embedding=UNIT)
                self.assertEqual(caught.exception.code, expected)
                self.assertFalse(client.ready)
                self.assertEqual(len(launched), 1)
                self.assertIsNotNone(launched[0].poll())

    def test_pysearch07_exited_worker_is_discarded_before_search(self):
        code = ("import sys,time\nprint('READY,1,2',flush=True)\n"
                "time.sleep(10)\n")
        replacement = ("import sys\nprint('READY,1,2',flush=True)\n"
                       "sys.stdin.buffer.readline()\n"
                       "print('RESULT,1,LSH,4,2,0,0,5,0,0')\n"
                       "print('END,1',flush=True)\n"
                       "sys.stdin.buffer.readline()\nprint('BYE,1',flush=True)\n")
        factory, launched, _ = self.fake_sequence((code, replacement))
        client = self.client(_popen_factory=factory).start()
        launched[0].kill()
        launched[0].wait(timeout=2)
        self.assertFalse(client.ready)
        self.assertEqual(client.search(mode="LSH", r=1, embedding=UNIT).request_id, 1)
        self.assertEqual(len(launched), 2)
        client.close()

    def test_pysearch08_concurrent_readiness_and_close(self):
        client = self.client().start()
        errors = []
        finished = threading.Event()

        def read_state():
            try:
                while not finished.is_set():
                    client.ready
                    client.pid
            except Exception as error:
                errors.append(error)

        reader = threading.Thread(target=read_state)
        reader.start()
        try:
            client.close()
        finally:
            finished.set()
            reader.join(timeout=2)
        self.assertFalse(reader.is_alive())
        self.assertEqual(errors, [])

    def test_pysearch09_unsolicited_trailing_row_rejected_on_next_call(self):
        code = ("import sys,time\n"
                "print('READY,1,2', flush=True)\n"
                "sys.stdin.buffer.readline()\n"
                "print('RESULT,1,LSH,4,2,0,0,5,0,0')\n"
                "print('END,1')\n"
                "print('PHOTO,'+'0'*64, flush=True)\n"
                "sys.stdin.buffer.readline()\n"
                "time.sleep(10)\n")
        factory, launched = self.fake(code)
        client = self.client(_popen_factory=factory).start()
        first = client.search(mode="LSH", r=1, embedding=UNIT)
        self.assertIsInstance(first, RawResult)
        deadline = time.monotonic() + 2
        while (client._stdout_queue.empty() and not client._stdout_buffer and
               time.monotonic() < deadline):
            time.sleep(0.005)
        self.assertTrue(not client._stdout_queue.empty() or client._stdout_buffer)
        with self.assertRaises(WorkerClientError) as caught:
            client.search(mode="LSH", r=1, embedding=UNIT)
        self.assertEqual(caught.exception.code, "PROTOCOL_ERROR")
        self.assertFalse(client.ready)
        self.assertIsNotNone(launched[0].poll())

    def test_pyrestart01_failed_query_then_next_restarts_same_configuration(self):
        bad = ("import sys\nprint('READY,1,2',flush=True)\n"
               "sys.stdin.buffer.readline()\n"
               "print('RESULT,1,LSH,4,2,0,0,5,1,0',flush=True)\n")
        good = ("import sys\nprint('READY,1,2',flush=True)\n"
                "request=sys.stdin.buffer.readline().decode('ascii').split(',')\n"
                "print('RESULT,'+request[1]+',LSH,4,2,0,0,5,0,0')\n"
                "print('END,'+request[1],flush=True)\n"
                "sys.stdin.buffer.readline()\nprint('BYE,1',flush=True)\n")
        factory, launched, arguments = self.fake_sequence((bad, good))
        client = self.client(tau="0.5", _popen_factory=factory).start()
        original_digest = client.gallery_digest
        with self.assertRaises(WorkerClientError) as caught:
            client.search(mode="LSH", r=1, embedding=UNIT)
        self.assertEqual(caught.exception.code, "PROTOCOL_ERROR")
        self.assertFalse(client.ready)
        result = client.search(mode="LSH", r=1, embedding=UNIT)
        self.assertEqual(result.request_id, 1)
        self.assertEqual(len(launched), 2)
        self.assertEqual(arguments[0], arguments[1])
        self.assertEqual(client.gallery_digest, original_digest)
        client.close()

    def test_pyrestart02_timeout_then_replacement_and_close_cancels_recovery(self):
        stalled = ("import sys,time\nprint('READY,1,2',flush=True)\n"
                   "sys.stdin.buffer.readline()\ntime.sleep(10)\n")
        good = ("import sys\nprint('READY,1,2',flush=True)\n"
                "sys.stdin.buffer.readline()\n"
                "print('RESULT,1,LSH,4,2,0,0,5,0,0')\n"
                "print('END,1',flush=True)\n"
                "sys.stdin.buffer.readline()\nprint('BYE,1',flush=True)\n")
        factory, launched, _ = self.fake_sequence((stalled, good))
        client = self.client(search_timeout=0.1, _popen_factory=factory).start()
        with self.assertRaises(WorkerClientError) as caught:
            client.search(mode="LSH", r=1, embedding=UNIT)
        self.assertEqual(caught.exception.code, "TIMEOUT")
        self.assertEqual(client.search(mode="LSH", r=1, embedding=UNIT).request_id, 1)
        client.close()
        with self.assertRaises(WorkerClientError) as caught:
            client.search(mode="LSH", r=1, embedding=UNIT)
        self.assertEqual(caught.exception.code, "NOT_READY")
        self.assertEqual(len(launched), 2)

    def test_pyrestart03_bad_replacement_ready_then_later_attempt(self):
        crashed = ("import sys\nprint('READY,1,2',flush=True)\n"
                   "sys.stdin.buffer.readline()\n")
        bad_ready = "print('READY,2,2',flush=True)\n"
        good = ("import sys\nprint('READY,1,2',flush=True)\n"
                "sys.stdin.buffer.readline()\n"
                "print('RESULT,1,LSH,4,2,0,0,5,0,0')\n"
                "print('END,1',flush=True)\n"
                "sys.stdin.buffer.readline()\nprint('BYE,1',flush=True)\n")
        factory, launched, _ = self.fake_sequence((crashed, bad_ready, good))
        client = self.client(_popen_factory=factory).start()
        with self.assertRaises(WorkerClientError):
            client.search(mode="LSH", r=1, embedding=UNIT)
        with self.assertRaises(WorkerClientError) as caught:
            client.search(mode="LSH", r=1, embedding=UNIT)
        self.assertEqual(caught.exception.code, "PROTOCOL_ERROR")
        self.assertFalse(client.ready)
        self.assertEqual(client.search(mode="LSH", r=1, embedding=UNIT).request_id, 1)
        self.assertEqual(len(launched), 3)
        client.close()

    def test_pyrestart04_bundle_change_blocks_restart_before_spawn(self):
        stalled = ("import sys,time\nprint('READY,1,2',flush=True)\n"
                   "sys.stdin.buffer.readline()\ntime.sleep(10)\n")
        factory, launched, _ = self.fake_sequence((stalled,))
        client = self.client(search_timeout=0.1, _popen_factory=factory).start()
        with self.assertRaises(WorkerClientError):
            client.search(mode="LSH", r=1, embedding=UNIT)
        gallery = self.target / "gallery.csv"
        gallery.write_bytes(gallery.read_bytes() + b"x")
        with self.assertRaises(WorkerClientError) as caught:
            client.search(mode="LSH", r=1, embedding=UNIT)
        self.assertEqual(caught.exception.code, "ARTIFACT_INVALID")
        self.assertEqual(len(launched), 1)
        self.assertFalse(client.ready)
        self.cleanup_bundle()
        self.ids = self.publish(3)
        with self.assertRaises(WorkerClientError) as caught:
            client.search(mode="LSH", r=1, embedding=UNIT)
        self.assertEqual(caught.exception.code, "ARTIFACT_INVALID")
        self.assertEqual(len(launched), 1)

    def test_pyrestart05_concurrent_later_callers_share_one_replacement(self):
        crashed = ("import sys\nprint('READY,1,2',flush=True)\n"
                   "sys.stdin.buffer.readline()\n")
        good = ("import sys\nprint('READY,1,2',flush=True)\n"
                "for _ in range(2):\n"
                " request=sys.stdin.buffer.readline().decode('ascii').split(',')\n"
                " print('RESULT,'+request[1]+',LSH,4,2,0,0,5,0,0')\n"
                " print('END,'+request[1],flush=True)\n"
                "sys.stdin.buffer.readline()\nprint('BYE,1',flush=True)\n")
        factory, launched, _ = self.fake_sequence((crashed, good))
        client = self.client(_popen_factory=factory).start()
        with self.assertRaises(WorkerClientError):
            client.search(mode="LSH", r=1, embedding=UNIT)
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(client.search, mode="LSH", r=1,
                                   embedding=UNIT) for _ in range(2)]
            results = [future.result(timeout=5) for future in futures]
        self.assertEqual({result.request_id for result in results}, {1, 2})
        self.assertEqual(len(launched), 2)
        client.close()

    def test_pyrestart06_never_started_and_failed_startup(self):
        bad = "print('READY,2,2',flush=True)\n"
        good = ("import sys\nprint('READY,1,2',flush=True)\n"
                "sys.stdin.buffer.readline()\n"
                "print('RESULT,1,LSH,4,2,0,0,5,0,0')\n"
                "print('END,1',flush=True)\n"
                "sys.stdin.buffer.readline()\nprint('BYE,1',flush=True)\n")
        factory, launched, _ = self.fake_sequence((bad, good))
        client = self.client(_popen_factory=factory)
        with self.assertRaises(WorkerClientError) as caught:
            client.search(mode="LSH", r=1, embedding=UNIT)
        self.assertEqual(caught.exception.code, "NOT_READY")
        self.assertEqual(len(launched), 0)
        with self.assertRaises(WorkerClientError) as caught:
            client.start()
        self.assertEqual(caught.exception.code, "PROTOCOL_ERROR")
        self.assertEqual(client.search(mode="LSH", r=1, embedding=UNIT).request_id, 1)
        self.assertEqual(len(launched), 2)
        client.close()

    def test_pysearch06_large_counted_group_uses_one_stdout_reader(self):
        self.cleanup_bundle()
        self.ids = self.publish(1000)
        code = ("import sys\n"
                "rows=open(sys.argv[1],encoding='ascii').read().splitlines()[1:]\n"
                "ids=[row.split(',')[0] for row in rows]\n"
                "print('READY,1,'+str(len(ids)),flush=True)\n"
                "sys.stdin.buffer.readline()\n"
                "print('RESULT,1,LSH,4,2,1000,1000,5,1,1000')\n"
                "print('MATCH,'+ids[0]+',1')\n"
                "for face_id in ids: print('PHOTO,'+face_id)\n"
                "print('END,1',flush=True)\n"
                "sys.stdin.buffer.readline()\n"
                "print('BYE,1',flush=True)\n")
        factory, launched = self.fake(code)
        client = self.client(tau="1.0", search_timeout=5.0,
                             _popen_factory=factory).start()
        reader = client._stdout_thread
        reply = client.search(mode="LSH", r=1, embedding=UNIT)
        self.assertEqual(reply.group_face_ids, self.ids)
        self.assertIs(client._stdout_thread, reader)
        self.assertTrue(reader.is_alive())
        client.close()
        self.assertEqual(launched[0].returncode, 0)


if __name__ == "__main__":
    unittest.main()
