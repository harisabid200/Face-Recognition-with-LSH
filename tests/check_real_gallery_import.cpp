#include <iostream>

#include "../cpp/gallery_import.hpp"

int main()
{
    DynamicArray<GalleryRecord> gallery;
    GalleryImportError error = GalleryImportError::NONE;
    if (!import_gallery(std::cin, gallery, &error) || gallery.size() == 0)
    {
        std::cerr << "gallery import failed\n";
        return 1;
    }

    const GalleryRecord* first = gallery.get(0);
    const GalleryRecord* last = gallery.get(gallery.size() - 1);
    if (first == nullptr || last == nullptr)
    {
        std::cerr << "gallery record access failed\n";
        return 1;
    }

    std::cout << "SFRIMPORT," << gallery.size() << ','
              << first->face_id << ',' << last->face_id << '\n';
    return 0;
}
