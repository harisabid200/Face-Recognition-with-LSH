"""Stage 5 persistent worker startup and sequential raw SEARCH ownership."""

import hashlib
import math
import queue
import re
import subprocess
import threading
import time
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .embedding_artifacts import ArtifactError, read_artifacts
from .response_protocol import ProtocolDecodeError, decode_response
from .search_request_protocol import ProtocolEncodeError, encode_search_request


_MAX_U64 = (1 << 64) - 1
_TAU = re.compile(r"-?[0-9]+(?:\.[0-9]+)?\Z")


class WorkerClientError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _tau_text(value):
    if value is None:
        return None
    if type(value) is not str or not _TAU.fullmatch(value):
        raise WorkerClientError("INVALID_CONFIG", "tau must be a decimal string")
    try:
        exact = Decimal(value)
        rounded = float(value)
    except (InvalidOperation, ValueError, OverflowError) as error:
        raise WorkerClientError("INVALID_CONFIG", "tau is invalid") from error
    if not -1 <= exact <= 1 or not math.isfinite(rounded) or (exact != 0 and rounded == 0):
        raise WorkerClientError("INVALID_CONFIG", "tau is outside the worker range")
    return value


def _control_line(raw: bytes, kind: str, count: int | None = None) -> bool:
    if not raw or len(raw) > 4096 or not raw.endswith(b"\n"):
        return False
    content = raw[:-1]
    if content.endswith(b"\r"):
        content = content[:-1]
    if not content or any(byte < 32 or byte > 126 for byte in content):
        return False
    expected = f"READY,1,{count}" if kind == "READY" else "BYE,1"
    return content == expected.encode("ascii")


def _pump_stdout(stream, output, stop):
    while not stop.is_set():
        try:
            value = stream.read(65536)
        except (OSError, ValueError) as error:
            value = error
        while not stop.is_set():
            try:
                output.put(value, timeout=0.1)
                break
            except queue.Full:
                pass
        if not value or isinstance(value, BaseException):
            return


def _drain_stderr(stream):
    try:
        while stream.read(4096):
            pass
    except (OSError, ValueError):
        pass


class WorkerClient:
    """Own one worker and serialize complete raw SEARCH transactions."""

    def __init__(self, *, run_dir, worker_executable, k: int, l: int,
                 seed: int, tau: str | None = None,
                 evaluation_output=None,
                 startup_timeout: float = 300.0,
                 search_timeout: float = 60.0, _popen_factory=None):
        if (type(k) is not int or k <= 0 or type(l) is not int or l <= 0 or
                type(seed) is not int or not 0 <= seed <= _MAX_U64):
            raise WorkerClientError("INVALID_CONFIG", "invalid K/L/seed")
        for value in (startup_timeout, search_timeout):
            if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
                raise WorkerClientError("INVALID_CONFIG", "timeouts must be positive finite seconds")
        self.run_dir = Path(run_dir)
        self.worker_executable = Path(worker_executable)
        self.k = k
        self.l = l
        self.seed = seed
        self.tau = _tau_text(tau)
        if evaluation_output is not None:
            if not isinstance(evaluation_output, (str, Path)):
                raise WorkerClientError("INVALID_CONFIG", "invalid evaluation output path")
            raw_path = str(evaluation_output)
            if "\x00" in raw_path:
                raise WorkerClientError("INVALID_CONFIG", "invalid evaluation output path")
            try:
                measure_path = Path(raw_path).absolute()
                unavailable = measure_path.exists() or not measure_path.parent.is_dir()
            except (OSError, ValueError) as error:
                raise WorkerClientError("INVALID_CONFIG", "invalid evaluation output path") from error
            if unavailable:
                raise WorkerClientError("INVALID_CONFIG", "evaluation output path must be new")
            self.evaluation_output = measure_path
        else:
            self.evaluation_output = None
        self.startup_timeout = float(startup_timeout)
        self.search_timeout = float(search_timeout)
        self._popen_factory = _popen_factory or subprocess.Popen
        self._process = None
        self._gallery_face_ids = ()
        self._gallery_digest = None
        self._pinned_gallery_face_ids = None
        self._pinned_gallery_digest = None
        self._restart_pending = False
        self._next_request_id = 1
        self._lock = threading.RLock()
        self._stdout_queue = None
        self._stdout_stop = None
        self._stdout_thread = None
        self._stdout_buffer = bytearray()
        self._stdout_position = 0

    @property
    def ready(self) -> bool:
        with self._lock:
            process = self._process
            return process is not None and process.poll() is None

    @property
    def pid(self) -> int | None:
        with self._lock:
            process = self._process
            return process.pid if process is not None and process.poll() is None else None

    @property
    def gallery_face_ids(self) -> tuple[str, ...]:
        return self._gallery_face_ids

    @property
    def gallery_digest(self) -> str | None:
        return self._gallery_digest

    def _await_line(self, deadline: float) -> bytes:
        while True:
            newline = self._stdout_buffer.find(b"\n", self._stdout_position)
            if newline >= 0:
                if newline - self._stdout_position + 1 > 4096:
                    raise WorkerClientError(
                        "PROTOCOL_ERROR", "worker stdout line is incomplete or overlong")
                line = bytes(self._stdout_buffer[self._stdout_position:newline + 1])
                self._stdout_position = newline + 1
                if self._stdout_position > 65536:
                    del self._stdout_buffer[:self._stdout_position]
                    self._stdout_position = 0
                return line
            if len(self._stdout_buffer) - self._stdout_position > 4096:
                raise WorkerClientError(
                    "PROTOCOL_ERROR", "worker stdout line is incomplete or overlong")
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise WorkerClientError("TIMEOUT", "worker response deadline expired")
            try:
                value = self._stdout_queue.get(timeout=remaining)
            except queue.Empty as error:
                raise WorkerClientError("TIMEOUT", "worker response deadline expired") from error
            if isinstance(value, BaseException):
                raise WorkerClientError("PROTOCOL_ERROR", "cannot read worker stdout") from value
            if not value:
                raise WorkerClientError("PROTOCOL_ERROR", "worker stdout ended")
            self._stdout_buffer.extend(value)

    def _discard(self):
        process = self._process
        self._process = None
        self._gallery_face_ids = ()
        self._gallery_digest = None
        self._next_request_id = 1
        if self._stdout_stop is not None:
            self._stdout_stop.set()
        if process is None:
            return
        if process.poll() is None:
            try:
                process.terminate()
            except OSError:
                pass
            try:
                process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                try:
                    process.kill()
                except OSError:
                    pass
                try:
                    process.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    pass
        for stream in (process.stdin, process.stdout, process.stderr):
            if stream is not None:
                try:
                    stream.close()
                except OSError:
                    pass
        if self._stdout_thread is not None:
            self._stdout_thread.join(timeout=0.2)
        self._stdout_queue = None
        self._stdout_stop = None
        self._stdout_thread = None
        self._stdout_buffer = bytearray()
        self._stdout_position = 0

    def start(self):
        with self._lock:
            try:
                return self._start_locked()
            except WorkerClientError:
                if not self.ready:
                    self._restart_pending = True
                raise

    def _start_locked(self):
        if self.ready:
            raise WorkerClientError("INVALID_STATE", "worker is already ready")
        self._discard()
        try:
            audit, parsed = read_artifacts(self.run_dir)
            gallery_path = self.run_dir / "gallery.csv"
            digest = audit["files"]["gallery.csv"]
            if hashlib.sha256(gallery_path.read_bytes()).hexdigest() != digest:
                raise ArtifactError("gallery changed before spawn")
            if not self.worker_executable.is_file():
                raise WorkerClientError("INVALID_CONFIG", "worker executable is missing")
        except (ArtifactError, OSError) as error:
            raise WorkerClientError("ARTIFACT_INVALID", "cannot verify frozen gallery bundle") from error

        ids = parsed["gallery"][0]
        if (self._pinned_gallery_digest is not None and
                (digest != self._pinned_gallery_digest or
                 ids != self._pinned_gallery_face_ids)):
            raise WorkerClientError("ARTIFACT_INVALID", "frozen gallery changed before restart")
        arguments = [str(self.worker_executable), "--gallery", str(gallery_path),
                     "--k", str(self.k), "--l", str(self.l), "--seed", str(self.seed)]
        if self.tau is not None:
            arguments += ["--tau", self.tau, "--gallery-key", digest]
        if self.evaluation_output is not None:
            try:
                unavailable = (self.evaluation_output.exists() or
                               not self.evaluation_output.parent.is_dir())
            except (OSError, ValueError) as error:
                raise WorkerClientError("INVALID_CONFIG", "invalid evaluation output path") from error
            if unavailable:
                raise WorkerClientError("INVALID_CONFIG", "evaluation output path must be new")
            arguments += ["--evaluation-output", str(self.evaluation_output)]
        try:
            process = self._popen_factory(arguments, stdin=subprocess.PIPE,
                                          stdout=subprocess.PIPE,
                                          stderr=subprocess.PIPE, bufsize=0)
        except OSError as error:
            raise WorkerClientError("STARTUP_FAILED", "cannot launch worker") from error
        self._process = process
        deadline = time.monotonic() + self.startup_timeout
        try:
            threading.Thread(target=_drain_stderr, args=(process.stderr,), daemon=True).start()
            self._stdout_queue = queue.Queue(maxsize=64)
            self._stdout_stop = threading.Event()
            self._stdout_thread = threading.Thread(
                target=_pump_stdout,
                args=(process.stdout, self._stdout_queue, self._stdout_stop),
                daemon=True,
            )
            self._stdout_thread.start()
            line = self._await_line(deadline)
            if not _control_line(line, "READY", len(ids)):
                raise WorkerClientError("PROTOCOL_ERROR", "worker READY is invalid")
            if process.poll() is not None:
                raise WorkerClientError("STARTUP_FAILED", "worker exited after READY")
            self._gallery_face_ids = ids
            self._gallery_digest = digest
            self._pinned_gallery_face_ids = ids
            self._pinned_gallery_digest = digest
            self._restart_pending = False
        except WorkerClientError:
            self._discard()
            raise
        except RuntimeError as error:
            self._discard()
            raise WorkerClientError("STARTUP_FAILED", "cannot monitor worker output") from error
        return self

    def close(self):
        with self._lock:
            try:
                return self._close_locked()
            finally:
                self._restart_pending = False
                self._pinned_gallery_face_ids = None
                self._pinned_gallery_digest = None

    def _close_locked(self):
        if self._process is None:
            return
        if self._process.poll() is not None:
            self._discard()
            raise WorkerClientError("SHUTDOWN_FAILED", "worker exited before QUIT")
        deadline = time.monotonic() + self.search_timeout
        try:
            self._process.stdin.write(b"QUIT\n")
            self._process.stdin.flush()
            line = self._await_line(deadline)
            if not _control_line(line, "BYE"):
                raise WorkerClientError("PROTOCOL_ERROR", "worker BYE is invalid")
            remaining = deadline - time.monotonic()
            if remaining <= 0 or self._process.wait(timeout=remaining) != 0:
                raise WorkerClientError("SHUTDOWN_FAILED", "worker did not exit cleanly")
        except (OSError, BrokenPipeError, subprocess.TimeoutExpired) as error:
            raise WorkerClientError("SHUTDOWN_FAILED", "worker shutdown failed") from error
        finally:
            self._discard()

    def search(self, *, mode: str, r: int, embedding):
        """Run one raw LSH or EXACT request without confidence or fallback logic."""
        with self._lock:
            if not self.ready:
                if self._process is not None:
                    self._discard()
                    self._restart_pending = True
                if self._restart_pending:
                    self._start_locked()
                else:
                    raise WorkerClientError("NOT_READY", "worker is not ready")
            if self._next_request_id > _MAX_U64:
                raise WorkerClientError("INVALID_STATE", "worker request IDs are exhausted")
            request_id = self._next_request_id
            try:
                request = encode_search_request(
                    request_id=request_id, mode=mode, r=r,
                    gallery_count=len(self._gallery_face_ids), embedding=embedding)
            except ProtocolEncodeError as error:
                raise WorkerClientError("INVALID_QUERY", str(error)) from error
            deadline = time.monotonic() + self.search_timeout
            self._next_request_id += 1
            try:
                self._process.stdin.write(request)
                self._process.stdin.flush()
                first = self._await_line(deadline)
                if first.startswith(b"ERROR,"):
                    frame = first
                elif first.startswith(b"RESULT,"):
                    content = first[:-1]
                    if content.endswith(b"\r"):
                        content = content[:-1]
                    fields = content.split(b",")
                    if (len(fields) != 10 or not fields[8].isdigit() or
                            not fields[9].isdigit()):
                        raise WorkerClientError("PROTOCOL_ERROR", "invalid counted response header")
                    ranked_count = int(fields[8])
                    group_count = int(fields[9])
                    if ranked_count > r or group_count > len(self._gallery_face_ids):
                        raise WorkerClientError("PROTOCOL_ERROR", "response row count exceeds limits")
                    lines = [first]
                    for _ in range(ranked_count + group_count + 1):
                        lines.append(self._await_line(deadline))
                    frame = b"".join(lines)
                else:
                    raise WorkerClientError("PROTOCOL_ERROR", "unexpected worker response")
                return decode_response(
                    frame, request_id=request_id, mode=mode, r=r,
                    k=self.k, l=self.l,
                    gallery_face_ids=self._gallery_face_ids,
                    tau_supplied=self.tau is not None,
                )
            except (OSError, ProtocolDecodeError, WorkerClientError, ValueError) as error:
                self._discard()
                self._restart_pending = True
                if isinstance(error, WorkerClientError):
                    raise
                if isinstance(error, ProtocolDecodeError):
                    raise WorkerClientError("PROTOCOL_ERROR", "invalid worker response") from error
                raise WorkerClientError("SEARCH_FAILED", "worker search transaction failed") from error
