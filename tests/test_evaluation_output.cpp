#include <cstddef>
#include <cstdint>
#include <iostream>
#include <sstream>
#include <string>

#include "../cpp/evaluation_output.hpp"
#include "../cpp/gallery_storage.hpp"

#define CHECK(condition) do { if (!(condition)) return false; } while (false)

static bool fixture(DynamicArray<GalleryRecord>& gallery, LshIndex& index)
{
    GalleryRecord record;
    record.face_id =
        "0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d";
    record.embedding[0] = 1.0;
    if (!gallery.reserve(2) || !gallery.push_back(record))
    {
        return false;
    }
    return index.build(gallery, 1, 1, 7, nullptr);
}

static bool eval30_index_row()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    CHECK(fixture(gallery, index));
    LshIndexStorage index_bytes = {};
    GalleryStorage gallery_bytes = {};
    CHECK(index.accounted_storage(&index_bytes));
    CHECK(accounted_gallery_storage(gallery, &gallery_bytes));

    std::string actual("old value");
    CHECK(encode_evaluation_index(index, gallery, actual));
    std::ostringstream expected;
    expected << "SFRMEASURE,1\nINDEX,1,1,7,1," << index.build_nanoseconds()
             << ',' << index_bytes.hyperplane_bytes
             << ',' << index_bytes.table_object_bytes
             << ',' << index_bytes.slot_bytes
             << ',' << index_bytes.node_bytes
             << ',' << index_bytes.key_bytes
             << ',' << index_bytes.bucket_bytes
             << ',' << index_bytes.total_bytes
             << ',' << gallery_bytes.record_slot_bytes
             << ',' << gallery_bytes.embedding_slot_bytes
             << ',' << gallery_bytes.metadata_slot_bytes
             << ',' << gallery_bytes.logical_face_id_chars << '\n';
    CHECK(actual == expected.str());
    CHECK(actual.find('\r') == std::string::npos);
    return true;
}

static bool eval30_index_rejection()
{
    DynamicArray<GalleryRecord> gallery;
    LshIndex index;
    std::string output("keep");
    CHECK(!encode_evaluation_index(index, gallery, output));
    CHECK(output == "keep");
    CHECK(fixture(gallery, index));
    DynamicArray<GalleryRecord> empty;
    CHECK(!encode_evaluation_index(index, empty, output));
    CHECK(output == "keep");
    return true;
}

static bool eval30_query_row()
{
    std::string output("keep");
    CHECK(encode_evaluation_query(1, RequestMode::LSH, 0, output));
    CHECK(output == "QUERY,1,LSH,0\n");
    CHECK(encode_evaluation_query(UINT64_MAX, RequestMode::EXACT, 72, output));
    CHECK(output == "QUERY,18446744073709551615,EXACT,72\n");
    return true;
}

static bool eval30_query_rejection()
{
    std::string output("keep");
    CHECK(!encode_evaluation_query(0, RequestMode::LSH, 4, output));
    CHECK(output == "keep");
    CHECK(!encode_evaluation_query(2, static_cast<RequestMode>(42), 4, output));
    CHECK(output == "keep");
    return true;
}

int main()
{
    typedef bool (*Test)();
    const Test cases[] = {eval30_index_row, eval30_index_rejection,
                          eval30_query_row, eval30_query_rejection};
    const char* names[] = {"EVAL-30 index row", "EVAL-30 index rejection",
                           "EVAL-30 query row", "EVAL-30 query rejection"};
    int passed = 0;
    for (std::size_t i = 0; i < 4; ++i)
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
    std::cout << passed << "/4 passed\n";
    return passed == 4 ? 0 : 1;
}
