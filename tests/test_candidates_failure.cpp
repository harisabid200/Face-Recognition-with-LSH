#include <cstddef>
#include <iostream>
#include <new>

static bool fail_next_candidate_allocation = false;

static void* test_candidate_allocate(std::size_t bytes)
{
    if (fail_next_candidate_allocation)
    {
        fail_next_candidate_allocation = false;
        throw 39;
    }
    return ::operator new(bytes);
}

#define SFR_DA_ALLOCATE(bytes) test_candidate_allocate(bytes)
#include "../cpp/candidate_collector.cpp"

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
    LshIndexError index_error = LshIndexError::NONE;
    if (!index.build(gallery, 1, 1, 17, &index_error))
    {
        return 1;
    }

    CandidateCollector collector;
    CandidateError error = CandidateError::NONE;
    if (!collector.initialize(1, &error))
    {
        return 1;
    }
    DynamicArray<std::size_t> output;
    if (!output.push_back(77))
    {
        return 1;
    }
    CandidateStats stats = {7, 8};
    fail_next_candidate_allocation = true;
    if (collector.collect(index, record.embedding, 128, output, stats, &error) ||
        error != CandidateError::RESOURCE_FAILURE ||
        output.size() != 1 || *output.get(0) != 77 ||
        stats.bucket_entries_visited != 7 || stats.unique_candidates != 8)
    {
        std::cout << "FAIL COL-04 collect\n";
        return 1;
    }
    if (!collector.collect(index, record.embedding, 128, output, stats, &error) ||
        output.size() != 1 || *output.get(0) != 0 ||
        stats.bucket_entries_visited != 1 || stats.unique_candidates != 1)
    {
        std::cout << "FAIL COL-04 retry\n";
        return 1;
    }
    fail_next_candidate_allocation = true;
    if (collector.initialize(2, &error) ||
        error != CandidateError::RESOURCE_FAILURE ||
        collector.gallery_count() != 1)
    {
        std::cout << "FAIL COL-04 initialize\n";
        return 1;
    }
    std::cout << "PASS COL-04\n";
    return 0;
}
