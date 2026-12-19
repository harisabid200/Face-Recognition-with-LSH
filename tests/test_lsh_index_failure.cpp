#include <cstddef>
#include <iostream>
#include <new>

static bool fail_next_hash_allocation = false;

static void* test_hash_allocate(std::size_t bytes)
{
    if (fail_next_hash_allocation)
    {
        fail_next_hash_allocation = false;
        throw 37;
    }
    return ::operator new(bytes);
}

#define SFR_HASH_ALLOCATE(bytes) test_hash_allocate(bytes)
#include "../cpp/lsh_index.cpp"

int main()
{
    DynamicArray<GalleryRecord> gallery;
    GalleryRecord record;
    record.face_id =
        "0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d";
    record.embedding[0] = 1.0;
    if (!gallery.push_back(record))
    {
        return 1;
    }

    LshIndex index;
    LshIndexError error = LshIndexError::NONE;
    if (!index.build(gallery, 1, 1, 17, &error))
    {
        return 1;
    }
    fail_next_hash_allocation = true;
    if (index.build(gallery, 2, 2, 18, &error) ||
        error != LshIndexError::RESOURCE_FAILURE ||
        !index.ready() || index.k() != 1 || index.l() != 1 ||
        index.seed() != 17 || index.gallery_count() != 1)
    {
        std::cout << "FAIL INDEX-04 rebuild\n";
        return 1;
    }
    const DynamicArray<std::size_t>* bucket = nullptr;
    if (!index.lookup_bucket(0, record.embedding, 128, &bucket, &error) ||
        bucket == nullptr || bucket->size() != 1 || *bucket->get(0) != 0)
    {
        std::cout << "FAIL INDEX-04 old lookup\n";
        return 1;
    }
    std::cout << "PASS INDEX-04\n";
    return 0;
}
