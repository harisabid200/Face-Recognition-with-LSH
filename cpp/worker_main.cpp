#include <cstddef>
#include <cstdint>
#include <cmath>
#include <fstream>
#include <iostream>
#include <limits>
#include <sstream>
#include <string>

#include "gallery_import.hpp"
#include "lsh_index.hpp"
#include "predicted_components.hpp"

struct WorkerOptions
{
    const char* gallery_path;
    std::size_t k;
    std::size_t l;
    std::uint64_t seed;
    double tau;
    const char* gallery_key;
    bool has_gallery;
    bool has_k;
    bool has_l;
    bool has_seed;
    bool has_tau;
    bool has_gallery_key;

    WorkerOptions()
        : gallery_path(nullptr), k(0), l(0), seed(0), tau(0.0),
          gallery_key(nullptr), has_gallery(false), has_k(false),
          has_l(false), has_seed(false), has_tau(false), has_gallery_key(false)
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
    if (options == nullptr || (argc != 9 && argc != 13))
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
        else
        {
            return false;
        }
    }
    return options->has_gallery && options->has_k && options->has_l &&
           options->has_seed && options->has_tau == options->has_gallery_key;
}

// Only QUIT is supported in this bounded startup task. SEARCH follows later.
static bool read_bounded_line(char* line, bool* too_long)
{
    std::size_t length = 0;
    *too_long = false;
    char next = '\0';
    while (std::cin.get(next))
    {
        if (next == '\n')
        {
            if (length != 0 && line[length - 1] == '\r')
            {
                --length;
            }
            for (std::size_t i = 0; i < length; ++i)
            {
                const unsigned char byte = static_cast<unsigned char>(line[i]);
                if (byte < 32 || byte > 126)
                {
                    *too_long = true;
                }
            }
            line[length] = '\0';
            return true;
        }
        if (length < 4095 && !*too_long)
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
    if (options.has_tau)
    {
        GroupBuildError group_error = GroupBuildError::NONE;
        bool built = false;
        try
        {
            const std::string manifest_key(options.gallery_key);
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

    std::cout << "READY,1," << gallery.size() << '\n' << std::flush;
    char line[4096];
    bool too_long = false;
    while (read_bounded_line(line, &too_long))
    {
        if (!too_long && same_text(line, "QUIT"))
        {
            std::cout << "BYE,1\n" << std::flush;
            return 0;
        }
        std::cout << "ERROR,0,BAD_REQUEST\n" << std::flush;
    }
    std::cerr << "worker input ended before QUIT\n";
    return 1;
}
