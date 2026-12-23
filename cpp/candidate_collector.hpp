#ifndef SFR_CANDIDATE_COLLECTOR_HPP
#define SFR_CANDIDATE_COLLECTOR_HPP

#include <cstddef>

#include "lsh_index.hpp"

struct CandidateStats
{
    std::size_t bucket_entries_visited;
    std::size_t unique_candidates;
};

enum class CandidateError
{
    NONE,
    NOT_READY,
    INVALID_CONFIGURATION,
    INVALID_QUERY,
    INVALID_BUCKET_INDEX,
    NUMERIC_FAILURE,
    RESOURCE_FAILURE,
    COUNTER_OVERFLOW
};

// One collector is bound to one gallery size. Reinitialize after gallery changes.
class CandidateCollector
{
public:
    CandidateCollector() noexcept;
    CandidateCollector(const CandidateCollector&) = delete;
    CandidateCollector& operator=(const CandidateCollector&) = delete;

    bool initialize(std::size_t gallery_count, CandidateError* error);
    bool collect(const LshIndex& index, const double* query,
                 std::size_t dimension, DynamicArray<std::size_t>& output,
                 CandidateStats& stats, CandidateError* error);
    std::size_t gallery_count() const noexcept;
    std::size_t stamp_capacity() const noexcept;

#ifdef SFR_CAND_TEST_ACCESS
    void test_set_epoch(std::size_t epoch) noexcept;
    std::size_t test_epoch() const noexcept;
#endif

private:
    DynamicArray<std::size_t> stamps_;
    std::size_t gallery_count_;
    std::size_t epoch_;
    bool initialized_;
};

#endif
