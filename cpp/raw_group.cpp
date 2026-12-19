#include "raw_group.hpp"

#include <cstddef>
#include <utility>

static bool fail_resolution(ResolveGroupError* error,
                            ResolveGroupError reason)
{
    if (error != nullptr)
    {
        *error = reason;
    }
    return false;
}

bool resolve_raw_group(const SearchResult& search,
                       const DynamicArray<GalleryRecord>& gallery,
                       const LshIndex& index,
                       PredictedComponents& components,
                       const std::string& manifest_key,
                       bool tau_supplied, double tau,
                       RawGroupResult& output, ResolveGroupError* error)
{
    if (error != nullptr)
    {
        *error = ResolveGroupError::NONE;
    }
    if (!index.ready())
    {
        return fail_resolution(error, ResolveGroupError::NOT_READY);
    }
    if (gallery.size() != index.gallery_count())
    {
        return fail_resolution(error, ResolveGroupError::INVALID_CONFIGURATION);
    }

    try
    {
        RawGroupResult replacement;
        if (search.ranked.size() == 0)
        {
            replacement.status = GroupStatus::NO_HIT;
            output = std::move(replacement);
            return true;
        }
        const std::size_t top_index = search.ranked.get(0)->record_index;
        if (top_index >= gallery.size())
        {
            return fail_resolution(error, ResolveGroupError::INVALID_TOP_HIT);
        }
        if (!tau_supplied)
        {
            replacement.status = GroupStatus::MISSING_TAU;
            output = std::move(replacement);
            return true;
        }
        if (!components.ready())
        {
            return fail_resolution(error, ResolveGroupError::NOT_READY);
        }
        if (!components.matches_key(manifest_key, index, tau))
        {
            return fail_resolution(error, ResolveGroupError::STALE_COMPONENTS);
        }
        std::size_t top_root = 0;
        if (!components.component_root(top_index, &top_root))
        {
            return fail_resolution(error, ResolveGroupError::CORRUPT_COMPONENT);
        }
        for (std::size_t i = 0; i < gallery.size(); ++i)
        {
            std::size_t root = 0;
            if (!components.component_root(i, &root))
            {
                return fail_resolution(error, ResolveGroupError::CORRUPT_COMPONENT);
            }
            if (root != top_root)
            {
                continue;
            }
            const GalleryRecord& record = *gallery.get(i);
            if (!valid_gallery_record(record))
            {
                return fail_resolution(error, ResolveGroupError::INVALID_GALLERY);
            }
            if (!replacement.face_ids.push_back(record.face_id))
            {
                return fail_resolution(error, ResolveGroupError::RESOURCE_FAILURE);
            }
        }
        if (replacement.face_ids.size() == 0)
        {
            return fail_resolution(error, ResolveGroupError::CORRUPT_COMPONENT);
        }
        replacement.status = GroupStatus::AVAILABLE;
        output = std::move(replacement);
        return true;
    }
    catch (...)
    {
        return fail_resolution(error, ResolveGroupError::RESOURCE_FAILURE);
    }
}
