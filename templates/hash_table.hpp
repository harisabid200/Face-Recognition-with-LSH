#ifndef SFR_HASH_TABLE_HPP
#define SFR_HASH_TABLE_HPP

#include <cstddef>
#include <cstdint>
#include <limits>
#include <new>
#include <utility>

#include "dynamic_array.hpp"

// The test target may inject allocation failures; production uses raw new.
#ifndef SFR_HASH_ALLOCATE
#define SFR_HASH_ALLOCATE(bytes) ::operator new(bytes)
#define SFR_HASH_OWNS_ALLOCATE_MACRO
#endif

class SignatureKey
{
public:
    SignatureKey() noexcept : bit_count_(0), bytes_()
    {
    }

    // Copies an exact canonical packed key. On failure the previous key stays.
    bool assign(std::size_t bit_count, const std::uint8_t* bytes,
                std::size_t byte_count)
    {
        if (bit_count == 0 || bytes == nullptr)
        {
            return false;
        }
        const std::size_t required = bit_count / 8 + (bit_count % 8 != 0);
        if (byte_count != required)
        {
            return false;
        }
        const unsigned int remainder = static_cast<unsigned int>(bit_count % 8);
        if (remainder != 0)
        {
            const std::uint8_t unused_mask =
                static_cast<std::uint8_t>(0xFFu << remainder);
            if ((bytes[byte_count - 1] & unused_mask) != 0)
            {
                return false;
            }
        }

        DynamicArray<std::uint8_t> replacement;
        if (!replacement.reserve(byte_count))
        {
            return false;
        }
        for (std::size_t i = 0; i < byte_count; ++i)
        {
            if (!replacement.push_back(bytes[i]))
            {
                return false;
            }
        }
        bytes_ = std::move(replacement);
        bit_count_ = bit_count;
        return true;
    }

    bool valid() const noexcept
    {
        if (bit_count_ == 0)
        {
            return false;
        }
        const std::size_t required = bit_count_ / 8 + (bit_count_ % 8 != 0);
        if (bytes_.size() != required)
        {
            return false;
        }
        const unsigned int remainder = static_cast<unsigned int>(bit_count_ % 8);
        if (remainder != 0)
        {
            const std::uint8_t unused_mask =
                static_cast<std::uint8_t>(0xFFu << remainder);
            if ((*bytes_.get(required - 1) & unused_mask) != 0)
            {
                return false;
            }
        }
        return true;
    }

    std::size_t bit_count() const noexcept { return bit_count_; }
    std::size_t byte_count() const noexcept { return bytes_.size(); }
    std::size_t byte_capacity() const noexcept { return bytes_.capacity(); }
    const std::uint8_t* byte_at(std::size_t index) const noexcept
    {
        return bytes_.get(index);
    }

    bool equals(const SignatureKey& other) const noexcept
    {
        if (bit_count_ != other.bit_count_ || bytes_.size() != other.bytes_.size())
        {
            return false;
        }
        for (std::size_t i = 0; i < bytes_.size(); ++i)
        {
            if (*bytes_.get(i) != *other.bytes_.get(i))
            {
                return false;
            }
        }
        return true;
    }

private:
    std::size_t bit_count_;
    DynamicArray<std::uint8_t> bytes_;
};

struct HashTableStorage
{
    std::size_t slot_bytes;
    std::size_t node_bytes;
    std::size_t key_bytes;
    std::size_t bucket_bytes;
    std::size_t total_bytes;
};

class HashTable
{
public:
    HashTable() : slots_(allocate_slots(8)), slot_count_(8), key_count_(0)
    {
    }

    HashTable(const HashTable&) = delete;
    HashTable& operator=(const HashTable&) = delete;

    HashTable(HashTable&& other) noexcept
        : slots_(other.slots_), slot_count_(other.slot_count_),
          key_count_(other.key_count_)
    {
        other.slots_ = nullptr;
        other.slot_count_ = 0;
        other.key_count_ = 0;
    }

    HashTable& operator=(HashTable&& other) noexcept
    {
        if (this != &other)
        {
            release();
            slots_ = other.slots_;
            slot_count_ = other.slot_count_;
            key_count_ = other.key_count_;
            other.slots_ = nullptr;
            other.slot_count_ = 0;
            other.key_count_ = 0;
        }
        return *this;
    }

    ~HashTable() noexcept { release(); }

    bool insert(const SignatureKey& key, std::size_t record_index)
    {
        if (!key.valid())
        {
            return false;
        }
        Node* existing = find_node(key);
        if (existing != nullptr)
        {
            return existing->bucket.push_back(record_index);
        }
        if (key_count_ == std::numeric_limits<std::size_t>::max())
        {
            return false;
        }

        Node* fresh = create_node(key, record_index);
        if (fresh == nullptr)
        {
            return false;
        }

        if (slots_ == nullptr) { // moved-from table is reusable
            try
            {
                slots_ = allocate_slots(8);
            }
            catch (...)
            {
                destroy_node(fresh);
                return false;
            }
            slot_count_ = 8;
        }

        const std::size_t threshold = slot_count_ - slot_count_ / 4;
        if (key_count_ + 1 > threshold)
        {
            const std::size_t limit =
                std::numeric_limits<std::size_t>::max() / sizeof(Node*);
            if (slot_count_ > limit / 2)
            {
                destroy_node(fresh);
                return false;
            }
            const std::size_t new_count = slot_count_ * 2;
            Node** larger = nullptr;
            try
            {
                larger = allocate_slots(new_count);
            }
            catch (...)
            {
                destroy_node(fresh);
                return false;
            }
            // All possible failures are over. Relink existing nodes in place.
            for (std::size_t i = 0; i < slot_count_; ++i)
            {
                Node* node = slots_[i];
                while (node != nullptr)
                {
                    Node* next = node->next;
                    const std::size_t slot = hash(node->key) % new_count;
                    node->next = larger[slot];
                    larger[slot] = node;
                    node = next;
                }
            }
            ::operator delete(slots_);
            slots_ = larger;
            slot_count_ = new_count;
        }

        const std::size_t slot = hash(fresh->key) % slot_count_;
        fresh->next = slots_[slot];
        slots_[slot] = fresh;
        ++key_count_;
        return true;
    }

    const DynamicArray<std::size_t>* find(const SignatureKey& key) const noexcept
    {
        if (!key.valid())
        {
            return nullptr;
        }
        const Node* node = find_node(key);
        return node == nullptr ? nullptr : &node->bucket;
    }

    std::size_t key_count() const noexcept { return key_count_; }
    std::size_t slot_count() const noexcept { return slot_count_; }

    // Counts owned object and buffer capacities, excluding allocator overhead.
    // A failed calculation leaves the caller's output unchanged.
    bool accounted_storage(HashTableStorage* output) const noexcept
    {
        if (output == nullptr ||
            slot_count_ > std::numeric_limits<std::size_t>::max() / sizeof(Node*))
        {
            return false;
        }
        HashTableStorage replacement = {};
        replacement.slot_bytes = slot_count_ * sizeof(Node*);
        for (std::size_t i = 0; i < slot_count_; ++i)
        {
            const Node* node = slots_[i];
            while (node != nullptr)
            {
                const std::size_t maximum =
                    std::numeric_limits<std::size_t>::max();
                if (replacement.node_bytes > maximum - sizeof(Node) ||
                    node->key.byte_capacity() >
                        (maximum - replacement.key_bytes) / sizeof(std::uint8_t) ||
                    node->bucket.capacity() >
                        (maximum - replacement.bucket_bytes) / sizeof(std::size_t))
                {
                    return false;
                }
                replacement.node_bytes += sizeof(Node);
                replacement.key_bytes +=
                    node->key.byte_capacity() * sizeof(std::uint8_t);
                replacement.bucket_bytes +=
                    node->bucket.capacity() * sizeof(std::size_t);
                node = node->next;
            }
        }
        const std::size_t maximum = std::numeric_limits<std::size_t>::max();
        if (replacement.node_bytes > maximum - replacement.slot_bytes)
        {
            return false;
        }
        replacement.total_bytes =
            replacement.slot_bytes + replacement.node_bytes;
        if (replacement.key_bytes > maximum - replacement.total_bytes)
        {
            return false;
        }
        replacement.total_bytes += replacement.key_bytes;
        if (replacement.bucket_bytes > maximum - replacement.total_bytes)
        {
            return false;
        }
        replacement.total_bytes += replacement.bucket_bytes;
        *output = replacement;
        return true;
    }

    void clear() noexcept
    {
        if (slots_ == nullptr)
        {
            return;
        }
        for (std::size_t i = 0; i < slot_count_; ++i)
        {
            Node* node = slots_[i];
            while (node != nullptr)
            {
                Node* next = node->next;
                destroy_node(node);
                node = next;
            }
            slots_[i] = nullptr;
        }
        key_count_ = 0;
    }

private:
    struct Node
    {
        SignatureKey key;
        DynamicArray<std::size_t> bucket;
        Node* next;
        explicit Node(const SignatureKey& source)
            : key(source), bucket(), next(nullptr)
            {
            }
    };

    Node** slots_;
    std::size_t slot_count_;
    std::size_t key_count_;

    static Node** allocate_slots(std::size_t count)
    {
        Node** slots = static_cast<Node**>(SFR_HASH_ALLOCATE(count * sizeof(Node*)));
        for (std::size_t i = 0; i < count; ++i) slots[i] = nullptr;
        return slots;
    }

    static Node* create_node(const SignatureKey& key, std::size_t index)
    {
        void* storage = nullptr;
        Node* node = nullptr;
        try
        {
            storage = SFR_HASH_ALLOCATE(sizeof(Node));
            node = new (storage) Node(key);
            if (!node->bucket.push_back(index))
            {
                destroy_node(node);
                return nullptr;
            }
            return node;
        }
        catch (...)
        {
            if (node != nullptr)
            {
                node->~Node();
            }
            ::operator delete(storage);
            return nullptr;
        }
    }

    static void destroy_node(Node* node) noexcept
    {
        node->~Node();
        ::operator delete(node);
    }

    static std::uint32_t hash(const SignatureKey& key) noexcept
    {
        std::uint32_t value = 0x811C9DC5u;
        const std::uint64_t width = static_cast<std::uint64_t>(key.bit_count());
        for (unsigned int i = 0; i < 8; ++i)
        {
            const std::uint8_t byte = static_cast<std::uint8_t>(width >> (i * 8));
            value = (value ^ byte) * 0x01000193u;
        }
        for (std::size_t i = 0; i < key.byte_count(); ++i)
        {
            value = (value ^ *key.byte_at(i)) * 0x01000193u;
        }
        return value;
    }

    Node* find_node(const SignatureKey& key) const noexcept
    {
        if (slots_ == nullptr || slot_count_ == 0)
        {
            return nullptr;
        }
        const std::size_t slot = hash(key) % slot_count_;
        Node* node = slots_[slot];
        while (node != nullptr)
        {
            if (node->key.equals(key))
            {
                return node;
            }
            node = node->next;
        }
        return nullptr;
    }

    void release() noexcept
    {
        clear();
        ::operator delete(slots_);
        slots_ = nullptr;
        slot_count_ = 0;
        key_count_ = 0;
    }
};

#ifdef SFR_HASH_OWNS_ALLOCATE_MACRO
#undef SFR_HASH_ALLOCATE
#undef SFR_HASH_OWNS_ALLOCATE_MACRO
#endif

#endif
