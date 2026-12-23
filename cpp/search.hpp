#ifndef SFR_SEARCH_HPP
#define SFR_SEARCH_HPP

#include <cstddef>
#include <cstdint>

#include "candidate_collector.hpp"
#include "../templates/max_heap.hpp"

struct SearchResult
{
    DynamicArray<ScoreEntry> ranked;
    std::size_t bucket_entries_visited = 0;
    std::size_t candidate_count = 0;
    std::size_t comparison_count = 0;
    std::uint64_t algorithm_ns = 0;
    std::size_t scratch_capacity_bytes = 0;
    std::size_t k = 0;
    std::size_t l = 0;
    std::uint64_t seed = 0;
};

enum class SearchError
{
    NONE,
    NOT_READY,
    INVALID_CONFIGURATION,
    INVALID_QUERY,
    INVALID_BUCKET_INDEX,
    INVALID_GALLERY,
    NUMERIC_FAILURE,
    RESOURCE_FAILURE,
    COUNTER_OVERFLOW
};

bool search_lsh(const DynamicArray<GalleryRecord>& gallery,
                const LshIndex& index, CandidateCollector& collector,
                const double* query, std::size_t dimension, std::size_t r,
                SearchResult& output, SearchError* error);

bool search_exact(const DynamicArray<GalleryRecord>& gallery,
                  const double* query, std::size_t dimension, std::size_t r,
                  SearchResult& output, SearchError* error);

#endif
