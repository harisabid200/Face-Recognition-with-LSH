#ifndef SFR_PREDICTED_COMPONENTS_HPP
#define SFR_PREDICTED_COMPONENTS_HPP

#include <cstddef>
#include <cstdint>
#include <string>

#include "co_bucket_pairs.hpp"
#include "../templates/union_find.hpp"

enum class GroupBuildError
{
    NONE,
    NOT_READY,
    INVALID_CONFIGURATION,
    INVALID_MANIFEST,
    INVALID_TAU,
    INVALID_GALLERY,
    INVALID_BUCKET_INDEX,
    NUMERIC_FAILURE,
    RESOURCE_FAILURE,
    COUNTER_OVERFLOW,
    CORRUPT_PAIR_SOURCE
};

class PredictedComponents
{
public:
    PredictedComponents() noexcept;
    PredictedComponents(const PredictedComponents&) = delete;
    PredictedComponents& operator=(const PredictedComponents&) = delete;

    bool build(const DynamicArray<GalleryRecord>& gallery,
               const LshIndex& index, const std::string& manifest_key,
               double tau, GroupBuildError* error);
    void clear_for_missing_tau() noexcept;

    bool ready() const noexcept;
    bool unverified() const noexcept;
    bool matches_key(const std::string& manifest_key,
                     const LshIndex& index, double tau) const noexcept;
    bool same_component(std::size_t a, std::size_t b, bool* same) noexcept;
    bool component_root(std::size_t index, std::size_t* root) noexcept;

    std::size_t gallery_count() const noexcept;
    std::size_t k() const noexcept;
    std::size_t l() const noexcept;
    std::uint64_t seed() const noexcept;
    double tau() const noexcept;
    std::size_t unique_pairs() const noexcept;
    std::size_t scored_pairs() const noexcept;
    std::size_t accepted_edges() const noexcept;
    std::size_t effective_unions() const noexcept;
    std::size_t redundant_edges() const noexcept;
    std::size_t nonsingleton_merges() const noexcept;
    std::size_t component_count() const noexcept;
    std::size_t singleton_count() const noexcept;
    std::size_t largest_size() const noexcept;
    const DynamicArray<std::size_t>* size_histogram() const noexcept;

#ifdef SFR_GROUP_TEST_ACCESS
    void test_corrupt_sets() noexcept
    {
        sets_.clear();
    }
#endif

private:
    UnionFind sets_;
    DynamicArray<std::size_t> histogram_;
    std::string manifest_key_;
    std::size_t gallery_count_;
    std::size_t k_;
    std::size_t l_;
    std::uint64_t seed_;
    double tau_;
    std::size_t unique_pairs_;
    std::size_t scored_pairs_;
    std::size_t accepted_edges_;
    std::size_t effective_unions_;
    std::size_t redundant_edges_;
    std::size_t nonsingleton_merges_;
    std::size_t singleton_count_;
    std::size_t largest_size_;
    bool ready_;
};

#endif
