#include <cmath>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <limits>
#include <string>

#include "../cpp/response_protocol.hpp"

#define CHECK(condition) do { if (!(condition)) return false; } while (false)

static std::string face_id(std::size_t number)
{
    std::string id(64, '0');
    const char* hex = "0123456789abcdef";
    for (std::size_t position = 64; number != 0 && position != 0;)
    {
        --position;
        id[position] = hex[number & 15];
        number >>= 4;
    }
    return id;
}

static bool gallery_of(std::size_t count, DynamicArray<GalleryRecord>& gallery)
{
    for (std::size_t i = 0; i < count; ++i)
    {
        GalleryRecord record;
        record.face_id = face_id(i);
        record.embedding[0] = 1.0;
        if (!gallery.push_back(record))
        {
            return false;
        }
    }
    return true;
}

static SearchRequest request(RequestMode mode, std::size_t r)
{
    SearchRequest item;
    item.request_id = 7;
    item.mode = mode;
    item.r = r;
    item.values[0] = 1.0;
    return item;
}

static SearchResult search(RequestMode mode, std::size_t gallery_count)
{
    SearchResult result;
    result.candidate_count = mode == RequestMode::EXACT ? gallery_count : 2;
    result.comparison_count = result.candidate_count;
    result.k = mode == RequestMode::EXACT ? 0 : 4;
    result.l = mode == RequestMode::EXACT ? 0 : 2;
    return result;
}

static bool response01()
{
    DynamicArray<GalleryRecord> gallery;
    CHECK(gallery_of(3, gallery));
    SearchRequest input = request(RequestMode::LSH, 2);
    SearchResult result = search(RequestMode::LSH, 3);
    CHECK(result.ranked.push_back({1.0, 1}));
    CHECK(result.ranked.push_back({0.5, 0}));
    RawGroupResult group;
    group.status = GroupStatus::AVAILABLE;
    CHECK(group.face_ids.push_back(face_id(0)));
    CHECK(group.face_ids.push_back(face_id(1)));
    std::string output = "old";
    ResponseEncodeError error = ResponseEncodeError::INVALID_INPUT;
    CHECK(encode_result(input, result, group, gallery, 123, output, &error));
    CHECK(error == ResponseEncodeError::NONE);
    const std::string expected =
        "RESULT,7,LSH,4,2,2,2,123,2,2\n"
        "MATCH," + face_id(1) + ",1\n" +
        "MATCH," + face_id(0) + ",0.5\n" +
        "PHOTO," + face_id(0) + "\n" +
        "PHOTO," + face_id(1) + "\n" +
        "END,7\n";
    CHECK(output == expected);
    return true;
}

static bool response02()
{
    DynamicArray<GalleryRecord> gallery;
    CHECK(gallery_of(2, gallery));
    SearchRequest input = request(RequestMode::EXACT, 1);
    SearchResult result = search(RequestMode::EXACT, 2);
    CHECK(result.ranked.push_back({-1.0, 0}));
    RawGroupResult group;
    group.status = GroupStatus::MISSING_TAU;
    std::string output;
    ResponseEncodeError error = ResponseEncodeError::NONE;
    CHECK(encode_result(input, result, group, gallery, 0, output, &error));
    CHECK(output == "RESULT,7,EXACT,0,0,2,2,0,1,0\nMATCH," +
                    face_id(0) + ",-1\nEND,7\n");
    return true;
}

static bool response03()
{
    DynamicArray<GalleryRecord> gallery;
    CHECK(gallery_of(2, gallery));
    SearchRequest input = request(RequestMode::LSH, 1);
    SearchResult result = search(RequestMode::LSH, 2);
    result.candidate_count = 0;
    result.comparison_count = 0;
    RawGroupResult group;
    group.status = GroupStatus::NO_HIT;
    std::string output;
    ResponseEncodeError error = ResponseEncodeError::NONE;
    CHECK(encode_result(input, result, group, gallery, 5, output, &error));
    CHECK(output == "RESULT,7,LSH,4,2,0,0,5,0,0\nEND,7\n");
    return true;
}

static bool response04()
{
    DynamicArray<GalleryRecord> gallery;
    CHECK(gallery_of(1000, gallery));
    SearchRequest input = request(RequestMode::LSH, 1);
    SearchResult result = search(RequestMode::LSH, 1000);
    CHECK(result.ranked.push_back({1.0, 500}));
    RawGroupResult group;
    group.status = GroupStatus::AVAILABLE;
    for (std::size_t i = 0; i < gallery.size(); ++i)
    {
        CHECK(group.face_ids.push_back(face_id(i)));
    }
    std::string output;
    ResponseEncodeError error = ResponseEncodeError::NONE;
    CHECK(encode_result(input, result, group, gallery, 999, output, &error));
    CHECK(output.find("RESULT,7,LSH,4,2,2,2,999,1,1000\n") == 0);
    CHECK(output.find("PHOTO," + face_id(0) + "\n") <
          output.find("PHOTO," + face_id(999) + "\n"));
    CHECK(output.find("PHOTO," + face_id(999) + "\nEND,7\n") != std::string::npos);
    std::size_t lines = 0;
    for (std::size_t i = 0; i < output.size(); ++i)
    {
        lines += output[i] == '\n' ? 1 : 0;
    }
    CHECK(lines == 1003);
    return true;
}

static bool response05()
{
    DynamicArray<GalleryRecord> gallery;
    CHECK(gallery_of(3, gallery));
    SearchRequest input = request(RequestMode::LSH, 2);
    SearchResult result = search(RequestMode::LSH, 3);
    RawGroupResult group;
    group.status = GroupStatus::MISSING_TAU;
    std::string output = "prior";
    ResponseEncodeError error = ResponseEncodeError::NONE;
    CHECK(result.ranked.push_back({1.0, 3}));
    CHECK(!encode_result(input, result, group, gallery, 1, output, &error));
    CHECK(error == ResponseEncodeError::INVALID_INPUT && output == "prior");
    result.ranked.clear();
    CHECK(result.ranked.push_back({std::numeric_limits<double>::quiet_NaN(), 0}));
    CHECK(!encode_result(input, result, group, gallery, 1, output, &error));
    CHECK(output == "prior");
    result.ranked.clear();
    CHECK(result.ranked.push_back({1.0, 0}));
    CHECK(result.ranked.push_back({0.5, 0}));
    CHECK(!encode_result(input, result, group, gallery, 1, output, &error));
    CHECK(output == "prior");
    result.ranked.clear();
    CHECK(result.ranked.push_back({1.0, 1}));
    group.status = GroupStatus::AVAILABLE;
    CHECK(group.face_ids.push_back(face_id(2)));
    CHECK(!encode_result(input, result, group, gallery, 1, output, &error));
    CHECK(output == "prior");
    group.face_ids.clear();
    CHECK(group.face_ids.push_back(face_id(2)));
    CHECK(group.face_ids.push_back(face_id(1)));
    CHECK(!encode_result(input, result, group, gallery, 1, output, &error));
    CHECK(output == "prior");
    group.face_ids.clear();
    CHECK(group.face_ids.push_back(face_id(1)));
    CHECK(group.face_ids.push_back(face_id(1)));
    CHECK(!encode_result(input, result, group, gallery, 1, output, &error));
    CHECK(output == "prior");
    group.face_ids.clear();
    CHECK(group.face_ids.push_back(face_id(4)));
    CHECK(!encode_result(input, result, group, gallery, 1, output, &error));
    CHECK(output == "prior");
    group.face_ids.clear();
    group.status = GroupStatus::MISSING_TAU;
    result.ranked.get(0)->score = 1.1;
    CHECK(!encode_result(input, result, group, gallery, 1, output, &error));
    CHECK(output == "prior");
    return true;
}

static bool response06()
{
    DynamicArray<GalleryRecord> gallery;
    CHECK(gallery_of(2, gallery));
    SearchRequest input = request(RequestMode::EXACT, 1);
    SearchResult result = search(RequestMode::EXACT, 2);
    CHECK(result.ranked.push_back({1.0, 0}));
    RawGroupResult group;
    group.status = GroupStatus::MISSING_TAU;
    std::string output = "prior";
    ResponseEncodeError error = ResponseEncodeError::NONE;
    result.k = 4;
    CHECK(!encode_result(input, result, group, gallery, 1, output, &error));
    CHECK(error == ResponseEncodeError::INVALID_INPUT && output == "prior");
    result.k = 0;
    result.candidate_count = 1;
    CHECK(!encode_result(input, result, group, gallery, 1, output, &error));
    CHECK(output == "prior");
    input.request_id = 0;
    CHECK(!encode_result(input, result, group, gallery, 1, output, &error));
    CHECK(output == "prior");
    return true;
}

static bool response07()
{
    std::string output = "prior";
    ResponseEncodeError error = ResponseEncodeError::NONE;
    CHECK(encode_error(0, ProtocolErrorCode::BAD_REQUEST, output, &error));
    CHECK(output == "ERROR,0,BAD_REQUEST\n" && error == ResponseEncodeError::NONE);
    CHECK(encode_error(7, ProtocolErrorCode::BAD_VECTOR, output, &error));
    CHECK(output == "ERROR,7,BAD_VECTOR\n");
    CHECK(encode_error(7, ProtocolErrorCode::BAD_MODE, output, &error));
    CHECK(output == "ERROR,7,BAD_MODE\n");
    CHECK(encode_error(7, ProtocolErrorCode::BAD_RESULT_COUNT, output, &error));
    CHECK(output == "ERROR,7,BAD_RESULT_COUNT\n");
    CHECK(encode_error(7, ProtocolErrorCode::SEARCH_FAILED, output, &error));
    CHECK(output == "ERROR,7,SEARCH_FAILED\n");
    CHECK(!encode_error(7, static_cast<ProtocolErrorCode>(100), output, &error));
    CHECK(error == ResponseEncodeError::INVALID_INPUT &&
          output == "ERROR,7,SEARCH_FAILED\n");
    CHECK(!encode_error(0, ProtocolErrorCode::SEARCH_FAILED, output, &error));
    CHECK(error == ResponseEncodeError::INVALID_INPUT &&
          output == "ERROR,7,SEARCH_FAILED\n");
    return true;
}

int main()
{
    struct Case { const char* name; bool (*run)(); };
    const Case cases[] = {
        {"RESP-01", response01}, {"RESP-02", response02},
        {"RESP-03", response03}, {"RESP-04", response04},
        {"RESP-05", response05}, {"RESP-06", response06},
        {"RESP-07", response07}
    };
    for (std::size_t i = 0; i < sizeof(cases) / sizeof(cases[0]); ++i)
    {
        if (!cases[i].run())
        {
            std::cout << "FAIL " << cases[i].name << '\n';
            return 1;
        }
        std::cout << "PASS " << cases[i].name << '\n';
    }
    return 0;
}
