#include "search_executor.hpp"

#include <chrono>
#include <cstdint>
#include <string>

static bool emit_failure(const SearchRequest& request,
                         ProtocolErrorCode code, ExecuteStatus result,
                         std::string& output, ExecuteStatus* status)
{
    ResponseEncodeError response_error = ResponseEncodeError::NONE;
    if (!encode_error(request.request_id, code, output, &response_error))
    {
        if (status != nullptr)
        {
            *status = ExecuteStatus::FATAL_ERROR;
        }
        return false;
    }
    if (status != nullptr)
    {
        *status = result;
    }
    return true;
}

bool execute_search_request(const SearchRequest& request,
                            const DynamicArray<GalleryRecord>& gallery,
                            const LshIndex& index,
                            CandidateCollector& collector,
                            PredictedComponents& components,
                            const std::string& manifest_key,
                            bool tau_supplied, double tau,
                            std::string& output, ExecuteStatus* status)
{
    if (status != nullptr)
    {
        *status = ExecuteStatus::FATAL_ERROR;
    }
    if (request.request_id == 0)
    {
        return false;
    }

    SearchResult search;
    SearchError search_error = SearchError::NONE;
    const std::chrono::steady_clock::time_point start =
        std::chrono::steady_clock::now();
    bool found = false;
    if (request.mode == RequestMode::LSH)
    {
        found = search_lsh(gallery, index, collector, request.values,
                           FACE_EMBEDDING_DIMENSION, request.r,
                           search, &search_error);
    }
    else if (request.mode == RequestMode::EXACT)
    {
        found = search_exact(gallery, request.values,
                             FACE_EMBEDDING_DIMENSION, request.r,
                             search, &search_error);
    }
    const std::chrono::steady_clock::time_point stop =
        std::chrono::steady_clock::now();

    if (request.mode != RequestMode::LSH &&
        request.mode != RequestMode::EXACT)
    {
        return emit_failure(request, ProtocolErrorCode::BAD_MODE,
                            ExecuteStatus::BAD_MODE, output, status);
    }
    if (!found)
    {
        if (search_error == SearchError::INVALID_QUERY)
        {
            return emit_failure(request, ProtocolErrorCode::BAD_VECTOR,
                                ExecuteStatus::BAD_VECTOR, output, status);
        }
        return emit_failure(request, ProtocolErrorCode::SEARCH_FAILED,
                            ExecuteStatus::SEARCH_FAILED, output, status);
    }

    const std::chrono::nanoseconds elapsed =
        std::chrono::duration_cast<std::chrono::nanoseconds>(stop - start);
    if (elapsed.count() < 0)
    {
        return emit_failure(request, ProtocolErrorCode::SEARCH_FAILED,
                            ExecuteStatus::SEARCH_FAILED, output, status);
    }
    const std::uint64_t algorithm_ns =
        static_cast<std::uint64_t>(elapsed.count());

    RawGroupResult group;
    ResolveGroupError group_error = ResolveGroupError::NONE;
    if (!resolve_raw_group(search, gallery, index, components, manifest_key,
                           tau_supplied, tau, group, &group_error))
    {
        return emit_failure(request, ProtocolErrorCode::SEARCH_FAILED,
                            ExecuteStatus::SEARCH_FAILED, output, status);
    }
    ResponseEncodeError response_error = ResponseEncodeError::NONE;
    if (!encode_result(request, search, group, gallery, algorithm_ns,
                       output, &response_error))
    {
        return emit_failure(request, ProtocolErrorCode::SEARCH_FAILED,
                            ExecuteStatus::SEARCH_FAILED, output, status);
    }
    if (status != nullptr)
    {
        *status = ExecuteStatus::RESULT;
    }
    return true;
}
