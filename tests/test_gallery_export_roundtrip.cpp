#include <cmath>
#include <iostream>
#include <limits>
#include <string>

#include "../cpp/gallery_import.hpp"

int main()
{
    DynamicArray<GalleryRecord> gallery;
    GalleryImportError error = GalleryImportError::NONE;
    if (!import_gallery(std::cin, gallery, &error) || gallery.size() != 2)
    {
        std::cerr << "CSV import failed or accepted count changed\n";
        return 1;
    }

    const GalleryRecord* first = gallery.get(0);
    const GalleryRecord* third = gallery.get(1);
    if (first == nullptr || third == nullptr ||
        first->face_id != "0a7182b6fd76437338dc45e94c83c73d6140e103759683c670ba836d7191a42d" ||
        third->face_id != "07515d6f3c3a857c50175b28bb6abe83d20f2625991a8e4e6e9c251be2415f77")
    {
        std::cerr << "Face ID or gallery order changed\n";
        return 1;
    }

    if (first->embedding[0] != std::numeric_limits<double>::max() ||
        first->embedding[1] != std::numeric_limits<double>::denorm_min() ||
        first->embedding[2] != 0.0 || !std::signbit(first->embedding[2]) ||
        first->embedding[3] != 3.141592653589793 ||
        third->embedding[0] != -1e-300)
    {
        std::cerr << "Binary64 boundary value changed\n";
        return 1;
    }

    for (std::size_t index = 4; index < 128; ++index)
    {
        if (first->embedding[index] != 0.0)
        {
            std::cerr << "First embedding value changed\n";
            return 1;
        }
    }
    for (std::size_t index = 1; index < 128; ++index)
    {
        if (third->embedding[index] != 1.0)
        {
            std::cerr << "Third embedding value changed\n";
            return 1;
        }
    }

    std::cout << "DATA-08 C++ importer round trip passed\n";
    return 0;
}
