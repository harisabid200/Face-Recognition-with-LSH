#include <cstddef>
#include <iostream>
#include <new>

static bool fail_next_raw_group_allocation = false;

static void* test_raw_group_allocate(std::size_t bytes)
{
    if (fail_next_raw_group_allocation)
    {
        fail_next_raw_group_allocation = false;
        throw 59;
    }
    return ::operator new(bytes);
}

#define SFR_DA_ALLOCATE(bytes) test_raw_group_allocate(bytes)
#include "../cpp/raw_group.cpp"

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
    PredictedComponents components;
    GroupBuildError build_error = GroupBuildError::NONE;
    if (!components.build(gallery, index, "manifest-a", 1.0,
                          &build_error))
    {
        return 1;
    }
    SearchResult search;
    const ScoreEntry hit = {1.0, 0};
    if (!search.ranked.push_back(hit))
    {
        return 1;
    }
    RawGroupResult result;
    if (!result.face_ids.push_back(std::string("old")))
    {
        return 1;
    }
    result.status = GroupStatus::MISSING_TAU;
    ResolveGroupError error = ResolveGroupError::NONE;
    fail_next_raw_group_allocation = true;
    if (resolve_raw_group(search, gallery, index, components,
                          "manifest-a", true, 1.0, result, &error) ||
        error != ResolveGroupError::RESOURCE_FAILURE ||
        result.status != GroupStatus::MISSING_TAU ||
        result.face_ids.size() != 1 ||
        *result.face_ids.get(0) != "old")
    {
        std::cout << "FAIL RESOLVE-02 transaction\n";
        return 1;
    }
    if (!resolve_raw_group(search, gallery, index, components,
                           "manifest-a", true, 1.0, result, &error) ||
        result.status != GroupStatus::AVAILABLE ||
        result.face_ids.size() != 2 ||
        *result.face_ids.get(0) != gallery.get(0)->face_id ||
        *result.face_ids.get(1) != gallery.get(1)->face_id)
    {
        std::cout << "FAIL RESOLVE-02 retry\n";
        return 1;
    }
    std::cout << "PASS RESOLVE-02\n";
    return 0;
}
