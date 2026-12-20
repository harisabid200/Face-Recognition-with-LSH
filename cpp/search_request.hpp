#ifndef SFR_SEARCH_REQUEST_HPP
#define SFR_SEARCH_REQUEST_HPP

#include <cstddef>
#include <cstdint>

#include "gallery_record.hpp"

enum class RequestMode
{
    LSH,
    EXACT
};

struct SearchRequest
{
    std::uint64_t request_id = 0;
    RequestMode mode = RequestMode::LSH;
    std::size_t r = 0;
    double values[FACE_EMBEDDING_DIMENSION] = {};
};

enum class RequestErrorCode
{
    NONE,
    BAD_REQUEST,
    BAD_MODE,
    BAD_RESULT_COUNT,
    BAD_VECTOR
};

struct RequestParseError
{
    std::uint64_t request_id_or_0 = 0;
    RequestErrorCode code = RequestErrorCode::NONE;
};

// content_length excludes LF but includes any final CR. No NUL terminator is required.
// On failure the prior output remains unchanged; error carries a typed protocol code.
bool parse_search_request(const char* bytes, std::size_t content_length,
                          std::size_t gallery_count, SearchRequest& output,
                          RequestParseError* error);

#endif
