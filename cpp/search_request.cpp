#include "search_request.hpp"

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <sstream>
#include <string>

#include "cosine.hpp"

static bool fail_request(RequestParseError* error, std::uint64_t id,
                         RequestErrorCode code)
{
    if (error != nullptr)
    {
        error->request_id_or_0 = id;
        error->code = code;
    }
    return false;
}

static bool same_field(const char* bytes, std::size_t length,
                       const char* word)
{
    std::size_t i = 0;
    for (; i < length && word[i] != '\0'; ++i)
    {
        if (bytes[i] != word[i])
        {
            return false;
        }
    }
    return i == length && word[i] == '\0';
}

static bool unsigned_token(const char* bytes, std::size_t length,
                           std::uint64_t* output)
{
    if (length == 0 || output == nullptr)
    {
        return false;
    }
    std::uint64_t value = 0;
    const std::uint64_t maximum = std::numeric_limits<std::uint64_t>::max();
    for (std::size_t i = 0; i < length; ++i)
    {
        if (bytes[i] < '0' || bytes[i] > '9')
        {
            return false;
        }
        const std::uint64_t digit = static_cast<std::uint64_t>(bytes[i] - '0');
        if (value > (maximum - digit) / 10)
        {
            return false;
        }
        value = value * 10 + digit;
    }
    *output = value;
    return true;
}

static std::uint64_t recover_id(const char* bytes, std::size_t length)
{
    if (bytes == nullptr)
    {
        return 0;
    }
    const std::size_t limit = length > 4095 ? 4095 : length;
    std::size_t first = 0;
    while (first < limit && bytes[first] != ',')
    {
        ++first;
    }
    if (first == limit)
    {
        return 0;
    }
    const std::size_t start = first + 1;
    std::size_t end = start;
    while (end < limit && bytes[end] != ',')
    {
        ++end;
    }
    std::uint64_t id = 0;
    return end < limit && unsigned_token(bytes + start, end - start, &id) && id != 0
               ? id : 0;
}

static bool decimal_token(const char* bytes, std::size_t length,
                          double* output)
{
    if (length == 0 || output == nullptr)
    {
        return false;
    }
    std::size_t position = 0;
    if (bytes[position] == '+' || bytes[position] == '-')
    {
        ++position;
    }
    bool mantissa_digit = false;
    bool nonzero_mantissa = false;
    while (position < length && bytes[position] >= '0' && bytes[position] <= '9')
    {
        mantissa_digit = true;
        nonzero_mantissa = nonzero_mantissa || bytes[position] != '0';
        ++position;
    }
    if (position < length && bytes[position] == '.')
    {
        ++position;
        while (position < length && bytes[position] >= '0' && bytes[position] <= '9')
        {
            mantissa_digit = true;
            nonzero_mantissa = nonzero_mantissa || bytes[position] != '0';
            ++position;
        }
    }
    if (!mantissa_digit)
    {
        return false;
    }
    if (position < length && (bytes[position] == 'e' || bytes[position] == 'E'))
    {
        ++position;
        if (position < length && (bytes[position] == '+' || bytes[position] == '-'))
        {
            ++position;
        }
        const std::size_t exponent_start = position;
        while (position < length && bytes[position] >= '0' && bytes[position] <= '9')
        {
            ++position;
        }
        if (position == exponent_start)
        {
            return false;
        }
    }
    if (position != length)
    {
        return false;
    }

    std::istringstream parser(std::string(bytes, length));
    double parsed = 0.0;
    parser >> parsed;
    if (parser.fail() || !parser.eof() || !std::isfinite(parsed) ||
        (parsed == 0.0 && nonzero_mantissa))
    {
        return false;
    }
    *output = parsed;
    return true;
}

bool parse_search_request(const char* bytes, std::size_t content_length,
                          std::size_t gallery_count, SearchRequest& output,
                          RequestParseError* error)
{
    if (error != nullptr)
    {
        error->request_id_or_0 = 0;
        error->code = RequestErrorCode::NONE;
    }
    const std::uint64_t recovered_id = recover_id(bytes, content_length);
    if (bytes == nullptr || content_length == 0 || content_length > 4095)
    {
        return fail_request(error, recovered_id, RequestErrorCode::BAD_REQUEST);
    }
    std::size_t length = content_length;
    if (bytes[length - 1] == '\r')
    {
        --length;
    }
    for (std::size_t i = 0; i < length; ++i)
    {
        const unsigned char byte = static_cast<unsigned char>(bytes[i]);
        if (byte < 32 || byte > 126)
        {
            return fail_request(error, recovered_id, RequestErrorCode::BAD_REQUEST);
        }
    }

    std::size_t starts[132];
    std::size_t lengths[132];
    std::size_t count = 0;
    std::size_t start = 0;
    for (std::size_t i = 0; i <= length; ++i)
    {
        if (i == length || bytes[i] == ',')
        {
            if (count == 132)
            {
                return fail_request(error, recovered_id, RequestErrorCode::BAD_REQUEST);
            }
            starts[count] = start;
            lengths[count] = i - start;
            ++count;
            start = i + 1;
        }
    }
    if (count != 132 || !same_field(bytes + starts[0], lengths[0], "SEARCH"))
    {
        return fail_request(error, recovered_id, RequestErrorCode::BAD_REQUEST);
    }
    SearchRequest parsed;
    if (!unsigned_token(bytes + starts[1], lengths[1], &parsed.request_id) ||
        parsed.request_id == 0)
    {
        return fail_request(error, 0, RequestErrorCode::BAD_REQUEST);
    }
    if (same_field(bytes + starts[2], lengths[2], "LSH"))
    {
        parsed.mode = RequestMode::LSH;
    }
    else if (same_field(bytes + starts[2], lengths[2], "EXACT"))
    {
        parsed.mode = RequestMode::EXACT;
    }
    else
    {
        return fail_request(error, parsed.request_id, RequestErrorCode::BAD_MODE);
    }
    std::uint64_t requested_count = 0;
    if (!unsigned_token(bytes + starts[3], lengths[3], &requested_count) ||
        requested_count > gallery_count)
    {
        return fail_request(error, parsed.request_id, RequestErrorCode::BAD_RESULT_COUNT);
    }
    parsed.r = static_cast<std::size_t>(requested_count);
    for (std::size_t i = 0; i < FACE_EMBEDDING_DIMENSION; ++i)
    {
        if (!decimal_token(bytes + starts[i + 4], lengths[i + 4],
                           &parsed.values[i]))
        {
            return fail_request(error, parsed.request_id, RequestErrorCode::BAD_VECTOR);
        }
    }
    double norm = 0.0;
    CosineError cosine_error = CosineError::NONE;
    if (!validate_cosine_vector(parsed.values, FACE_EMBEDDING_DIMENSION,
                                &norm, &cosine_error))
    {
        return fail_request(error, parsed.request_id, RequestErrorCode::BAD_VECTOR);
    }
    output = parsed;
    return true;
}
