#include "search_executor.hpp"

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
                            std::string& output, ExecuteStatus* status,
                            std::size_t* scratch_capacity_bytes)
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

    RawGroupResult group;
    ResolveGroupError group_error = ResolveGroupError::NONE;
    if (!resolve_raw_group(search, gallery, index, components, manifest_key,
                           tau_supplied, tau, group, &group_error))
    {
        return emit_failure(request, ProtocolErrorCode::SEARCH_FAILED,
                            ExecuteStatus::SEARCH_FAILED, output, status);
    }
    ResponseEncodeError response_error = ResponseEncodeError::NONE;
    if (!encode_result(request, search, group, gallery, search.algorithm_ns,
                       output, &response_error))
    {
        return emit_failure(request, ProtocolErrorCode::SEARCH_FAILED,
                            ExecuteStatus::SEARCH_FAILED, output, status);
    }
    if (status != nullptr)
    {
        *status = ExecuteStatus::RESULT;
    }
    if (scratch_capacity_bytes != nullptr)
    {
        *scratch_capacity_bytes = search.scratch_capacity_bytes;
    }
    return true;
}
