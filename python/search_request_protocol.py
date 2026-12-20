"""Encode one dataset-independent D-039 SEARCH request for binary stdin."""

import math
from typing import Iterable

from .embedding_validation import EmbeddingValidationError, validate_embedding


_MAX_U64 = (1 << 64) - 1


class ProtocolEncodeError(ValueError):
    """A query cannot be represented by the approved worker protocol."""


def encode_search_request(*, request_id: int, mode: str, r: int,
                          gallery_count: int, embedding: Iterable[float]) -> bytes:
    """Return exactly one 132-field ASCII/LF request with no identity metadata."""
    if type(request_id) is not int or not 1 <= request_id <= _MAX_U64:
        raise ProtocolEncodeError("request ID must be a positive uint64")
    if type(mode) is not str or mode not in ("LSH", "EXACT"):
        raise ProtocolEncodeError("mode must be LSH or EXACT")
    if type(gallery_count) is not int or not 0 <= gallery_count <= _MAX_U64:
        raise ProtocolEncodeError("gallery count must be a nonnegative uint64")
    if type(r) is not int or not 0 <= r <= gallery_count:
        raise ProtocolEncodeError("result count exceeds accepted gallery")
    try:
        values = validate_embedding(embedding)
    except EmbeddingValidationError as error:
        raise ProtocolEncodeError(str(error)) from error

    squared_norm = 0.0
    nonzero = False
    for value in values:
        nonzero = nonzero or value != 0.0
        square = value * value
        if not math.isfinite(square):
            raise ProtocolEncodeError("query norm is not finite")
        squared_norm += square
        if not math.isfinite(squared_norm):
            raise ProtocolEncodeError("query norm is not finite")
    if not nonzero or squared_norm == 0.0 or not math.isfinite(math.sqrt(squared_norm)):
        raise ProtocolEncodeError("query norm is zero or cannot be represented")

    line = (f"SEARCH,{request_id},{mode},{r}," +
            ",".join(format(value, ".17g") for value in values) + "\n")
    encoded = line.encode("ascii")
    if len(encoded) > 4096:
        raise ProtocolEncodeError("request exceeds 4096 physical bytes")
    return encoded
