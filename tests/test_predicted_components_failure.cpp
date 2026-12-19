#include <cstddef>
#include <iostream>
#include <new>

static bool fail_next_group_allocation = false;

static void* test_group_allocate(std::size_t bytes)
{
    if (fail_next_group_allocation)
    {
        fail_next_group_allocation = false;
        throw 53;
    }
    return ::operator new(bytes);
}

#define SFR_DA_ALLOCATE(bytes) test_group_allocate(bytes)
#include "../cpp/predicted_components.cpp"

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
    PredictedComponents groups;
    GroupBuildError error = GroupBuildError::NONE;
    if (!groups.build(gallery, index, "manifest-a", 1.0, &error))
    {
        return 1;
    }
    fail_next_group_allocation = true;
    if (groups.build(gallery, index, "manifest-b", 0.0, &error) ||
        error != GroupBuildError::RESOURCE_FAILURE ||
        !groups.ready() || groups.component_count() != 1 ||
        !groups.matches_key("manifest-a", index, 1.0) ||
        groups.matches_key("manifest-b", index, 0.0))
    {
        std::cout << "FAIL CLUST-20 prior state\n";
        return 1;
    }
    bool same = false;
    if (!groups.same_component(0, 1, &same) || !same)
    {
        std::cout << "FAIL CLUST-20 old component\n";
        return 1;
    }
    std::cout << "PASS CLUST-20 component build\n";
    return 0;
}
