#ifndef SFR_LSH_INDEX_HPP
#define SFR_LSH_INDEX_HPP

#include <cstddef>
#include <cstdint>

#include "gallery_record.hpp"
#include "lsh_signature.hpp"
#include "../templates/dynamic_array.hpp"
#include "../templates/hash_table.hpp"

enum class LshIndexError
{
    NONE,
    NOT_READY,
    INVALID_CONFIGURATION,
    INVALID_GALLERY,
    INVALID_QUERY,
    INVALID_NORMAL,
    NUMERIC_FAILURE,
    RESOURCE_FAILURE
};

struct LshIndexStorage
{
    std::size_t hyperplane_bytes;
    std::size_t table_object_bytes;
    std::size_t slot_bytes;
    std::size_t node_bytes;
    std::size_t key_bytes;
    std::size_t bucket_bytes;
    std::size_t total_bytes;
};

// The caller keeps the accepted gallery unchanged and in the same order.
class LshIndex
{
public:
    LshIndex() noexcept;
    ~LshIndex() noexcept;

    LshIndex(const LshIndex&) = delete;
    LshIndex& operator=(const LshIndex&) = delete;
    LshIndex(LshIndex&& other) noexcept;
    LshIndex& operator=(LshIndex&& other) noexcept;

    bool build(const DynamicArray<GalleryRecord>& gallery,
               std::size_t k, std::size_t l, std::uint64_t seed,
               LshIndexError* error);

    // A successful miss returns a null bucket. A nonnull bucket is borrowed
    // and remains valid only until the index is rebuilt or destroyed.
    bool lookup_bucket(std::size_t table, const double* query,
                       std::size_t dimension,
                       const DynamicArray<std::size_t>** bucket,
                       LshIndexError* error) const;

    bool ready() const noexcept;
    std::size_t k() const noexcept;
    std::size_t l() const noexcept;
    std::uint64_t seed() const noexcept;
    std::size_t gallery_count() const noexcept;
    std::uint64_t build_nanoseconds() const noexcept;
    bool accounted_storage(LshIndexStorage* output) const noexcept;

#ifdef SFR_LSH_TEST_ACCESS
    bool test_build_with_normals(const DynamicArray<GalleryRecord>& gallery,
                                 std::size_t k, std::size_t l,
                                 std::uint64_t seed,
                                 const DynamicArray<Hyperplane>& normals,
                                 LshIndexError* error);
    bool test_insert_bucket_index(std::size_t table, const double* query,
                                  std::size_t dimension,
                                  std::size_t record_index);
#endif

private:
    DynamicArray<Hyperplane> normals_;
    HashTable* tables_;
    std::size_t k_;
    std::size_t l_;
    std::uint64_t seed_;
    std::size_t gallery_count_;
    std::uint64_t build_nanoseconds_;
    bool ready_;

    bool build_internal(const DynamicArray<GalleryRecord>& gallery,
                        std::size_t k, std::size_t l, std::uint64_t seed,
                        const DynamicArray<Hyperplane>* supplied_normals,
                        LshIndexError* error);
    void release() noexcept;
};

#endif
