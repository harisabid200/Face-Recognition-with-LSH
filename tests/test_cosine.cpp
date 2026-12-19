#include <cmath>
#include <cstddef>
#include <iostream>
#include <limits>

#include "../cpp/cosine.hpp"

#define CHECK(condition) do { if (!(condition)) return false; } while (false)

static bool close_to(double actual, double expected)
{
    return std::fabs(actual - expected) < 1e-12;
}

static bool cos01()
{
    double a[FACE_EMBEDDING_DIMENSION] = {};
    double b[FACE_EMBEDDING_DIMENSION] = {};
    a[0] = 3.0; a[1] = 4.0;
    b[0] = 6.0; b[1] = 8.0;
    double score = 99.0;
    CosineError error = CosineError::NONE;
    CHECK(cosine_similarity(a, b, 128, &score, &error));
    CHECK(error == CosineError::NONE && close_to(score, 1.0));
    return true;
}

static bool cos02()
{
    double a[FACE_EMBEDDING_DIMENSION] = {};
    double b[FACE_EMBEDDING_DIMENSION] = {};
    a[0] = 1.0; b[1] = 1.0;
    double score = 99.0;
    CosineError error = CosineError::NONE;
    CHECK(cosine_similarity(a, b, 128, &score, &error));
    CHECK(score == 0.0);
    return true;
}

static bool cos03()
{
    double a[FACE_EMBEDDING_DIMENSION] = {};
    double b[FACE_EMBEDDING_DIMENSION] = {};
    a[0] = 1.0; b[0] = -1.0;
    double score = 99.0;
    CosineError error = CosineError::NONE;
    CHECK(cosine_similarity(a, b, 128, &score, &error));
    CHECK(score == -1.0);
    return true;
}

static bool cos04()
{
    double zero[FACE_EMBEDDING_DIMENSION] = {};
    double one[FACE_EMBEDDING_DIMENSION] = {};
    one[0] = 1.0;
    double score = 77.0;
    double norm = 88.0;
    CosineError error = CosineError::NONE;
    CHECK(!validate_cosine_vector(zero, 128, &norm, &error));
    CHECK(error == CosineError::INVALID_VECTOR && norm == 88.0);
    CHECK(!cosine_similarity(zero, one, 128, &score, &error));
    CHECK(error == CosineError::INVALID_VECTOR && score == 77.0);
    CHECK(!cosine_similarity(one, one, 127, &score, &error));
    CHECK(error == CosineError::INVALID_VECTOR && score == 77.0);
    one[1] = std::numeric_limits<double>::infinity();
    CHECK(!cosine_similarity(one, one, 128, &score, &error));
    CHECK(error == CosineError::INVALID_VECTOR && score == 77.0);
    one[1] = std::numeric_limits<double>::quiet_NaN();
    CHECK(!validate_cosine_vector(one, 128, &norm, &error));
    CHECK(error == CosineError::INVALID_VECTOR && norm == 88.0);
    return true;
}

static bool cos06()
{
    double a[FACE_EMBEDDING_DIMENSION] = {};
    double b[FACE_EMBEDDING_DIMENSION] = {};
    double score = 77.0;
    double norm = 88.0;
    CosineError error = CosineError::NONE;
    a[0] = 1e-200; b[0] = 1.0;
    CHECK(!validate_cosine_vector(a, 128, &norm, &error));
    CHECK(error == CosineError::NUMERIC_FAILURE && norm == 88.0);
    CHECK(!cosine_similarity(a, b, 128, &score, &error));
    CHECK(error == CosineError::NUMERIC_FAILURE && score == 77.0);
    a[0] = 1e200;
    CHECK(!validate_cosine_vector(a, 128, &norm, &error));
    CHECK(error == CosineError::NUMERIC_FAILURE && norm == 88.0);
    a[0] = 1e154;
    CHECK(validate_cosine_vector(a, 128, &norm, &error));
    CHECK(close_to(norm / 1e154, 1.0));
    a[0] = 1e-100; b[0] = 1e-100;
    CHECK(cosine_similarity(a, b, 128, &score, &error));
    CHECK(close_to(score, 1.0));
    a[0] = 1e100; b[0] = 1e100;
    CHECK(cosine_similarity(a, b, 128, &score, &error));
    CHECK(close_to(score, 1.0));
    return true;
}

static bool cos07()
{
    double score = 77.0;
    CosineError error = CosineError::NONE;
    CHECK(test_clamp_cosine(1.0 + 5e-13, &score, &error));
    CHECK(score == 1.0);
    CHECK(test_clamp_cosine(-1.0 - 5e-13, &score, &error));
    CHECK(score == -1.0);
    CHECK(!test_clamp_cosine(1.0 + 2e-12, &score, &error));
    CHECK(error == CosineError::NUMERIC_FAILURE && score == -1.0);
    CHECK(!test_clamp_cosine(-1.0 - 2e-12, &score, &error));
    CHECK(error == CosineError::NUMERIC_FAILURE && score == -1.0);
    return true;
}

int main()
{
    typedef bool (*Test)();
    const Test cases[] = {cos01, cos02, cos03, cos04, cos06, cos07};
    const char* names[] = {"COS-01", "COS-02", "COS-03", "COS-04", "COS-06", "COS-07"};
    int passed = 0;
    for (std::size_t i = 0; i < 6; ++i)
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
    std::cout << passed << "/6 passed\n";
    return passed == 6 ? 0 : 1;
}
