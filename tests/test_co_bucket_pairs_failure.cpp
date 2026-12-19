#include <cstddef>
#include <iostream>
#include <new>

static bool fail_next_pair_allocation = false;

static void* test_pair_allocate(std::size_t bytes)
{
    if (fail_next_pair_allocation)
    {
        fail_next_pair_allocation = false;
        throw 47;
    }
    return ::operator new(bytes);
}

#define SFR_DA_ALLOCATE(bytes) test_pair_allocate(bytes)
#include "../cpp/co_bucket_pairs.cpp"

int main()
{
    DynamicArray<GalleryRecord> gallery;
    const char* ids[] = {
        "0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d",
        "1a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d"
    };
    for (std::size_t i = 0; i < 2; ++i)
    {
        GalleryRecord record;
        record.face_id = ids[i];
        record.embedding[0] = 1.0;
        if (!gallery.push_back(record))
        {
            return 1;
        }
    }
    LshIndex index;
    LshIndexError index_error = LshIndexError::NONE;
    if (!index.build(gallery, 1, 1, 17, &index_error))
    {
        return 1;
    }
    CoBucketPairs pairs;
    PairError error = PairError::NONE;
    if (!pairs.build(index, gallery, &error) || pairs.unique_count() != 1)
    {
        return 1;
    }
    fail_next_pair_allocation = true;
    if (pairs.build(index, gallery, &error) ||
        error != PairError::RESOURCE_FAILURE ||
        pairs.unique_count() != 1 || pairs.raw_occurrences() != 1)
    {
        std::cout << "FAIL PAIR-03 transaction\n";
        return 1;
    }
    pairs.rewind();
    GalleryPair pair = {99, 99};
    if (!pairs.next(&pair) || pair.first != 0 || pair.second != 1 ||
        pairs.next(&pair))
    {
        std::cout << "FAIL PAIR-03 old stream\n";
        return 1;
    }
    std::cout << "PASS PAIR-03\n";
    return 0;
}
