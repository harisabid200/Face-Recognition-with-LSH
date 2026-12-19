#include "co_bucket_pairs.hpp"

#include <cstddef>
#include <cstdint>
#include <limits>
#include <utility>

static bool fail_pairs(PairError* error, PairError reason)
{
    if (error != nullptr)
    {
        *error = reason;
    }
    return false;
}

static PairError map_pair_lookup(LshIndexError error)
{
    if (error == LshIndexError::NOT_READY)
    {
        return PairError::NOT_READY;
    }
    if (error == LshIndexError::INVALID_QUERY)
    {
        return PairError::INVALID_GALLERY;
    }
    if (error == LshIndexError::NUMERIC_FAILURE)
    {
        return PairError::NUMERIC_FAILURE;
    }
    if (error == LshIndexError::RESOURCE_FAILURE)
    {
        return PairError::RESOURCE_FAILURE;
    }
    return PairError::INVALID_CONFIGURATION;
}

CoBucketPairs::CoBucketPairs() noexcept
    : row_starts_(), bits_(), gallery_count_(0), raw_occurrences_(0),
      unique_count_(0), cursor_i_(0), cursor_j_(1), ready_(false)
{
}

bool CoBucketPairs::build(const LshIndex& index,
                          const DynamicArray<GalleryRecord>& gallery,
                          PairError* error)
{
    if (error != nullptr)
    {
        *error = PairError::NONE;
    }
    if (!index.ready())
    {
        return fail_pairs(error, PairError::NOT_READY);
    }
    const std::size_t n = gallery.size();
    if (n != index.gallery_count())
    {
        return fail_pairs(error, PairError::INVALID_CONFIGURATION);
    }
    if (n == std::numeric_limits<std::size_t>::max())
    {
        return fail_pairs(error, PairError::COUNTER_OVERFLOW);
    }

    try
    {
        CoBucketPairs replacement;
        std::size_t total_pairs = 0;
        for (std::size_t i = 0; i < n; ++i)
        {
            if (!replacement.row_starts_.push_back(total_pairs))
            {
                return fail_pairs(error, PairError::RESOURCE_FAILURE);
            }
            const std::size_t row_length = n - i - 1;
            if (row_length >
                std::numeric_limits<std::size_t>::max() - total_pairs)
            {
                return fail_pairs(error, PairError::COUNTER_OVERFLOW);
            }
            total_pairs += row_length;
        }
        if (!replacement.row_starts_.push_back(total_pairs))
        {
            return fail_pairs(error, PairError::RESOURCE_FAILURE);
        }
        const std::size_t byte_count =
            total_pairs / 8 + (total_pairs % 8 != 0);
        if (!replacement.bits_.reserve(byte_count))
        {
            return fail_pairs(error, PairError::RESOURCE_FAILURE);
        }
        for (std::size_t i = 0; i < byte_count; ++i)
        {
            if (!replacement.bits_.push_back(0))
            {
                return fail_pairs(error, PairError::RESOURCE_FAILURE);
            }
        }

        for (std::size_t table = 0; table < index.l(); ++table)
        {
            for (std::size_t i = 0; i < n; ++i)
            {
                const DynamicArray<std::size_t>* bucket = nullptr;
                LshIndexError lookup_error = LshIndexError::NONE;
                if (!index.lookup_bucket(table, gallery.get(i)->embedding,
                                         FACE_EMBEDDING_DIMENSION,
                                         &bucket, &lookup_error))
                {
                    return fail_pairs(error, map_pair_lookup(lookup_error));
                }
                if (bucket == nullptr)
                {
                    continue;
                }
                for (std::size_t position = 0; position < bucket->size();
                     ++position)
                {
                    const std::size_t j = *bucket->get(position);
                    if (j >= n)
                    {
                        return fail_pairs(error, PairError::INVALID_BUCKET_INDEX);
                    }
                    if (j <= i)
                    {
                        continue;
                    }
                    if (replacement.raw_occurrences_ ==
                        std::numeric_limits<std::size_t>::max())
                    {
                        return fail_pairs(error, PairError::COUNTER_OVERFLOW);
                    }
                    ++replacement.raw_occurrences_;
                    const std::size_t bit_index =
                        *replacement.row_starts_.get(i) + (j - i - 1);
                    const std::uint8_t mask =
                        static_cast<std::uint8_t>(1u << (bit_index % 8));
                    std::uint8_t* byte = replacement.bits_.get(bit_index / 8);
                    if ((*byte & mask) == 0)
                    {
                        *byte = static_cast<std::uint8_t>(*byte | mask);
                        if (replacement.unique_count_ ==
                            std::numeric_limits<std::size_t>::max())
                        {
                            return fail_pairs(error, PairError::COUNTER_OVERFLOW);
                        }
                        ++replacement.unique_count_;
                    }
                }
            }
        }
        replacement.gallery_count_ = n;
        replacement.ready_ = true;
        row_starts_ = std::move(replacement.row_starts_);
        bits_ = std::move(replacement.bits_);
        gallery_count_ = replacement.gallery_count_;
        raw_occurrences_ = replacement.raw_occurrences_;
        unique_count_ = replacement.unique_count_;
        ready_ = true;
        rewind();
        return true;
    }
    catch (...)
    {
        return fail_pairs(error, PairError::RESOURCE_FAILURE);
    }
}

void CoBucketPairs::rewind() noexcept
{
    cursor_i_ = 0;
    cursor_j_ = 1;
}

bool CoBucketPairs::next(GalleryPair* output) noexcept
{
    if (!ready_ || output == nullptr)
    {
        return false;
    }
    while (cursor_i_ < gallery_count_ &&
           cursor_i_ + 1 < gallery_count_)
    {
        if (cursor_j_ >= gallery_count_)
        {
            ++cursor_i_;
            cursor_j_ = cursor_i_ + 1;
            continue;
        }
        const std::size_t i = cursor_i_;
        const std::size_t j = cursor_j_;
        ++cursor_j_;
        const std::size_t bit_index =
            *row_starts_.get(i) + (j - i - 1);
        const std::uint8_t mask =
            static_cast<std::uint8_t>(1u << (bit_index % 8));
        if ((*bits_.get(bit_index / 8) & mask) != 0)
        {
            output->first = i;
            output->second = j;
            return true;
        }
    }
    return false;
}

bool CoBucketPairs::ready() const noexcept { return ready_; }
std::size_t CoBucketPairs::gallery_count() const noexcept
{
    return gallery_count_;
}
std::size_t CoBucketPairs::raw_occurrences() const noexcept
{
    return raw_occurrences_;
}
std::size_t CoBucketPairs::unique_count() const noexcept
{
    return unique_count_;
}
std::size_t CoBucketPairs::bitmap_bytes() const noexcept
{
    return bits_.size();
}
