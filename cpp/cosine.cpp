#include "cosine.hpp"

#include <cmath>
#include <cstddef>

static bool fail_cosine(CosineError* error, CosineError reason)
{
    if (error != nullptr)
    {
        *error = reason;
    }
    return false;
}

static bool checked_cosine_score(double raw, double* score,
                                 CosineError* error)
{
    if (score == nullptr)
    {
        return fail_cosine(error, CosineError::INVALID_VECTOR);
    }
    if (!std::isfinite(raw) || raw < -1.0 - 1e-12 ||
        raw > 1.0 + 1e-12)
    {
        return fail_cosine(error, CosineError::NUMERIC_FAILURE);
    }
    if (raw < -1.0)
    {
        raw = -1.0;
    }
    if (raw > 1.0)
    {
        raw = 1.0;
    }
    *score = raw;
    if (error != nullptr)
    {
        *error = CosineError::NONE;
    }
    return true;
}

bool validate_cosine_vector(const double* vector, std::size_t dimension,
                            double* norm, CosineError* error)
{
    if (error != nullptr)
    {
        *error = CosineError::NONE;
    }
    if (vector == nullptr || norm == nullptr ||
        dimension != FACE_EMBEDDING_DIMENSION)
    {
        return fail_cosine(error, CosineError::INVALID_VECTOR);
    }

    bool nonzero = false;
    // A 32-bit x87 build may retain wider intermediates under optimization.
    // Store each arithmetic result as binary64 before checking it.
    volatile double squared_norm = 0.0;
    for (std::size_t i = 0; i < FACE_EMBEDDING_DIMENSION; ++i)
    {
        const double coordinate = vector[i];
        if (!std::isfinite(coordinate))
        {
            return fail_cosine(error, CosineError::INVALID_VECTOR);
        }
        if (coordinate != 0.0)
        {
            nonzero = true;
        }
        volatile double square = coordinate * coordinate;
        if (!std::isfinite(square))
        {
            return fail_cosine(error, CosineError::NUMERIC_FAILURE);
        }
        squared_norm += square;
        if (!std::isfinite(squared_norm))
        {
            return fail_cosine(error, CosineError::NUMERIC_FAILURE);
        }
    }
    if (!nonzero)
    {
        return fail_cosine(error, CosineError::INVALID_VECTOR);
    }
    if (squared_norm == 0.0)
    {
        return fail_cosine(error, CosineError::NUMERIC_FAILURE);
    }
    volatile double computed_norm = std::sqrt(squared_norm);
    if (!std::isfinite(computed_norm) || computed_norm == 0.0)
    {
        return fail_cosine(error, CosineError::NUMERIC_FAILURE);
    }
    *norm = computed_norm;
    return true;
}

bool cosine_similarity(const double* first, const double* second,
                       std::size_t dimension, double* score,
                       CosineError* error)
{
    if (error != nullptr)
    {
        *error = CosineError::NONE;
    }
    if (score == nullptr)
    {
        return fail_cosine(error, CosineError::INVALID_VECTOR);
    }
    double first_norm = 0.0;
    double second_norm = 0.0;
    if (!validate_cosine_vector(first, dimension, &first_norm, error) ||
        !validate_cosine_vector(second, dimension, &second_norm, error))
    {
        return false;
    }

    volatile double dot = 0.0;
    for (std::size_t i = 0; i < FACE_EMBEDDING_DIMENSION; ++i)
    {
        volatile double product = first[i] * second[i];
        if (!std::isfinite(product))
        {
            return fail_cosine(error, CosineError::NUMERIC_FAILURE);
        }
        dot += product;
        if (!std::isfinite(dot))
        {
            return fail_cosine(error, CosineError::NUMERIC_FAILURE);
        }
    }
    volatile double denominator = first_norm * second_norm;
    if (!std::isfinite(denominator) || denominator == 0.0)
    {
        return fail_cosine(error, CosineError::NUMERIC_FAILURE);
    }
    volatile double quotient = dot / denominator;
    return checked_cosine_score(quotient, score, error);
}

#ifdef SFR_COS_TEST_ACCESS
bool test_clamp_cosine(double raw, double* score, CosineError* error)
{
    return checked_cosine_score(raw, score, error);
}
#endif
