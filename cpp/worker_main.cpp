#include <cstddef>
#include <cstdint>
#include <cmath>
#include <fstream>
#include <iostream>
#include <limits>
#include <sstream>
#include <string>
#include <stdio.h>
#include <io.h>
#include <fcntl.h>

#include "gallery_import.hpp"
#include "evaluation_output.hpp"
#include "lsh_index.hpp"
#include "predicted_components.hpp"
#include "search_executor.hpp"
#include "search_request.hpp"

// MinGW.org hides this approved CRT declaration under C++14 strict ANSI.
extern "C" int _fileno(FILE* stream);

struct WorkerOptions
{
    const char* gallery_path;
    std::size_t k;
    std::size_t l;
    std::uint64_t seed;
    double tau;
    const char* gallery_key;
    const char* evaluation_output_path;
    bool has_gallery;
    bool has_k;
    bool has_l;
    bool has_seed;
    bool has_tau;
    bool has_gallery_key;
    bool has_evaluation_output;

    WorkerOptions()
        : gallery_path(nullptr), k(0), l(0), seed(0), tau(0.0),
          gallery_key(nullptr), evaluation_output_path(nullptr),
          has_gallery(false), has_k(false),
          has_l(false), has_seed(false), has_tau(false),
          has_gallery_key(false), has_evaluation_output(false)
    {
    }
};

static bool same_text(const char* left, const char* right)
{
    if (left == nullptr || right == nullptr)
    {
        return false;
    }
    for (std::size_t i = 0;; ++i)
    {
        if (left[i] != right[i])
        {
            return false;
        }
        if (left[i] == '\0')
        {
            return true;
        }
    }
}

static bool parse_u64(const char* token, std::uint64_t* value)
{
    if (token == nullptr || token[0] == '\0' || value == nullptr)
    {
        return false;
    }
    std::uint64_t number = 0;
    const std::uint64_t maximum = std::numeric_limits<std::uint64_t>::max();
    for (std::size_t i = 0; token[i] != '\0'; ++i)
    {
        if (token[i] < '0' || token[i] > '9')
        {
            return false;
        }
        const std::uint64_t digit = static_cast<std::uint64_t>(token[i] - '0');
        if (number > (maximum - digit) / 10)
        {
            return false;
        }
        number = number * 10 + digit;
    }
    *value = number;
    return true;
}

static bool parse_size(const char* token, std::size_t* value)
{
    std::uint64_t number = 0;
    if (value == nullptr || !parse_u64(token, &number) || number == 0 ||
        number > std::numeric_limits<std::size_t>::max())
    {
        return false;
    }
    *value = static_cast<std::size_t>(number);
    return true;
}

static bool valid_gallery_key(const char* token)
{
    if (token == nullptr)
    {
        return false;
    }
    for (std::size_t i = 0; i < 64; ++i)
    {
        const char value = token[i];
        if (!((value >= '0' && value <= '9') ||
              (value >= 'a' && value <= 'f')))
        {
            return false;
        }
    }
    return token[64] == '\0';
}

static bool parse_tau(const char* token, double* value)
{
    if (token == nullptr || value == nullptr)
    {
        return false;
    }
    std::size_t position = token[0] == '-' ? 1 : 0;
    std::size_t digits = 0;
    int integer_magnitude = 0;
    bool any_nonzero = false;
    while (token[position] >= '0' && token[position] <= '9')
    {
        const int digit = token[position] - '0';
        if (digit != 0)
        {
            any_nonzero = true;
        }
        if (integer_magnitude <= 1)
        {
            integer_magnitude = integer_magnitude * 10 + digit;
        }
        ++position;
        ++digits;
    }
    if (digits == 0)
    {
        return false;
    }
    if (token[position] == '.')
    {
        ++position;
        std::size_t fraction_digits = 0;
        bool fraction_nonzero = false;
        while (token[position] >= '0' && token[position] <= '9')
        {
            if (token[position] != '0')
            {
                any_nonzero = true;
                fraction_nonzero = true;
            }
            ++position;
            ++fraction_digits;
        }
        if (fraction_digits == 0)
        {
            return false;
        }
        if (integer_magnitude == 1 && fraction_nonzero)
        {
            return false;
        }
    }
    if (token[position] != '\0' || integer_magnitude > 1)
    {
        return false;
    }

    std::istringstream input(token);
    double parsed = 0.0;
    input >> parsed;
    if (input.fail() || !input.eof() || !std::isfinite(parsed) ||
        parsed < -1.0 || parsed > 1.0 || (parsed == 0.0 && any_nonzero))
    {
        return false;
    }
    *value = parsed;
    return true;
}

static bool parse_options(int argc, char** argv, WorkerOptions* options)
{
    if (options == nullptr || (argc != 9 && argc != 11 &&
                               argc != 13 && argc != 15))
    {
        return false;
    }
    for (int i = 1; i < argc; i += 2)
    {
        const char* flag = argv[i];
        const char* value = argv[i + 1];
        if (same_text(flag, "--gallery"))
        {
            if (options->has_gallery || value == nullptr || value[0] == '\0')
            {
                return false;
            }
            options->gallery_path = value;
            options->has_gallery = true;
        }
        else if (same_text(flag, "--k"))
        {
            if (options->has_k || !parse_size(value, &options->k))
            {
                return false;
            }
            options->has_k = true;
        }
        else if (same_text(flag, "--l"))
        {
            if (options->has_l || !parse_size(value, &options->l))
            {
                return false;
            }
            options->has_l = true;
        }
        else if (same_text(flag, "--seed"))
        {
            if (options->has_seed || !parse_u64(value, &options->seed))
            {
                return false;
            }
            options->has_seed = true;
        }
        else if (same_text(flag, "--tau"))
        {
            if (options->has_tau || !parse_tau(value, &options->tau))
            {
                return false;
            }
            options->has_tau = true;
        }
        else if (same_text(flag, "--gallery-key"))
        {
            if (options->has_gallery_key || !valid_gallery_key(value))
            {
                return false;
            }
            options->gallery_key = value;
            options->has_gallery_key = true;
        }
        else if (same_text(flag, "--evaluation-output"))
        {
            if (options->has_evaluation_output ||
                value == nullptr || value[0] == '\0')
            {
                return false;
            }
            options->evaluation_output_path = value;
            options->has_evaluation_output = true;
        }
        else
        {
            return false;
        }
    }
    return options->has_gallery && options->has_k && options->has_l &&
           options->has_seed && options->has_tau == options->has_gallery_key;
}

// Read physical input bytes through LF. A rejected long line is drained so the
// next complete request starts at a clean boundary.
static bool read_bounded_line(char* line, std::size_t* content_length,
                              bool* too_long)
{
    std::size_t length = 0;
    *too_long = false;
    char next = '\0';
    while (std::cin.get(next))
    {
        if (next == '\n')
        {
            *content_length = length;
            return true;
        }
        if (length < 4095)
        {
            line[length] = next;
            ++length;
        }
        else
        {
            *too_long = true;
        }
    }
    return false;
}

static ProtocolErrorCode map_request_error(RequestErrorCode code)
{
    if (code == RequestErrorCode::BAD_MODE)
    {
        return ProtocolErrorCode::BAD_MODE;
    }
    if (code == RequestErrorCode::BAD_RESULT_COUNT)
    {
        return ProtocolErrorCode::BAD_RESULT_COUNT;
    }
    if (code == RequestErrorCode::BAD_VECTOR)
    {
        return ProtocolErrorCode::BAD_VECTOR;
    }
    return ProtocolErrorCode::BAD_REQUEST;
}

static bool send_error(std::uint64_t request_id, ProtocolErrorCode code)
{
    std::string frame;
    ResponseEncodeError response_error = ResponseEncodeError::NONE;
    if (!encode_error(request_id, code, frame, &response_error))
    {
        return false;
    }
    std::cout << frame << std::flush;
    return static_cast<bool>(std::cout);
}

int main(int argc, char** argv)
{
    WorkerOptions options;
    if (!parse_options(argc, argv, &options))
    {
        std::cerr << "invalid worker startup arguments\n";
        return 1;
    }

    std::ifstream input(options.gallery_path, std::ios::in | std::ios::binary);
    if (!input)
    {
        std::cerr << "cannot open gallery\n";
        return 1;
    }
    DynamicArray<GalleryRecord> gallery;
    GalleryImportError import_error = GalleryImportError::NONE;
    if (!import_gallery(input, gallery, &import_error))
    {
        std::cerr << "gallery import failed: " << static_cast<int>(import_error) << '\n';
        return 1;
    }
    input.close();

    LshIndex index;
    LshIndexError index_error = LshIndexError::NONE;
    if (!index.build(gallery, options.k, options.l, options.seed, &index_error))
    {
        std::cerr << "index build failed: " << static_cast<int>(index_error) << '\n';
        return 1;
    }

    PredictedComponents components;
    std::string manifest_key;
    if (options.has_tau)
    {
        GroupBuildError group_error = GroupBuildError::NONE;
        bool built = false;
        try
        {
            manifest_key = options.gallery_key;
            built = components.build(gallery, index, manifest_key,
                                     options.tau, &group_error);
        }
        catch (...)
        {
            std::cerr << "component build resource failure\n";
            return 1;
        }
        if (!built)
        {
            std::cerr << "component build failed: " << static_cast<int>(group_error) << '\n';
            return 1;
        }
    }
    else
    {
        components.clear_for_missing_tau();
    }

    CandidateCollector collector;
    CandidateError candidate_error = CandidateError::NONE;
    if (!collector.initialize(gallery.size(), &candidate_error))
    {
        std::cerr << "candidate collector initialization failed: "
                  << static_cast<int>(candidate_error) << '\n';
        return 1;
    }
    if (_setmode(_fileno(stdin), _O_BINARY) == -1)
    {
        std::cerr << "binary stdin initialization failed\n";
        return 1;
    }

    std::ofstream evaluation_output;
    if (options.has_evaluation_output)
    {
        std::ifstream existing(options.evaluation_output_path,
                               std::ios::in | std::ios::binary);
        if (existing)
        {
            std::cerr << "evaluation output already exists\n";
            return 1;
        }
        evaluation_output.open(options.evaluation_output_path,
                               std::ios::out | std::ios::app | std::ios::binary);
        std::string index_frame;
        if (!evaluation_output ||
            !encode_evaluation_index(index, gallery, index_frame))
        {
            std::cerr << "evaluation output initialization failed\n";
            return 1;
        }
        evaluation_output << index_frame << std::flush;
        if (!evaluation_output)
        {
            std::cerr << "evaluation index write failed\n";
            return 1;
        }
    }

    std::cout << "READY,1," << gallery.size() << '\n' << std::flush;
    if (!std::cout)
    {
        std::cerr << "worker output failed before request\n";
        return 1;
    }
    char line[4096];
    bool too_long = false;
    std::size_t content_length = 0;
    std::uint64_t last_request_id = 0;
    while (read_bounded_line(line, &content_length, &too_long))
    {
        if (!too_long &&
            ((content_length == 4 && line[0] == 'Q' && line[1] == 'U' &&
              line[2] == 'I' && line[3] == 'T') ||
             (content_length == 5 && line[0] == 'Q' && line[1] == 'U' &&
              line[2] == 'I' && line[3] == 'T' && line[4] == '\r')))
        {
            std::cout << "BYE,1\n" << std::flush;
            return std::cout ? 0 : 1;
        }

        SearchRequest request;
        RequestParseError request_error;
        // The parser rejects content_length 4096 before reading past the
        // retained 4095 bytes; its ID recovery is bounded to that prefix.
        const std::size_t parse_length = too_long ? 4096 : content_length;
        if (!parse_search_request(line, parse_length, gallery.size(),
                                  request, &request_error))
        {
            const std::uint64_t id = request_error.request_id_or_0;
            const ProtocolErrorCode code =
                id != 0 && id <= last_request_id
                    ? ProtocolErrorCode::BAD_REQUEST
                    : map_request_error(request_error.code);
            if (id > last_request_id)
            {
                last_request_id = id;
            }
            if (!send_error(id, code))
            {
                std::cerr << "worker error output failed\n";
                return 1;
            }
            continue;
        }
        if (request.request_id <= last_request_id)
        {
            if (!send_error(request.request_id, ProtocolErrorCode::BAD_REQUEST))
            {
                std::cerr << "worker duplicate-id output failed\n";
                return 1;
            }
            continue;
        }
        last_request_id = request.request_id;
        std::string frame;
        ExecuteStatus status = ExecuteStatus::FATAL_ERROR;
        std::size_t scratch_bytes = 0;
        if (!execute_search_request(request, gallery, index, collector,
                                    components, manifest_key, options.has_tau,
                                    options.tau, frame, &status,
                                    &scratch_bytes))
        {
            std::cerr << "worker search framing failed\n";
            return 1;
        }
        if (options.has_evaluation_output && status == ExecuteStatus::RESULT)
        {
            std::string query_frame;
            if (!encode_evaluation_query(request.request_id, request.mode,
                                         scratch_bytes, query_frame))
            {
                std::cerr << "evaluation query encoding failed\n";
                return 1;
            }
            evaluation_output << query_frame << std::flush;
            if (!evaluation_output)
            {
                std::cerr << "evaluation query write failed\n";
                return 1;
            }
        }
        std::cout << frame << std::flush;
        if (!std::cout)
        {
            std::cerr << "worker search output failed\n";
            return 1;
        }
    }
    std::cerr << "worker input ended before QUIT\n";
    return 1;
}
