#include <cstddef>
#include <iostream>
#include <limits>

#include "../cpp/search.hpp"

#define CHECK(condition) do { if (!(condition)) return false; } while (false)

static bool fixture(DynamicArray<GalleryRecord>& gallery, LshIndex& index)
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
    DynamicArray<Hyperplane> normals;
    Hyperplane first, second;
    first.component[0] = 1.0;
    second.component[1] = -1.0;
    if (!normals.push_back(first) || !normals.push_back(second))
    {
        return false;
    }
    LshIndexError error = LshIndexError::NONE;
    return index.test_build_with_normals(gallery, 1, 2, 17, normals, &error);
}

static bool query01()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CHECK(fixture(gallery, index));
    CandidateCollector collector;
    CandidateError candidate_error = CandidateError::NONE;
    CHECK(collector.initialize(3, &candidate_error));
    SearchResult result;
    result.algorithm_ns = std::numeric_limits<std::uint64_t>::max();
    SearchError error = SearchError::NONE;
    CHECK(search_lsh(gallery, index, collector, gallery.get(0)->embedding,
                     128, 3, result, &error));
    CHECK(result.bucket_entries_visited == 5);
    CHECK(result.candidate_count == 3 && result.comparison_count == 3);
    CHECK(result.k == 1 && result.l == 2 && result.seed == 17);
    CHECK(result.algorithm_ns != std::numeric_limits<std::uint64_t>::max());
    CHECK(result.ranked.size() == 3);
    return true;
}

static bool query02()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CHECK(fixture(gallery, index));
    CandidateCollector collector;
    CandidateError candidate_error = CandidateError::NONE;
    CHECK(collector.initialize(3, &candidate_error));
    SearchResult result;
    SearchError error = SearchError::NONE;
    CHECK(search_lsh(gallery, index, collector, gallery.get(0)->embedding,
                     128, 9, result, &error));
    CHECK(result.ranked.size() == 3);
    CHECK(result.ranked.get(0)->record_index == 0);
    CHECK(result.ranked.get(1)->record_index == 1);
    CHECK(result.ranked.get(2)->record_index == 2);
    CHECK(result.ranked.get(0)->score == 1.0);
    CHECK(result.ranked.get(1)->score == 1.0);
    CHECK(result.ranked.get(2)->score == 0.0);
    CHECK(search_lsh(gallery, index, collector, gallery.get(0)->embedding,
                     128, 0, result, &error));
    CHECK(result.ranked.size() == 0 && result.comparison_count == 3);
    return true;
}

static bool query06()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CHECK(fixture(gallery, index));
    CandidateCollector collector;
    CandidateError candidate_error = CandidateError::NONE;
    CHECK(collector.initialize(3, &candidate_error));
    SearchResult result;
    SearchError error = SearchError::NONE;
    CHECK(search_lsh(gallery, index, collector, gallery.get(0)->embedding,
                     128, 2, result, &error));
    CHECK(result.ranked.size() == 2);
    CHECK(search_lsh(gallery, index, collector, gallery.get(0)->embedding,
                     128, 2, result, &error));
    CHECK(result.ranked.size() == 2);
    CHECK(result.ranked.get(0)->record_index == 0);
    CHECK(result.ranked.get(1)->record_index == 1);
    return true;
}

static bool query07()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CHECK(fixture(gallery, index));
    CandidateCollector collector;
    CandidateError candidate_error = CandidateError::NONE;
    CHECK(collector.initialize(3, &candidate_error));
    SearchResult result;
    result.candidate_count = 77;
    result.algorithm_ns = 123;
    SearchError error = SearchError::NONE;
    CHECK(!search_lsh(gallery, index, collector, gallery.get(0)->embedding,
                      127, 2, result, &error));
    CHECK(error == SearchError::INVALID_QUERY && result.candidate_count == 77);
    CHECK(result.algorithm_ns == 123);
    return true;
}

static bool query08()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CHECK(fixture(gallery, index));
    CandidateCollector collector;
    CandidateError candidate_error = CandidateError::NONE;
    CHECK(collector.initialize(3, &candidate_error));
    SearchResult result;
    result.comparison_count = 77;
    SearchError error = SearchError::NONE;
    double query[FACE_EMBEDDING_DIMENSION] = {};
    query[0] = std::numeric_limits<double>::quiet_NaN();
    CHECK(!search_lsh(gallery, index, collector, query,
                      128, 2, result, &error));
    CHECK(error == SearchError::INVALID_QUERY && result.comparison_count == 77);
    return true;
}

static bool rank01()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CHECK(fixture(gallery, index));
    CandidateCollector collector;
    CandidateError candidate_error = CandidateError::NONE;
    CHECK(collector.initialize(3, &candidate_error));
    CHECK(index.test_insert_bucket_index(0, gallery.get(0)->embedding, 128, 99));
    SearchResult result;
    result.candidate_count = 77;
    SearchError error = SearchError::NONE;
    CHECK(!search_lsh(gallery, index, collector, gallery.get(0)->embedding,
                      128, 2, result, &error));
    CHECK(error == SearchError::INVALID_BUCKET_INDEX);
    CHECK(result.candidate_count == 77);
    return true;
}

static bool rank02()
{
    DynamicArray<GalleryRecord> gallery;
    GalleryRecord record;
    record.face_id =
        "0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d";
    record.embedding[0] = 1.0;
    CHECK(gallery.push_back(record));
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
    CHECK(collector.initialize(1, &candidate_error));
    double query[FACE_EMBEDDING_DIMENSION] = {};
    query[0] = -1.0;
    SearchResult result;
    SearchError error = SearchError::NONE;
    CHECK(search_lsh(gallery, index, collector, query, 128, 5, result, &error));
    CHECK(result.ranked.size() == 0 && result.candidate_count == 0);
    CHECK(result.comparison_count == 0 && result.bucket_entries_visited == 0);
    return true;
}

static bool eval26_lsh_scratch()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CHECK(fixture(gallery, index));
    CandidateCollector collector;
    CHECK(collector.initialize(3, nullptr));
    SearchResult result;
    CHECK(search_lsh(gallery, index, collector, gallery.get(0)->embedding,
                     128, 3, result, nullptr));
    const std::size_t expected =
        collector.stamp_capacity() * sizeof(std::size_t) +
        4 * sizeof(std::size_t) + 8 * sizeof(ScoreEntry);
    CHECK(result.candidate_count == 3);
    CHECK(result.scratch_capacity_bytes == expected);
    return true;
}

int main()
{
    typedef bool (*Test)();
    const Test cases[] = {query01, query02, query06, query07, query08, rank01,
                          rank02, eval26_lsh_scratch};
    const char* names[] = {"QUERY-01", "QUERY-02", "QUERY-06",
                           "QUERY-07", "QUERY-08", "RANK-01", "RANK-02",
                           "EVAL-26 LSH scratch"};
    int passed = 0;
    for (std::size_t i = 0; i < 8; ++i)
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
    std::cout << passed << "/8 passed\n";
    return passed == 8 ? 0 : 1;
}
