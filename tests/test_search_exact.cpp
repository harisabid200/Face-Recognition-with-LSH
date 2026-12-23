#include <cmath>
#include <cstddef>
#include <iostream>
#include <limits>

#include "../cpp/search.hpp"

#define CHECK(condition) do { if (!(condition)) return false; } while (false)

static bool fixture(DynamicArray<GalleryRecord>& gallery)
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
        record.embedding[i == 2 ? 1 : 0] = 1.0;
        if (!gallery.push_back(record))
        {
            return false;
        }
    }
    return true;
}

static bool query03()
{
    DynamicArray<GalleryRecord> gallery;
    CHECK(fixture(gallery));
    SearchResult result;
    result.algorithm_ns = std::numeric_limits<std::uint64_t>::max();
    SearchError error = SearchError::NONE;
    CHECK(search_exact(gallery, gallery.get(0)->embedding, 128, 9,
                       result, &error));
    CHECK(result.ranked.size() == 3);
    CHECK(result.ranked.get(0)->record_index == 0);
    CHECK(result.ranked.get(1)->record_index == 1);
    CHECK(result.ranked.get(2)->record_index == 2);
    CHECK(result.candidate_count == 3 && result.comparison_count == 3);
    CHECK(result.bucket_entries_visited == 0 && result.k == 0);
    CHECK(result.l == 0 && result.seed == 0);
    CHECK(result.algorithm_ns != std::numeric_limits<std::uint64_t>::max());
    CHECK(search_exact(gallery, gallery.get(0)->embedding, 128, 0,
                       result, &error));
    CHECK(result.ranked.size() == 0 && result.comparison_count == 3);
    return true;
}

static bool eval26_exact_scratch()
{
    DynamicArray<GalleryRecord> gallery;
    CHECK(fixture(gallery));
    SearchResult result;
    CHECK(search_exact(gallery, gallery.get(0)->embedding,
                       128, 3, result, nullptr));
    CHECK(result.scratch_capacity_bytes == 8 * sizeof(ScoreEntry));
    CHECK(result.ranked.size() == 3);
    return true;
}

static bool query04()
{
    DynamicArray<GalleryRecord> gallery;
    GalleryRecord best;
    best.face_id =
        "0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d";
    best.embedding[0] = 1.0;
    best.embedding[1] = 1.0;
    CHECK(gallery.push_back(best));
    GalleryRecord worse;
    worse.face_id =
        "1a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d";
    worse.embedding[0] = -1.0;
    CHECK(gallery.push_back(worse));
    double query[FACE_EMBEDDING_DIMENSION] = {};
    query[0] = 1.0;

    DynamicArray<Hyperplane> normals;
    Hyperplane normal;
    normal.component[1] = -1.0;
    CHECK(normals.push_back(normal));
    LshIndex index;
    LshIndexError index_error = LshIndexError::NONE;
    CHECK(index.test_build_with_normals(gallery, 1, 1, 17,
                                        normals, &index_error));
    CandidateCollector collector;
    CandidateError candidate_error = CandidateError::NONE;
    CHECK(collector.initialize(2, &candidate_error));
    SearchResult lsh, exact;
    SearchError error = SearchError::NONE;
    CHECK(search_lsh(gallery, index, collector, query, 128, 1, lsh, &error));
    CHECK(search_exact(gallery, query, 128, 1, exact, &error));
    CHECK(lsh.ranked.size() == 1 && lsh.ranked.get(0)->record_index == 1);
    CHECK(exact.ranked.size() == 1 && exact.ranked.get(0)->record_index == 0);
    CHECK(lsh.comparison_count == 1 && exact.comparison_count == 2);
    return true;
}

static bool query05()
{
    DynamicArray<GalleryRecord> gallery;
    CHECK(fixture(gallery));
    DynamicArray<Hyperplane> normals;
    Hyperplane normal;
    normal.component[0] = 1.0;
    CHECK(normals.push_back(normal));
    LshIndex index;
    LshIndexError index_error = LshIndexError::NONE;
    CHECK(index.test_build_with_normals(gallery, 1, 1, 17,
                                        normals, &index_error));
    CandidateCollector collector;
    CandidateError candidate_error = CandidateError::NONE;
    CHECK(collector.initialize(3, &candidate_error));
    SearchResult lsh, exact;
    SearchError error = SearchError::NONE;
    CHECK(search_lsh(gallery, index, collector, gallery.get(0)->embedding,
                     128, 3, lsh, &error));
    CHECK(search_exact(gallery, gallery.get(0)->embedding, 128, 3,
                       exact, &error));
    CHECK(lsh.ranked.size() == 3 && exact.ranked.size() == 3);
    std::size_t top_three_overlap = 0;
    for (std::size_t i = 0; i < 3; ++i)
    {
        CHECK(lsh.ranked.get(i)->record_index == exact.ranked.get(i)->record_index);
        CHECK(lsh.ranked.get(i)->score == exact.ranked.get(i)->score);
        for (std::size_t j = 0; j < 3; ++j)
        {
            if (lsh.ranked.get(i)->record_index ==
                exact.ranked.get(j)->record_index)
            {
                ++top_three_overlap;
            }
        }
    }
    CHECK(top_three_overlap == 3);
    CHECK(lsh.ranked.get(0)->record_index ==
          exact.ranked.get(0)->record_index);
    return true;
}

static bool exact01()
{
    DynamicArray<GalleryRecord> gallery;
    double query[FACE_EMBEDDING_DIMENSION] = {};
    query[0] = 1.0;
    SearchResult result;
    SearchError error = SearchError::NONE;
    CHECK(search_exact(gallery, query, 128, 5, result, &error));
    CHECK(result.ranked.size() == 0 && result.comparison_count == 0);
    result.comparison_count = 77;
    result.algorithm_ns = 123;
    CHECK(!search_exact(gallery, query, 127, 5, result, &error));
    CHECK(error == SearchError::INVALID_QUERY && result.comparison_count == 77);
    CHECK(result.algorithm_ns == 123);
    query[0] = std::numeric_limits<double>::quiet_NaN();
    CHECK(!search_exact(gallery, query, 128, 5, result, &error));
    CHECK(error == SearchError::INVALID_QUERY && result.comparison_count == 77);
    query[0] = 1.0;
    CHECK(fixture(gallery));
    gallery.get(1)->embedding[0] = std::numeric_limits<double>::quiet_NaN();
    CHECK(!search_exact(gallery, query, 128, 5, result, &error));
    CHECK(error == SearchError::INVALID_GALLERY && result.comparison_count == 77);
    return true;
}

int main()
{
    typedef bool (*Test)();
    const Test cases[] = {query03, query04, query05, exact01,
                          eval26_exact_scratch};
    const char* names[] = {"QUERY-03", "QUERY-04", "QUERY-05", "EXACT-01",
                           "EVAL-26 EXACT scratch"};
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
