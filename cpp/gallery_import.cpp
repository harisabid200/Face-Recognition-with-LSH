#include "gallery_import.hpp"

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <locale>
#include <sstream>
#include <string>
#include <utility>

#include "../templates/hash_table.hpp"

static bool fail_import(GalleryImportError* error, GalleryImportError reason)
{
    if (error != nullptr)
    {
        *error = reason;
    }
    return false;
}

// A complete line must end in LF. CR and extended bytes are not in D-038.
static bool read_ascii_line(std::istream& input, std::string& line)
{
    line.clear();
    char character = 0;
    while (input.get(character))
    {
        const unsigned char byte = static_cast<unsigned char>(character);
        if (byte == 10)
        {
            return true;
        }
        if (byte == 13 || byte > 127)
        {
            return false;
        }
        line += character;
    }
    return false;
}

static bool parse_count(const std::string& header, std::size_t* count)
{
    const std::string prefix = "SFRGALLERY,1,128,";
    if (header.size() <= prefix.size() ||
        header.compare(0, prefix.size(), prefix) != 0)
    {
        return false;
    }

    std::size_t parsed = 0;
    const std::size_t maximum = std::numeric_limits<std::size_t>::max();
    for (std::size_t i = prefix.size(); i < header.size(); ++i)
    {
        const char character = header[i];
        if (character < '0' || character > '9')
        {
            return false;
        }
        const std::size_t digit = static_cast<std::size_t>(character - '0');
        if (parsed > (maximum - digit) / 10)
        {
            return false;
        }
        parsed = parsed * 10 + digit;
    }
    *count = parsed;
    return true;
}

static bool parse_decimal(const std::string& token, double* value)
{
    if (token.empty())
    {
        return false;
    }

    bool nonzero_mantissa = false;
    bool in_exponent = false;
    for (std::size_t i = 0; i < token.size(); ++i)
    {
        const char character = token[i];
        if (character == 'e' || character == 'E')
        {
            in_exponent = true;
        }
        else if (character >= '1' && character <= '9' && !in_exponent)
        {
            nonzero_mantissa = true;
        }
        const bool digit = character >= '0' && character <= '9';
        if (!digit && character != '+' && character != '-' &&
            character != '.' && character != 'e' && character != 'E')
        {
            return false;
        }
    }

    std::istringstream parser(token);
    parser.imbue(std::locale::classic());
    double parsed = 0.0;
    parser >> parsed;
    if (!parser || !parser.eof() || !std::isfinite(parsed))
    {
        return false;
    }
    if (parsed == 0.0 && nonzero_mantissa)
    {
        return false;
    }
    *value = parsed;
    return true;
}

static bool parse_row(const std::string& line, GalleryRecord* record)
{
    const std::size_t first_comma = line.find(',');
    if (first_comma != 64)
    {
        return false;
    }
    record->face_id = line.substr(0, first_comma);

    std::size_t start = first_comma + 1;
    for (std::size_t i = 0; i < FACE_EMBEDDING_DIMENSION; ++i)
    {
        const std::size_t comma = line.find(',', start);
        if ((i + 1 < FACE_EMBEDDING_DIMENSION && comma == std::string::npos) ||
            (i + 1 == FACE_EMBEDDING_DIMENSION && comma != std::string::npos))
        {
            return false;
        }
        const std::size_t end = comma == std::string::npos ? line.size() : comma;
        if (!parse_decimal(line.substr(start, end - start), &record->embedding[i]))
        {
            return false;
        }
        start = end + 1;
    }
    return valid_gallery_record(*record);
}

static std::uint8_t hex_digit(char character)
{
    if (character >= '0' && character <= '9')
    {
        return static_cast<std::uint8_t>(character - '0');
    }
    return static_cast<std::uint8_t>(character - 'a' + 10);
}

static bool make_face_key(const std::string& face_id, SignatureKey* key)
{
    std::uint8_t bytes[32];
    for (std::size_t i = 0; i < 32; ++i)
    {
        const std::uint8_t high = hex_digit(face_id[i * 2]);
        const std::uint8_t low = hex_digit(face_id[i * 2 + 1]);
        bytes[i] = static_cast<std::uint8_t>(high * 16 + low);
    }
    return key->assign(256, bytes, 32);
}

bool import_gallery(std::istream& input,
                    DynamicArray<GalleryRecord>& gallery,
                    GalleryImportError* error)
{
    if (error != nullptr)
    {
        *error = GalleryImportError::NONE;
    }

    try
    {
        std::string line;
        if (!read_ascii_line(input, line))
        {
            return fail_import(error, input.bad() ? GalleryImportError::READ_FAILURE
                                                  : GalleryImportError::INVALID_HEADER);
        }
        std::size_t expected = 0;
        if (!parse_count(line, &expected))
        {
            return fail_import(error, GalleryImportError::INVALID_HEADER);
        }

        DynamicArray<GalleryRecord> parsed;
        HashTable seen;
        for (std::size_t i = 0; i < expected; ++i)
        {
            if (!read_ascii_line(input, line))
            {
                return fail_import(error, input.bad() ? GalleryImportError::READ_FAILURE
                                                      : GalleryImportError::INVALID_ROW);
            }
            GalleryRecord record;
            if (!parse_row(line, &record))
            {
                return fail_import(error, GalleryImportError::INVALID_ROW);
            }
            SignatureKey key;
            if (!make_face_key(record.face_id, &key))
            {
                return fail_import(error, GalleryImportError::RESOURCE_FAILURE);
            }
            if (seen.find(key) != nullptr)
            {
                return fail_import(error, GalleryImportError::DUPLICATE_FACE_ID);
            }
            if (!seen.insert(key, i) || !parsed.push_back(record))
            {
                return fail_import(error, GalleryImportError::RESOURCE_FAILURE);
            }
        }

        char extra = 0;
        if (input.get(extra))
        {
            return fail_import(error, GalleryImportError::INVALID_ROW);
        }
        if (input.bad() || !input.eof())
        {
            return fail_import(error, GalleryImportError::READ_FAILURE);
        }

        gallery = std::move(parsed);
        return true;
    }
    catch (...)
    {
        return fail_import(error, input.bad() ? GalleryImportError::READ_FAILURE
                                              : GalleryImportError::RESOURCE_FAILURE);
    }
}
