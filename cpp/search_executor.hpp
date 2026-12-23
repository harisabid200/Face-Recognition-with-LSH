#ifndef SFR_SEARCH_EXECUTOR_HPP
#define SFR_SEARCH_EXECUTOR_HPP

#include <cstddef>
#include <string>

#include "response_protocol.hpp"

enum class ExecuteStatus
{
    RESULT,
    BAD_VECTOR,
    BAD_MODE,
    SEARCH_FAILED,
    FATAL_ERROR
};

// The request has already passed D-089 parsing. The caller owns the ready
// gallery, index and collector for the lifetime of each sequential request.
// A complete RESULT or ERROR frame replaces output. A fatal framing failure
// leaves output unchanged and requires the caller to stop the worker.
bool execute_search_request(const SearchRequest& request,
                            const DynamicArray<GalleryRecord>& gallery,
                            const LshIndex& index,
                            CandidateCollector& collector,
                            PredictedComponents& components,
                            const std::string& manifest_key,
                            bool tau_supplied, double tau,
                            std::string& output, ExecuteStatus* status,
                            std::size_t* scratch_capacity_bytes = nullptr);

#endif
