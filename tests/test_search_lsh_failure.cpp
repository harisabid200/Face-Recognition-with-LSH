#include <cstddef>
#include <iostream>
#include <new>

static bool fail_next_search_allocation = false;

static void* test_search_allocate(std::size_t bytes)
{
    if (fail_next_search_allocation)
    {
        fail_next_search_allocation = false;
        throw 41;
    }
    return ::operator new(bytes);
}

#define SFR_DA_ALLOCATE(bytes) test_search_allocate(bytes)
#include "../cpp/search.cpp"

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
    CandidateError candidate_error = CandidateError::NONE;
    if (!collector.initialize(1, &candidate_error))
    {
        return 1;
    }
    SearchResult result;
    result.candidate_count = 77;
    result.comparison_count = 88;
    SearchError error = SearchError::NONE;
    fail_next_search_allocation = true;
    if (search_lsh(gallery, index, collector, record.embedding,
                   128, 1, result, &error) ||
        error != SearchError::RESOURCE_FAILURE ||
        result.candidate_count != 77 || result.comparison_count != 88 ||
        result.ranked.size() != 0)
    {
        std::cout << "FAIL RANK-03 transaction\n";
        return 1;
    }
    if (!search_lsh(gallery, index, collector, record.embedding,
                    128, 1, result, &error) ||
        result.ranked.size() != 1 || result.ranked.get(0)->record_index != 0 ||
        result.candidate_count != 1 || result.comparison_count != 1)
    {
        std::cout << "FAIL RANK-03 retry\n";
        return 1;
    }
    std::cout << "PASS RANK-03\n";
    return 0;
}
