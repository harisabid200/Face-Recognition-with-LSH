#include <cstddef>
#include <cstdint>
#include <iostream>
#include <limits>
#include <string>
#include <utility>

#include "../cpp/lsh_index.hpp"

#define CHECK(condition) do { if (!(condition)) return false; } while (false)

static const char* face_a =
    "0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d";
static const char* face_b =
    "1a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d";
static const char* face_c =
    "2a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d";

static bool add_face(DynamicArray<GalleryRecord>& gallery,
                     const char* id, double x, double y)
{
    GalleryRecord record;
    record.face_id = id;
    record.embedding[0] = x;
    record.embedding[1] = y;
    return gallery.push_back(record);
}

static bool fixed_fixture(DynamicArray<GalleryRecord>& gallery,
                          DynamicArray<Hyperplane>& normals)
{
    if (!add_face(gallery, face_a, 1.0, 0.0) ||
        !add_face(gallery, face_b, -1.0, 0.0) ||
        !add_face(gallery, face_c, 0.0, 1.0))
    {
        return false;
    }
    Hyperplane first, second;
    first.component[0] = 1.0;
    second.component[1] = -1.0;
    return normals.push_back(first) && normals.push_back(second);
}

static bool lsh06()
{
    DynamicArray<GalleryRecord> gallery;
    DynamicArray<Hyperplane> normals;
    CHECK(fixed_fixture(gallery, normals));
    LshIndex index;
    LshIndexError error = LshIndexError::NONE;
    CHECK(index.test_build_with_normals(gallery, 1, 2, 17, normals, &error));
    CHECK(error == LshIndexError::NONE);
    CHECK(index.ready() && index.gallery_count() == 3);

    const DynamicArray<std::size_t>* bucket = nullptr;
    CHECK(index.lookup_bucket(0, gallery.get(0)->embedding, 128, &bucket, &error));
    CHECK(bucket != nullptr && bucket->size() == 2);
    CHECK(*bucket->get(0) == 0 && *bucket->get(1) == 2);
    CHECK(index.lookup_bucket(0, gallery.get(1)->embedding, 128, &bucket, &error));
    CHECK(bucket != nullptr && bucket->size() == 1 && *bucket->get(0) == 1);
    CHECK(index.lookup_bucket(1, gallery.get(0)->embedding, 128, &bucket, &error));
    CHECK(bucket != nullptr && bucket->size() == 2);
    CHECK(*bucket->get(0) == 0 && *bucket->get(1) == 1);
    CHECK(index.lookup_bucket(1, gallery.get(2)->embedding, 128, &bucket, &error));
    CHECK(bucket != nullptr && bucket->size() == 1 && *bucket->get(0) == 2);
    return true;
}

static bool lsh07()
{
    DynamicArray<GalleryRecord> gallery;
    CHECK(add_face(gallery, face_a, 1.0, 0.0));
    const std::size_t k_values[] = {4, 8, 12, 16};
    const std::size_t l_values[] = {1, 2, 4, 8, 16};
    LshIndex index;
    LshIndexError error = LshIndexError::NONE;
    for (std::size_t ki = 0; ki < 4; ++ki)
    {
        for (std::size_t li = 0; li < 5; ++li)
        {
            for (std::uint64_t seed = 1; seed <= 3; ++seed)
            {
                CHECK(index.build(gallery, k_values[ki], l_values[li], seed, &error));
                CHECK(error == LshIndexError::NONE);
                CHECK(index.ready() && index.k() == k_values[ki]);
                CHECK(index.l() == l_values[li] && index.seed() == seed);
                CHECK(index.gallery_count() == 1);
                for (std::size_t table = 0; table < index.l(); ++table)
                {
                    const DynamicArray<std::size_t>* bucket = nullptr;
                    CHECK(index.lookup_bucket(table, gallery.get(0)->embedding,
                                              128, &bucket, &error));
                    CHECK(bucket != nullptr && bucket->size() == 1);
                    CHECK(*bucket->get(0) == 0);
                }
            }
        }
    }
    return true;
}

static bool lsh10()
{
    DynamicArray<GalleryRecord> gallery;
    CHECK(add_face(gallery, face_a, 1.0, 0.0));
    LshIndex index;
    LshIndexError error = LshIndexError::NONE;
    CHECK(index.build(gallery, 1, 1, 17, &error));
    DynamicArray<Hyperplane> bad_normals;
    Hyperplane zero;
    CHECK(bad_normals.push_back(zero));
    CHECK(!index.test_build_with_normals(gallery, 1, 1, 18, bad_normals, &error));
    CHECK(error == LshIndexError::INVALID_NORMAL);
    CHECK(index.ready() && index.seed() == 17);
    bad_normals.get(0)->component[0] = std::numeric_limits<double>::infinity();
    CHECK(!index.test_build_with_normals(gallery, 1, 1, 18, bad_normals, &error));
    CHECK(error == LshIndexError::INVALID_NORMAL);
    CHECK(index.ready() && index.seed() == 17);
    return true;
}

static bool cand01()
{
    DynamicArray<GalleryRecord> gallery;
    DynamicArray<Hyperplane> normals;
    CHECK(fixed_fixture(gallery, normals));
    LshIndex index;
    LshIndexError error = LshIndexError::NONE;
    CHECK(index.test_build_with_normals(gallery, 1, 2, 17, normals, &error));
    const DynamicArray<std::size_t>* bucket = nullptr;
    CHECK(index.lookup_bucket(0, gallery.get(0)->embedding, 128, &bucket, &error));
    CHECK(bucket != nullptr && bucket->size() == 2);
    return true;
}

static bool cand04()
{
    DynamicArray<GalleryRecord> gallery;
    CHECK(add_face(gallery, face_a, 1.0, 0.0));
    DynamicArray<Hyperplane> normals;
    Hyperplane first, second;
    first.component[0] = 1.0;
    second.component[0] = 1.0;
    CHECK(normals.push_back(first) && normals.push_back(second));
    LshIndex index;
    LshIndexError error = LshIndexError::NONE;
    CHECK(index.test_build_with_normals(gallery, 2, 1, 17, normals, &error));
    double opposite[FACE_EMBEDDING_DIMENSION] = {};
    opposite[0] = -1.0;
    const DynamicArray<std::size_t>* bucket = nullptr;
    CHECK(index.lookup_bucket(0, opposite, 128, &bucket, &error));
    CHECK(error == LshIndexError::NONE && bucket == nullptr);
    return true;
}

static bool index01()
{
    DynamicArray<GalleryRecord> gallery;
    CHECK(add_face(gallery, face_a, 1.0, 0.0));
    LshIndex index;
    LshIndexError error = LshIndexError::NONE;
    CHECK(index.build(gallery, 1, 1, 17, &error));
    CHECK(!index.build(gallery, 0, 1, 18, &error));
    CHECK(error == LshIndexError::INVALID_CONFIGURATION);
    CHECK(!index.build(gallery, 1, 0, 18, &error));
    CHECK(error == LshIndexError::INVALID_CONFIGURATION);
    CHECK(!index.build(gallery, std::numeric_limits<std::size_t>::max(),
                       2, 18, &error));
    CHECK(error == LshIndexError::INVALID_CONFIGURATION);
    CHECK(index.ready() && index.seed() == 17);

    DynamicArray<GalleryRecord> invalid;
    CHECK(add_face(invalid, face_b, 0.0, 0.0));
    CHECK(!index.build(invalid, 1, 1, 18, &error));
    CHECK(error == LshIndexError::INVALID_GALLERY);
    invalid.get(0)->embedding[0] = std::numeric_limits<double>::quiet_NaN();
    CHECK(!index.build(invalid, 1, 1, 18, &error));
    CHECK(error == LshIndexError::INVALID_GALLERY);
    CHECK(index.ready() && index.seed() == 17 && index.gallery_count() == 1);
    return true;
}

static bool index02()
{
    LshIndex index;
    LshIndexError error = LshIndexError::NONE;
    const DynamicArray<std::size_t>* bucket = nullptr;
    double query[FACE_EMBEDDING_DIMENSION] = {};
    query[0] = 1.0;
    CHECK(!index.lookup_bucket(0, query, 128, &bucket, &error));
    CHECK(error == LshIndexError::NOT_READY && bucket == nullptr);

    DynamicArray<GalleryRecord> empty;
    CHECK(index.build(empty, 1, 1, 17, &error));
    CHECK(index.ready() && index.gallery_count() == 0);
    CHECK(index.lookup_bucket(0, query, 128, &bucket, &error));
    CHECK(error == LshIndexError::NONE && bucket == nullptr);
    CHECK(!index.lookup_bucket(1, query, 128, &bucket, &error));
    CHECK(error == LshIndexError::INVALID_CONFIGURATION);
    CHECK(!index.lookup_bucket(0, query, 127, &bucket, &error));
    CHECK(error == LshIndexError::INVALID_QUERY);
    query[0] = 0.0;
    CHECK(!index.lookup_bucket(0, query, 128, &bucket, &error));
    CHECK(error == LshIndexError::INVALID_QUERY);
    query[0] = std::numeric_limits<double>::infinity();
    CHECK(!index.lookup_bucket(0, query, 128, &bucket, &error));
    CHECK(error == LshIndexError::INVALID_QUERY);
    return true;
}

static bool index03()
{
    DynamicArray<GalleryRecord> gallery;
    CHECK(add_face(gallery, face_a, 1.0, 0.0));
    LshIndex original;
    LshIndexError error = LshIndexError::NONE;
    CHECK(original.build(gallery, 1, 1, 17, &error));
    LshIndex moved(std::move(original));
    CHECK(!original.ready() && moved.ready());
    CHECK(moved.gallery_count() == 1 && moved.seed() == 17);
    const DynamicArray<std::size_t>* bucket = nullptr;
    CHECK(moved.lookup_bucket(0, gallery.get(0)->embedding, 128, &bucket, &error));
    CHECK(bucket != nullptr && bucket->size() == 1);
    LshIndex assigned;
    assigned = std::move(moved);
    CHECK(!moved.ready() && assigned.ready());
    CHECK(assigned.lookup_bucket(0, gallery.get(0)->embedding, 128, &bucket, &error));
    CHECK(bucket != nullptr && *bucket->get(0) == 0);
    return true;
}

static bool eval12_build_time()
{
    DynamicArray<GalleryRecord> gallery;
    CHECK(add_face(gallery, face_a, 1.0, 0.0));
    LshIndex index;
    CHECK(index.build_nanoseconds() == 0);
    LshIndexError error = LshIndexError::NONE;
    CHECK(index.build(gallery, 1, 1, 17, &error));
    const std::uint64_t first_build_ns = index.build_nanoseconds();
    CHECK(index.ready() && error == LshIndexError::NONE);

    DynamicArray<Hyperplane> invalid_normals;
    CHECK(invalid_normals.push_back(Hyperplane()));
    CHECK(!index.test_build_with_normals(gallery, 1, 1, 18,
                                         invalid_normals, &error));
    CHECK(error == LshIndexError::INVALID_NORMAL);
    CHECK(index.seed() == 17 && index.build_nanoseconds() == first_build_ns);

    LshIndex moved(std::move(index));
    CHECK(!index.ready() && index.build_nanoseconds() == 0);
    CHECK(moved.ready() && moved.build_nanoseconds() == first_build_ns);
    LshIndex assigned;
    assigned = std::move(moved);
    CHECK(!moved.ready() && moved.build_nanoseconds() == 0);
    CHECK(assigned.ready() && assigned.build_nanoseconds() == first_build_ns);
    CHECK(assigned.build(gallery, 2, 2, 19, &error));
    CHECK(assigned.ready() && assigned.seed() == 19);
    return true;
}

static bool eval26_index_storage()
{
    DynamicArray<GalleryRecord> gallery;
    DynamicArray<Hyperplane> normals;
    CHECK(fixed_fixture(gallery, normals));
    LshIndex index;
    LshIndexStorage bytes = {};
    CHECK(!index.accounted_storage(&bytes));
    CHECK(index.test_build_with_normals(gallery, 1, 2, 17, normals, nullptr));
    CHECK(index.accounted_storage(&bytes));
    CHECK(bytes.hyperplane_bytes == 2 * sizeof(Hyperplane));
    CHECK(bytes.table_object_bytes == 2 * sizeof(HashTable));
    CHECK(bytes.slot_bytes == 16 * sizeof(void*));
    CHECK(bytes.node_bytes > 0 && bytes.key_bytes == 4);
    CHECK(bytes.bucket_bytes == 6 * sizeof(std::size_t));
    CHECK(bytes.total_bytes == bytes.hyperplane_bytes + bytes.table_object_bytes +
                               bytes.slot_bytes + bytes.node_bytes +
                               bytes.key_bytes + bytes.bucket_bytes);
    const LshIndexStorage previous = bytes;
    CHECK(!index.build(gallery, 0, 2, 18, nullptr));
    CHECK(index.accounted_storage(&bytes));
    CHECK(bytes.total_bytes == previous.total_bytes);
    CHECK(!index.accounted_storage(nullptr));
    return true;
}

int main()
{
    typedef bool (*Test)();
    const Test cases[] = {lsh06, lsh07, lsh10, cand01, cand04,
                          index01, index02, index03, eval12_build_time,
                          eval26_index_storage};
    const char* names[] = {"LSH-06", "LSH-07", "LSH-10 index", "CAND-01",
                           "CAND-04", "INDEX-01", "INDEX-02", "INDEX-03",
                           "EVAL-12 build time", "EVAL-26 index storage"};
    int passed = 0;
    for (std::size_t i = 0; i < 10; ++i)
    {
        if (cases[i]())
        {
            std::cout << "PASS " << names[i] << '\n';
            ++passed;
        }
        else
        {
            std::cout << "FAIL " << names[i] << '\n';
        }
    }
    std::cout << passed << "/10 passed\n";
    return passed == 10 ? 0 : 1;
}
