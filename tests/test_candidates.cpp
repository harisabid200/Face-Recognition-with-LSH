#include <cstddef>
#include <iostream>
#include <limits>

#include "../cpp/candidate_collector.hpp"

#define CHECK(condition) do { if (!(condition)) return false; } while (false)

static bool fixture(DynamicArray<GalleryRecord>& gallery, LshIndex& index)
{
    const char* ids[] = {
        "0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d",
        "1a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d",
        "2a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d"
    };
    const double x[] = {1.0, -1.0, 0.0};
    const double y[] = {0.0, 0.0, 1.0};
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
    Hyperplane first, second;
    first.component[0] = 1.0;
    second.component[1] = -1.0;
    if (!normals.push_back(first) || !normals.push_back(second))
    {
        return false;
    }
    LshIndexError index_error = LshIndexError::NONE;
    return index.test_build_with_normals(gallery, 1, 2, 17, normals, &index_error);
}

static bool cand02()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CHECK(fixture(gallery, index));
    CandidateCollector collector;
    CandidateError error = CandidateError::NONE;
    CHECK(collector.initialize(3, &error));
    DynamicArray<std::size_t> candidates;
    CandidateStats stats = {0, 0};
    CHECK(collector.collect(index, gallery.get(0)->embedding, 128,
                            candidates, stats, &error));
    CHECK(error == CandidateError::NONE);
    CHECK(stats.bucket_entries_visited == 4 && stats.unique_candidates == 3);
    CHECK(candidates.size() == 3);
    CHECK(*candidates.get(0) == 0 && *candidates.get(1) == 2);
    CHECK(*candidates.get(2) == 1);
    return true;
}

static bool cand03()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CHECK(fixture(gallery, index));
    CandidateCollector collector;
    CandidateError error = CandidateError::NONE;
    CHECK(collector.initialize(3, &error));
    DynamicArray<std::size_t> candidates;
    CandidateStats stats = {0, 0};
    CHECK(collector.collect(index, gallery.get(2)->embedding, 128,
                            candidates, stats, &error));
    CHECK(stats.bucket_entries_visited == 3 && stats.unique_candidates == 2);
    CHECK(candidates.size() == 2);
    CHECK(*candidates.get(0) == 0 && *candidates.get(1) == 2);
    return true;
}

static bool cand05()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CHECK(fixture(gallery, index));
    CHECK(index.test_insert_bucket_index(0, gallery.get(0)->embedding,
                                          128, 99));
    CandidateCollector collector;
    CandidateError error = CandidateError::NONE;
    CHECK(collector.initialize(3, &error));
    DynamicArray<std::size_t> candidates;
    const std::size_t old = 77;
    CHECK(candidates.push_back(old));
    CandidateStats stats = {7, 8};
    CHECK(!collector.collect(index, gallery.get(0)->embedding, 128,
                             candidates, stats, &error));
    CHECK(error == CandidateError::INVALID_BUCKET_INDEX);
    CHECK(candidates.size() == 1 && *candidates.get(0) == 77);
    CHECK(stats.bucket_entries_visited == 7 && stats.unique_candidates == 8);

    CHECK(collector.collect(index, gallery.get(1)->embedding, 128,
                            candidates, stats, &error));
    CHECK(candidates.size() == 2);
    CHECK(*candidates.get(0) == 1 && *candidates.get(1) == 0);
    CHECK(stats.bucket_entries_visited == 3 && stats.unique_candidates == 2);
    return true;
}

static bool cand06()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CHECK(fixture(gallery, index));
    CHECK(index.test_insert_bucket_index(0, gallery.get(0)->embedding,
                                          128, 0));
    CandidateCollector collector;
    CandidateError error = CandidateError::NONE;
    CHECK(collector.initialize(3, &error));
    DynamicArray<std::size_t> candidates;
    CandidateStats stats = {0, 0};
    CHECK(collector.collect(index, gallery.get(0)->embedding, 128,
                            candidates, stats, &error));
    CHECK(stats.bucket_entries_visited == 5 && stats.unique_candidates == 3);
    CHECK(candidates.size() == 3);
    return true;
}

static bool col01()
{
    CandidateCollector collector;
    CandidateError error = CandidateError::NONE;
    DynamicArray<std::size_t> candidates;
    CandidateStats stats = {0, 0};
    LshIndex index;
    double query[FACE_EMBEDDING_DIMENSION] = {};
    query[0] = 1.0;
    CHECK(!collector.collect(index, query, 128, candidates, stats, &error));
    CHECK(error == CandidateError::NOT_READY);
    CHECK(collector.initialize(0, &error));
    DynamicArray<GalleryRecord> empty;
    LshIndexError index_error = LshIndexError::NONE;
    CHECK(index.build(empty, 1, 1, 17, &index_error));
    CHECK(collector.collect(index, query, 128, candidates, stats, &error));
    CHECK(candidates.size() == 0 && stats.bucket_entries_visited == 0);
    CHECK(stats.unique_candidates == 0);
    return true;
}

static bool col02()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CHECK(fixture(gallery, index));
    CandidateCollector collector;
    CandidateError error = CandidateError::NONE;
    CHECK(collector.initialize(3, &error));
    collector.test_set_epoch(std::numeric_limits<std::size_t>::max());
    DynamicArray<std::size_t> candidates;
    CandidateStats stats = {0, 0};
    CHECK(collector.collect(index, gallery.get(0)->embedding, 128,
                            candidates, stats, &error));
    CHECK(collector.test_epoch() == 1);
    CHECK(candidates.size() == 3 && stats.unique_candidates == 3);
    CHECK(collector.collect(index, gallery.get(0)->embedding, 128,
                            candidates, stats, &error));
    CHECK(collector.test_epoch() == 2);
    CHECK(candidates.size() == 3 && stats.unique_candidates == 3);
    return true;
}

static bool col03()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CHECK(fixture(gallery, index));
    CandidateCollector collector;
    CandidateError error = CandidateError::NONE;
    CHECK(collector.initialize(2, &error));
    DynamicArray<std::size_t> candidates;
    const std::size_t prior = 55;
    CHECK(candidates.push_back(prior));
    CandidateStats stats = {7, 8};
    CHECK(!collector.collect(index, gallery.get(0)->embedding, 128,
                             candidates, stats, &error));
    CHECK(error == CandidateError::INVALID_CONFIGURATION);
    CHECK(candidates.size() == 1 && *candidates.get(0) == prior);
    CHECK(stats.bucket_entries_visited == 7 && stats.unique_candidates == 8);
    CHECK(!collector.initialize(std::numeric_limits<std::size_t>::max(),
                                &error));
    CHECK(error == CandidateError::RESOURCE_FAILURE);
    CHECK(collector.gallery_count() == 2);
    return true;
}

int main()
{
    typedef bool (*Test)();
    const Test cases[] = {cand02, cand03, cand05, cand06, col01, col02, col03};
    const char* names[] = {"CAND-02", "CAND-03", "CAND-05", "CAND-06",
                           "COL-01", "COL-02", "COL-03"};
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
