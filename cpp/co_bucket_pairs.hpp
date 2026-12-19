#ifndef SFR_CO_BUCKET_PAIRS_HPP
#define SFR_CO_BUCKET_PAIRS_HPP

#include <cstddef>
#include <cstdint>

#include "lsh_index.hpp"

struct GalleryPair
{
    std::size_t first;
    std::size_t second;
};

enum class PairError
{
    NONE,
    NOT_READY,
    INVALID_CONFIGURATION,
    INVALID_GALLERY,
    INVALID_BUCKET_INDEX,
    NUMERIC_FAILURE,
    RESOURCE_FAILURE,
    COUNTER_OVERFLOW
};

// One bit per possible unordered gallery pair. Pair indices follow frozen
// gallery order; the caller keeps the gallery and index unchanged after build.
class CoBucketPairs
{
public:
    CoBucketPairs() noexcept;
    CoBucketPairs(const CoBucketPairs&) = delete;
    CoBucketPairs& operator=(const CoBucketPairs&) = delete;

    bool build(const LshIndex& index,
               const DynamicArray<GalleryRecord>& gallery,
               PairError* error);
    void rewind() noexcept;
    bool next(GalleryPair* output) noexcept;

    bool ready() const noexcept;
    std::size_t gallery_count() const noexcept;
    std::size_t raw_occurrences() const noexcept;
    std::size_t unique_count() const noexcept;
    std::size_t bitmap_bytes() const noexcept;

private:
    DynamicArray<std::size_t> row_starts_;
    DynamicArray<std::uint8_t> bits_;
    std::size_t gallery_count_;
    std::size_t raw_occurrences_;
    std::size_t unique_count_;
    std::size_t cursor_i_;
    std::size_t cursor_j_;
    bool ready_;
};

#endif
