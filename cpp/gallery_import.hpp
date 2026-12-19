#ifndef SFR_GALLERY_IMPORT_HPP
#define SFR_GALLERY_IMPORT_HPP

#include <iostream>

#include "gallery_record.hpp"
#include "../templates/dynamic_array.hpp"

enum class GalleryImportError
{
    NONE,
    INVALID_HEADER,
    INVALID_ROW,
    DUPLICATE_FACE_ID,
    READ_FAILURE,
    RESOURCE_FAILURE
};

// Replaces gallery only after the entire D-038 stream has been validated.
bool import_gallery(std::istream& input,
                    DynamicArray<GalleryRecord>& gallery,
                    GalleryImportError* error);

#endif
