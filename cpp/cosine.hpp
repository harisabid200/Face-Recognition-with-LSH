#ifndef SFR_COSINE_HPP
#define SFR_COSINE_HPP

#include <cstddef>

#include "gallery_record.hpp"

enum class CosineError
{
    NONE,
    INVALID_VECTOR,
    NUMERIC_FAILURE
};

// Both functions publish their output only after all checks succeed.
bool validate_cosine_vector(const double* vector, std::size_t dimension,
                            double* norm, CosineError* error);

bool cosine_similarity(const double* first, const double* second,
                       std::size_t dimension, double* score,
                       CosineError* error);

#ifdef SFR_COS_TEST_ACCESS
bool test_clamp_cosine(double raw, double* score, CosineError* error);
#endif

#endif
