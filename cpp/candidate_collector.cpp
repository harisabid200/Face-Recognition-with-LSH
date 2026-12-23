#include "candidate_collector.hpp"

#include <cstddef>
#include <limits>
#include <utility>

static bool fail_candidate(CandidateError* error, CandidateError reason)
{
    if (error != nullptr)
    {
        *error = reason;
    }
    return false;
}

static CandidateError map_index_error(LshIndexError error)
{
    if (error == LshIndexError::INVALID_QUERY)
    {
        return CandidateError::INVALID_QUERY;
    }
    if (error == LshIndexError::NUMERIC_FAILURE)
    {
        return CandidateError::NUMERIC_FAILURE;
    }
    if (error == LshIndexError::RESOURCE_FAILURE)
    {
        return CandidateError::RESOURCE_FAILURE;
    }
    if (error == LshIndexError::NOT_READY)
    {
        return CandidateError::NOT_READY;
    }
    return CandidateError::INVALID_CONFIGURATION;
}

CandidateCollector::CandidateCollector() noexcept
    : stamps_(), gallery_count_(0), epoch_(0), initialized_(false)
{
}

bool CandidateCollector::initialize(std::size_t gallery_count,
                                    CandidateError* error)
{
    if (error != nullptr)
    {
        *error = CandidateError::NONE;
    }
    try
    {
        DynamicArray<std::size_t> replacement;
        if (!replacement.reserve(gallery_count))
        {
            return fail_candidate(error, CandidateError::RESOURCE_FAILURE);
        }
        for (std::size_t i = 0; i < gallery_count; ++i)
        {
            if (!replacement.push_back(0))
            {
                return fail_candidate(error, CandidateError::RESOURCE_FAILURE);
            }
        }
        stamps_ = std::move(replacement);
        gallery_count_ = gallery_count;
        epoch_ = 0;
        initialized_ = true;
        return true;
    }
    catch (...)
    {
        return fail_candidate(error, CandidateError::RESOURCE_FAILURE);
    }
}

bool CandidateCollector::collect(const LshIndex& index, const double* query,
                                 std::size_t dimension,
                                 DynamicArray<std::size_t>& output,
                                 CandidateStats& stats, CandidateError* error)
{
    if (error != nullptr)
    {
        *error = CandidateError::NONE;
    }
    if (!initialized_ || !index.ready())
    {
        return fail_candidate(error, CandidateError::NOT_READY);
    }
    if (gallery_count_ != index.gallery_count())
    {
        return fail_candidate(error, CandidateError::INVALID_CONFIGURATION);
    }

    // Zero is reserved for an unseen slot. A failed query leaves its epoch
    // abandoned so the next query cannot inherit its partial marks.
    if (epoch_ == std::numeric_limits<std::size_t>::max())
    {
        for (std::size_t i = 0; i < stamps_.size(); ++i)
        {
            *stamps_.get(i) = 0;
        }
        epoch_ = 1;
    }
    else
    {
        ++epoch_;
    }

    try
    {
        DynamicArray<std::size_t> replacement;
        std::size_t visited = 0;
        for (std::size_t table = 0; table < index.l(); ++table)
        {
            const DynamicArray<std::size_t>* bucket = nullptr;
            LshIndexError index_error = LshIndexError::NONE;
            if (!index.lookup_bucket(table, query, dimension,
                                     &bucket, &index_error))
            {
                return fail_candidate(error, map_index_error(index_error));
            }
            if (bucket == nullptr)
            {
                continue;
            }
            for (std::size_t i = 0; i < bucket->size(); ++i)
            {
                if (visited == std::numeric_limits<std::size_t>::max())
                {
                    return fail_candidate(error, CandidateError::COUNTER_OVERFLOW);
                }
                ++visited;
                const std::size_t record_index = *bucket->get(i);
                if (record_index >= gallery_count_)
                {
                    return fail_candidate(error, CandidateError::INVALID_BUCKET_INDEX);
                }
                if (*stamps_.get(record_index) != epoch_)
                {
                    if (!replacement.push_back(record_index))
                    {
                        return fail_candidate(error, CandidateError::RESOURCE_FAILURE);
                    }
                    *stamps_.get(record_index) = epoch_;
                }
            }
        }
        const std::size_t unique = replacement.size();
        output = std::move(replacement);
        stats.bucket_entries_visited = visited;
        stats.unique_candidates = unique;
        return true;
    }
    catch (...)
    {
        return fail_candidate(error, CandidateError::RESOURCE_FAILURE);
    }
}

std::size_t CandidateCollector::gallery_count() const noexcept
{
    return gallery_count_;
}

std::size_t CandidateCollector::stamp_capacity() const noexcept
{
    return stamps_.capacity();
}

#ifdef SFR_CAND_TEST_ACCESS
void CandidateCollector::test_set_epoch(std::size_t epoch) noexcept
{
    epoch_ = epoch;
}

std::size_t CandidateCollector::test_epoch() const noexcept
{
    return epoch_;
}
#endif
