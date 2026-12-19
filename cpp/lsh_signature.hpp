#ifndef SFR_LSH_SIGNATURE_HPP
#define SFR_LSH_SIGNATURE_HPP

#include <cstddef>
#include <cstdint>

#include "gallery_record.hpp"
#include "../templates/dynamic_array.hpp"
#include "../templates/hash_table.hpp"

struct Hyperplane
{
    double component[FACE_EMBEDDING_DIMENSION] = {};
};

enum class LshSignatureError
{
    NONE,
    INVALID_CONFIGURATION,
    INVALID_VECTOR,
    INVALID_NORMAL,
    NUMERIC_FAILURE,
    RESOURCE_FAILURE
};

// Produces L*K normals in table, hyperplane and component draw order.
bool generate_hyperplanes(std::size_t k, std::size_t l, std::uint64_t seed,
                          DynamicArray<Hyperplane>& output,
                          LshSignatureError* error);

// Caller supplies at least K contiguous hyperplanes for one table.
bool compute_signature(const Hyperplane* first_normal, std::size_t k,
                       const double* embedding, std::size_t dimension,
                       SignatureKey& output, LshSignatureError* error);

#endif
