#ifndef SFR_UNION_FIND_HPP
#define SFR_UNION_FIND_HPP

#include <cstddef>
#include <utility>

#include "dynamic_array.hpp"

class UnionFind
{
public:
    UnionFind() noexcept : parent_(), root_size_(), component_count_(0)
    {
    }

    UnionFind(const UnionFind&) = delete;
    UnionFind& operator=(const UnionFind&) = delete;

    UnionFind(UnionFind&& other) noexcept
        : parent_(std::move(other.parent_)),
          root_size_(std::move(other.root_size_)),
          component_count_(other.component_count_)
    {
        other.component_count_ = 0;
    }

    UnionFind& operator=(UnionFind&& other) noexcept
    {
        if (this != &other)
        {
            parent_ = std::move(other.parent_);
            root_size_ = std::move(other.root_size_);
            component_count_ = other.component_count_;
            other.component_count_ = 0;
        }
        return *this;
    }

    bool reset(std::size_t count)
    {
        DynamicArray<std::size_t> new_parent, new_size;
        if (!new_parent.reserve(count) || !new_size.reserve(count))
        {
            return false;
        }
        for (std::size_t i = 0; i < count; ++i)
        {
            const std::size_t one = 1;
            if (!new_parent.push_back(i) || !new_size.push_back(one))
            {
                return false;
            }
        }
        parent_ = std::move(new_parent);
        root_size_ = std::move(new_size);
        component_count_ = count;
        return true;
    }

    bool find(std::size_t index, std::size_t* root)
    {
        if (root == nullptr || index >= parent_.size())
        {
            return false;
        }

        std::size_t current = index;
        while (*parent_.get(current) != current)
        {
            current = *parent_.get(current);
        }
        const std::size_t result = current;

        current = index;
        while (*parent_.get(current) != current)
        {
            const std::size_t next = *parent_.get(current);
            *parent_.get(current) = result;
            current = next;
        }
        *root = result;
        return true;
    }

    bool unite(std::size_t a, std::size_t b)
    {
        if (a >= parent_.size() || b >= parent_.size())
        {
            return false;
        }
        std::size_t root_a = 0, root_b = 0;
        find(a, &root_a);
        find(b, &root_b);
        if (root_a == root_b)
        {
            return true;
        }

        const std::size_t size_a = *root_size_.get(root_a);
        const std::size_t size_b = *root_size_.get(root_b);
        if (size_a < size_b || (size_a == size_b && root_a > root_b))
        {
            const std::size_t saved = root_a;
            root_a = root_b;
            root_b = saved;
        }
        *parent_.get(root_b) = root_a;
        *root_size_.get(root_a) += *root_size_.get(root_b);
        --component_count_;
        return true;
    }

    bool component_size(std::size_t index, std::size_t* count)
    {
        if (count == nullptr || index >= parent_.size())
        {
            return false;
        }
        std::size_t root = 0;
        find(index, &root);
        *count = *root_size_.get(root);
        return true;
    }

    std::size_t element_count() const noexcept { return parent_.size(); }
    std::size_t component_count() const noexcept { return component_count_; }

    void clear() noexcept
    {
        parent_.clear();
        root_size_.clear();
        component_count_ = 0;
    }

#ifdef SFR_UF_TEST_ACCESS
    std::size_t test_parent(std::size_t index) const noexcept
    {
        return index < parent_.size() ? *parent_.get(index) : parent_.size();
    }
#endif

private:
    DynamicArray<std::size_t> parent_;
    DynamicArray<std::size_t> root_size_;
    std::size_t component_count_;
};

#endif
