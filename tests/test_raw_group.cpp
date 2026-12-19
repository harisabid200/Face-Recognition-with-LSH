#include <cstddef>
#include <iostream>
#include <string>

#include "../cpp/raw_group.hpp"

#define CHECK(condition) do { if (!(condition)) return false; } while (false)

static bool fixture(DynamicArray<GalleryRecord>& gallery, LshIndex& index,
                    PredictedComponents& components)
{
    const char* ids[] = {
        "0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d",
        "1a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d",
        "2a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d"
    };
    for (std::size_t i = 0; i < 3; ++i)
    {
        GalleryRecord record;
        record.face_id = ids[i];
        record.embedding[0] = i == 2 ? -1.0 : 1.0;
        if (!gallery.push_back(record))
        {
            return false;
        }
    }
    DynamicArray<Hyperplane> normals;
    Hyperplane normal;
    normal.component[2] = 1.0; // one bucket, grouping uses cosine
    if (!normals.push_back(normal))
    {
        return false;
    }
    LshIndexError index_error = LshIndexError::NONE;
    if (!index.test_build_with_normals(gallery, 1, 1, 17,
                                       normals, &index_error))
    {
        return false;
    }
    GroupBuildError group_error = GroupBuildError::NONE;
    return components.build(gallery, index, "manifest-a", 1.0,
                            &group_error);
}

static bool group01()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    PredictedComponents components;
    CHECK(fixture(gallery, index, components));
    CandidateCollector collector;
    CandidateError candidate_error = CandidateError::NONE;
    CHECK(collector.initialize(3, &candidate_error));
    SearchResult lsh, exact;
    SearchError search_error = SearchError::NONE;
    CHECK(search_lsh(gallery, index, collector, gallery.get(0)->embedding,
                     128, 2, lsh, &search_error));
    CHECK(search_exact(gallery, gallery.get(0)->embedding,
                       128, 2, exact, &search_error));
    CHECK(lsh.ranked.get(0)->record_index == 0);
    CHECK(exact.ranked.get(0)->record_index == 0);
    RawGroupResult lsh_group, exact_group;
    ResolveGroupError error = ResolveGroupError::NONE;
    CHECK(resolve_raw_group(lsh, gallery, index, components,
                            "manifest-a", true, 1.0, lsh_group, &error));
    CHECK(resolve_raw_group(exact, gallery, index, components,
                            "manifest-a", true, 1.0, exact_group, &error));
    CHECK(lsh_group.status == GroupStatus::AVAILABLE);
    CHECK(exact_group.status == GroupStatus::AVAILABLE);
    CHECK(lsh_group.face_ids.size() == 2 && exact_group.face_ids.size() == 2);
    CHECK(*lsh_group.face_ids.get(0) == gallery.get(0)->face_id);
    CHECK(*lsh_group.face_ids.get(1) == gallery.get(1)->face_id);
    CHECK(*exact_group.face_ids.get(0) == *lsh_group.face_ids.get(0));
    CHECK(*exact_group.face_ids.get(1) == *lsh_group.face_ids.get(1));
    return true;
}

static bool group02()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    PredictedComponents components;
    CHECK(fixture(gallery, index, components));
    SearchResult ranked;
    const ScoreEntry hit = {1.0, 1}; // top hit is second member
    CHECK(ranked.ranked.push_back(hit));
    RawGroupResult result;
    ResolveGroupError error = ResolveGroupError::NONE;
    CHECK(resolve_raw_group(ranked, gallery, index, components,
                            "manifest-a", true, 1.0, result, &error));
    CHECK(result.face_ids.size() == 2);
    CHECK(*result.face_ids.get(0) == gallery.get(0)->face_id);
    CHECK(*result.face_ids.get(1) == gallery.get(1)->face_id);
    return true;
}

static bool group07()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    PredictedComponents components;
    CHECK(fixture(gallery, index, components));
    SearchResult empty;
    RawGroupResult result;
    CHECK(result.face_ids.push_back(std::string("old")));
    result.status = GroupStatus::AVAILABLE;
    ResolveGroupError error = ResolveGroupError::NONE;
    CHECK(resolve_raw_group(empty, gallery, index, components,
                            "manifest-a", false, 0.0, result, &error));
    CHECK(result.status == GroupStatus::NO_HIT && result.face_ids.size() == 0);
    SearchResult ranked;
    const ScoreEntry hit = {1.0, 0};
    CHECK(ranked.ranked.push_back(hit));
    components.clear_for_missing_tau();
    CHECK(resolve_raw_group(ranked, gallery, index, components,
                            "manifest-a", false, 0.0, result, &error));
    CHECK(result.status == GroupStatus::MISSING_TAU);
    CHECK(result.face_ids.size() == 0 && index.ready());
    return true;
}

static bool group08()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    PredictedComponents components;
    CHECK(fixture(gallery, index, components));
    SearchResult ranked;
    const ScoreEntry hit = {1.0, 0};
    CHECK(ranked.ranked.push_back(hit));
    RawGroupResult result;
    result.status = GroupStatus::MISSING_TAU;
    ResolveGroupError error = ResolveGroupError::NONE;
    components.test_corrupt_sets();
    CHECK(!resolve_raw_group(ranked, gallery, index, components,
                             "manifest-a", true, 1.0, result, &error));
    CHECK(error == ResolveGroupError::CORRUPT_COMPONENT);
    CHECK(result.status == GroupStatus::MISSING_TAU);
    return true;
}

static bool resolve01()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    PredictedComponents components;
    CHECK(fixture(gallery, index, components));
    SearchResult ranked;
    const ScoreEntry hit = {1.0, 0};
    CHECK(ranked.ranked.push_back(hit));
    RawGroupResult result;
    ResolveGroupError error = ResolveGroupError::NONE;
    CHECK(!resolve_raw_group(ranked, gallery, index, components,
                             "manifest-b", true, 1.0, result, &error));
    CHECK(error == ResolveGroupError::STALE_COMPONENTS);
    CHECK(!resolve_raw_group(ranked, gallery, index, components,
                             "manifest-a", true, 0.0, result, &error));
    CHECK(error == ResolveGroupError::STALE_COMPONENTS);
    *ranked.ranked.get(0) = {1.0, 99};
    CHECK(!resolve_raw_group(ranked, gallery, index, components,
                             "manifest-a", true, 1.0, result, &error));
    CHECK(error == ResolveGroupError::INVALID_TOP_HIT);
    return true;
}

int main()
{
    typedef bool (*Test)();
    const Test cases[] = {group01, group02, group07, group08, resolve01};
    const char* names[] = {"GROUP-01", "GROUP-02", "GROUP-07",
                           "GROUP-08", "RESOLVE-01"};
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
