#ifndef SFR_EVALUATION_OUTPUT_HPP
#define SFR_EVALUATION_OUTPUT_HPP

#include <cstddef>
#include <cstdint>
#include <string>

#include "lsh_index.hpp"
#include "search_request.hpp"

// Benchmark-only ASCII/LF sidecar rows. On failure output is unchanged.
bool encode_evaluation_index(const LshIndex& index,
                             const DynamicArray<GalleryRecord>& gallery,
                             std::string& output);

bool encode_evaluation_query(std::uint64_t request_id, RequestMode mode,
                             std::size_t scratch_capacity_bytes,
                             std::string& output);

#endif
