#include <cstddef>
#include <cstdint>
#include <iostream>
#include <string>

#include "../cpp/search_request.hpp"

#define CHECK(condition) do { if (!(condition)) return false; } while (false)

static std::string request(const std::string& id, const std::string& mode,
                           const std::string& r, const std::string& first)
{
    std::string line = "SEARCH," + id + "," + mode + "," + r;
    for (std::size_t i = 0; i < FACE_EMBEDDING_DIMENSION; ++i)
    {
        line += ",";
        line += i == 0 ? first : "0";
    }
    return line;
}

static bool rejected(const std::string& line, std::size_t gallery_count,
                     RequestErrorCode code, std::uint64_t id)
{
    SearchRequest output;
    output.request_id = 99;
    output.mode = RequestMode::EXACT;
    output.r = 7;
    output.values[0] = 42.0;
    output.values[127] = -3.0;
    RequestParseError error;
    CHECK(!parse_search_request(line.data(), line.size(), gallery_count,
                                output, &error));
    CHECK(error.code == code && error.request_id_or_0 == id);
    CHECK(output.request_id == 99 && output.mode == RequestMode::EXACT &&
          output.r == 7 && output.values[0] == 42.0 &&
          output.values[127] == -3.0);
    return true;
}

static bool request01()
{
    SearchRequest output;
    RequestParseError error;
    const std::string line = request("7", "LSH", "1", "1");
    CHECK(parse_search_request(line.data(), line.size(), 3, output, &error));
    CHECK(output.request_id == 7 && output.mode == RequestMode::LSH &&
          output.r == 1 && output.values[0] == 1.0 &&
          output.values[127] == 0.0 && error.code == RequestErrorCode::NONE);

    const std::string exact = request("18446744073709551615", "EXACT", "0", "-1e+0");
    CHECK(parse_search_request(exact.data(), exact.size(), 0, output, &error));
    CHECK(output.request_id == 18446744073709551615ULL &&
          output.mode == RequestMode::EXACT && output.r == 0 &&
          output.values[0] == -1.0);
    return true;
}

static bool request02()
{
    const std::string valid = request("7", "LSH", "1", "1");
    CHECK(rejected(valid.substr(0, valid.size() - 2), 3,
                   RequestErrorCode::BAD_REQUEST, 7));
    CHECK(rejected(valid + ",person-id", 3,
                   RequestErrorCode::BAD_REQUEST, 7));
    CHECK(rejected("FIND" + valid.substr(6), 3,
                   RequestErrorCode::BAD_REQUEST, 7));
    CHECK(rejected(request("0", "LSH", "1", "1"), 3,
                   RequestErrorCode::BAD_REQUEST, 0));
    CHECK(rejected(request("18446744073709551616", "LSH", "1", "1"), 3,
                   RequestErrorCode::BAD_REQUEST, 0));
    CHECK(rejected(request("x", "LSH", "1", "1"), 3,
                   RequestErrorCode::BAD_REQUEST, 0));
    return true;
}

static bool request03()
{
    CHECK(rejected(request("7", "APPROX", "1", "1"), 3,
                   RequestErrorCode::BAD_MODE, 7));
    CHECK(rejected(request("7", "LSH", "4", "1"), 3,
                   RequestErrorCode::BAD_RESULT_COUNT, 7));
    CHECK(rejected(request("7", "LSH", "-1", "1"), 3,
                   RequestErrorCode::BAD_RESULT_COUNT, 7));
    CHECK(rejected(request("7", "LSH", "18446744073709551616", "1"), 3,
                   RequestErrorCode::BAD_RESULT_COUNT, 7));
    CHECK(rejected(request("7", "APPROX", "4", "1"), 3,
                   RequestErrorCode::BAD_MODE, 7));
    return true;
}

static bool request04()
{
    const char* bad[] = {"nan", "Inf", "1e309", "1e-400", "1e200", "0x1p0",
                         "1e", "1e+", " 1", "1 ", "1,2", ".", "+"};
    for (std::size_t i = 0; i < sizeof(bad) / sizeof(bad[0]); ++i)
    {
        const RequestErrorCode expected = i == 10
            ? RequestErrorCode::BAD_REQUEST : RequestErrorCode::BAD_VECTOR;
        CHECK(rejected(request("7", "EXACT", "1", bad[i]), 3, expected, 7));
    }
    CHECK(rejected(request("7", "EXACT", "1", "0"), 3,
                   RequestErrorCode::BAD_VECTOR, 7));
    return true;
}

static bool request05()
{
    SearchRequest output;
    RequestParseError error;
    const std::string line = request("8", "LSH", "2", "+.5e1");
    CHECK(parse_search_request(line.data(), line.size(), 3, output, &error));
    CHECK(output.request_id == 8 && output.values[0] == 5.0);
    const std::string cr = line + "\r";
    CHECK(parse_search_request(cr.data(), cr.size(), 3, output, &error));
    CHECK(output.request_id == 8);
    return true;
}

static bool request06()
{
    const std::string prefix = "SEARCH,7,LSH,1,";
    std::string suffix;
    for (std::size_t i = 1; i < FACE_EMBEDDING_DIMENSION; ++i)
    {
        suffix += ",0";
    }
    const std::size_t first_length = 4095 - prefix.size() - suffix.size();
    const std::string first(first_length - 1, '0');
    const std::string boundary = prefix + first + "1" + suffix;
    CHECK(boundary.size() == 4095);
    SearchRequest output;
    RequestParseError error;
    CHECK(parse_search_request(boundary.data(), boundary.size(), 3,
                               output, &error));
    CHECK(output.values[0] == 1.0);
    CHECK(rejected(prefix + "0" + first + "1" + suffix, 3,
                   RequestErrorCode::BAD_REQUEST, 7));
    return true;
}

static bool request07()
{
    std::string line = request("7", "LSH", "1", "1");
    line[18] = '\0';
    CHECK(rejected(line, 3, RequestErrorCode::BAD_REQUEST, 7));
    line = request("7", "LSH", "1", "1");
    line[18] = static_cast<char>(0xff);
    CHECK(rejected(line, 3, RequestErrorCode::BAD_REQUEST, 7));
    line = request("7", "LSH", "1", "1");
    line[18] = '\r';
    CHECK(rejected(line, 3, RequestErrorCode::BAD_REQUEST, 7));
    SearchRequest output;
    RequestParseError error;
    CHECK(!parse_search_request(nullptr, 0, 3, output, &error));
    CHECK(error.code == RequestErrorCode::BAD_REQUEST &&
          error.request_id_or_0 == 0);
    return true;
}

int main()
{
    struct Case { const char* name; bool (*run)(); };
    const Case cases[] = {
        {"REQ-01", request01}, {"REQ-02", request02},
        {"REQ-03", request03}, {"REQ-04", request04},
        {"REQ-05", request05}, {"REQ-06", request06},
        {"REQ-07", request07}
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
