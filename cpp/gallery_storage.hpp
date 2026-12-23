#ifndef SFR_GALLERY_STORAGE_HPP
#define SFR_GALLERY_STORAGE_HPP

#include <cstddef>
#include <limits>

#include "gallery_record.hpp"
#include "../templates/dynamic_array.hpp"

struct GalleryStorage
{
    std::size_t record_count;
    std::size_t record_capacity;
    std::size_t record_slot_bytes;
    std::size_t embedding_slot_bytes;
    std::size_t metadata_slot_bytes;
    std::size_t logical_face_id_chars;
};

// Counts the gallery's custom array capacity. String heap allocations are opaque.
inline bool accounted_gallery_storage(
    const DynamicArray<GalleryRecord>& gallery,
    GalleryStorage* output) noexcept
{
    if (output == nullptr)
    {
        return false;
    }
    const std::size_t maximum = std::numeric_limits<std::size_t>::max();
    const std::size_t capacity = gallery.capacity();
    const std::size_t embedding_width =
        FACE_EMBEDDING_DIMENSION * sizeof(double);
    if (capacity > maximum / sizeof(GalleryRecord) ||
        capacity > maximum / embedding_width)
    {
        return false;
    }
    GalleryStorage replacement = {};
    replacement.record_count = gallery.size();
    replacement.record_capacity = capacity;
    replacement.record_slot_bytes = capacity * sizeof(GalleryRecord);
    replacement.embedding_slot_bytes = capacity * embedding_width;
    replacement.metadata_slot_bytes =
        replacement.record_slot_bytes - replacement.embedding_slot_bytes;
    for (std::size_t i = 0; i < gallery.size(); ++i)
    {
        const std::size_t length = gallery.get(i)->face_id.size();
        if (length > maximum - replacement.logical_face_id_chars)
        {
            return false;
        }
        replacement.logical_face_id_chars += length;
    }
    *output = replacement;
    return true;
}

#endif
