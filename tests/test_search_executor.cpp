#include <cstddef>
#include <iostream>
#include <string>

#include "../cpp/search_executor.hpp"

#define CHECK(condition) do { if (!(condition)) return false; } while (false)

static const char* face_a =
    "0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d";
static const char* face_b =
    "1a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d";
static const char* face_c =
    "2a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d";

struct Fixture
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CandidateCollector collector;
    PredictedComponents components;
};

static bool setup(Fixture& fixture, bool with_tau)
{
    const char* ids[3] = {face_a, face_b, face_c};
    for (std::size_t i = 0; i < 3; ++i)
    {
        GalleryRecord record;
        record.face_id = ids[i];
        record.embedding[0] = i == 2 ? -1.0 : 1.0;
        if (!fixture.gallery.push_back(record))
        {
            return false;
        }
    }
    LshIndexError index_error = LshIndexError::NONE;
    CandidateError candidate_error = CandidateError::NONE;
    if (!fixture.index.build(fixture.gallery, 4, 2, 17, &index_error) ||
        !fixture.collector.initialize(fixture.gallery.size(),
                                      &candidate_error))
    {
        return false;
    }
    if (with_tau)
    {
        GroupBuildError group_error = GroupBuildError::NONE;
        if (!fixture.components.build(fixture.gallery, fixture.index,
                                      "fixture", 1.0, &group_error))
        {
            return false;
        }
    }
    return true;
}

static SearchRequest request(std::uint64_t id, RequestMode mode,
                             std::size_t r, double first)
{
    SearchRequest item;
    item.request_id = id;
    item.mode = mode;
    item.r = r;
    item.values[0] = first;
    return item;
}

static bool has(const std::string& output, const std::string& line)
{
    return output.find(line + "\n") != std::string::npos;
}

static bool valid_timing_header(const std::string& output)
{
    const std::size_t end = output.find('\n');
    if (end == std::string::npos)
    {
        return false;
    }
    std::size_t field = 0;
    std::size_t start = 0;
    for (std::size_t i = 0; i <= end; ++i)
    {
        if (i != end && output[i] != ',')
        {
            continue;
        }
        if (field == 7)
        {
            if (i == start)
            {
                return false;
            }
            for (std::size_t j = start; j < i; ++j)
            {
                if (output[j] < '0' || output[j] > '9')
                {
                    return false;
                }
            }
        }
        ++field;
        start = i + 1;
    }
    return field == 10;
}

static bool exec01()
{
    Fixture fixture;
    CHECK(setup(fixture, false));
    std::string output;
    ExecuteStatus status = ExecuteStatus::FATAL_ERROR;
    std::size_t scratch_bytes = 0;
    const SearchRequest exact = request(7, RequestMode::EXACT, 3, 1.0);
    CHECK(execute_search_request(exact, fixture.gallery, fixture.index,
                                 fixture.collector, fixture.components,
                                 "fixture", false, 0.0, output, &status,
                                 &scratch_bytes));
    CHECK(status == ExecuteStatus::RESULT);
    CHECK(scratch_bytes > 0);
    CHECK(output.find("RESULT,7,EXACT,0,0,3,3,") == 0);
    CHECK(valid_timing_header(output));
    CHECK(has(output, std::string("MATCH,") + face_a + ",1"));
    CHECK(has(output, std::string("MATCH,") + face_b + ",1"));
    CHECK(has(output, std::string("MATCH,") + face_c + ",-1"));
    CHECK(output.find("PHOTO,") == std::string::npos);
    CHECK(has(output, "END,7"));
    return true;
}

static bool exec02()
{
    Fixture fixture;
    CHECK(setup(fixture, true));
    std::string output;
    ExecuteStatus status = ExecuteStatus::FATAL_ERROR;
    const SearchRequest lsh = request(8, RequestMode::LSH, 3, 1.0);
    CHECK(execute_search_request(lsh, fixture.gallery, fixture.index,
                                 fixture.collector, fixture.components,
                                 "fixture", true, 1.0, output, &status));
    CHECK(status == ExecuteStatus::RESULT);
    CHECK(output.find("RESULT,8,LSH,4,2,2,2,") == 0);
    CHECK(valid_timing_header(output));
    CHECK(has(output, std::string("PHOTO,") + face_a));
    CHECK(has(output, std::string("PHOTO,") + face_b));
    CHECK(output.find(std::string("PHOTO,") + face_a) <
          output.find(std::string("PHOTO,") + face_b));
    CHECK(output.find(std::string("PHOTO,") + face_c) == std::string::npos);
    CHECK(has(output, "END,8"));
    const SearchRequest second_lsh = request(16, RequestMode::LSH, 1, -1.0);
    CHECK(execute_search_request(second_lsh, fixture.gallery, fixture.index,
                                 fixture.collector, fixture.components,
                                 "fixture", true, 1.0, output, &status));
    CHECK(status == ExecuteStatus::RESULT);
    CHECK(output.find("RESULT,16,LSH,4,2,1,1,") == 0);
    CHECK(has(output, std::string("MATCH,") + face_c + ",1"));
    CHECK(has(output, std::string("PHOTO,") + face_c));
    CHECK(output.find(std::string("MATCH,") + face_a) == std::string::npos);
    const SearchRequest exact = request(9, RequestMode::EXACT, 1, -1.0);
    CHECK(execute_search_request(exact, fixture.gallery, fixture.index,
                                 fixture.collector, fixture.components,
                                 "fixture", true, 1.0, output, &status));
    CHECK(output.find("RESULT,9,EXACT,0,0,3,3,") == 0);
    CHECK(has(output, std::string("PHOTO,") + face_c));
    CHECK(output.find(std::string("PHOTO,") + face_a) == std::string::npos);
    return true;
}

static bool exec03()
{
    Fixture fixture;
    CHECK(setup(fixture, false));
    std::string output;
    ExecuteStatus status = ExecuteStatus::FATAL_ERROR;
    const SearchRequest zero = request(10, RequestMode::LSH, 0, 1.0);
    CHECK(execute_search_request(zero, fixture.gallery, fixture.index,
                                 fixture.collector, fixture.components,
                                 "fixture", false, 0.0, output, &status));
    CHECK(status == ExecuteStatus::RESULT);
    CHECK(output.find("RESULT,10,LSH,4,2,2,2,") == 0);
    CHECK(output.find("MATCH,") == std::string::npos);
    CHECK(output.find("PHOTO,") == std::string::npos);
    CHECK(has(output, "END,10"));
    return true;
}

static bool exec04()
{
    Fixture fixture;
    CHECK(setup(fixture, true));
    std::string output = "old";
    ExecuteStatus status = ExecuteStatus::RESULT;
    std::size_t scratch_bytes = 77;
    const SearchRequest invalid = request(11, RequestMode::EXACT, 1, 0.0);
    CHECK(execute_search_request(invalid, fixture.gallery, fixture.index,
                                 fixture.collector, fixture.components,
                                 "fixture", true, 1.0, output, &status,
                                 &scratch_bytes));
    CHECK(status == ExecuteStatus::BAD_VECTOR);
    CHECK(scratch_bytes == 77);
    CHECK(output == "ERROR,11,BAD_VECTOR\n");
    const SearchRequest valid = request(12, RequestMode::EXACT, 1, 1.0);
    CHECK(execute_search_request(valid, fixture.gallery, fixture.index,
                                 fixture.collector, fixture.components,
                                 "stale", true, 1.0, output, &status));
    CHECK(status == ExecuteStatus::SEARCH_FAILED);
    CHECK(output == "ERROR,12,SEARCH_FAILED\n");
    return true;
}

static bool exec05()
{
    Fixture fixture;
    CHECK(setup(fixture, false));
    std::string output = "old";
    ExecuteStatus status = ExecuteStatus::RESULT;
    const SearchRequest invalid = request(0, RequestMode::LSH, 1, 1.0);
    CHECK(!execute_search_request(invalid, fixture.gallery, fixture.index,
                                  fixture.collector, fixture.components,
                                  "fixture", false, 0.0, output, &status));
    CHECK(status == ExecuteStatus::FATAL_ERROR && output == "old");
    const SearchRequest bad_mode =
        request(13, static_cast<RequestMode>(3), 1, 1.0);
    CHECK(execute_search_request(bad_mode, fixture.gallery, fixture.index,
                                 fixture.collector, fixture.components,
                                 "fixture", false, 0.0, output, &status));
    CHECK(status == ExecuteStatus::BAD_MODE);
    CHECK(output == "ERROR,13,BAD_MODE\n");
    return true;
}

static bool exec06()
{
    Fixture fixture;
    CHECK(setup(fixture, false));
    SearchRequest empty = request(14, RequestMode::LSH, 1, 0.0);
    bool found_empty_bucket = false;
    for (std::size_t dimension = 0;
         dimension < FACE_EMBEDDING_DIMENSION; ++dimension)
    {
        empty.values[dimension] = 1.0;
        SearchResult probe;
        SearchError error = SearchError::NONE;
        CHECK(search_lsh(fixture.gallery, fixture.index, fixture.collector,
                         empty.values, FACE_EMBEDDING_DIMENSION, 1,
                         probe, &error));
        if (probe.candidate_count == 0)
        {
            found_empty_bucket = true;
            break;
        }
        empty.values[dimension] = 0.0;
    }
    CHECK(found_empty_bucket);
    std::string output;
    ExecuteStatus status = ExecuteStatus::FATAL_ERROR;
    CHECK(execute_search_request(empty, fixture.gallery, fixture.index,
                                 fixture.collector, fixture.components,
                                 "fixture", false, 0.0, output, &status));
    CHECK(status == ExecuteStatus::RESULT);
    CHECK(output.find("RESULT,14,LSH,4,2,0,0,") == 0);
    CHECK(output.find("MATCH,") == std::string::npos);
    CHECK(output.find("PHOTO,") == std::string::npos);
    CHECK(has(output, "END,14"));
    empty.request_id = 15;
    empty.mode = RequestMode::EXACT;
    CHECK(execute_search_request(empty, fixture.gallery, fixture.index,
                                 fixture.collector, fixture.components,
                                 "fixture", false, 0.0, output, &status));
    CHECK(output.find("RESULT,15,EXACT,0,0,3,3,") == 0);
    CHECK(output.find("MATCH,") != std::string::npos);
    return true;
}

int main()
{
    bool (*cases[])() = {exec01, exec02, exec03, exec04, exec05,
                        exec06};
    const char* names[] = {"EXEC-01", "EXEC-02", "EXEC-03",
                           "EXEC-04", "EXEC-05", "EXEC-06"};
    for (std::size_t i = 0; i < 6; ++i)
    {
        if (!cases[i]())
        {
            std::cout << "FAIL " << names[i] << '\n';
            return 1;
        }
        std::cout << "PASS " << names[i] << '\n';
    }
    return 0;
}
