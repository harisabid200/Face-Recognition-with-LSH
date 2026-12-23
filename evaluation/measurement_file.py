"""Strict D-120 reader for the opt-in C++ benchmark measurement file."""

from dataclasses import dataclass
from pathlib import Path


_MAX_U64 = (1 << 64) - 1


class MeasurementError(ValueError):
    """The sidecar cannot be joined to the approved worker run."""


@dataclass(frozen=True)
class IndexMeasurement:
    k: int
    l: int
    seed: int
    gallery_count: int
    build_ns: int
    hyperplane_bytes: int
    table_object_bytes: int
    slot_bytes: int
    node_bytes: int
    key_bytes: int
    bucket_bytes: int
    index_total_bytes: int
    gallery_record_slot_bytes: int
    gallery_embedding_slot_bytes: int
    gallery_metadata_slot_bytes: int
    gallery_logical_face_id_chars: int


@dataclass(frozen=True)
class QueryMeasurement:
    request_id: int
    mode: str
    scratch_capacity_bytes: int


@dataclass(frozen=True)
class MeasurementFile:
    index: IndexMeasurement
    queries: tuple[QueryMeasurement, ...]


def _uint(token: str) -> int:
    if (not token or len(token) > 20 or not token.isascii() or
            not token.isdecimal() or
            token != str(int(token))):
        raise MeasurementError("noncanonical unsigned measurement field")
    value = int(token)
    if value > _MAX_U64:
        raise MeasurementError("measurement field exceeds uint64")
    return value


def _lines(data: bytes) -> tuple[str, ...]:
    if (type(data) is not bytes or not data.endswith(b"\n") or b"\r" in data):
        raise MeasurementError("measurement file must be complete ASCII/LF bytes")
    raw_lines = data.split(b"\n")[:-1]
    if any(not line or any(byte < 32 or byte > 126 for byte in line)
           for line in raw_lines):
        raise MeasurementError("measurement file contains invalid ASCII")
    return tuple(line.decode("ascii") for line in raw_lines)


def parse_measurements(data: bytes, *, k: int, l: int, seed: int,
                       gallery_count: int,
                       expected_requests: tuple[tuple[int, str], ...]) -> MeasurementFile:
    """Require exact startup config and every successful request in order."""
    if (any(type(value) is not int or not 0 <= value <= _MAX_U64
            for value in (k, l, seed, gallery_count)) or
            k == 0 or l == 0 or type(expected_requests) is not tuple):
        raise MeasurementError("invalid expected measurement configuration")
    expected_ids = set()
    for item in expected_requests:
        if (type(item) is not tuple or len(item) != 2 or
                type(item[0]) is not int or not 1 <= item[0] <= _MAX_U64 or
                item[1] not in ("LSH", "EXACT") or item[0] in expected_ids):
            raise MeasurementError("invalid expected request sequence")
        expected_ids.add(item[0])

    lines = _lines(data)
    if len(lines) != len(expected_requests) + 2 or lines[0] != "SFRMEASURE,1":
        raise MeasurementError("measurement version or row count differs")
    header = lines[1].split(",")
    if len(header) != 17 or header[0] != "INDEX":
        raise MeasurementError("invalid INDEX row")
    values = tuple(_uint(token) for token in header[1:])
    index = IndexMeasurement(*values)
    if (index.k, index.l, index.seed, index.gallery_count) != (k, l, seed, gallery_count):
        raise MeasurementError("INDEX row differs from worker startup")
    if (index.index_total_bytes != sum((index.hyperplane_bytes,
                                        index.table_object_bytes,
                                        index.slot_bytes, index.node_bytes,
                                        index.key_bytes, index.bucket_bytes)) or
            index.gallery_record_slot_bytes !=
            index.gallery_embedding_slot_bytes + index.gallery_metadata_slot_bytes or
            index.gallery_logical_face_id_chars != 64 * gallery_count):
        raise MeasurementError("INDEX capacity components do not reconcile")

    queries = []
    for line, expected in zip(lines[2:], expected_requests):
        fields = line.split(",")
        if len(fields) != 4 or fields[0] != "QUERY":
            raise MeasurementError("invalid QUERY row")
        query = QueryMeasurement(_uint(fields[1]), fields[2], _uint(fields[3]))
        if (query.request_id, query.mode) != expected:
            raise MeasurementError("QUERY row differs from successful worker result")
        queries.append(query)
    return MeasurementFile(index, tuple(queries))


def read_measurements(path: Path, *, k: int, l: int, seed: int,
                      gallery_count: int,
                      expected_requests: tuple[tuple[int, str], ...]) -> MeasurementFile:
    try:
        data = Path(path).read_bytes()
    except OSError as error:
        raise MeasurementError("cannot read benchmark measurement file") from error
    return parse_measurements(data, k=k, l=l, seed=seed,
                              gallery_count=gallery_count,
                              expected_requests=expected_requests)
