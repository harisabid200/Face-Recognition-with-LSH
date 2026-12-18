#ifndef SFR_DYNAMIC_ARRAY_HPP
#define SFR_DYNAMIC_ARRAY_HPP

#include <cstddef>
#include <cstdint>
#include <limits>
#include <new>

// Test builds can inject allocation failure without changing the public API.
#ifndef SFR_DA_ALLOCATE
#define SFR_DA_ALLOCATE(bytes) ::operator new(bytes)
#define SFR_DA_OWNS_ALLOCATE_MACRO
#endif

template <typename T>
class DynamicArray
{
public:
    DynamicArray() noexcept
        : raw_(nullptr), data_(nullptr), size_(0), capacity_(0)
    {
    }

    DynamicArray(const DynamicArray& other)
        : raw_(nullptr), data_(nullptr), size_(0), capacity_(0)
    {
        if (other.capacity_ == 0)
        {
            return;
        }
        Allocation next = allocate(other.capacity_); // failures propagate
        std::size_t built = 0;
        try
        {
            for (; built < other.size_; ++built)
            {
                new (static_cast<void*>(at(next.data, built))) T(*at(other.data_, built));
            }
        }
        catch (...)
        {
            destroy(next.data, built);
            ::operator delete(next.raw);
            throw;
        }
        raw_ = next.raw;
        data_ = next.data;
        size_ = other.size_;
        capacity_ = other.capacity_;
    }

    DynamicArray& operator=(const DynamicArray& other)
    {
        if (this != &other)
        {
            DynamicArray replacement(other); // old state survives failure
            swap(replacement);
        }
        return *this;
    }

    DynamicArray(DynamicArray&& other) noexcept
        : raw_(other.raw_), data_(other.data_), size_(other.size_),
          capacity_(other.capacity_)
    {
        other.raw_ = nullptr;
        other.data_ = nullptr;
        other.size_ = 0;
        other.capacity_ = 0;
    }

    DynamicArray& operator=(DynamicArray&& other) noexcept
    {
        if (this != &other)
        {
            release();
            raw_ = other.raw_;
            data_ = other.data_;
            size_ = other.size_;
            capacity_ = other.capacity_;
            other.raw_ = nullptr;
            other.data_ = nullptr;
            other.size_ = 0;
            other.capacity_ = 0;
        }
        return *this;
    }

    ~DynamicArray() noexcept { release(); }

    std::size_t size() const noexcept { return size_; }
    std::size_t capacity() const noexcept { return capacity_; }

    bool reserve(std::size_t minimum_capacity)
    {
        if (minimum_capacity <= capacity_)
        {
            return true;
        }
        if (minimum_capacity > max_capacity())
        {
            return false;
        }

        Allocation next = {nullptr, nullptr};
        std::size_t built = 0;
        try
        {
            next = allocate(minimum_capacity);
            for (; built < size_; ++built)
            {
                new (static_cast<void*>(at(next.data, built))) T(*at(data_, built));
            }
        }
        catch (...)
        {
            destroy(next.data, built);
            ::operator delete(next.raw);
            return false;
        }

        destroy(data_, size_);
        ::operator delete(raw_);
        raw_ = next.raw;
        data_ = next.data;
        capacity_ = minimum_capacity;
        return true;
    }

    bool push_back(const T& value)
    {
        if (size_ < capacity_)
        {
            try
            {
                new (static_cast<void*>(at(data_, size_))) T(value);
            }
            catch (...)
            {
                return false;
            }
            ++size_;
            return true;
        }

        const std::size_t maximum = max_capacity();
        if (capacity_ > maximum / 2)
        {
            return false;
        }
        const std::size_t next_capacity = capacity_ == 0 ? 1 : capacity_ * 2;
        if (next_capacity > maximum)
        {
            return false;
        }

        Allocation next = {nullptr, nullptr};
        std::size_t built = 0;
        try
        {
            next = allocate(next_capacity);
            for (; built < size_; ++built)
            {
                new (static_cast<void*>(at(next.data, built))) T(*at(data_, built));
            }
            // The old object stays alive when value aliases an existing item.
            new (static_cast<void*>(at(next.data, built))) T(value);
            ++built;
        }
        catch (...)
        {
            destroy(next.data, built);
            ::operator delete(next.raw);
            return false;
        }

        destroy(data_, size_);
        ::operator delete(raw_);
        raw_ = next.raw;
        data_ = next.data;
        size_ = built;
        capacity_ = next_capacity;
        return true;
    }

    T* get(std::size_t index) noexcept
    {
        return index < size_ ? at(data_, index) : nullptr;
    }

    const T* get(std::size_t index) const noexcept
    {
        return index < size_ ? at(data_, index) : nullptr;
    }

    void clear() noexcept
    {
        destroy(data_, size_);
        size_ = 0;
    }

private:
    struct Allocation
    {
        void* raw;
        unsigned char* data;
    };

    void* raw_;                 // Original address required by operator delete.
    unsigned char* data_;      // Address aligned for T, within raw_.
    std::size_t size_;
    std::size_t capacity_;

    static std::size_t max_capacity() noexcept
    {
        const std::size_t padding = alignof(T) - 1;
        return (std::numeric_limits<std::size_t>::max() - padding) / sizeof(T);
    }

    static Allocation allocate(std::size_t count)
    {
        // Old MinGW C++14 new may not align a type such as alignas(64).
        // Keep the original pointer for delete and move the element start forward.
        const std::size_t bytes = count * sizeof(T) + alignof(T) - 1;
        void* raw = SFR_DA_ALLOCATE(bytes);
        const std::uintptr_t address = reinterpret_cast<std::uintptr_t>(raw);
        const std::size_t remainder = static_cast<std::size_t>(address % alignof(T));
        const std::size_t offset = remainder == 0 ? 0 : alignof(T) - remainder;
        Allocation result = {raw, static_cast<unsigned char*>(raw) + offset};
        return result;
    }

    static T* at(unsigned char* data, std::size_t index) noexcept
    {
        return reinterpret_cast<T*>(data + index * sizeof(T));
    }

    static const T* at(const unsigned char* data, std::size_t index) noexcept
    {
        return reinterpret_cast<const T*>(data + index * sizeof(T));
    }

    static void destroy(unsigned char* data, std::size_t count) noexcept
    {
        while (count != 0)
        {
            --count;
            at(data, count)->~T();
        }
    }

    void release() noexcept
    {
        destroy(data_, size_);
        ::operator delete(raw_);
        raw_ = nullptr;
        data_ = nullptr;
        size_ = 0;
        capacity_ = 0;
    }

    void swap(DynamicArray& other) noexcept
    {
        void* old_raw = raw_;
        raw_ = other.raw_;
        other.raw_ = old_raw;
        unsigned char* old_data = data_;
        data_ = other.data_;
        other.data_ = old_data;
        std::size_t count = size_;
        size_ = other.size_;
        other.size_ = count;
        count = capacity_;
        capacity_ = other.capacity_;
        other.capacity_ = count;
    }
};

#ifdef SFR_DA_OWNS_ALLOCATE_MACRO
#undef SFR_DA_ALLOCATE
#undef SFR_DA_OWNS_ALLOCATE_MACRO
#endif

#endif
