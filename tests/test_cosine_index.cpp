#include <cstddef>
#include <iostream>

#include "../cpp/lsh_index.hpp"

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

    record.embedding[0] = 1e-200;
    *gallery.get(0) = record;
    if (index.build(gallery, 1, 1, 18, &error) ||
        error != LshIndexError::NUMERIC_FAILURE ||
        !index.ready() || index.seed() != 17)
    {
        std::cout << "FAIL INDEX-05 underflow build\n";
        return 1;
    }
    record.embedding[0] = 1e200;
    *gallery.get(0) = record;
    if (index.build(gallery, 1, 1, 18, &error) ||
        error != LshIndexError::NUMERIC_FAILURE ||
        !index.ready() || index.seed() != 17)
    {
        std::cout << "FAIL INDEX-05 overflow build\n";
        return 1;
    }
    const DynamicArray<std::size_t>* bucket = nullptr;
    if (index.lookup_bucket(0, record.embedding, 128, &bucket, &error) ||
        error != LshIndexError::NUMERIC_FAILURE)
    {
        std::cout << "FAIL INDEX-05 overflow query\n";
        return 1;
    }
    record.embedding[0] = 1e-200;
    if (index.lookup_bucket(0, record.embedding, 128, &bucket, &error) ||
        error != LshIndexError::NUMERIC_FAILURE)
    {
        std::cout << "FAIL INDEX-05 underflow query\n";
        return 1;
    }
    record.embedding[0] = 1.0;
    if (!index.lookup_bucket(0, record.embedding, 128, &bucket, &error) ||
        bucket == nullptr || bucket->size() != 1 || *bucket->get(0) != 0)
    {
        std::cout << "FAIL INDEX-05 old index lookup\n";
        return 1;
    }
    std::cout << "PASS INDEX-05\n";
    return 0;
}
