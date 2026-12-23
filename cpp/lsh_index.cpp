#include "lsh_index.hpp"
#include "cosine.hpp"

#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <utility>

static bool fail_index(LshIndexError* error, LshIndexError reason)
{
    if (error != nullptr)
    {
        *error = reason;
    }
    return false;
}

static bool add_storage_bytes(std::size_t count, std::size_t width,
                              std::size_t* accumulator) noexcept
{
    const std::size_t maximum = std::numeric_limits<std::size_t>::max();
    if (accumulator == nullptr || width == 0 ||
        count > (maximum - *accumulator) / width)
    {
        return false;
    }
    *accumulator += count * width;
    return true;
}

static bool valid_normal(const Hyperplane& plane)
{
    bool nonzero = false;
    for (std::size_t i = 0; i < FACE_EMBEDDING_DIMENSION; ++i)
    {
        if (!std::isfinite(plane.component[i]))
        {
            return false;
        }
        if (plane.component[i] != 0.0)
        {
            nonzero = true;
        }
    }
    return nonzero;
}

static LshIndexError signature_error(LshSignatureError error, bool gallery_input)
{
    if (error == LshSignatureError::INVALID_VECTOR)
    {
        return gallery_input ? LshIndexError::INVALID_GALLERY
                             : LshIndexError::INVALID_QUERY;
    }
    if (error == LshSignatureError::INVALID_NORMAL)
    {
        return LshIndexError::INVALID_NORMAL;
    }
    if (error == LshSignatureError::NUMERIC_FAILURE)
    {
        return LshIndexError::NUMERIC_FAILURE;
    }
    if (error == LshSignatureError::RESOURCE_FAILURE)
    {
        return LshIndexError::RESOURCE_FAILURE;
    }
    return LshIndexError::INVALID_CONFIGURATION;
}

LshIndex::LshIndex() noexcept
    : normals_(), tables_(nullptr), k_(0), l_(0), seed_(0),
      gallery_count_(0), build_nanoseconds_(0), ready_(false)
{
}

LshIndex::~LshIndex() noexcept
{
    release();
}

LshIndex::LshIndex(LshIndex&& other) noexcept
    : normals_(std::move(other.normals_)), tables_(other.tables_),
      k_(other.k_), l_(other.l_), seed_(other.seed_),
      gallery_count_(other.gallery_count_),
      build_nanoseconds_(other.build_nanoseconds_), ready_(other.ready_)
{
    other.tables_ = nullptr;
    other.k_ = 0;
    other.l_ = 0;
    other.seed_ = 0;
    other.gallery_count_ = 0;
    other.build_nanoseconds_ = 0;
    other.ready_ = false;
}

LshIndex& LshIndex::operator=(LshIndex&& other) noexcept
{
    if (this != &other)
    {
        release();
        normals_ = std::move(other.normals_);
        tables_ = other.tables_;
        k_ = other.k_;
        l_ = other.l_;
        seed_ = other.seed_;
        gallery_count_ = other.gallery_count_;
        build_nanoseconds_ = other.build_nanoseconds_;
        ready_ = other.ready_;
        other.tables_ = nullptr;
        other.k_ = 0;
        other.l_ = 0;
        other.seed_ = 0;
        other.gallery_count_ = 0;
        other.build_nanoseconds_ = 0;
        other.ready_ = false;
    }
    return *this;
}

void LshIndex::release() noexcept
{
    delete[] tables_;
    tables_ = nullptr;
    normals_.clear();
    k_ = 0;
    l_ = 0;
    seed_ = 0;
    gallery_count_ = 0;
    build_nanoseconds_ = 0;
    ready_ = false;
}

bool LshIndex::build(const DynamicArray<GalleryRecord>& gallery,
                     std::size_t k, std::size_t l, std::uint64_t seed,
                     LshIndexError* error)
{
    return build_internal(gallery, k, l, seed, nullptr, error);
}

#ifdef SFR_LSH_TEST_ACCESS
bool LshIndex::test_build_with_normals(
    const DynamicArray<GalleryRecord>& gallery, std::size_t k,
    std::size_t l, std::uint64_t seed,
    const DynamicArray<Hyperplane>& normals, LshIndexError* error)
{
    return build_internal(gallery, k, l, seed, &normals, error);
}

bool LshIndex::test_insert_bucket_index(std::size_t table,
                                        const double* query,
                                        std::size_t dimension,
                                        std::size_t record_index)
{
    double norm = 0.0;
    CosineError cosine_error = CosineError::NONE;
    if (!ready_ || table >= l_ ||
        !validate_cosine_vector(query, dimension, &norm, &cosine_error))
    {
        return false;
    }
    SignatureKey key;
    LshSignatureError problem = LshSignatureError::NONE;
    if (!compute_signature(normals_.get(table * k_), k_, query,
                           dimension, key, &problem))
    {
        return false;
    }
    return tables_[table].insert(key, record_index);
}
#endif

bool LshIndex::build_internal(const DynamicArray<GalleryRecord>& gallery,
                              std::size_t k, std::size_t l,
                              std::uint64_t seed,
                              const DynamicArray<Hyperplane>* supplied_normals,
                              LshIndexError* error)
{
    if (error != nullptr)
    {
        *error = LshIndexError::NONE;
    }
    const std::size_t maximum = std::numeric_limits<std::size_t>::max();
    if (k == 0 || l == 0 || k > maximum / l ||
        l > maximum / sizeof(HashTable))
    {
        return fail_index(error, LshIndexError::INVALID_CONFIGURATION);
    }
    for (std::size_t i = 0; i < gallery.size(); ++i)
    {
        const GalleryRecord& record = *gallery.get(i);
        if (!valid_gallery_record(record))
        {
            return fail_index(error, LshIndexError::INVALID_GALLERY);
        }
        double norm = 0.0;
        CosineError cosine_error = CosineError::NONE;
        if (!validate_cosine_vector(record.embedding,
                                    FACE_EMBEDDING_DIMENSION,
                                    &norm, &cosine_error))
        {
            return fail_index(error, cosine_error == CosineError::NUMERIC_FAILURE
                                        ? LshIndexError::NUMERIC_FAILURE
                                        : LshIndexError::INVALID_GALLERY);
        }
    }

    try
    {
        LshIndex replacement;
        const std::chrono::steady_clock::time_point start =
            std::chrono::steady_clock::now();
        if (supplied_normals != nullptr)
        {
            if (supplied_normals->size() != k * l)
            {
                return fail_index(error, LshIndexError::INVALID_CONFIGURATION);
            }
            replacement.normals_ = *supplied_normals;
        }
        else
        {
            LshSignatureError normal_error = LshSignatureError::NONE;
            if (!generate_hyperplanes(k, l, seed, replacement.normals_,
                                      &normal_error))
            {
                return fail_index(error, signature_error(normal_error, true));
            }
        }
        for (std::size_t i = 0; i < replacement.normals_.size(); ++i)
        {
            if (!valid_normal(*replacement.normals_.get(i)))
            {
                return fail_index(error, LshIndexError::INVALID_NORMAL);
            }
        }

        replacement.tables_ = new HashTable[l];
        replacement.k_ = k;
        replacement.l_ = l;
        replacement.seed_ = seed;
        replacement.gallery_count_ = gallery.size();
        for (std::size_t table = 0; table < l; ++table)
        {
            const Hyperplane* first_normal = replacement.normals_.get(table * k);
            for (std::size_t record = 0; record < gallery.size(); ++record)
            {
                SignatureKey key;
                LshSignatureError signature_problem = LshSignatureError::NONE;
                if (!compute_signature(first_normal, k,
                                       gallery.get(record)->embedding,
                                       FACE_EMBEDDING_DIMENSION, key,
                                       &signature_problem))
                {
                    return fail_index(error, signature_error(signature_problem, true));
                }
                if (!replacement.tables_[table].insert(key, record))
                {
                    return fail_index(error, LshIndexError::RESOURCE_FAILURE);
                }
            }
        }
        replacement.ready_ = true;
        const std::chrono::steady_clock::time_point stop =
            std::chrono::steady_clock::now();
        const std::chrono::nanoseconds elapsed =
            std::chrono::duration_cast<std::chrono::nanoseconds>(stop - start);
        if (elapsed.count() < 0)
        {
            return fail_index(error, LshIndexError::NUMERIC_FAILURE);
        }
        replacement.build_nanoseconds_ =
            static_cast<std::uint64_t>(elapsed.count());
        *this = std::move(replacement);
        return true;
    }
    catch (...)
    {
        return fail_index(error, LshIndexError::RESOURCE_FAILURE);
    }
}

bool LshIndex::lookup_bucket(std::size_t table, const double* query,
                             std::size_t dimension,
                             const DynamicArray<std::size_t>** bucket,
                             LshIndexError* error) const
{
    if (error != nullptr)
    {
        *error = LshIndexError::NONE;
    }
    if (bucket == nullptr)
    {
        return fail_index(error, LshIndexError::INVALID_CONFIGURATION);
    }
    *bucket = nullptr;
    if (!ready_)
    {
        return fail_index(error, LshIndexError::NOT_READY);
    }
    if (table >= l_)
    {
        return fail_index(error, LshIndexError::INVALID_CONFIGURATION);
    }
    double norm = 0.0;
    CosineError cosine_error = CosineError::NONE;
    if (!validate_cosine_vector(query, dimension, &norm, &cosine_error))
    {
        return fail_index(error, cosine_error == CosineError::NUMERIC_FAILURE
                                    ? LshIndexError::NUMERIC_FAILURE
                                    : LshIndexError::INVALID_QUERY);
    }

    SignatureKey key;
    LshSignatureError signature_problem = LshSignatureError::NONE;
    if (!compute_signature(normals_.get(table * k_), k_, query, dimension,
                           key, &signature_problem))
    {
        return fail_index(error, signature_error(signature_problem, false));
    }
    *bucket = tables_[table].find(key);
    return true;
}

bool LshIndex::ready() const noexcept
{
    return ready_;
}

std::size_t LshIndex::k() const noexcept
{
    return k_;
}

std::size_t LshIndex::l() const noexcept
{
    return l_;
}

std::uint64_t LshIndex::seed() const noexcept
{
    return seed_;
}

std::size_t LshIndex::gallery_count() const noexcept
{
    return gallery_count_;
}

std::uint64_t LshIndex::build_nanoseconds() const noexcept
{
    return build_nanoseconds_;
}

bool LshIndex::accounted_storage(LshIndexStorage* output) const noexcept
{
    if (!ready_ || output == nullptr || tables_ == nullptr)
    {
        return false;
    }
    LshIndexStorage replacement = {};
    if (!add_storage_bytes(normals_.capacity(), sizeof(Hyperplane),
                           &replacement.hyperplane_bytes) ||
        !add_storage_bytes(l_, sizeof(HashTable),
                           &replacement.table_object_bytes))
    {
        return false;
    }
    for (std::size_t i = 0; i < l_; ++i)
    {
        HashTableStorage table = {};
        if (!tables_[i].accounted_storage(&table) ||
            !add_storage_bytes(table.slot_bytes, 1, &replacement.slot_bytes) ||
            !add_storage_bytes(table.node_bytes, 1, &replacement.node_bytes) ||
            !add_storage_bytes(table.key_bytes, 1, &replacement.key_bytes) ||
            !add_storage_bytes(table.bucket_bytes, 1, &replacement.bucket_bytes))
        {
            return false;
        }
    }
    if (!add_storage_bytes(replacement.hyperplane_bytes, 1,
                           &replacement.total_bytes) ||
        !add_storage_bytes(replacement.table_object_bytes, 1,
                           &replacement.total_bytes) ||
        !add_storage_bytes(replacement.slot_bytes, 1,
                           &replacement.total_bytes) ||
        !add_storage_bytes(replacement.node_bytes, 1,
                           &replacement.total_bytes) ||
        !add_storage_bytes(replacement.key_bytes, 1,
                           &replacement.total_bytes) ||
        !add_storage_bytes(replacement.bucket_bytes, 1,
                           &replacement.total_bytes))
    {
        return false;
    }
    *output = replacement;
    return true;
}
