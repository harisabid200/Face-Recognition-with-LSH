#ifndef SFR_RESPONSE_PROTOCOL_HPP
#define SFR_RESPONSE_PROTOCOL_HPP

#include <cstdint>
#include <string>

#include "raw_group.hpp"
#include "search_request.hpp"

enum class ResponseEncodeError
{
    NONE,
    INVALID_INPUT,
    RESOURCE_FAILURE
};

enum class ProtocolErrorCode
{
    BAD_REQUEST,
    BAD_VECTOR,
    BAD_MODE,
    BAD_RESULT_COUNT,
    SEARCH_FAILED
};

// The gallery must be a complete immutable D-038 import with unique Face IDs.
// Both functions replace output only after a complete valid frame is built.
bool encode_result(const SearchRequest& request, const SearchResult& search,
                   const RawGroupResult& group,
                   const DynamicArray<GalleryRecord>& gallery,
                   std::uint64_t algorithm_ns, std::string& output,
                   ResponseEncodeError* error);

bool encode_error(std::uint64_t request_id_or_0, ProtocolErrorCode code,
                  std::string& output, ResponseEncodeError* error);

#endif
