#include "search.hpp"

#include <chrono>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <utility>

#include "cosine.hpp"

static bool fail_search(SearchError* error, SearchError reason)
{
    if (error != nullptr)
    {
        *error = reason;
    }
    return false;
}

static SearchError map_candidate_error(CandidateError error)
{
    if (error == CandidateError::NOT_READY)
    {
        return SearchError::NOT_READY;
    }
    if (error == CandidateError::INVALID_QUERY)
    {
        return SearchError::INVALID_QUERY;
    }
    if (error == CandidateError::INVALID_BUCKET_INDEX)
    {
        return SearchError::INVALID_BUCKET_INDEX;
    }
    if (error == CandidateError::NUMERIC_FAILURE)
    {
        return SearchError::NUMERIC_FAILURE;
    }
    if (error == CandidateError::RESOURCE_FAILURE)
    {
        return SearchError::RESOURCE_FAILURE;
    }
    if (error == CandidateError::COUNTER_OVERFLOW)
    {
        return SearchError::COUNTER_OVERFLOW;
    }
    return SearchError::INVALID_CONFIGURATION;
}

static bool elapsed_nanoseconds(
    const std::chrono::steady_clock::time_point& start,
    const std::chrono::steady_clock::time_point& stop,
    std::uint64_t* output)
{
    const std::chrono::nanoseconds elapsed =
        std::chrono::duration_cast<std::chrono::nanoseconds>(stop - start);
    if (output == nullptr || elapsed.count() < 0)
    {
        return false;
    }
    *output = static_cast<std::uint64_t>(elapsed.count());
    return true;
}

static bool add_scratch_bytes(std::size_t capacity, std::size_t width,
                              std::size_t* total) noexcept
{
    const std::size_t maximum = std::numeric_limits<std::size_t>::max();
    if (total == nullptr || width == 0 ||
        capacity > (maximum - *total) / width)
    {
        return false;
    }
    *total += capacity * width;
    return true;
}

bool search_lsh(const DynamicArray<GalleryRecord>& gallery,
                const LshIndex& index, CandidateCollector& collector,
                const double* query, std::size_t dimension, std::size_t r,
                SearchResult& output, SearchError* error)
{
    if (error != nullptr)
    {
        *error = SearchError::NONE;
    }
    if (!index.ready())
    {
        return fail_search(error, SearchError::NOT_READY);
    }
    if (gallery.size() != index.gallery_count() ||
        collector.gallery_count() != gallery.size())
    {
        return fail_search(error, SearchError::INVALID_CONFIGURATION);
    }

    const std::chrono::steady_clock::time_point start =
        std::chrono::steady_clock::now();
    try
    {
        DynamicArray<std::size_t> candidates;
        CandidateStats candidate_stats = {0, 0};
        CandidateError candidate_error = CandidateError::NONE;
        if (!collector.collect(index, query, dimension, candidates,
                               candidate_stats, &candidate_error))
        {
            return fail_search(error, map_candidate_error(candidate_error));
        }

        DynamicArray<ScoreEntry> scored;
        for (std::size_t i = 0; i < candidates.size(); ++i)
        {
            const std::size_t record_index = *candidates.get(i);
            if (record_index >= gallery.size())
            {
                return fail_search(error, SearchError::INVALID_BUCKET_INDEX);
            }
            const GalleryRecord& record = *gallery.get(record_index);
            if (!valid_gallery_record(record))
            {
                return fail_search(error, SearchError::INVALID_GALLERY);
            }
            double score = 0.0;
            CosineError cosine_error = CosineError::NONE;
            if (!cosine_similarity(query, record.embedding, dimension,
                                   &score, &cosine_error))
            {
                return fail_search(error,
                    cosine_error == CosineError::INVALID_VECTOR
                        ? SearchError::INVALID_GALLERY
                        : SearchError::NUMERIC_FAILURE);
            }
            const ScoreEntry entry = {score, record_index};
            if (!scored.push_back(entry))
            {
                return fail_search(error, SearchError::RESOURCE_FAILURE);
            }
        }

        MaxHeap heap;
        if (!heap.build(scored))
        {
            return fail_search(error, SearchError::RESOURCE_FAILURE);
        }
        SearchResult replacement;
        const std::size_t limit = r < candidates.size() ? r : candidates.size();
        for (std::size_t i = 0; i < limit; ++i)
        {
            ScoreEntry entry = {0.0, 0};
            if (!heap.pop(&entry) || !replacement.ranked.push_back(entry))
            {
                return fail_search(error, SearchError::RESOURCE_FAILURE);
            }
        }
        const std::chrono::steady_clock::time_point stop =
            std::chrono::steady_clock::now();
        if (!elapsed_nanoseconds(start, stop, &replacement.algorithm_ns))
        {
            return fail_search(error, SearchError::NUMERIC_FAILURE);
        }
        if (!add_scratch_bytes(collector.stamp_capacity(), sizeof(std::size_t),
                               &replacement.scratch_capacity_bytes) ||
            !add_scratch_bytes(candidates.capacity(), sizeof(std::size_t),
                               &replacement.scratch_capacity_bytes) ||
            !add_scratch_bytes(scored.capacity(), sizeof(ScoreEntry),
                               &replacement.scratch_capacity_bytes) ||
            !add_scratch_bytes(heap.entry_capacity(), sizeof(ScoreEntry),
                               &replacement.scratch_capacity_bytes))
        {
            return fail_search(error, SearchError::COUNTER_OVERFLOW);
        }
        replacement.bucket_entries_visited =
            candidate_stats.bucket_entries_visited;
        replacement.candidate_count = candidates.size();
        replacement.comparison_count = candidates.size();
        replacement.k = index.k();
        replacement.l = index.l();
        replacement.seed = index.seed();
        output = std::move(replacement);
        return true;
    }
    catch (...)
    {
        return fail_search(error, SearchError::RESOURCE_FAILURE);
    }
}

bool search_exact(const DynamicArray<GalleryRecord>& gallery,
                  const double* query, std::size_t dimension, std::size_t r,
                  SearchResult& output, SearchError* error)
{
    if (error != nullptr)
    {
        *error = SearchError::NONE;
    }
    double query_norm = 0.0;
    CosineError cosine_error = CosineError::NONE;
    if (!validate_cosine_vector(query, dimension, &query_norm, &cosine_error))
    {
        return fail_search(error,
            cosine_error == CosineError::INVALID_VECTOR
                ? SearchError::INVALID_QUERY
                : SearchError::NUMERIC_FAILURE);
    }

    const std::chrono::steady_clock::time_point start =
        std::chrono::steady_clock::now();
    try
    {
        DynamicArray<ScoreEntry> scored;
        for (std::size_t i = 0; i < gallery.size(); ++i)
        {
            const GalleryRecord& record = *gallery.get(i);
            if (!valid_gallery_record(record))
            {
                return fail_search(error, SearchError::INVALID_GALLERY);
            }
            double score = 0.0;
            cosine_error = CosineError::NONE;
            if (!cosine_similarity(query, record.embedding, dimension,
                                   &score, &cosine_error))
            {
                return fail_search(error,
                    cosine_error == CosineError::INVALID_VECTOR
                        ? SearchError::INVALID_GALLERY
                        : SearchError::NUMERIC_FAILURE);
            }
            const ScoreEntry entry = {score, i};
            if (!scored.push_back(entry))
            {
                return fail_search(error, SearchError::RESOURCE_FAILURE);
            }
        }

        MaxHeap heap;
        if (!heap.build(scored))
        {
            return fail_search(error, SearchError::RESOURCE_FAILURE);
        }
        SearchResult replacement;
        const std::size_t limit = r < gallery.size() ? r : gallery.size();
        for (std::size_t i = 0; i < limit; ++i)
        {
            ScoreEntry entry = {0.0, 0};
            if (!heap.pop(&entry) || !replacement.ranked.push_back(entry))
            {
                return fail_search(error, SearchError::RESOURCE_FAILURE);
            }
        }
        const std::chrono::steady_clock::time_point stop =
            std::chrono::steady_clock::now();
        if (!elapsed_nanoseconds(start, stop, &replacement.algorithm_ns))
        {
            return fail_search(error, SearchError::NUMERIC_FAILURE);
        }
        if (!add_scratch_bytes(scored.capacity(), sizeof(ScoreEntry),
                               &replacement.scratch_capacity_bytes) ||
            !add_scratch_bytes(heap.entry_capacity(), sizeof(ScoreEntry),
                               &replacement.scratch_capacity_bytes))
        {
            return fail_search(error, SearchError::COUNTER_OVERFLOW);
        }
        replacement.bucket_entries_visited = 0;
        replacement.candidate_count = gallery.size();
        replacement.comparison_count = gallery.size();
        replacement.k = 0;
        replacement.l = 0;
        replacement.seed = 0;
        output = std::move(replacement);
        return true;
    }
    catch (...)
    {
        return fail_search(error, SearchError::RESOURCE_FAILURE);
    }
}
