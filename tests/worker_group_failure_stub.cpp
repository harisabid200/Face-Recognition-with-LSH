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

bool PredictedComponents::ready() const noexcept
{
    return false;
}

bool PredictedComponents::matches_key(const std::string&,
                                      const LshIndex&, double) const noexcept
{
    return false;
}

bool PredictedComponents::component_root(std::size_t, std::size_t*) noexcept
{
    return false;
}
