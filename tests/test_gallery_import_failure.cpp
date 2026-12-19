#include <cstddef>
#include <iostream>
#include <new>
#include <sstream>
#include <string>

static bool fail_next_array_allocation = false;
static bool fail_next_hash_allocation = false;

static void* test_array_allocate(std::size_t bytes)
{
    if (fail_next_array_allocation)
    {
        fail_next_array_allocation = false;
        throw 17;
    }
    return ::operator new(bytes);
}

static void* test_hash_allocate(std::size_t bytes)
{
    if (fail_next_hash_allocation)
    {
        fail_next_hash_allocation = false;
        throw 18;
    }
    return ::operator new(bytes);
}

#define SFR_DA_ALLOCATE(bytes) test_array_allocate(bytes)
#define SFR_HASH_ALLOCATE(bytes) test_hash_allocate(bytes)
#include "../cpp/gallery_import.cpp"

static bool unchanged(const DynamicArray<GalleryRecord>& gallery)
{
    return gallery.size() == 1 &&
           gallery.get(0)->face_id ==
               "0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d" &&
           gallery.get(0)->embedding[0] == 42.0;
}

int main()
{
    DynamicArray<GalleryRecord> gallery;
    GalleryRecord previous;
    previous.face_id =
        "0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d";
    previous.embedding[0] = 42.0;
    if (!gallery.push_back(previous))
    {
        return 1;
    }

    std::string text = "SFRGALLERY,1,128,1\n";
    text += "1a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d";
    for (std::size_t i = 0; i < 128; ++i)
    {
        text += ",1";
    }
    text += '\n';

    GalleryImportError error = GalleryImportError::NONE;
    fail_next_hash_allocation = true;
    std::istringstream hash_input(text);
    if (import_gallery(hash_input, gallery, &error) ||
        error != GalleryImportError::RESOURCE_FAILURE || !unchanged(gallery))
    {
        std::cout << "FAIL IMP-09 hash allocation\n";
        return 1;
    }

    error = GalleryImportError::NONE;
    fail_next_array_allocation = true;
    std::istringstream array_input(text);
    if (import_gallery(array_input, gallery, &error) ||
        error != GalleryImportError::RESOURCE_FAILURE || !unchanged(gallery))
    {
        std::cout << "FAIL IMP-09 array allocation\n";
        return 1;
    }

    std::cout << "PASS IMP-09\n";
    return 0;
}
