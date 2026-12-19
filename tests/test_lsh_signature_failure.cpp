#include <cstddef>
#include <cstdint>
#include <iostream>
#include <new>

static bool fail_next_allocation = false;

static void* test_allocate(std::size_t bytes)
{
    if (fail_next_allocation)
    {
        fail_next_allocation = false;
        throw 23;
    }
    return ::operator new(bytes);
}

#define SFR_DA_ALLOCATE(bytes) test_allocate(bytes)
#include "../cpp/lsh_signature.cpp"

int main()
{
    DynamicArray<Hyperplane> normals;
    Hyperplane earlier;
    earlier.component[0] = 7.0;
    if (!normals.push_back(earlier))
    {
        return 1;
    }

    LshSignatureError error = LshSignatureError::NONE;
    fail_next_allocation = true;
    if (generate_hyperplanes(1, 1, 17, normals, &error) ||
        error != LshSignatureError::RESOURCE_FAILURE || normals.size() != 1 ||
        normals.get(0)->component[0] != 7.0)
    {
        std::cout << "FAIL LSH-11 generator\n";
        return 1;
    }

    SignatureKey key;
    const std::uint8_t old_bit = 1;
    if (!key.assign(1, &old_bit, 1))
    {
        return 1;
    }
    Hyperplane plane;
    plane.component[0] = 1.0;
    double embedding[FACE_EMBEDDING_DIMENSION] = {};
    embedding[0] = -1.0;
    error = LshSignatureError::NONE;
    fail_next_allocation = true;
    if (compute_signature(&plane, 1, embedding, 128, key, &error) ||
        error != LshSignatureError::RESOURCE_FAILURE ||
        key.bit_count() != 1 || *key.byte_at(0) != 1)
    {
        std::cout << "FAIL LSH-11 signature\n";
        return 1;
    }

    std::cout << "PASS LSH-11\n";
    return 0;
}
