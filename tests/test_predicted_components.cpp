#include <cstddef>
#include <iostream>
#include <limits>

#include "../cpp/predicted_components.hpp"

#define CHECK(condition) do { if (!(condition)) return false; } while (false)

static bool fixture(DynamicArray<GalleryRecord>& gallery, LshIndex& index)
{
    const char* ids[] = {
        "0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d",
        "1a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d",
        "2a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d"
    };
    const double x[] = {1.0, 0.0, -1.0};
    const double y[] = {0.0, 1.0, 0.0};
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
    DynamicArray<Hyperplane> normals;
    Hyperplane normal;
    normal.component[2] = 1.0; // all three zero dots, one shared bucket
    if (!normals.push_back(normal))
    {
        return false;
    }
    LshIndexError error = LshIndexError::NONE;
    return index.test_build_with_normals(gallery, 1, 1, 17, normals, &error);
}

static bool clust12()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CHECK(fixture(gallery, index));
    PredictedComponents groups;
    GroupBuildError error = GroupBuildError::NONE;
    CHECK(groups.build(gallery, index, "manifest-a", 0.0, &error));
    CHECK(groups.unique_pairs() == 3 && groups.scored_pairs() == 3);
    CHECK(groups.accepted_edges() == 2 && groups.effective_unions() == 2);
    CHECK(groups.component_count() == 1);
    bool same = false;
    CHECK(groups.same_component(0, 2, &same) && same);
    return true;
}

static bool clust13()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CHECK(fixture(gallery, index));
    PredictedComponents groups;
    GroupBuildError error = GroupBuildError::NONE;
    CHECK(groups.build(gallery, index, "manifest-a", 0.0, &error));
    CHECK(groups.nonsingleton_merges() == 1);
    CHECK(groups.redundant_edges() == 0);
    CHECK(groups.component_count() == 1);
    return true;
}

static bool clust14()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CHECK(fixture(gallery, index));
    PredictedComponents groups;
    GroupBuildError error = GroupBuildError::NONE;
    CHECK(groups.build(gallery, index, "manifest-a", 0.0, &error));
    CHECK(groups.ready() && groups.unverified());
    CHECK(groups.matches_key("manifest-a", index, 0.0));
    CHECK(!groups.matches_key("manifest-b", index, 0.0));
    CHECK(!groups.matches_key("manifest-a", index, 1.0));
    CHECK(groups.gallery_count() == 3 && groups.tau() == 0.0);
    CHECK(groups.k() == 1 && groups.l() == 1 && groups.seed() == 17);
    CHECK(groups.component_count() == 1 && groups.singleton_count() == 0);
    CHECK(groups.largest_size() == 3);
    CHECK(groups.size_histogram() != nullptr);
    CHECK(groups.size_histogram()->size() == 4);
    CHECK(*groups.size_histogram()->get(3) == 1);
    return true;
}

static bool clust15()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CHECK(fixture(gallery, index));
    PredictedComponents groups;
    GroupBuildError error = GroupBuildError::NONE;
    CHECK(groups.build(gallery, index, "manifest-a", 0.0, &error));
    CHECK(!groups.build(gallery, index, "manifest-a",
                        std::numeric_limits<double>::quiet_NaN(), &error));
    CHECK(error == GroupBuildError::INVALID_TAU && groups.ready());
    CHECK(!groups.build(gallery, index, "manifest-a", 1.1, &error));
    CHECK(error == GroupBuildError::INVALID_TAU && groups.ready());
    CHECK(!groups.build(gallery, index, "", 0.0, &error));
    CHECK(error == GroupBuildError::INVALID_MANIFEST && groups.ready());
    groups.clear_for_missing_tau();
    CHECK(!groups.ready() && index.ready());
    CHECK(groups.size_histogram() == nullptr);
    return true;
}

static bool clust18()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CHECK(fixture(gallery, index));
    PredictedComponents groups;
    GroupBuildError error = GroupBuildError::NONE;
    CHECK(groups.build(gallery, index, "manifest-a", 0.0, &error));
    CHECK(groups.component_count() == 1);
    CHECK(groups.build(gallery, index, "manifest-b", 1.0, &error));
    CHECK(groups.component_count() == 3 && groups.singleton_count() == 3);
    CHECK(groups.largest_size() == 1);
    CHECK(!groups.matches_key("manifest-a", index, 0.0));
    CHECK(groups.matches_key("manifest-b", index, 1.0));
    LshIndex changed_index;
    LshIndexError index_error = LshIndexError::NONE;
    CHECK(changed_index.build(gallery, 1, 1, 18, &index_error));
    CHECK(!groups.matches_key("manifest-b", changed_index, 1.0));
    CHECK(groups.build(gallery, changed_index, "manifest-b", 1.0, &error));
    CHECK(groups.matches_key("manifest-b", changed_index, 1.0));
    CHECK(groups.component_count() == 3);
    return true;
}

static bool clust17()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CHECK(fixture(gallery, index));
    PredictedComponents groups;
    GroupBuildError error = GroupBuildError::NONE;
    CHECK(groups.build(gallery, index, "manifest-a", 0.0, &error));
    CHECK(groups.build(gallery, index, "manifest-a", 0.0, &error));
    CHECK(groups.unique_pairs() == 3 && groups.scored_pairs() == 3);
    CHECK(groups.accepted_edges() == 2 && groups.effective_unions() == 2);
    CHECK(groups.component_count() == 1);
    return true;
}

static bool group01()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CHECK(fixture(gallery, index));
    gallery.get(1)->embedding[0] = 1.0;
    gallery.get(1)->embedding[1] = 0.0;
    gallery.get(2)->embedding[0] = 1.0;
    gallery.get(2)->embedding[1] = 0.0;
    DynamicArray<Hyperplane> normals;
    Hyperplane normal;
    normal.component[2] = 1.0;
    CHECK(normals.push_back(normal));
    LshIndexError index_error = LshIndexError::NONE;
    CHECK(index.test_build_with_normals(gallery, 1, 1, 17,
                                        normals, &index_error));
    PredictedComponents groups;
    GroupBuildError error = GroupBuildError::NONE;
    CHECK(groups.build(gallery, index, "manifest-a", 1.0, &error));
    CHECK(groups.unique_pairs() == 3 && groups.scored_pairs() == 3);
    CHECK(groups.accepted_edges() == 3 && groups.effective_unions() == 2);
    CHECK(groups.redundant_edges() == 1);
    CHECK(groups.nonsingleton_merges() == 1);
    CHECK(groups.component_count() == 1);
    return true;
}

int main()
{
    typedef bool (*Test)();
    const Test cases[] = {clust12, clust13, clust14, clust15, clust17,
                          clust18, group01};
    const char* names[] = {"CLUST-12", "CLUST-13", "CLUST-14",
                           "CLUST-15", "CLUST-17", "CLUST-18", "GROUP-01"};
    int passed = 0;
    for (std::size_t i = 0; i < 7; ++i)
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
    std::cout << passed << "/7 passed\n";
    return passed == 7 ? 0 : 1;
}
