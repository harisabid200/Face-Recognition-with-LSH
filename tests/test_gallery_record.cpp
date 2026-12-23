#include <cmath>
#include <cstddef>
#include <iostream>
#include <limits>
#include <string>

#include "../cpp/gallery_record.hpp"
#include "../cpp/gallery_storage.hpp"
#include "../templates/dynamic_array.hpp"

#define CHECK(condition) do { if (!(condition)) return false; } while (false)

static const char* fixture_face_id =
    "0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d";

static bool rec01()
{
    GalleryRecord record;
    CHECK(record.face_id.empty());
    CHECK(sizeof(record.embedding) / sizeof(record.embedding[0]) == 128);
    for (std::size_t i = 0; i < 128; ++i)
    {
        CHECK(record.embedding[i] == 0.0);
    }
    CHECK(!valid_gallery_record(record));
    return true;
}

static bool rec02()
{
    GalleryRecord record;
    record.face_id = fixture_face_id;
    for (std::size_t i = 0; i < 128; ++i)
    {
        record.embedding[i] = static_cast<double>(i) / 8.0;
    }
    CHECK(valid_gallery_record(record));
    record.embedding[0] = std::numeric_limits<double>::max();
    record.embedding[127] = std::numeric_limits<double>::min();
    CHECK(valid_gallery_record(record));
    return true;
}

static bool rec03()
{
    GalleryRecord record;
    record.face_id = fixture_face_id;
    CHECK(valid_gallery_record(record));

    record.face_id.pop_back();
    CHECK(!valid_gallery_record(record));
    record.face_id = std::string(fixture_face_id) + "0";
    CHECK(!valid_gallery_record(record));
    record.face_id = fixture_face_id;
    record.face_id[0] = 'A';
    CHECK(!valid_gallery_record(record));
    record.face_id[0] = 'g';
    CHECK(!valid_gallery_record(record));
    record.face_id[0] = '\0';
    CHECK(!valid_gallery_record(record));
    record.face_id[0] = static_cast<char>(0x80);
    CHECK(!valid_gallery_record(record));
    return true;
}

static bool rec04()
{
    GalleryRecord record;
    record.face_id = fixture_face_id;
    CHECK(valid_gallery_record(record));
    record.embedding[63] = std::numeric_limits<double>::infinity();
    CHECK(!valid_gallery_record(record));
    record.embedding[63] = -std::numeric_limits<double>::infinity();
    CHECK(!valid_gallery_record(record));
    record.embedding[63] = std::numeric_limits<double>::quiet_NaN();
    CHECK(!valid_gallery_record(record));
    return true;
}

static bool rec05()
{
    GalleryRecord first;
    first.face_id = fixture_face_id;
    for (std::size_t i = 0; i < 128; ++i)
    {
        first.embedding[i] = static_cast<double>(i) + 2.0;
    }
    GalleryRecord second = first;
    second.face_id[0] = 'f';
    for (std::size_t i = 0; i < 128; ++i)
    {
        second.embedding[i] = -static_cast<double>(i) - 3.0;
    }
    CHECK(valid_gallery_record(first) && valid_gallery_record(second));

    DynamicArray<GalleryRecord> gallery;
    CHECK(gallery.push_back(first));
    CHECK(gallery.push_back(second));
    CHECK(gallery.size() == 2);
    CHECK(gallery.get(0)->face_id == first.face_id);
    CHECK(gallery.get(1)->face_id == second.face_id);
    for (std::size_t i = 0; i < 128; ++i)
    {
        CHECK(gallery.get(0)->embedding[i] == static_cast<double>(i) + 2.0);
        CHECK(gallery.get(1)->embedding[i] == -static_cast<double>(i) - 3.0);
    }

    DynamicArray<GalleryRecord> copy(gallery);
    copy.get(0)->face_id[0] = 'e';
    copy.get(0)->embedding[127] = 4.0;
    CHECK(gallery.get(0)->face_id[0] == '0');
    CHECK(gallery.get(0)->embedding[127] == 129.0);
    return true;
}

static bool eval26_gallery_storage()
{
    DynamicArray<GalleryRecord> gallery;
    GalleryStorage bytes = {};
    CHECK(!accounted_gallery_storage(gallery, nullptr));
    CHECK(accounted_gallery_storage(gallery, &bytes));
    CHECK(bytes.record_count == 0 && bytes.record_capacity == 0);
    CHECK(bytes.record_slot_bytes == 0 && bytes.logical_face_id_chars == 0);

    CHECK(gallery.reserve(4));
    GalleryRecord first;
    first.face_id = fixture_face_id;
    CHECK(gallery.push_back(first));
    CHECK(gallery.push_back(first));
    CHECK(accounted_gallery_storage(gallery, &bytes));
    CHECK(bytes.record_count == 2 && bytes.record_capacity == 4);
    CHECK(bytes.record_slot_bytes == 4 * sizeof(GalleryRecord));
    CHECK(bytes.embedding_slot_bytes == 4 * 128 * sizeof(double));
    CHECK(bytes.metadata_slot_bytes ==
          4 * (sizeof(GalleryRecord) - 128 * sizeof(double)));
    CHECK(bytes.logical_face_id_chars == 128);
    gallery.clear();
    CHECK(accounted_gallery_storage(gallery, &bytes));
    CHECK(bytes.record_count == 0 && bytes.record_capacity == 4);
    CHECK(bytes.record_slot_bytes == 4 * sizeof(GalleryRecord));
    CHECK(bytes.logical_face_id_chars == 0);
    return true;
}

int main()
{
    typedef bool (*Test)();
    const Test cases[] = {rec01, rec02, rec03, rec04, rec05,
                          eval26_gallery_storage};
    const char* names[] = {"REC-01", "REC-02", "REC-03", "REC-04", "REC-05",
                           "EVAL-26 gallery storage"};
    int passed = 0;
    for (std::size_t i = 0; i < 6; ++i)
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
    std::cout << passed << "/6 passed\n";
    return passed == 6 ? 0 : 1;
}
