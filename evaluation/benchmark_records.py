"""Strict canonical raw benchmark records and manifest helpers for Stage 8."""

from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import re


_MAX_U64 = (1 << 64) - 1
_RUN = re.compile(r"[A-Za-z0-9_-]+\Z")
_FACE = re.compile(r"[0-9a-f]{64}\Z")
_TOKEN = re.compile(r"[A-Za-z0-9_.-]+\Z")
_SPLITS = ("validation", "test")
_DISTRIBUTIONS = {"LSH": "gaussian_n0_i128", "EXACT": "not_applicable"}

OBSERVATION_COLUMNS = (
    "run_id", "request_id", "query_id", "split", "mode", "k", "l",
    "distribution", "seed", "repeat", "result_face_ids",
    "recall_candidate_at_5", "recall_final_at_5", "top1_neighbor_overlap",
    "top1_person_correct_if_verified", "algorithm_ns", "candidate_count",
    "cosine_comparisons", "index_build_ns", "accounted_index_bytes",
    "hyperplane_bytes", "table_object_bytes", "slot_bytes", "node_bytes",
    "key_bytes", "bucket_bytes", "gallery_storage_bytes",
    "gallery_embedding_slot_bytes", "gallery_metadata_slot_bytes",
    "gallery_logical_face_id_chars", "peak_query_scratch_bytes", "env_id",
)

CENSUS_COLUMNS = (
    "run_id", "request_id", "query_id", "split", "k", "l", "distribution",
    "seed", "candidate_count", "cosine_comparisons", "algorithm_ns",
    "peak_query_scratch_bytes", "candidate_face_ids",
)

_INDEX_COLUMNS = (
    "index_build_ns", "accounted_index_bytes", "hyperplane_bytes",
    "table_object_bytes", "slot_bytes", "node_bytes", "key_bytes",
    "bucket_bytes", "gallery_storage_bytes", "gallery_embedding_slot_bytes",
    "gallery_metadata_slot_bytes", "gallery_logical_face_id_chars",
)


class RecordError(ValueError):
    """A raw benchmark record or manifest cannot be trusted."""


@dataclass(frozen=True)
class RawObservation:
    run_id: str
    request_id: int
    query_id: str
    split: str
    mode: str
    k: int
    l: int
    distribution: str
    seed: int
    repeat: int
    result_face_ids: tuple[str, ...]
    recall_candidate_at_5: float | None
    recall_final_at_5: float | None
    top1_neighbor_overlap: int | None
    algorithm_ns: int
    candidate_count: int
    cosine_comparisons: int
    index_build_ns: int | None
    accounted_index_bytes: int | None
    hyperplane_bytes: int | None
    table_object_bytes: int | None
    slot_bytes: int | None
    node_bytes: int | None
    key_bytes: int | None
    bucket_bytes: int | None
    gallery_storage_bytes: int | None
    gallery_embedding_slot_bytes: int | None
    gallery_metadata_slot_bytes: int | None
    gallery_logical_face_id_chars: int | None
    peak_query_scratch_bytes: int
    env_id: str


@dataclass(frozen=True)
class CensusObservation:
    run_id: str
    request_id: int
    query_id: str
    split: str
    k: int
    l: int
    distribution: str
    seed: int
    candidate_count: int
    cosine_comparisons: int
    algorithm_ns: int
    peak_query_scratch_bytes: int
    candidate_face_ids: tuple[str, ...]


def _uint(value, name):
    if type(value) is not int or not 0 <= value <= _MAX_U64:
        raise RecordError(f"invalid unsigned field: {name}")
    return value


def _positive(value, name):
    if type(value) is not int or not 1 <= value <= _MAX_U64:
        raise RecordError(f"invalid positive field: {name}")
    return value


def _token(value, name):
    if type(value) is not str or not _TOKEN.fullmatch(value):
        raise RecordError(f"invalid token field: {name}")
    return value


def _face_ids(value, name, expected_length=None):
    if type(value) is not tuple:
        raise RecordError(f"{name} must be a tuple of Face IDs")
    if any(type(item) is not str or not _FACE.fullmatch(item) for item in value):
        raise RecordError(f"{name} contains an invalid Face ID")
    if len(set(value)) != len(value):
        raise RecordError(f"{name} contains duplicate Face IDs")
    if expected_length is not None and len(value) != expected_length:
        raise RecordError(f"{name} length differs from count")
    return value


def _recall(value, name):
    if (type(value) not in (int, float) or not math.isfinite(value) or
            not 0 <= value <= 1):
        raise RecordError(f"invalid recall field: {name}")
    return float(value)


def _check_observation(row):
    if not isinstance(row, RawObservation):
        raise RecordError("invalid raw observation")
    _token(row.run_id, "run_id")
    _positive(row.request_id, "request_id")
    if type(row.query_id) is not str or not _FACE.fullmatch(row.query_id):
        raise RecordError("invalid query_id")
    if row.split not in _SPLITS or row.mode not in ("LSH", "EXACT"):
        raise RecordError("invalid split or mode")
    if row.repeat not in (1, 2, 3) or type(row.repeat) is not int:
        raise RecordError("invalid repeat")
    _uint(row.k, "k")
    _uint(row.l, "l")
    _uint(row.seed, "seed")
    _uint(row.algorithm_ns, "algorithm_ns")
    _uint(row.candidate_count, "candidate_count")
    _uint(row.cosine_comparisons, "cosine_comparisons")
    if row.cosine_comparisons != row.candidate_count:
        raise RecordError("cosine comparisons differ from candidates")
    _face_ids(row.result_face_ids, "result_face_ids",
              min(5, row.candidate_count))
    _uint(row.peak_query_scratch_bytes, "peak_query_scratch_bytes")
    _token(row.env_id, "env_id")
    for name in _INDEX_COLUMNS:
        if row.__dict__[name] is not None:
            _uint(row.__dict__[name], name)
    if row.mode == "LSH":
        if row.k <= 0 or row.l <= 0 or row.seed <= 0:
            raise RecordError("invalid LSH configuration")
        if row.distribution != _DISTRIBUTIONS["LSH"]:
            raise RecordError("invalid LSH distribution")
        candidate_recall = _recall(row.recall_candidate_at_5, "recall_candidate_at_5")
        final_recall = _recall(row.recall_final_at_5, "recall_final_at_5")
        if row.top1_neighbor_overlap not in (0, 1) or type(row.top1_neighbor_overlap) is not int:
            raise RecordError("invalid top1_neighbor_overlap")
        if final_recall > candidate_recall:
            raise RecordError("final recall exceeds candidate recall")
        if row.top1_neighbor_overlap == 1 and final_recall == 0:
            raise RecordError("top1 overlap contradicts final recall")
        if row.candidate_count == 0 and (candidate_recall != 0 or final_recall != 0 or
                                         row.top1_neighbor_overlap != 0):
            raise RecordError("empty candidate set must have zero LSH metrics")
        if any(row.__dict__[name] is None for name in _INDEX_COLUMNS):
            raise RecordError("LSH observation is missing index measurements")
        if row.accounted_index_bytes != sum((row.hyperplane_bytes,
                                             row.table_object_bytes,
                                             row.slot_bytes, row.node_bytes,
                                             row.key_bytes, row.bucket_bytes)):
            raise RecordError("index capacity columns do not reconcile")
        if row.gallery_storage_bytes != (row.gallery_embedding_slot_bytes +
                                         row.gallery_metadata_slot_bytes):
            raise RecordError("gallery capacity columns do not reconcile")
    else:
        if (row.k, row.l, row.seed) != (0, 0, 0):
            raise RecordError("exact observation must report K=L=seed=0")
        if row.distribution != _DISTRIBUTIONS["EXACT"]:
            raise RecordError("invalid exact distribution")
        if (row.recall_candidate_at_5 is not None or
                row.recall_final_at_5 is not None or
                row.top1_neighbor_overlap is not None):
            raise RecordError("exact observation must not carry LSH metrics")
        if any(row.__dict__[name] is not None for name in _INDEX_COLUMNS):
            raise RecordError("exact observation must not carry LSH index measurements")
    return row


def _check_census(row):
    if not isinstance(row, CensusObservation):
        raise RecordError("invalid census observation")
    _token(row.run_id, "run_id")
    _positive(row.request_id, "request_id")
    if type(row.query_id) is not str or not _FACE.fullmatch(row.query_id):
        raise RecordError("invalid census query_id")
    if row.split not in _SPLITS:
        raise RecordError("invalid census split")
    _uint(row.k, "k")
    _uint(row.l, "l")
    _uint(row.seed, "seed")
    if row.k <= 0 or row.l <= 0 or row.seed <= 0:
        raise RecordError("invalid census LSH configuration")
    if row.distribution != _DISTRIBUTIONS["LSH"]:
        raise RecordError("invalid census distribution")
    _uint(row.candidate_count, "candidate_count")
    _uint(row.cosine_comparisons, "cosine_comparisons")
    if row.cosine_comparisons != row.candidate_count:
        raise RecordError("census comparisons differ from candidates")
    _uint(row.algorithm_ns, "algorithm_ns")
    _uint(row.peak_query_scratch_bytes, "peak_query_scratch_bytes")
    _face_ids(row.candidate_face_ids, "candidate_face_ids", row.candidate_count)
    return row


def _format_face_ids(values):
    return ";".join(values)


def _observation_fields(row):
    metric = (lambda value: "" if value is None else format(value, ".17g"))
    index = (lambda value: "" if value is None else str(value))
    return (
        row.run_id, str(row.request_id), row.query_id, row.split, row.mode,
        str(row.k), str(row.l), row.distribution, str(row.seed),
        str(row.repeat), _format_face_ids(row.result_face_ids),
        metric(row.recall_candidate_at_5), metric(row.recall_final_at_5),
        "" if row.top1_neighbor_overlap is None else str(row.top1_neighbor_overlap),
        "", str(row.algorithm_ns), str(row.candidate_count),
        str(row.cosine_comparisons), *(index(row.__dict__[name]) for name in _INDEX_COLUMNS),
        str(row.peak_query_scratch_bytes), row.env_id,
    )


def _census_fields(row):
    return (
        row.run_id, str(row.request_id), row.query_id, row.split, str(row.k),
        str(row.l), row.distribution, str(row.seed), str(row.candidate_count),
        str(row.cosine_comparisons), str(row.algorithm_ns),
        str(row.peak_query_scratch_bytes), _format_face_ids(row.candidate_face_ids),
    )


def _lines(data):
    if type(data) is not bytes or not data.endswith(b"\n") or b"\r" in data:
        raise RecordError("CSV must be complete ASCII/LF bytes")
    try:
        text = data.decode("ascii")
    except UnicodeError as error:
        raise RecordError("CSV must be ASCII") from error
    lines = text.split("\n")[:-1]
    if not lines:
        raise RecordError("CSV is empty")
    return tuple(tuple(line.split(",")) for line in lines)


def encode_observations(rows) -> bytes:
    if type(rows) not in (tuple, list):
        raise RecordError("observations must be a sequence")
    seen = set()
    lines = [",".join(OBSERVATION_COLUMNS)]
    for row in rows:
        _check_observation(row)
        key = (row.run_id, row.query_id, row.split, row.mode,
               row.k, row.l, row.seed, row.repeat)
        if key in seen:
            raise RecordError("duplicate observation key")
        seen.add(key)
        lines.append(",".join(_observation_fields(row)))
    return ("\n".join(lines) + "\n").encode("ascii")


def _parse_uint(token, name):
    if (not token or len(token) > 20 or not token.isascii() or
            not token.isdecimal()):
        raise RecordError(f"noncanonical unsigned field: {name}")
    try:
        value = int(token)
    except ValueError as error:
        raise RecordError(f"noncanonical unsigned field: {name}") from error
    if token != str(value):
        raise RecordError(f"noncanonical unsigned field: {name}")
    return _uint(value, name)


def _parse_optional_uint(token, name):
    return None if token == "" else _parse_uint(token, name)


def _parse_optional_recall(token, name):
    if token == "":
        return None
    try:
        value = float(token)
    except ValueError as error:
        raise RecordError(f"invalid recall field: {name}") from error
    if format(value, ".17g") != token:
        raise RecordError(f"noncanonical recall field: {name}")
    return _recall(value, name)


def _parse_face_list(token, name, expected_length):
    if token == "":
        values = ()
    else:
        values = tuple(token.split(";"))
    return _face_ids(values, name, expected_length)


def decode_observations(data: bytes) -> tuple[RawObservation, ...]:
    lines = _lines(data)
    if lines[0] != OBSERVATION_COLUMNS:
        raise RecordError("observation header differs")
    rows = []
    seen = set()
    for fields in lines[1:]:
        if len(fields) != len(OBSERVATION_COLUMNS):
            raise RecordError("observation field count differs")
        value = dict(zip(OBSERVATION_COLUMNS, fields))
        repeat = _parse_uint(value["repeat"], "repeat")
        if repeat not in (1, 2, 3):
            raise RecordError("invalid repeat")
        candidate_count = _parse_uint(value["candidate_count"], "candidate_count")
        row = RawObservation(
            run_id=value["run_id"], request_id=_parse_uint(value["request_id"], "request_id"),
            query_id=value["query_id"], split=value["split"], mode=value["mode"],
            k=_parse_uint(value["k"], "k"), l=_parse_uint(value["l"], "l"),
            distribution=value["distribution"],
            seed=_parse_uint(value["seed"], "seed"), repeat=repeat,
            result_face_ids=_parse_face_list(value["result_face_ids"], "result_face_ids",
                                             min(5, candidate_count)),
            recall_candidate_at_5=_parse_optional_recall(
                value["recall_candidate_at_5"], "recall_candidate_at_5"),
            recall_final_at_5=_parse_optional_recall(
                value["recall_final_at_5"], "recall_final_at_5"),
            top1_neighbor_overlap=(None if value["top1_neighbor_overlap"] == "" else
                                   _parse_uint(value["top1_neighbor_overlap"],
                                               "top1_neighbor_overlap")),
            algorithm_ns=_parse_uint(value["algorithm_ns"], "algorithm_ns"),
            candidate_count=candidate_count,
            cosine_comparisons=_parse_uint(value["cosine_comparisons"], "cosine_comparisons"),
            index_build_ns=_parse_optional_uint(value["index_build_ns"], "index_build_ns"),
            accounted_index_bytes=_parse_optional_uint(value["accounted_index_bytes"],
                                                       "accounted_index_bytes"),
            hyperplane_bytes=_parse_optional_uint(value["hyperplane_bytes"], "hyperplane_bytes"),
            table_object_bytes=_parse_optional_uint(value["table_object_bytes"],
                                                    "table_object_bytes"),
            slot_bytes=_parse_optional_uint(value["slot_bytes"], "slot_bytes"),
            node_bytes=_parse_optional_uint(value["node_bytes"], "node_bytes"),
            key_bytes=_parse_optional_uint(value["key_bytes"], "key_bytes"),
            bucket_bytes=_parse_optional_uint(value["bucket_bytes"], "bucket_bytes"),
            gallery_storage_bytes=_parse_optional_uint(value["gallery_storage_bytes"],
                                                       "gallery_storage_bytes"),
            gallery_embedding_slot_bytes=_parse_optional_uint(
                value["gallery_embedding_slot_bytes"], "gallery_embedding_slot_bytes"),
            gallery_metadata_slot_bytes=_parse_optional_uint(
                value["gallery_metadata_slot_bytes"], "gallery_metadata_slot_bytes"),
            gallery_logical_face_id_chars=_parse_optional_uint(
                value["gallery_logical_face_id_chars"], "gallery_logical_face_id_chars"),
            peak_query_scratch_bytes=_parse_uint(value["peak_query_scratch_bytes"],
                                                 "peak_query_scratch_bytes"),
            env_id=value["env_id"],
        )
        if value["top1_person_correct_if_verified"] != "":
            raise RecordError("verified person field must remain unavailable")
        _check_observation(row)
        key = (row.run_id, row.query_id, row.split, row.mode,
               row.k, row.l, row.seed, row.repeat)
        if key in seen:
            raise RecordError("duplicate observation key")
        seen.add(key)
        rows.append(row)
    return tuple(rows)


def encode_census(rows) -> bytes:
    if type(rows) not in (tuple, list):
        raise RecordError("census observations must be a sequence")
    seen = set()
    lines = [",".join(CENSUS_COLUMNS)]
    for row in rows:
        _check_census(row)
        key = (row.run_id, row.query_id, row.split, row.k, row.l, row.seed)
        if key in seen:
            raise RecordError("duplicate census key")
        seen.add(key)
        lines.append(",".join(_census_fields(row)))
    return ("\n".join(lines) + "\n").encode("ascii")


def _decode_census_fields(fields):
    if len(fields) != len(CENSUS_COLUMNS):
        raise RecordError("census field count differs")
    value = dict(zip(CENSUS_COLUMNS, fields))
    count = _parse_uint(value["candidate_count"], "candidate_count")
    row = CensusObservation(
        run_id=value["run_id"], request_id=_parse_uint(value["request_id"], "request_id"),
        query_id=value["query_id"], split=value["split"],
        k=_parse_uint(value["k"], "k"), l=_parse_uint(value["l"], "l"),
        distribution=value["distribution"], seed=_parse_uint(value["seed"], "seed"),
        candidate_count=count,
        cosine_comparisons=_parse_uint(value["cosine_comparisons"],
                                       "cosine_comparisons"),
        algorithm_ns=_parse_uint(value["algorithm_ns"], "algorithm_ns"),
        peak_query_scratch_bytes=_parse_uint(value["peak_query_scratch_bytes"],
                                             "peak_query_scratch_bytes"),
        candidate_face_ids=_parse_face_list(value["candidate_face_ids"],
                                            "candidate_face_ids", count),
    )
    _check_census(row)
    return row


def decode_census(data: bytes) -> tuple[CensusObservation, ...]:
    lines = _lines(data)
    if lines[0] != CENSUS_COLUMNS:
        raise RecordError("census header differs")
    rows = []
    seen = set()
    for fields in lines[1:]:
        row = _decode_census_fields(fields)
        key = (row.run_id, row.query_id, row.split, row.k, row.l, row.seed)
        if key in seen:
            raise RecordError("duplicate census key")
        seen.add(key)
        rows.append(row)
    return tuple(rows)


def iter_census(path: Path, *, expected_sha256=None):
    """Yield validated census rows one line at a time without loading the file."""
    if expected_sha256 is not None and (
            type(expected_sha256) is not str or not _FACE.fullmatch(expected_sha256)):
        raise RecordError("invalid expected census SHA-256")
    seen = set()
    digest = hashlib.sha256()
    try:
        with Path(path).open("rb") as handle:
            header = handle.readline()
            digest.update(header)
            if (not header.endswith(b"\n") or b"\r" in header or
                    any(byte < 32 or byte > 126 for byte in header[:-1])):
                raise RecordError("census file must use complete ASCII/LF bytes")
            if header[:-1].decode("ascii").split(",") != list(CENSUS_COLUMNS):
                raise RecordError("census header differs")
            for raw in handle:
                digest.update(raw)
                if (not raw.endswith(b"\n") or b"\r" in raw or
                        not raw or
                        any(byte < 32 or byte > 126 for byte in raw[:-1])):
                    raise RecordError("census file must use complete ASCII/LF bytes")
                fields = raw[:-1].decode("ascii").split(",")
                row = _decode_census_fields(fields)
                key = (row.run_id, row.query_id, row.split, row.k, row.l, row.seed)
                if key in seen:
                    raise RecordError("duplicate census key")
                seen.add(key)
                yield row
    except OSError as error:
        raise RecordError("cannot read census CSV") from error
    if expected_sha256 is not None and digest.hexdigest() != expected_sha256:
        raise RecordError("census SHA-256 differs from manifest")


def _observation_key(row):
    return (row.run_id, row.query_id, row.split, row.mode,
            row.k, row.l, row.seed, row.repeat)


def _census_key(row):
    return (row.run_id, row.query_id, row.split, row.k, row.l, row.seed)


class _RowAppender:
    def __init__(self, path, columns, check, fields, key, kind):
        self._check = check
        self._fields = fields
        self._key = key
        self._kind = kind
        self._seen = set()
        self._offset = 0
        self._handle = None
        target = Path(path)
        handle = None
        try:
            size = target.stat().st_size if target.exists() else 0
            handle = target.open("ab")
            if size == 0:
                header = (",".join(columns) + "\n").encode("ascii")
                handle.write(header)
                size = len(header)
            self._handle = handle
            self._offset = size
        except OSError as error:
            if handle is not None:
                try:
                    handle.close()
                except OSError:
                    pass
            raise RecordError(f"cannot open {kind} CSV") from error

    @property
    def offset(self):
        return self._offset

    def append(self, row):
        if self._handle is None:
            raise RecordError(f"{self._kind} CSV is closed")
        self._check(row)
        key = self._key(row)
        if key in self._seen:
            raise RecordError(f"duplicate {self._kind} key")
        line = (",".join(self._fields(row)) + "\n").encode("ascii")
        try:
            self._handle.write(line)
        except OSError as error:
            raise RecordError(f"cannot write {self._kind} CSV") from error
        self._seen.add(key)
        self._offset += len(line)

    def flush(self):
        if self._handle is None:
            return
        try:
            self._handle.flush()
        except OSError as error:
            raise RecordError(f"cannot flush {self._kind} CSV") from error

    def truncate(self, offset):
        if type(offset) is not int or offset < 0:
            raise RecordError(f"invalid {self._kind} CSV offset")
        if self._handle is None:
            raise RecordError(f"{self._kind} CSV is closed")
        try:
            self._handle.flush()
            self._handle.truncate(offset)
        except OSError as error:
            raise RecordError(f"cannot truncate {self._kind} CSV") from error
        self._offset = offset

    def close(self):
        if self._handle is None:
            return
        handle = self._handle
        self._handle = None
        try:
            handle.close()
        except OSError as error:
            raise RecordError(f"cannot close {self._kind} CSV") from error

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False


class ObservationAppender(_RowAppender):
    """Validate and append canonical raw observation rows in binary mode."""

    def __init__(self, path):
        super().__init__(path, OBSERVATION_COLUMNS, _check_observation,
                         _observation_fields, _observation_key, "observation")


class CensusAppender(_RowAppender):
    """Validate and append canonical candidate census rows in binary mode."""

    def __init__(self, path):
        super().__init__(path, CENSUS_COLUMNS, _check_census,
                         _census_fields, _census_key, "census")


def read_observations(path: Path) -> tuple[RawObservation, ...]:
    try:
        return decode_observations(Path(path).read_bytes())
    except OSError as error:
        raise RecordError("cannot read observation CSV") from error


def read_census(path: Path) -> tuple[CensusObservation, ...]:
    try:
        return decode_census(Path(path).read_bytes())
    except OSError as error:
        raise RecordError("cannot read census CSV") from error


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise RecordError("duplicate manifest JSON key")
        result[key] = value
    return result


_MANIFEST_KEYS = {
    "format", "version", "run_id", "status", "dataset", "model", "benchmark",
    "environment", "worker", "steps", "failures", "outputs",
}
_MANIFEST_DATASET_KEYS = {
    "source", "resource_version", "slice_sha256", "counts", "identity_labels",
}
_MANIFEST_MODEL_KEYS = {
    "dlib_version", "landmark_sha256", "recognition_sha256", "dimension",
}
_MANIFEST_BENCHMARK_KEYS = {
    "k_values", "l_values", "seeds", "r", "splits", "distribution",
    "warmup_policy", "repeats", "timing_boundary", "accounted_storage",
    "candidate_census", "exact_baseline_startup", "tau",
    "predicted_group_assessment",
}
_MANIFEST_ENVIRONMENT_KEYS = {
    "env_id", "compiler", "target", "build_flags", "source_commit", "os",
    "cpu", "ram_bytes",
}
_MANIFEST_OUTPUT_KEYS = {"path", "sha256"}


_MANIFEST_SLICE_KEYS = {
    "source_csv_sha256", "gallery_sha256", "validation_sha256",
    "test_sha256", "combined_sha256",
}
_MANIFEST_COUNT_KEYS = {"selected", "accepted", "rejected"}
_MANIFEST_COUNT_SPLITS = {"gallery", "validation", "test"}
_MANIFEST_STEP_KEYS = {
    "order", "name", "type", "status", "splits", "r", "startup", "warmups",
    "timed_repeats", "successful_requests", "sidecar",
    "index_measurement_role",
}
_MANIFEST_INDEX_KEYS = {
    "build_ns", "hyperplane_bytes", "table_object_bytes", "slot_bytes",
    "node_bytes", "key_bytes", "bucket_bytes", "index_total_bytes",
    "gallery_record_slot_bytes", "gallery_embedding_slot_bytes",
    "gallery_metadata_slot_bytes", "gallery_logical_face_id_chars",
}
_MANIFEST_EXACT_STARTUP_KEYS = {
    "k", "l", "seed", "decision", "excluded_from_lsh_index_measurements",
}


def _all_finite(value):
    if type(value) is float:
        return math.isfinite(value)
    if isinstance(value, dict):
        return all(_all_finite(item) for item in value.values())
    if isinstance(value, list):
        return all(_all_finite(item) for item in value)
    return True


def _validate_manifest(manifest):
    if not _all_finite(manifest):
        raise RecordError("manifest contains a nonfinite number")
    if not isinstance(manifest, dict) or set(manifest) != _MANIFEST_KEYS:
        raise RecordError("invalid benchmark manifest schema")
    if (manifest["format"] != "SFRBENCHMARK" or type(manifest["version"]) is not int or
            manifest["version"] != 1 or
            manifest["status"] not in ("completed", "failed") or
            type(manifest["run_id"]) is not str or not _TOKEN.fullmatch(manifest["run_id"])):
        raise RecordError("invalid benchmark manifest header")
    dataset = manifest["dataset"]
    if (not isinstance(dataset, dict) or set(dataset) != _MANIFEST_DATASET_KEYS or
            dataset["source"] != "kaggle:jessicali9530/celeba-dataset" or
            dataset["resource_version"] != "29561/37705" or
            dataset["identity_labels"] != "unavailable" or
            not isinstance(dataset["slice_sha256"], dict) or
            set(dataset["slice_sha256"]) != _MANIFEST_SLICE_KEYS or
            any(type(value) is not str or not _FACE.fullmatch(value)
                for value in dataset["slice_sha256"].values()) or
            not isinstance(dataset["counts"], dict) or
            set(dataset["counts"]) != _MANIFEST_COUNT_SPLITS):
        raise RecordError("invalid benchmark manifest dataset block")
    for split, block in dataset["counts"].items():
        if (not isinstance(block, dict) or set(block) != _MANIFEST_COUNT_KEYS or
                any(type(block[key]) is not int or block[key] < 0
                    for key in _MANIFEST_COUNT_KEYS) or
                block["accepted"] + block["rejected"] != block["selected"]):
            raise RecordError("invalid benchmark manifest dataset counts")
    model = manifest["model"]
    if (not isinstance(model, dict) or set(model) != _MANIFEST_MODEL_KEYS or
            type(model["dimension"]) is not int or model["dimension"] != 128 or
            type(model["dlib_version"]) is not str or not model["dlib_version"] or
            any(type(model[key]) is not str or not _FACE.fullmatch(model[key])
                for key in ("landmark_sha256", "recognition_sha256"))):
        raise RecordError("invalid benchmark manifest model block")
    benchmark = manifest["benchmark"]
    if (not isinstance(benchmark, dict) or set(benchmark) != _MANIFEST_BENCHMARK_KEYS or
            any(type(benchmark[key]) is not list or not benchmark[key] or
                any(type(item) is not int or item <= 0 for item in benchmark[key])
                for key in ("k_values", "l_values", "seeds")) or
            benchmark["splits"] != ["validation", "test"] or
            type(benchmark["r"]) is not int or benchmark["r"] != 5 or
            type(benchmark["repeats"]) is not int or benchmark["repeats"] != 3 or
            benchmark["distribution"] != "gaussian_n0_i128" or
            any(type(benchmark[key]) is not str or not benchmark[key] for key in
                ("warmup_policy", "timing_boundary", "accounted_storage",
                 "candidate_census")) or
            benchmark["tau"] != "not_supplied" or
            benchmark["predicted_group_assessment"] != "blocked_without_explicit_tau"):
        raise RecordError("invalid benchmark manifest configuration block")
    exact_startup = benchmark["exact_baseline_startup"]
    if (not isinstance(exact_startup, dict) or
            set(exact_startup) != _MANIFEST_EXACT_STARTUP_KEYS or
            (exact_startup["k"], exact_startup["l"], exact_startup["seed"]) != (4, 1, 1) or
            exact_startup["decision"] != "D-121" or
            exact_startup["excluded_from_lsh_index_measurements"] is not True):
        raise RecordError("invalid benchmark manifest exact startup block")
    environment = manifest["environment"]
    if (not isinstance(environment, dict) or
            set(environment) != _MANIFEST_ENVIRONMENT_KEYS or
            type(environment["env_id"]) is not str or
            not _TOKEN.fullmatch(environment["env_id"]) or
            type(environment["ram_bytes"]) is not int or environment["ram_bytes"] <= 0 or
            any(type(environment[key]) is not str or not environment[key]
                for key in ("compiler", "target", "build_flags", "source_commit", "os", "cpu"))):
        raise RecordError("invalid benchmark manifest environment block")
    worker = manifest["worker"]
    if (not isinstance(worker, dict) or set(worker) != {"executable_name", "sha256"} or
            type(worker["executable_name"]) is not str or not worker["executable_name"] or
            type(worker["sha256"]) is not str or not _FACE.fullmatch(worker["sha256"])):
        raise RecordError("invalid benchmark manifest worker block")
    if not isinstance(manifest["steps"], list) or not isinstance(manifest["failures"], list):
        raise RecordError("invalid benchmark manifest step or failure list")
    outputs = manifest["outputs"]
    if (not isinstance(outputs, dict) or set(outputs) != {"observations", "census"} or
            any(not isinstance(outputs[key], dict) or
                set(outputs[key]) != _MANIFEST_OUTPUT_KEYS or
                type(outputs[key]["path"]) is not str or not outputs[key]["path"] or
                (outputs[key]["sha256"] is not None and
                 (type(outputs[key]["sha256"]) is not str or
                  not _FACE.fullmatch(outputs[key]["sha256"])))
                for key in ("observations", "census"))):
        raise RecordError("invalid benchmark manifest outputs block")
    for step in manifest["steps"]:
        if (not isinstance(step, dict) or
                not set(_MANIFEST_STEP_KEYS).issubset(step) or
                set(step) - _MANIFEST_STEP_KEYS - {"index_measurement"} or
                type(step["order"]) is not int or step["order"] < 0 or
                type(step["name"]) is not str or not step["name"] or
                step["type"] not in ("exact", "index") or
                step["status"] not in ("completed", "failed") or
                not isinstance(step["splits"], list) or
                step["splits"] not in (["validation", "test"],
                                       ["validation"], ["test"]) or
                type(step["r"]) is not int or step["r"] != 5 or
                not isinstance(step["startup"], dict) or
                set(step["startup"]) != {"k", "l", "seed"} or
                any(type(step["startup"][key]) is not int or step["startup"][key] <= 0
                    for key in ("k", "l", "seed")) or
                not isinstance(step["warmups"], dict) or
                any(type(value) is not int or value < 0
                    for value in step["warmups"].values()) or
                type(step["timed_repeats"]) is not int or step["timed_repeats"] != 3 or
                type(step["successful_requests"]) is not int or step["successful_requests"] < 0 or
                not isinstance(step["sidecar"], dict) or
                set(step["sidecar"]) != {"path", "sha256"} or
                type(step["sidecar"]["path"]) is not str or not step["sidecar"]["path"] or
                (step["sidecar"]["sha256"] is not None and
                 (type(step["sidecar"]["sha256"]) is not str or
                  not _FACE.fullmatch(step["sidecar"]["sha256"]))) or
                (step["status"] == "completed" and step["sidecar"]["sha256"] is None) or
                step["index_measurement_role"] not in
                ("excluded_exact_startup", "lsh_grid") or
                (step["type"] == "exact") !=
                (step["index_measurement_role"] == "excluded_exact_startup")):
            raise RecordError("invalid benchmark manifest step")
        if step["type"] == "index" and step["status"] == "completed":
            index = step.get("index_measurement")
            if (not isinstance(index, dict) or set(index) != _MANIFEST_INDEX_KEYS or
                    any(type(index[key]) is not int or index[key] < 0
                        for key in _MANIFEST_INDEX_KEYS)):
                raise RecordError("invalid benchmark manifest index measurement")
        elif "index_measurement" in step:
            raise RecordError("unexpected benchmark manifest index measurement")
    for failure in manifest["failures"]:
        if (not isinstance(failure, dict) or
                set(failure) != {"step_order", "step", "stage", "error_code", "message"} or
                type(failure["step_order"]) is not int or failure["step_order"] < 0 or
                not all(type(failure[key]) is str and failure[key]
                        for key in ("step", "stage", "error_code", "message"))):
            raise RecordError("invalid benchmark manifest failure")
    return manifest


def write_manifest(path: Path, manifest) -> Path:
    _validate_manifest(manifest)
    try:
        data = (json.dumps(manifest, ensure_ascii=True, sort_keys=True,
                           allow_nan=False, separators=(",", ":")) + "\n").encode("utf-8")
    except (TypeError, ValueError) as error:
        raise RecordError("cannot encode benchmark manifest JSON") from error
    target = Path(path)
    try:
        with target.open("xb") as handle:
            handle.write(data)
    except OSError as error:
        raise RecordError("cannot create benchmark manifest") from error
    return target


def _manifest_float(token):
    value = float(token)
    if not math.isfinite(value):
        raise RecordError("nonfinite manifest JSON number")
    return value


def read_manifest(path: Path) -> dict:
    try:
        data = Path(path).read_bytes()
        if not data.endswith(b"\n") or b"\r" in data:
            raise RecordError("manifest must use complete LF-terminated UTF-8 JSON")
        text = data.decode("utf-8")
        manifest = json.loads(text, object_pairs_hook=_unique_pairs,
                              parse_float=_manifest_float,
                              parse_constant=lambda value: (_ for _ in ()).throw(
                                  RecordError("nonfinite manifest JSON value")))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise RecordError("cannot read benchmark manifest") from error
    return _validate_manifest(manifest)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with Path(path).open("rb") as handle:
            while True:
                chunk = handle.read(1024 * 1024)
                if not chunk:
                    break
                digest.update(chunk)
    except OSError as error:
        raise RecordError("cannot hash local file") from error
    return digest.hexdigest()
