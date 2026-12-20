#include "response_protocol.hpp"

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <sstream>
#include <string>

static bool fail_response(ResponseEncodeError* error, ResponseEncodeError reason)
{
    if (error != nullptr)
    {
        *error = reason;
    }
    return false;
}

static bool valid_frame(const std::string& frame)
{
    std::size_t line_bytes = 0;
    for (std::size_t i = 0; i < frame.size(); ++i)
    {
        const unsigned char byte = static_cast<unsigned char>(frame[i]);
        if (byte == '\n')
        {
            if (line_bytes + 1 > 4096)
            {
                return false;
            }
            line_bytes = 0;
        }
        else
        {
            if (byte < 32 || byte > 126)
            {
                return false;
            }
            ++line_bytes;
        }
    }
    return !frame.empty() && line_bytes == 0;
}

static const char* error_name(ProtocolErrorCode code)
{
    switch (code)
    {
    case ProtocolErrorCode::BAD_REQUEST:
        return "BAD_REQUEST";
    case ProtocolErrorCode::BAD_VECTOR:
        return "BAD_VECTOR";
    case ProtocolErrorCode::BAD_MODE:
        return "BAD_MODE";
    case ProtocolErrorCode::BAD_RESULT_COUNT:
        return "BAD_RESULT_COUNT";
    case ProtocolErrorCode::SEARCH_FAILED:
        return "SEARCH_FAILED";
    }
    return nullptr;
}

bool encode_error(std::uint64_t request_id_or_0, ProtocolErrorCode code,
                  std::string& output, ResponseEncodeError* error)
{
    if (error != nullptr)
    {
        *error = ResponseEncodeError::NONE;
    }
    const char* name = error_name(code);
    if (name == nullptr ||
        (request_id_or_0 == 0 && code != ProtocolErrorCode::BAD_REQUEST))
    {
        return fail_response(error, ResponseEncodeError::INVALID_INPUT);
    }
    try
    {
        std::ostringstream frame;
        frame << "ERROR," << request_id_or_0 << ',' << name << '\n';
        std::string replacement = frame.str();
        if (!frame || !valid_frame(replacement))
        {
            return fail_response(error, ResponseEncodeError::INVALID_INPUT);
        }
        output.swap(replacement);
        return true;
    }
    catch (...)
    {
        return fail_response(error, ResponseEncodeError::RESOURCE_FAILURE);
    }
}

bool encode_result(const SearchRequest& request, const SearchResult& search,
                   const RawGroupResult& group,
                   const DynamicArray<GalleryRecord>& gallery,
                   std::uint64_t algorithm_ns, std::string& output,
                   ResponseEncodeError* error)
{
    if (error != nullptr)
    {
        *error = ResponseEncodeError::NONE;
    }
    if (request.request_id == 0 || request.r > gallery.size() ||
        search.ranked.size() > request.r ||
        search.ranked.size() > search.candidate_count ||
        search.candidate_count > gallery.size() ||
        search.comparison_count != search.candidate_count ||
        group.face_ids.size() > gallery.size())
    {
        return fail_response(error, ResponseEncodeError::INVALID_INPUT);
    }
    if (request.mode == RequestMode::EXACT)
    {
        if (search.k != 0 || search.l != 0 ||
            search.candidate_count != gallery.size())
        {
            return fail_response(error, ResponseEncodeError::INVALID_INPUT);
        }
    }
    else if (request.mode == RequestMode::LSH)
    {
        if (search.k == 0 || search.l == 0)
        {
            return fail_response(error, ResponseEncodeError::INVALID_INPUT);
        }
    }
    else
    {
        return fail_response(error, ResponseEncodeError::INVALID_INPUT);
    }
    if (search.ranked.size() == 0)
    {
        if (group.status != GroupStatus::NO_HIT || group.face_ids.size() != 0)
        {
            return fail_response(error, ResponseEncodeError::INVALID_INPUT);
        }
    }
    else if (group.status == GroupStatus::MISSING_TAU)
    {
        if (group.face_ids.size() != 0)
        {
            return fail_response(error, ResponseEncodeError::INVALID_INPUT);
        }
    }
    else if (group.status != GroupStatus::AVAILABLE || group.face_ids.size() == 0)
    {
        return fail_response(error, ResponseEncodeError::INVALID_INPUT);
    }

    try
    {
        DynamicArray<std::uint8_t> seen;
        if (!seen.reserve(gallery.size()))
        {
            return fail_response(error, ResponseEncodeError::RESOURCE_FAILURE);
        }
        for (std::size_t i = 0; i < gallery.size(); ++i)
        {
            if (!seen.push_back(0))
            {
                return fail_response(error, ResponseEncodeError::RESOURCE_FAILURE);
            }
        }
        for (std::size_t i = 0; i < search.ranked.size(); ++i)
        {
            const ScoreEntry& match = *search.ranked.get(i);
            if (match.record_index >= gallery.size() ||
                !std::isfinite(match.score) || match.score < -1.0 ||
                match.score > 1.0 || *seen.get(match.record_index) != 0 ||
                !valid_gallery_record(*gallery.get(match.record_index)))
            {
                return fail_response(error, ResponseEncodeError::INVALID_INPUT);
            }
            *seen.get(match.record_index) = 1;
        }

        std::size_t next_gallery = 0;
        bool top_is_member = false;
        for (std::size_t i = 0; i < group.face_ids.size(); ++i)
        {
            const std::string& member = *group.face_ids.get(i);
            while (next_gallery < gallery.size() &&
                   gallery.get(next_gallery)->face_id != member)
            {
                ++next_gallery;
            }
            if (next_gallery == gallery.size() ||
                !valid_gallery_record(*gallery.get(next_gallery)))
            {
                return fail_response(error, ResponseEncodeError::INVALID_INPUT);
            }
            if (next_gallery == search.ranked.get(0)->record_index)
            {
                top_is_member = true;
            }
            ++next_gallery;
        }
        if (group.status == GroupStatus::AVAILABLE && !top_is_member)
        {
            return fail_response(error, ResponseEncodeError::INVALID_INPUT);
        }

        std::ostringstream frame;
        frame.precision(std::numeric_limits<double>::max_digits10);
        const char* mode = request.mode == RequestMode::LSH ? "LSH" : "EXACT";
        frame << "RESULT," << request.request_id << ',' << mode << ','
              << search.k << ',' << search.l << ',' << search.candidate_count
              << ',' << search.comparison_count << ',' << algorithm_ns << ','
              << search.ranked.size() << ',' << group.face_ids.size() << '\n';
        for (std::size_t i = 0; i < search.ranked.size(); ++i)
        {
            const ScoreEntry& match = *search.ranked.get(i);
            frame << "MATCH," << gallery.get(match.record_index)->face_id
                  << ',' << match.score << '\n';
        }
        for (std::size_t i = 0; i < group.face_ids.size(); ++i)
        {
            frame << "PHOTO," << *group.face_ids.get(i) << '\n';
        }
        frame << "END," << request.request_id << '\n';
        std::string replacement = frame.str();
        if (!frame || !valid_frame(replacement))
        {
            return fail_response(error, ResponseEncodeError::INVALID_INPUT);
        }
        output.swap(replacement);
        return true;
    }
    catch (...)
    {
        return fail_response(error, ResponseEncodeError::RESOURCE_FAILURE);
    }
}
