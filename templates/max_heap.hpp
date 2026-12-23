#ifndef SFR_MAX_HEAP_HPP
#define SFR_MAX_HEAP_HPP

#include <cmath>
#include <cstddef>
#include <utility>

#include "dynamic_array.hpp"

struct ScoreEntry
{
    double score;
    std::size_t record_index;
};

class MaxHeap
{
public:
    MaxHeap() noexcept : entries_(), heap_size_(0)
    {
    }

    MaxHeap(const MaxHeap&) = delete;
    MaxHeap& operator=(const MaxHeap&) = delete;

    MaxHeap(MaxHeap&& other) noexcept
        : entries_(std::move(other.entries_)),
          heap_size_(other.heap_size_)
    {
        other.heap_size_ = 0;
    }

    MaxHeap& operator=(MaxHeap&& other) noexcept
    {
        if (this != &other)
        {
            entries_ = std::move(other.entries_);
            heap_size_ = other.heap_size_;
            other.heap_size_ = 0;
        }
        return *this;
    }

    bool build(const DynamicArray<ScoreEntry>& entries)
    {
        for (std::size_t i = 0; i < entries.size(); ++i)
        {
            if (!std::isfinite(entries.get(i)->score))
            {
                return false;
            }
        }

        try
        {
            DynamicArray<ScoreEntry> replacement(entries);
            for (std::size_t i = entries.size() / 2; i != 0;)
            {
                --i;
                sift_down(replacement, entries.size(), i);
            }
            entries_ = std::move(replacement);
            heap_size_ = entries.size();
            return true;
        }
        catch (...)
        {
            return false;
        }
    }

    bool push(const ScoreEntry& entry)
    {
        if (!std::isfinite(entry.score))
        {
            return false;
        }
        if (heap_size_ < entries_.size())
        {
            *entries_.get(heap_size_) = entry;
        }
        else if (!entries_.push_back(entry))
        {
            return false;
        }

        std::size_t child = heap_size_;
        ++heap_size_;
        while (child != 0)
        {
            const std::size_t parent = (child - 1) / 2;
            if (!higher(*entries_.get(child), *entries_.get(parent)))
            {
                break;
            }
            swap(*entries_.get(child), *entries_.get(parent));
            child = parent;
        }
        return true;
    }

    const ScoreEntry* peek() const noexcept
    {
        return heap_size_ == 0 ? nullptr : entries_.get(0);
    }

    bool pop(ScoreEntry* out)
    {
        if (out == nullptr || heap_size_ == 0)
        {
            return false;
        }
        *out = *entries_.get(0);
        --heap_size_;
        if (heap_size_ != 0)
        {
            *entries_.get(0) = *entries_.get(heap_size_);
            sift_down(entries_, heap_size_, 0);
        }
        // DynamicArray has no erase. Old tail slots are reused by later push.
        return true;
    }

    std::size_t size() const noexcept { return heap_size_; }
    std::size_t entry_capacity() const noexcept { return entries_.capacity(); }

    void clear() noexcept
    {
        entries_.clear();
        heap_size_ = 0;
    }

private:
    DynamicArray<ScoreEntry> entries_;
    std::size_t heap_size_;

    static bool higher(const ScoreEntry& a, const ScoreEntry& b) noexcept
    {
        if (a.score > b.score)
        {
            return true;
        }
        if (a.score < b.score)
        {
            return false;
        }
        return a.record_index < b.record_index;
    }

    static void swap(ScoreEntry& a, ScoreEntry& b) noexcept
    {
        const ScoreEntry saved = a;
        a = b;
        b = saved;
    }

    static void sift_down(DynamicArray<ScoreEntry>& items,
                          std::size_t count, std::size_t parent) noexcept
    {
        while (parent < count / 2)
        {
            const std::size_t left = parent * 2 + 1;
            std::size_t best = left;
            if (left + 1 < count && higher(*items.get(left + 1), *items.get(left)))
            {
                best = left + 1;
            }
            if (!higher(*items.get(best), *items.get(parent)))
            {
                break;
            }
            swap(*items.get(best), *items.get(parent));
            parent = best;
        }
    }
};

#endif
