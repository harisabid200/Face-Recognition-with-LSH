#include <cstddef>
#include <iostream>

#include "../cpp/co_bucket_pairs.hpp"

#define CHECK(condition) do { if (!(condition)) return false; } while (false)

static bool gallery_fixture(DynamicArray<GalleryRecord>& gallery)
{
    const char* ids[] = {
        "0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d",
        "1a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d",
        "2a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d"
    };
    const double x[] = {1.0, 1.0, -1.0};
    const double y[] = {0.0, 1.0, 1.0};
    for (std::size_t i = 0; i < 3; ++i)
    {
        GalleryRecord record;
        record.face_id = ids[i];
        record.embedding[0] = x[i];
        record.embedding[1] = y[i];
        if (!gallery.push_back(record))
        {
            return false;
        }
    }
    return true;
}

static bool index_fixture(const DynamicArray<GalleryRecord>& gallery,
                          std::size_t tables, LshIndex& index)
{
    DynamicArray<Hyperplane> normals;
    Hyperplane first, second;
    first.component[0] = 1.0;
    second.component[1] = 1.0;
    if (!normals.push_back(first))
    {
        return false;
    }
    if (tables == 2 && !normals.push_back(second))
    {
        return false;
    }
    LshIndexError error = LshIndexError::NONE;
    return index.test_build_with_normals(gallery, 1, tables,
                                         17 + tables, normals, &error);
}

static bool clust09()
{
    DynamicArray<GalleryRecord> gallery;
    CHECK(gallery_fixture(gallery));
    LshIndex index;
    CHECK(index_fixture(gallery, 2, index));
    CoBucketPairs pairs;
    PairError error = PairError::NONE;
    CHECK(pairs.build(index, gallery, &error));
    CHECK(error == PairError::NONE);
    CHECK(pairs.raw_occurrences() == 4 && pairs.unique_count() == 3);
    CHECK(pairs.bitmap_bytes() == 1);
    GalleryPair pair = {99, 99};
    CHECK(pairs.next(&pair) && pair.first == 0 && pair.second == 1);
    CHECK(pairs.next(&pair) && pair.first == 0 && pair.second == 2);
    CHECK(pairs.next(&pair) && pair.first == 1 && pair.second == 2);
    CHECK(!pairs.next(&pair));
    pairs.rewind();
    CHECK(pairs.next(&pair) && pair.first == 0 && pair.second == 1);
    return true;
}

static bool clust10()
{
    DynamicArray<GalleryRecord> gallery;
    CHECK(gallery_fixture(gallery));
    LshIndex index;
    CHECK(index_fixture(gallery, 1, index));
    CoBucketPairs pairs;
    PairError error = PairError::NONE;
    CHECK(pairs.build(index, gallery, &error));
    CHECK(pairs.raw_occurrences() == 1 && pairs.unique_count() == 1);
    GalleryPair pair = {99, 99};
    CHECK(pairs.next(&pair) && pair.first == 0 && pair.second == 1);
    CHECK(!pairs.next(&pair));
    return true;
}

static bool clust11_pairs()
{
    DynamicArray<GalleryRecord> gallery;
    CHECK(gallery_fixture(gallery));
    LshIndex index_two, index_one;
    CHECK(index_fixture(gallery, 2, index_two));
    CHECK(index_fixture(gallery, 1, index_one));
    CoBucketPairs pairs;
    PairError error = PairError::NONE;
    CHECK(pairs.build(index_two, gallery, &error));
    CHECK(pairs.unique_count() == 3);
    CHECK(pairs.build(index_one, gallery, &error));
    CHECK(pairs.unique_count() == 1 && pairs.raw_occurrences() == 1);
    GalleryPair pair = {99, 99};
    CHECK(pairs.next(&pair) && pair.first == 0 && pair.second == 1);
    CHECK(!pairs.next(&pair));
    return true;
}

static bool pair01()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    LshIndexError index_error = LshIndexError::NONE;
    CHECK(index.build(gallery, 1, 1, 17, &index_error));
    CoBucketPairs pairs;
    PairError error = PairError::NONE;
    CHECK(pairs.build(index, gallery, &error));
    CHECK(pairs.unique_count() == 0 && pairs.raw_occurrences() == 0);
    GalleryPair pair = {99, 99};
    CHECK(!pairs.next(&pair));
    GalleryRecord one;
    one.face_id =
        "0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d";
    one.embedding[0] = 1.0;
    CHECK(gallery.push_back(one));
    CHECK(index.build(gallery, 1, 1, 17, &index_error));
    CHECK(pairs.build(index, gallery, &error));
    CHECK(pairs.unique_count() == 0 && !pairs.next(&pair));
    return true;
}

static bool pair02()
{
    DynamicArray<GalleryRecord> gallery;
    CHECK(gallery_fixture(gallery));
    LshIndex index;
    CHECK(index_fixture(gallery, 2, index));
    CHECK(index.test_insert_bucket_index(0, gallery.get(0)->embedding, 128, 0));
    CHECK(index.test_insert_bucket_index(0, gallery.get(0)->embedding, 128, 1));
    CoBucketPairs pairs;
    PairError error = PairError::NONE;
    CHECK(pairs.build(index, gallery, &error));
    CHECK(pairs.raw_occurrences() == 5 && pairs.unique_count() == 3);
    CHECK(index.test_insert_bucket_index(0, gallery.get(0)->embedding, 128, 99));
    CHECK(!pairs.build(index, gallery, &error));
    CHECK(error == PairError::INVALID_BUCKET_INDEX && pairs.unique_count() == 3);
    pairs.rewind();
    GalleryPair pair = {99, 99};
    CHECK(pairs.next(&pair) && pair.first == 0 && pair.second == 1);
    return true;
}

int main()
{
    typedef bool (*Test)();
    const Test cases[] = {clust09, clust10, clust11_pairs, pair01, pair02};
    const char* names[] = {"CLUST-09", "CLUST-10", "CLUST-11 pairs",
                           "PAIR-01", "PAIR-02"};
    int passed = 0;
    for (std::size_t i = 0; i < 5; ++i)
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
    std::cout << passed << "/5 passed\n";
    return passed == 5 ? 0 : 1;
}
