#include "../cpp/predicted_components.hpp"

// Test link substitute: a requested component build fails after valid startup.
PredictedComponents::PredictedComponents() noexcept
{
}

bool PredictedComponents::build(const DynamicArray<GalleryRecord>&,
                                const LshIndex&, const std::string&,
                                double, GroupBuildError* error)
{
    if (error != nullptr)
    {
        *error = GroupBuildError::RESOURCE_FAILURE;
    }
    return false;
}

void PredictedComponents::clear_for_missing_tau() noexcept
{
}
