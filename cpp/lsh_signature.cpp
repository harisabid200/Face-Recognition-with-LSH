#include "lsh_signature.hpp"

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <random>
#include <utility>

static bool fail_lsh(LshSignatureError* error, LshSignatureError reason)
{
    if (error != nullptr)
    {
        *error = reason;
    }
    return false;
}

bool generate_hyperplanes(std::size_t k, std::size_t l, std::uint64_t seed,
                          DynamicArray<Hyperplane>& output,
                          LshSignatureError* error)
{
    if (error != nullptr)
    {
        *error = LshSignatureError::NONE;
    }
    if (k == 0 || l == 0 || k > std::numeric_limits<std::size_t>::max() / l)
    {
        return fail_lsh(error, LshSignatureError::INVALID_CONFIGURATION);
    }

    try
    {
        DynamicArray<Hyperplane> generated;
        if (!generated.reserve(k * l))
        {
            return fail_lsh(error, LshSignatureError::RESOURCE_FAILURE);
        }
        std::mt19937_64 engine(seed);
        std::normal_distribution<double> distribution(0.0, 1.0);
        for (std::size_t table = 0; table < l; ++table)
        {
            for (std::size_t plane_index = 0; plane_index < k; ++plane_index)
            {
                Hyperplane plane;
                bool nonzero = false;
                for (std::size_t component = 0;
                     component < FACE_EMBEDDING_DIMENSION; ++component)
                {
                    const double value = distribution(engine);
                    if (!std::isfinite(value))
                    {
                        return fail_lsh(error, LshSignatureError::INVALID_NORMAL);
                    }
                    plane.component[component] = value;
                    if (value != 0.0)
                    {
                        nonzero = true;
                    }
                }
                if (!nonzero)
                {
                    return fail_lsh(error, LshSignatureError::INVALID_NORMAL);
                }
                if (!generated.push_back(plane))
                {
                    return fail_lsh(error, LshSignatureError::RESOURCE_FAILURE);
                }
            }
        }
        output = std::move(generated);
        return true;
    }
    catch (...)
    {
        return fail_lsh(error, LshSignatureError::RESOURCE_FAILURE);
    }
}

bool compute_signature(const Hyperplane* first_normal, std::size_t k,
                       const double* embedding, std::size_t dimension,
                       SignatureKey& output, LshSignatureError* error)
{
    if (error != nullptr)
    {
        *error = LshSignatureError::NONE;
    }
    if (first_normal == nullptr || k == 0)
    {
        return fail_lsh(error, LshSignatureError::INVALID_CONFIGURATION);
    }
    if (embedding == nullptr || dimension != FACE_EMBEDDING_DIMENSION)
    {
        return fail_lsh(error, LshSignatureError::INVALID_VECTOR);
    }
    for (std::size_t i = 0; i < FACE_EMBEDDING_DIMENSION; ++i)
    {
        if (!std::isfinite(embedding[i]))
        {
            return fail_lsh(error, LshSignatureError::INVALID_VECTOR);
        }
    }

    try
    {
        const std::size_t byte_count = k / 8 + (k % 8 != 0);
        DynamicArray<std::uint8_t> bytes;
        if (!bytes.reserve(byte_count))
        {
            return fail_lsh(error, LshSignatureError::RESOURCE_FAILURE);
        }
        for (std::size_t i = 0; i < byte_count; ++i)
        {
            const std::uint8_t zero = 0;
            if (!bytes.push_back(zero))
            {
                return fail_lsh(error, LshSignatureError::RESOURCE_FAILURE);
            }
        }

        for (std::size_t plane_index = 0; plane_index < k; ++plane_index)
        {
            const Hyperplane& plane = first_normal[plane_index];
            bool nonzero = false;
            for (std::size_t component = 0;
                 component < FACE_EMBEDDING_DIMENSION; ++component)
            {
                const double value = plane.component[component];
                if (!std::isfinite(value))
                {
                    return fail_lsh(error, LshSignatureError::INVALID_NORMAL);
                }
                if (value != 0.0)
                {
                    nonzero = true;
                }
            }
            if (!nonzero)
            {
                return fail_lsh(error, LshSignatureError::INVALID_NORMAL);
            }

            double dot = 0.0;
            for (std::size_t component = 0;
                 component < FACE_EMBEDDING_DIMENSION; ++component)
            {
                const double product = embedding[component] * plane.component[component];
                if (!std::isfinite(product))
                {
                    return fail_lsh(error, LshSignatureError::NUMERIC_FAILURE);
                }
                dot += product;
                if (!std::isfinite(dot))
                {
                    return fail_lsh(error, LshSignatureError::NUMERIC_FAILURE);
                }
            }
            if (dot >= 0.0)
            {
                const std::uint8_t bit =
                    static_cast<std::uint8_t>(1u << (plane_index % 8));
                *bytes.get(plane_index / 8) =
                    static_cast<std::uint8_t>(*bytes.get(plane_index / 8) | bit);
            }
        }
        if (!output.assign(k, bytes.get(0), byte_count))
        {
            return fail_lsh(error, LshSignatureError::RESOURCE_FAILURE);
        }
        return true;
    }
    catch (...)
    {
        return fail_lsh(error, LshSignatureError::RESOURCE_FAILURE);
    }
}
