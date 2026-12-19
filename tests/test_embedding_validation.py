"""Synthetic PY-05 checks for the shared 128-D descriptor boundary."""

import math
import sys
import unittest

from python.embedding_validation import EmbeddingValidationError, validate_embedding


class EmbeddingValidationTests(unittest.TestCase):
    def test_finite_binary64_boundary_values_are_preserved(self):
        values = [0.0] * 128
        values[0] = sys.float_info.max
        values[1] = math.ulp(0.0)
        values[2] = -0.0
        values[3] = -1e-300
        result = validate_embedding(iter(values))
        self.assertIsInstance(result, tuple)
        self.assertEqual(result, tuple(values))
        self.assertLess(math.copysign(1.0, result[2]), 0)
        values[0] = 1.0
        self.assertEqual(result[0], sys.float_info.max)

    def test_wrong_dimensions_fail(self):
        for count in (0, 127, 129):
            with self.subTest(count=count):
                with self.assertRaises(EmbeddingValidationError) as caught:
                    validate_embedding([0.0] * count)
                self.assertEqual(caught.exception.code, "INVALID_EMBEDDING")

    def test_bool_text_and_noniterable_fail(self):
        for bad in (True, "1", None):
            values = [0.0] * 127 + [bad]
            with self.subTest(bad=bad):
                with self.assertRaises(EmbeddingValidationError):
                    validate_embedding(values)
        with self.assertRaises(EmbeddingValidationError):
            validate_embedding(None)

    def test_nan_infinity_and_conversion_overflow_fail(self):
        for bad in (math.nan, math.inf, -math.inf, 10 ** 400):
            values = [0.0] * 127 + [bad]
            with self.subTest(bad=str(bad)[:20]):
                with self.assertRaises(EmbeddingValidationError):
                    validate_embedding(values)

if __name__ == "__main__":
    unittest.main()
