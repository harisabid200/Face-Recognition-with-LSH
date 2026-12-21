"""Stage 5 worker startup, READY validation and clean QUIT ownership."""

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


def _read_one_line(stream, output):
    try:
        output.put(stream.readline(4097))
    except (OSError, ValueError) as error:
        output.put(error)


def _drain_stderr(stream):
    try:
        while stream.read(4096):
            pass
    except (OSError, ValueError):
        pass


class WorkerClient:
    """Own one ready worker; SEARCH is added in the next bounded task."""

    def __init__(self, *, run_dir, worker_executable, k: int, l: int,
                 seed: int, tau: str | None = None,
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
        self.startup_timeout = float(startup_timeout)
        self.search_timeout = float(search_timeout)
        self._popen_factory = _popen_factory or subprocess.Popen
        self._process = None
        self._gallery_face_ids = ()
        self._gallery_digest = None

    @property
    def ready(self) -> bool:
        return self._process is not None and self._process.poll() is None

    @property
    def pid(self) -> int | None:
        return self._process.pid if self.ready else None

    @property
    def gallery_face_ids(self) -> tuple[str, ...]:
        return self._gallery_face_ids

    @property
    def gallery_digest(self) -> str | None:
        return self._gallery_digest

    def _await_line(self, deadline: float) -> bytes:
        pending = queue.Queue(maxsize=1)
        thread = threading.Thread(target=_read_one_line,
                                  args=(self._process.stdout, pending), daemon=True)
        thread.start()
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise WorkerClientError("TIMEOUT", "worker response deadline expired")
        try:
            value = pending.get(timeout=remaining)
        except queue.Empty as error:
            raise WorkerClientError("TIMEOUT", "worker response deadline expired") from error
        if isinstance(value, BaseException):
            raise WorkerClientError("PROTOCOL_ERROR", "cannot read worker stdout") from value
        if not value:
            raise WorkerClientError("PROTOCOL_ERROR", "worker stdout ended")
        return value

    def _discard(self):
        process = self._process
        self._process = None
        self._gallery_face_ids = ()
        self._gallery_digest = None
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

    def start(self):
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
        arguments = [str(self.worker_executable), "--gallery", str(gallery_path),
                     "--k", str(self.k), "--l", str(self.l), "--seed", str(self.seed)]
        if self.tau is not None:
            arguments += ["--tau", self.tau, "--gallery-key", digest]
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
            line = self._await_line(deadline)
            if not _control_line(line, "READY", len(ids)):
                raise WorkerClientError("PROTOCOL_ERROR", "worker READY is invalid")
            if process.poll() is not None:
                raise WorkerClientError("STARTUP_FAILED", "worker exited after READY")
            self._gallery_face_ids = ids
            self._gallery_digest = digest
        except WorkerClientError:
            self._discard()
            raise
        except RuntimeError as error:
            self._discard()
            raise WorkerClientError("STARTUP_FAILED", "cannot monitor worker output") from error
        return self

    def close(self):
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
