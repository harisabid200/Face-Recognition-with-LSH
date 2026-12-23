#include "evaluation_output.hpp"

#include <cstddef>
#include <cstdint>
#include <string>
#include <utility>

#include "gallery_storage.hpp"

static void append_unsigned(std::string& output, std::uint64_t value)
{
    char digits[20];
    std::size_t length = 0;
    do
    {
        digits[length] = static_cast<char>('0' + value % 10);
        ++length;
        value /= 10;
    }
    while (value != 0);
    while (length != 0)
    {
        --length;
        output.push_back(digits[length]);
    }
}

static void append_field(std::string& output, std::uint64_t value)
{
    output.push_back(',');
    append_unsigned(output, value);
}

bool encode_evaluation_index(const LshIndex& index,
                             const DynamicArray<GalleryRecord>& gallery,
                             std::string& output)
{
    if (!index.ready() || index.gallery_count() != gallery.size())
    {
        return false;
    }
    LshIndexStorage index_bytes = {};
    GalleryStorage gallery_bytes = {};
    if (!index.accounted_storage(&index_bytes) ||
        !accounted_gallery_storage(gallery, &gallery_bytes))
    {
        return false;
    }
    try
    {
        std::string replacement("SFRMEASURE,1\nINDEX");
        append_field(replacement, index.k());
        append_field(replacement, index.l());
        append_field(replacement, index.seed());
        append_field(replacement, index.gallery_count());
        append_field(replacement, index.build_nanoseconds());
        append_field(replacement, index_bytes.hyperplane_bytes);
        append_field(replacement, index_bytes.table_object_bytes);
        append_field(replacement, index_bytes.slot_bytes);
        append_field(replacement, index_bytes.node_bytes);
        append_field(replacement, index_bytes.key_bytes);
        append_field(replacement, index_bytes.bucket_bytes);
        append_field(replacement, index_bytes.total_bytes);
        append_field(replacement, gallery_bytes.record_slot_bytes);
        append_field(replacement, gallery_bytes.embedding_slot_bytes);
        append_field(replacement, gallery_bytes.metadata_slot_bytes);
        append_field(replacement, gallery_bytes.logical_face_id_chars);
        replacement.push_back('\n');
        output = std::move(replacement);
        return true;
    }
    catch (...)
    {
        return false;
    }
}

bool encode_evaluation_query(std::uint64_t request_id, RequestMode mode,
                             std::size_t scratch_capacity_bytes,
                             std::string& output)
{
    if (request_id == 0 || (mode != RequestMode::LSH && mode != RequestMode::EXACT))
    {
        return false;
    }
    try
    {
        std::string replacement("QUERY");
        append_field(replacement, request_id);
        replacement += mode == RequestMode::LSH ? ",LSH" : ",EXACT";
        append_field(replacement, scratch_capacity_bytes);
        replacement.push_back('\n');
        output = std::move(replacement);
        return true;
    }
    catch (...)
    {
        return false;
    }
}
