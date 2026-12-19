#ifndef SFR_RAW_GROUP_HPP
#define SFR_RAW_GROUP_HPP

#include <cstddef>
#include <string>

#include "predicted_components.hpp"
#include "search.hpp"

enum class GroupStatus
{
    AVAILABLE,
    NO_HIT,
    MISSING_TAU
};

struct RawGroupResult
{
    DynamicArray<std::string> face_ids;
    GroupStatus status = GroupStatus::NO_HIT;
};

enum class ResolveGroupError
{
    NONE,
    NOT_READY,
    INVALID_CONFIGURATION,
    INVALID_TOP_HIT,
    STALE_COMPONENTS,
    CORRUPT_COMPONENT,
    INVALID_GALLERY,
    RESOURCE_FAILURE
};

bool resolve_raw_group(const SearchResult& search,
                       const DynamicArray<GalleryRecord>& gallery,
                       const LshIndex& index,
                       PredictedComponents& components,
                       const std::string& manifest_key,
                       bool tau_supplied, double tau,
                       RawGroupResult& output, ResolveGroupError* error);

#endif
