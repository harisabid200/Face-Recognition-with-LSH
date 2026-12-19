#include <cstddef>
#include <iostream>
#include <limits>
#include <sstream>
#include <string>

#include "../cpp/gallery_import.hpp"

#define CHECK(condition) do { if (!(condition)) return false; } while (false)

static const char* face_a =
    "0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d";
static const char* face_b =
    "1a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d";

static std::string row(const std::string& face_id, std::size_t values,
                       const std::string& token = "0")
{
    std::string text = face_id;
    for (std::size_t i = 0; i < values; ++i)
    {
        text += ',';
        text += token;
    }
    text += '\n';
    return text;
}

static bool import_text(const std::string& text,
                        DynamicArray<GalleryRecord>& gallery,
                        GalleryImportError* error)
{
    std::istringstream input(text);
    return import_gallery(input, gallery, error);
}

static bool imp01()
{
    DynamicArray<GalleryRecord> gallery;
    GalleryImportError error = GalleryImportError::INVALID_ROW;
    CHECK(import_text("SFRGALLERY,1,128,0\n", gallery, &error));
    CHECK(error == GalleryImportError::NONE && gallery.size() == 0);

    std::string text = "SFRGALLERY,1,128,2\n";
    text += row(face_a, 128, "1.25");
    text += row(face_b, 128, "-2.5");
    CHECK(import_text(text, gallery, &error));
    CHECK(error == GalleryImportError::NONE && gallery.size() == 2);
    CHECK(gallery.get(0)->face_id == face_a);
    CHECK(gallery.get(1)->face_id == face_b);
    for (std::size_t i = 0; i < 128; ++i)
    {
        CHECK(gallery.get(0)->embedding[i] == 1.25);
        CHECK(gallery.get(1)->embedding[i] == -2.5);
    }
    return true;
}

static bool imp02()
{
    DynamicArray<GalleryRecord> gallery;
    GalleryImportError error = GalleryImportError::NONE;
    CHECK(!import_text("SFRGALLERY,2,128,0\n", gallery, &error));
    CHECK(error == GalleryImportError::INVALID_HEADER);
    CHECK(!import_text("SFRGALLERY,1,127,0\n", gallery, &error));
    CHECK(error == GalleryImportError::INVALID_HEADER);
    CHECK(!import_text("SFRGALLERY,1,128,-1\n", gallery, &error));
    CHECK(error == GalleryImportError::INVALID_HEADER);
    CHECK(!import_text("SFRGALLERY,1,128,184467440737095516160\n", gallery, &error));
    CHECK(error == GalleryImportError::INVALID_HEADER);
    CHECK(!import_text("SFRGALLERY,1,128,1\n", gallery, &error));
    CHECK(error == GalleryImportError::INVALID_ROW);
    CHECK(!import_text("SFRGALLERY,1,128,0\n" + row(face_a, 128), gallery, &error));
    CHECK(error == GalleryImportError::INVALID_ROW);
    return true;
}

static bool imp03()
{
    DynamicArray<GalleryRecord> gallery;
    GalleryImportError error = GalleryImportError::NONE;
    CHECK(!import_text("SFRGALLERY,1,128,1\n" + row(face_a, 127), gallery, &error));
    CHECK(error == GalleryImportError::INVALID_ROW);
    CHECK(!import_text("SFRGALLERY,1,128,1\n" + row(face_a, 129), gallery, &error));
    CHECK(error == GalleryImportError::INVALID_ROW);
    std::string with_empty = row(face_a, 128);
    with_empty.replace(65, 1, "");
    CHECK(!import_text("SFRGALLERY,1,128,1\n" + with_empty, gallery, &error));
    CHECK(error == GalleryImportError::INVALID_ROW);
    return true;
}

static bool imp04()
{
    DynamicArray<GalleryRecord> gallery;
    GalleryImportError error = GalleryImportError::NONE;
    CHECK(!import_text("SFRGALLERY,1,128,1\n" + row("bad", 128), gallery, &error));
    CHECK(error == GalleryImportError::INVALID_ROW);
    std::string text = "SFRGALLERY,1,128,2\n";
    text += row(face_a, 128);
    text += row(face_a, 128);
    CHECK(!import_text(text, gallery, &error));
    CHECK(error == GalleryImportError::DUPLICATE_FACE_ID);
    return true;
}

static bool imp05()
{
    DynamicArray<GalleryRecord> gallery;
    GalleryImportError error = GalleryImportError::NONE;
    const char* bad_tokens[] = {"nan", "inf", "1e309", "1e-400", "1x", " 1", "1 ", "1e+"};
    for (std::size_t i = 0; i < 8; ++i)
    {
        CHECK(!import_text("SFRGALLERY,1,128,1\n" + row(face_a, 128, bad_tokens[i]),
                           gallery, &error));
        CHECK(error == GalleryImportError::INVALID_ROW);
    }
    return true;
}

static bool imp06()
{
    DynamicArray<GalleryRecord> gallery;
    GalleryImportError error = GalleryImportError::INVALID_ROW;
    std::string data = face_a;
    data += ",1.7976931348623157e+308";
    data += ",4.9406564584124654e-324";
    data += ",-0";
    for (std::size_t i = 3; i < 128; ++i)
    {
        data += ",0";
    }
    data += '\n';
    CHECK(import_text("SFRGALLERY,1,128,1\n" + data, gallery, &error));
    CHECK(error == GalleryImportError::NONE && gallery.size() == 1);
    CHECK(gallery.get(0)->embedding[0] == std::numeric_limits<double>::max());
    CHECK(gallery.get(0)->embedding[1] == std::numeric_limits<double>::denorm_min());
    CHECK(gallery.get(0)->embedding[2] == 0.0);
    return true;
}

static bool imp07()
{
    DynamicArray<GalleryRecord> gallery;
    GalleryImportError error = GalleryImportError::NONE;
    CHECK(!import_text("SFRGALLERY,1,128,0\r\n", gallery, &error));
    CHECK(error == GalleryImportError::INVALID_HEADER);
    CHECK(!import_text("SFRGALLERY,1,128,0", gallery, &error));
    CHECK(error == GalleryImportError::INVALID_HEADER);
    std::string non_ascii = "SFRGALLERY,1,128,0\n";
    non_ascii[0] = static_cast<char>(0x80);
    CHECK(!import_text(non_ascii, gallery, &error));
    CHECK(error == GalleryImportError::INVALID_HEADER);
    std::string row_without_lf = row(face_a, 128);
    row_without_lf.pop_back();
    CHECK(!import_text("SFRGALLERY,1,128,1\n" + row_without_lf,
                       gallery, &error));
    CHECK(error == GalleryImportError::INVALID_ROW);
    return true;
}

static bool imp08()
{
    DynamicArray<GalleryRecord> gallery;
    GalleryRecord previous;
    previous.face_id = face_b;
    previous.embedding[0] = 42.0;
    CHECK(gallery.push_back(previous));

    GalleryImportError error = GalleryImportError::NONE;
    std::string text = "SFRGALLERY,1,128,2\n";
    text += row(face_a, 128);
    text += row(face_a, 128);
    CHECK(!import_text(text, gallery, &error));
    CHECK(error == GalleryImportError::DUPLICATE_FACE_ID);
    CHECK(gallery.size() == 1);
    CHECK(gallery.get(0)->face_id == face_b);
    CHECK(gallery.get(0)->embedding[0] == 42.0);

    std::istringstream failed("SFRGALLERY,1,128,0\n");
    failed.setstate(std::ios::badbit);
    CHECK(!import_gallery(failed, gallery, &error));
    CHECK(error == GalleryImportError::READ_FAILURE);
    CHECK(gallery.size() == 1 && gallery.get(0)->face_id == face_b);
    return true;
}

int main()
{
    typedef bool (*Test)();
    const Test cases[] = {imp01, imp02, imp03, imp04, imp05, imp06, imp07, imp08};
    const char* names[] = {"IMP-01", "IMP-02", "IMP-03", "IMP-04",
                           "IMP-05", "IMP-06", "IMP-07", "IMP-08"};
    int passed = 0;
    for (std::size_t i = 0; i < 8; ++i)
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
    std::cout << passed << "/8 passed\n";
    return passed == 8 ? 0 : 1;
}
