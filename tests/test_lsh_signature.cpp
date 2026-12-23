#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <limits>
#include <random>

#include "../cpp/lsh_signature.hpp"

#define CHECK(condition) do { if (!(condition)) return false; } while (false)

static void clear_embedding(double* values)
{
    for (std::size_t i = 0; i < FACE_EMBEDDING_DIMENSION; ++i)
    {
        values[i] = 0.0;
    }
}

static bool lsh01()
{
    Hyperplane normal;
    normal.component[0] = 1.0;
    double embedding[FACE_EMBEDDING_DIMENSION];
    clear_embedding(embedding);
    embedding[0] = -1.0;
    SignatureKey key;
    LshSignatureError error = LshSignatureError::NONE;
    CHECK(compute_signature(&normal, 1, embedding, 128, key, &error));
    CHECK(error == LshSignatureError::NONE);
    CHECK(key.bit_count() == 1 && *key.byte_at(0) == 0);
    return true;
}

static bool lsh02()
{
    Hyperplane normal;
    normal.component[0] = 1.0;
    double embedding[FACE_EMBEDDING_DIMENSION];
    clear_embedding(embedding);
    embedding[1] = 1.0;
    SignatureKey key;
    LshSignatureError error = LshSignatureError::NONE;
    CHECK(compute_signature(&normal, 1, embedding, 128, key, &error));
    CHECK(error == LshSignatureError::NONE);
    CHECK(key.bit_count() == 1 && *key.byte_at(0) == 1);
    return true;
}

static bool lsh03()
{
    Hyperplane normal;
    normal.component[0] = 1.0;
    double embedding[FACE_EMBEDDING_DIMENSION];
    clear_embedding(embedding);
    embedding[0] = 1.0;
    SignatureKey key;
    LshSignatureError error = LshSignatureError::NONE;
    CHECK(compute_signature(&normal, 1, embedding, 128, key, &error));
    CHECK(error == LshSignatureError::NONE);
    CHECK(key.bit_count() == 1 && *key.byte_at(0) == 1);
    return true;
}

static bool lsh04()
{
    Hyperplane normals[10];
    for (std::size_t i = 0; i < 10; ++i)
    {
        normals[i].component[0] = i % 2 == 0 ? 1.0 : -1.0;
    }
    double embedding[FACE_EMBEDDING_DIMENSION];
    clear_embedding(embedding);
    embedding[0] = 1.0;
    SignatureKey key;
    LshSignatureError error = LshSignatureError::NONE;
    CHECK(compute_signature(normals, 10, embedding, 128, key, &error));
    CHECK(error == LshSignatureError::NONE);
    CHECK(key.bit_count() == 10 && key.byte_count() == 2);
    CHECK(*key.byte_at(0) == 0x55u);
    CHECK(*key.byte_at(1) == 0x01u);
    return true;
}

static bool lsh05()
{
    Hyperplane normals[2];
    normals[0].component[0] = 1.0;
    normals[1].component[0] = -1.0;
    double embedding[FACE_EMBEDDING_DIMENSION];
    clear_embedding(embedding);
    embedding[0] = 1.0;
    SignatureKey first, second;
    LshSignatureError error = LshSignatureError::NONE;
    CHECK(compute_signature(&normals[0], 1, embedding, 128, first, &error));
    CHECK(compute_signature(&normals[1], 1, embedding, 128, second, &error));
    CHECK(*first.byte_at(0) == 1 && *second.byte_at(0) == 0);
    return true;
}

static bool lsh09()
{
    DynamicArray<Hyperplane> generated, repeated, changed;
    LshSignatureError error = LshSignatureError::NONE;
    CHECK(generate_hyperplanes(3, 2, 17, generated, &error));
    CHECK(error == LshSignatureError::NONE && generated.size() == 6);
    CHECK(generate_hyperplanes(3, 2, 17, repeated, &error));
    CHECK(generate_hyperplanes(3, 2, 18, changed, &error));

    std::mt19937_64 reference_engine(17);
    std::normal_distribution<double> reference_distribution(0.0, 1.0);
    bool changed_seed_differs = false;
    for (std::size_t table = 0; table < 2; ++table)
    {
        for (std::size_t plane = 0; plane < 3; ++plane)
        {
            const std::size_t index = table * 3 + plane;
            bool nonzero = false;
            for (std::size_t component = 0; component < 128; ++component)
            {
                // Compare the stored binary64 normal with a stored binary64 draw.
                // On 32-bit x87, an optimized temporary can retain extra precision.
                volatile double expected = reference_distribution(reference_engine);
                const double actual = generated.get(index)->component[component];
                CHECK(actual == expected);
                CHECK(actual == repeated.get(index)->component[component]);
                CHECK(std::isfinite(actual));
                if (actual != 0.0)
                {
                    nonzero = true;
                }
                if (actual != changed.get(index)->component[component])
                {
                    changed_seed_differs = true;
                }
            }
            CHECK(nonzero);
        }
    }
    CHECK(changed_seed_differs);

    CHECK(!generate_hyperplanes(0, 2, 17, generated, &error));
    CHECK(error == LshSignatureError::INVALID_CONFIGURATION && generated.size() == 6);
    CHECK(!generate_hyperplanes(2, 0, 17, generated, &error));
    CHECK(error == LshSignatureError::INVALID_CONFIGURATION && generated.size() == 6);
    CHECK(!generate_hyperplanes(std::numeric_limits<std::size_t>::max(), 2,
                                17, generated, &error));
    CHECK(error == LshSignatureError::INVALID_CONFIGURATION && generated.size() == 6);
    return true;
}

static bool lsh10()
{
    Hyperplane valid;
    valid.component[0] = 1.0;
    double embedding[FACE_EMBEDDING_DIMENSION];
    clear_embedding(embedding);
    embedding[0] = 1.0;
    SignatureKey key;
    LshSignatureError error = LshSignatureError::NONE;
    CHECK(compute_signature(&valid, 1, embedding, 128, key, &error));
    CHECK(*key.byte_at(0) == 1);

    Hyperplane zero;
    CHECK(!compute_signature(&zero, 1, embedding, 128, key, &error));
    CHECK(error == LshSignatureError::INVALID_NORMAL && *key.byte_at(0) == 1);
    Hyperplane nonfinite;
    nonfinite.component[0] = std::numeric_limits<double>::infinity();
    CHECK(!compute_signature(&nonfinite, 1, embedding, 128, key, &error));
    CHECK(error == LshSignatureError::INVALID_NORMAL && *key.byte_at(0) == 1);

    embedding[0] = std::numeric_limits<double>::quiet_NaN();
    CHECK(!compute_signature(&valid, 1, embedding, 128, key, &error));
    CHECK(error == LshSignatureError::INVALID_VECTOR && *key.byte_at(0) == 1);
    embedding[0] = std::numeric_limits<double>::max();
    valid.component[0] = 2.0;
    CHECK(!compute_signature(&valid, 1, embedding, 128, key, &error));
    CHECK(error == LshSignatureError::NUMERIC_FAILURE && *key.byte_at(0) == 1);

    CHECK(!compute_signature(&valid, 1, embedding, 127, key, &error));
    CHECK(error == LshSignatureError::INVALID_VECTOR && *key.byte_at(0) == 1);
    CHECK(!compute_signature(nullptr, 1, embedding, 128, key, &error));
    CHECK(error == LshSignatureError::INVALID_CONFIGURATION && *key.byte_at(0) == 1);
    return true;
}

int main()
{
    typedef bool (*Test)();
    const Test cases[] = {lsh01, lsh02, lsh03, lsh04, lsh05, lsh09, lsh10};
    const char* names[] = {"LSH-01", "LSH-02", "LSH-03", "LSH-04",
                           "LSH-05", "LSH-09", "LSH-10"};
    int passed = 0;
    for (std::size_t i = 0; i < 7; ++i)
    {
        if (cases[i]())
        {
            std::cout << "PASS " << names[i] << '\n';
            ++passed;
        }
        else
        {
            std::cout << "FAIL " << names[i] << '\n';
        }
    }
    std::cout << passed << "/7 passed\n";
    return passed == 7 ? 0 : 1;
}
