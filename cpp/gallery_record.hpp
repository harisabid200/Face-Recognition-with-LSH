#ifndef SFR_GALLERY_RECORD_HPP
#define SFR_GALLERY_RECORD_HPP

#include <cmath>
#include <cstddef>
#include <string>

constexpr std::size_t FACE_EMBEDDING_DIMENSION = 128;

// One accepted gallery image. Person IDs and image paths stay outside C++.
struct GalleryRecord
{
    std::string face_id;
    double embedding[FACE_EMBEDDING_DIMENSION] = {};
};

// Checks one record. CSV shape, duplicate IDs and row count are importer checks.
inline bool valid_gallery_record(const GalleryRecord& record)
{
    if (record.face_id.size() != 64)
    {
        return false;
    }

    for (std::size_t i = 0; i < record.face_id.size(); ++i)
    {
        const char character = record.face_id[i];
        const bool decimal_digit = character >= '0' && character <= '9';
        const bool lower_hex_letter = character >= 'a' && character <= 'f';
        if (!decimal_digit && !lower_hex_letter)
        {
            return false;
        }
    }

    for (std::size_t i = 0; i < FACE_EMBEDDING_DIMENSION; ++i)
    {
        if (!std::isfinite(record.embedding[i]))
        {
            return false;
        }
    }

    return true;
}

#endif
