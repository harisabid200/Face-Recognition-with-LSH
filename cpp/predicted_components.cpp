#include "predicted_components.hpp"

#include <cmath>
#include <cstddef>
#include <limits>
#include <utility>

#include "cosine.hpp"

static bool fail_groups(GroupBuildError* error, GroupBuildError reason)
{
    if (error != nullptr)
    {
        *error = reason;
    }
    return false;
}

static GroupBuildError map_pair_error(PairError error)
{
    if (error == PairError::NOT_READY)
    {
        return GroupBuildError::NOT_READY;
    }
    if (error == PairError::INVALID_GALLERY)
    {
        return GroupBuildError::INVALID_GALLERY;
    }
    if (error == PairError::INVALID_BUCKET_INDEX)
    {
        return GroupBuildError::INVALID_BUCKET_INDEX;
    }
    if (error == PairError::NUMERIC_FAILURE)
    {
        return GroupBuildError::NUMERIC_FAILURE;
    }
    if (error == PairError::RESOURCE_FAILURE)
    {
        return GroupBuildError::RESOURCE_FAILURE;
    }
    if (error == PairError::COUNTER_OVERFLOW)
    {
        return GroupBuildError::COUNTER_OVERFLOW;
    }
    return GroupBuildError::INVALID_CONFIGURATION;
}

PredictedComponents::PredictedComponents() noexcept
    : sets_(), histogram_(), manifest_key_(), gallery_count_(0),
      k_(0), l_(0), seed_(0), tau_(0.0), unique_pairs_(0),
      scored_pairs_(0), accepted_edges_(0), effective_unions_(0),
      redundant_edges_(0), nonsingleton_merges_(0), singleton_count_(0),
      largest_size_(0), ready_(false)
{
}

bool PredictedComponents::build(const DynamicArray<GalleryRecord>& gallery,
                                const LshIndex& index,
                                const std::string& manifest_key,
                                double tau, GroupBuildError* error)
{
    if (error != nullptr)
    {
        *error = GroupBuildError::NONE;
    }
    if (manifest_key.empty())
    {
        return fail_groups(error, GroupBuildError::INVALID_MANIFEST);
    }
    if (!std::isfinite(tau) || tau < -1.0 || tau > 1.0)
    {
        return fail_groups(error, GroupBuildError::INVALID_TAU);
    }
    if (!index.ready())
    {
        return fail_groups(error, GroupBuildError::NOT_READY);
    }
    if (gallery.size() != index.gallery_count())
    {
        return fail_groups(error, GroupBuildError::INVALID_CONFIGURATION);
    }
    const std::size_t n = gallery.size();
    if (n == std::numeric_limits<std::size_t>::max())
    {
        return fail_groups(error, GroupBuildError::COUNTER_OVERFLOW);
    }

    try
    {
        CoBucketPairs pairs;
        PairError pair_error = PairError::NONE;
        if (!pairs.build(index, gallery, &pair_error))
        {
            return fail_groups(error, map_pair_error(pair_error));
        }
        PredictedComponents replacement;
        if (!replacement.sets_.reset(n))
        {
            return fail_groups(error, GroupBuildError::RESOURCE_FAILURE);
        }
        replacement.manifest_key_ = manifest_key;
        replacement.gallery_count_ = n;
        replacement.k_ = index.k();
        replacement.l_ = index.l();
        replacement.seed_ = index.seed();
        replacement.tau_ = tau;
        replacement.unique_pairs_ = pairs.unique_count();

        GalleryPair pair = {0, 0};
        while (pairs.next(&pair))
        {
            if (pair.first >= n || pair.second >= n ||
                pair.first >= pair.second)
            {
                return fail_groups(error, GroupBuildError::CORRUPT_PAIR_SOURCE);
            }
            double score = 0.0;
            CosineError cosine_error = CosineError::NONE;
            if (!cosine_similarity(gallery.get(pair.first)->embedding,
                                   gallery.get(pair.second)->embedding,
                                   FACE_EMBEDDING_DIMENSION,
                                   &score, &cosine_error))
            {
                return fail_groups(error,
                    cosine_error == CosineError::INVALID_VECTOR
                        ? GroupBuildError::INVALID_GALLERY
                        : GroupBuildError::NUMERIC_FAILURE);
            }
            if (replacement.scored_pairs_ ==
                std::numeric_limits<std::size_t>::max())
            {
                return fail_groups(error, GroupBuildError::COUNTER_OVERFLOW);
            }
            ++replacement.scored_pairs_;
            if (score < tau)
            {
                continue;
            }
            if (replacement.accepted_edges_ ==
                std::numeric_limits<std::size_t>::max())
            {
                return fail_groups(error, GroupBuildError::COUNTER_OVERFLOW);
            }
            ++replacement.accepted_edges_;
            std::size_t root_a = 0, root_b = 0;
            if (!replacement.sets_.find(pair.first, &root_a) ||
                !replacement.sets_.find(pair.second, &root_b))
            {
                return fail_groups(error, GroupBuildError::CORRUPT_PAIR_SOURCE);
            }
            if (root_a == root_b)
            {
                ++replacement.redundant_edges_;
                continue;
            }
            std::size_t size_a = 0, size_b = 0;
            if (!replacement.sets_.component_size(root_a, &size_a) ||
                !replacement.sets_.component_size(root_b, &size_b) ||
                !replacement.sets_.unite(root_a, root_b))
            {
                return fail_groups(error, GroupBuildError::CORRUPT_PAIR_SOURCE);
            }
            ++replacement.effective_unions_;
            if (size_a > 1 || size_b > 1)
            {
                ++replacement.nonsingleton_merges_;
            }
        }
        if (replacement.scored_pairs_ != replacement.unique_pairs_)
        {
            return fail_groups(error, GroupBuildError::CORRUPT_PAIR_SOURCE);
        }

        if (!replacement.histogram_.reserve(n + 1))
        {
            return fail_groups(error, GroupBuildError::RESOURCE_FAILURE);
        }
        for (std::size_t i = 0; i <= n; ++i)
        {
            if (!replacement.histogram_.push_back(0))
            {
                return fail_groups(error, GroupBuildError::RESOURCE_FAILURE);
            }
        }
        for (std::size_t i = 0; i < n; ++i)
        {
            std::size_t root = 0;
            if (!replacement.sets_.find(i, &root))
            {
                return fail_groups(error, GroupBuildError::CORRUPT_PAIR_SOURCE);
            }
            if (root != i)
            {
                continue;
            }
            std::size_t size = 0;
            if (!replacement.sets_.component_size(i, &size) ||
                size == 0 || size > n)
            {
                return fail_groups(error, GroupBuildError::CORRUPT_PAIR_SOURCE);
            }
            ++*replacement.histogram_.get(size);
            if (size == 1)
            {
                ++replacement.singleton_count_;
            }
            if (size > replacement.largest_size_)
            {
                replacement.largest_size_ = size;
            }
        }

        sets_ = std::move(replacement.sets_);
        histogram_ = std::move(replacement.histogram_);
        manifest_key_.swap(replacement.manifest_key_);
        gallery_count_ = replacement.gallery_count_;
        k_ = replacement.k_;
        l_ = replacement.l_;
        seed_ = replacement.seed_;
        tau_ = replacement.tau_;
        unique_pairs_ = replacement.unique_pairs_;
        scored_pairs_ = replacement.scored_pairs_;
        accepted_edges_ = replacement.accepted_edges_;
        effective_unions_ = replacement.effective_unions_;
        redundant_edges_ = replacement.redundant_edges_;
        nonsingleton_merges_ = replacement.nonsingleton_merges_;
        singleton_count_ = replacement.singleton_count_;
        largest_size_ = replacement.largest_size_;
        ready_ = true;
        return true;
    }
    catch (...)
    {
        return fail_groups(error, GroupBuildError::RESOURCE_FAILURE);
    }
}

void PredictedComponents::clear_for_missing_tau() noexcept
{
    sets_.clear();
    histogram_.clear();
    manifest_key_.clear();
    gallery_count_ = 0;
    k_ = 0;
    l_ = 0;
    seed_ = 0;
    tau_ = 0.0;
    unique_pairs_ = 0;
    scored_pairs_ = 0;
    accepted_edges_ = 0;
    effective_unions_ = 0;
    redundant_edges_ = 0;
    nonsingleton_merges_ = 0;
    singleton_count_ = 0;
    largest_size_ = 0;
    ready_ = false;
}

bool PredictedComponents::ready() const noexcept
{
    return ready_;
}

bool PredictedComponents::unverified() const noexcept
{
    return ready_;
}
bool PredictedComponents::matches_key(const std::string& manifest_key,
                                      const LshIndex& index,
                                      double tau) const noexcept
{
    return ready_ && index.ready() && manifest_key == manifest_key_ &&
           gallery_count_ == index.gallery_count() &&
           k_ == index.k() && l_ == index.l() &&
           seed_ == index.seed() && tau_ == tau;
}
bool PredictedComponents::same_component(std::size_t a, std::size_t b,
                                         bool* same) noexcept
{
    if (!ready_ || same == nullptr || a >= gallery_count_ ||
        b >= gallery_count_)
    {
        return false;
    }
    std::size_t root_a = 0, root_b = 0;
    if (!sets_.find(a, &root_a) || !sets_.find(b, &root_b))
    {
        return false;
    }
    *same = root_a == root_b;
    return true;
}
bool PredictedComponents::component_root(std::size_t index,
                                         std::size_t* root) noexcept
{
    return ready_ && sets_.find(index, root);
}
std::size_t PredictedComponents::gallery_count() const noexcept
{
    return gallery_count_;
}
std::size_t PredictedComponents::k() const noexcept
{
    return k_;
}

std::size_t PredictedComponents::l() const noexcept
{
    return l_;
}

std::uint64_t PredictedComponents::seed() const noexcept
{
    return seed_;
}

double PredictedComponents::tau() const noexcept
{
    return tau_;
}
std::size_t PredictedComponents::unique_pairs() const noexcept
{
    return unique_pairs_;
}
std::size_t PredictedComponents::scored_pairs() const noexcept
{
    return scored_pairs_;
}
std::size_t PredictedComponents::accepted_edges() const noexcept
{
    return accepted_edges_;
}
std::size_t PredictedComponents::effective_unions() const noexcept
{
    return effective_unions_;
}
std::size_t PredictedComponents::redundant_edges() const noexcept
{
    return redundant_edges_;
}
std::size_t PredictedComponents::nonsingleton_merges() const noexcept
{
    return nonsingleton_merges_;
}
std::size_t PredictedComponents::component_count() const noexcept
{
    return ready_ ? sets_.component_count() : 0;
}
std::size_t PredictedComponents::singleton_count() const noexcept
{
    return singleton_count_;
}
std::size_t PredictedComponents::largest_size() const noexcept
{
    return largest_size_;
}
const DynamicArray<std::size_t>*
PredictedComponents::size_histogram() const noexcept
{
    return ready_ ? &histogram_ : nullptr;
}
