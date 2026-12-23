"""Strict, dataset-independent decoder for one D-039 worker response frame."""

from dataclasses import dataclass
import math
import re


_MAX_U64 = (1 << 64) - 1
_HEX_ID = re.compile(r"[0-9a-f]{64}\Z")
_DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z")
_PRINTABLE_LINE = re.compile(rb"[\x20-\x7e]+\Z")
_ERROR_CODES = frozenset({"BAD_REQUEST", "BAD_VECTOR", "BAD_MODE",
                          "BAD_RESULT_COUNT", "SEARCH_FAILED"})
_GALLERY_CACHE = None


class ProtocolDecodeError(ValueError):
    """A worker response cannot be trusted as one complete correlated frame."""


@dataclass(frozen=True)
class RankedMatch:
    face_id: str
    cosine_score: float


@dataclass(frozen=True)
class RawResult:
    request_id: int
    mode: str
    k: int
    l: int
    candidate_count: int
    comparison_count: int
    algorithm_ns: int
    ranked: tuple[RankedMatch, ...]
    group_face_ids: tuple[str, ...]


@dataclass(frozen=True)
class WorkerErrorFrame:
    request_id: int
    code: str


def _unsigned(token: str) -> int:
    if not token or not token.isascii() or not token.isdecimal():
        raise ProtocolDecodeError("invalid unsigned decimal field")
    value = int(token)
    if value > _MAX_U64:
        raise ProtocolDecodeError("unsigned decimal field overflows uint64")
    return value


def _score(token: str) -> float:
    if not _DECIMAL.fullmatch(token):
        raise ProtocolDecodeError("invalid cosine score field")
    try:
        score = float(token)
    except (ValueError, OverflowError) as error:
        raise ProtocolDecodeError("invalid cosine score field") from error
    if not math.isfinite(score) or not -1.0 <= score <= 1.0:
        raise ProtocolDecodeError("cosine score is not finite in [-1,1]")
    if score == 0.0 and any(digit in token for digit in "123456789"):
        mantissa = token.lower().split("e", 1)[0]
        if any(digit in mantissa for digit in "123456789"):
            raise ProtocolDecodeError("nonzero cosine score underflows to zero")
    return score


def _lines(frame: bytes) -> tuple[str, ...]:
    if not isinstance(frame, bytes) or not frame or not frame.endswith(b"\n"):
        raise ProtocolDecodeError("response must be complete bytes ending in LF")
    raw_lines = frame.split(b"\n")[:-1]
    lines = []
    for raw in raw_lines:
        if len(raw) + 1 > 4096:
            raise ProtocolDecodeError("response line exceeds 4096 physical bytes")
        if raw.endswith(b"\r"):
            raw = raw[:-1]
        if not _PRINTABLE_LINE.fullmatch(raw):
            raise ProtocolDecodeError("response line contains invalid ASCII")
        lines.append(raw.decode("ascii"))
    return tuple(lines)


def _gallery_map(gallery_face_ids: tuple[str, ...]) -> dict[str, int]:
    """Return the validated Face ID positions, reusing the last valid tuple."""
    global _GALLERY_CACHE
    cached = _GALLERY_CACHE
    if cached is not None and cached[0] is gallery_face_ids:
        return cached[1]
    gallery_positions = {}
    for position, face_id in enumerate(gallery_face_ids):
        if not isinstance(face_id, str) or not _HEX_ID.fullmatch(face_id) or face_id in gallery_positions:
            raise ProtocolDecodeError("invalid frozen gallery Face IDs")
        gallery_positions[face_id] = position
    _GALLERY_CACHE = (gallery_face_ids, gallery_positions)
    return gallery_positions


def decode_response(frame: bytes, *, request_id: int, mode: str, r: int,
                    k: int, l: int, gallery_face_ids: tuple[str, ...],
                    tau_supplied: bool) -> RawResult | WorkerErrorFrame:
    """Decode one complete frame, checking it against the outstanding request."""
    if (type(request_id) is not int or not 1 <= request_id <= _MAX_U64 or
            mode not in ("LSH", "EXACT") or type(r) is not int or r < 0 or
            type(k) is not int or k <= 0 or type(l) is not int or l <= 0 or
            type(tau_supplied) is not bool or
            not isinstance(gallery_face_ids, tuple) or r > len(gallery_face_ids)):
        raise ProtocolDecodeError("invalid expected request configuration")
    gallery_positions = _gallery_map(gallery_face_ids)

    lines = _lines(frame)
    header = lines[0].split(",")
    if header[0] == "ERROR":
        if len(lines) != 1 or len(header) != 3 or _unsigned(header[1]) != request_id or header[2] not in _ERROR_CODES:
            raise ProtocolDecodeError("uncorrelated or malformed worker error")
        return WorkerErrorFrame(request_id, header[2])
    if header[0] != "RESULT" or len(header) != 10:
        raise ProtocolDecodeError("invalid RESULT header")
    values = tuple(_unsigned(token) for token in (header[1], *header[3:]))
    returned_id, returned_k, returned_l, candidates, comparisons, algorithm_ns, ranked_count, group_count = values
    if returned_id != request_id or header[2] != mode:
        raise ProtocolDecodeError("response does not match outstanding request")
    if (returned_k, returned_l) != ((k, l) if mode == "LSH" else (0, 0)):
        raise ProtocolDecodeError("response K/L differs from search mode or index")
    if (candidates > len(gallery_face_ids) or comparisons != candidates or
            ranked_count != min(r, candidates) or
            group_count > len(gallery_face_ids) or
            (mode == "EXACT" and candidates != len(gallery_face_ids))):
        raise ProtocolDecodeError("response counters are inconsistent")
    if len(lines) != ranked_count + group_count + 2:
        raise ProtocolDecodeError("response row count does not match header")

    ranked = []
    seen_matches = set()
    previous_score = None
    previous_position = None
    for line in lines[1:1 + ranked_count]:
        fields = line.split(",")
        if len(fields) != 3 or fields[0] != "MATCH":
            raise ProtocolDecodeError("invalid MATCH row")
        face_id = fields[1]
        if face_id not in gallery_positions or face_id in seen_matches:
            raise ProtocolDecodeError("unknown or duplicate ranked Face ID")
        score = _score(fields[2])
        position = gallery_positions[face_id]
        if previous_score is not None and (score > previous_score or
                                           (score == previous_score and position <= previous_position)):
            raise ProtocolDecodeError("ranked matches are out of order")
        previous_score = score
        previous_position = position
        seen_matches.add(face_id)
        ranked.append(RankedMatch(face_id, score))

    members = []
    previous_position = -1
    for line in lines[1 + ranked_count:-1]:
        fields = line.split(",")
        if len(fields) != 2 or fields[0] != "PHOTO":
            raise ProtocolDecodeError("invalid PHOTO row")
        face_id = fields[1]
        if face_id not in gallery_positions:
            raise ProtocolDecodeError("unknown group Face ID")
        position = gallery_positions[face_id]
        if position <= previous_position:
            raise ProtocolDecodeError("duplicate or out-of-order group Face ID")
        previous_position = position
        members.append(face_id)
    if (len(members) != group_count or
            (not ranked and members) or
            (not tau_supplied and members) or
            (tau_supplied and ranked and (not members or ranked[0].face_id not in members))):
        raise ProtocolDecodeError("group does not match top hit or tau state")
    end = lines[-1].split(",")
    if len(end) != 2 or end[0] != "END" or _unsigned(end[1]) != request_id:
        raise ProtocolDecodeError("missing or uncorrelated END")
    return RawResult(request_id, mode, returned_k, returned_l, candidates,
                     comparisons, algorithm_ns, tuple(ranked), tuple(members))
