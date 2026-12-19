#include <cstddef>
#include <iostream>
#include <new>

static bool fail_next_exact_allocation = false;

static void* test_exact_allocate(std::size_t bytes)
{
    if (fail_next_exact_allocation)
    {
        fail_next_exact_allocation = false;
        throw 43;
    }
    return ::operator new(bytes);
}

#define SFR_DA_ALLOCATE(bytes) test_exact_allocate(bytes)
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
    SearchResult result;
    result.candidate_count = 77;
    result.comparison_count = 88;
    SearchError error = SearchError::NONE;
    fail_next_exact_allocation = true;
    if (search_exact(gallery, record.embedding, 128, 1, result, &error) ||
        error != SearchError::RESOURCE_FAILURE ||
        result.candidate_count != 77 || result.comparison_count != 88 ||
        result.ranked.size() != 0)
    {
        std::cout << "FAIL EXACT-02 transaction\n";
        return 1;
    }
    if (!search_exact(gallery, record.embedding, 128, 1, result, &error) ||
        result.ranked.size() != 1 || result.ranked.get(0)->record_index != 0 ||
        result.candidate_count != 1 || result.comparison_count != 1)
    {
        std::cout << "FAIL EXACT-02 retry\n";
        return 1;
    }
    std::cout << "PASS EXACT-02\n";
    return 0;
}
