"""Shared D-035 validation for gallery and query face descriptors."""

import math
from numbers import Real
from typing import Iterable


class EmbeddingValidationError(ValueError):
    code = "INVALID_EMBEDDING"


def validate_embedding(values: Iterable[Real]) -> tuple[float, ...]:
    """Return 128 finite binary64 coordinates or one typed validation failure."""
    try:
        coordinates = tuple(values)
    except TypeError as error:
        raise EmbeddingValidationError("embedding must be iterable") from error

    if len(coordinates) != 128:
        raise EmbeddingValidationError("embedding must have exactly 128 values")

    validated = []
    for value in coordinates:
        if isinstance(value, bool) or not isinstance(value, Real):
            raise EmbeddingValidationError("embedding values must be real numbers")
        try:
            number = float(value)
        except (OverflowError, ValueError, TypeError) as error:
            raise EmbeddingValidationError("embedding value cannot be represented as binary64") from error
        if not math.isfinite(number):
            raise EmbeddingValidationError("embedding values must be finite")
        validated.append(number)

    return tuple(validated)
