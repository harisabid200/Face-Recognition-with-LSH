#include <cstddef>
#include <cstdint>
#include <iostream>
#include <limits>
#include <new>

static int hash_allocations_before_failure = -1;
static bool fail_next_array_allocation = false;

static void* test_hash_allocate(std::size_t bytes) {
    if (hash_allocations_before_failure == 0) {
        hash_allocations_before_failure = -1;
        throw 99;
    }
    if (hash_allocations_before_failure > 0) --hash_allocations_before_failure;
    return ::operator new(bytes);
}
static void* test_array_allocate(std::size_t bytes) {
    if (fail_next_array_allocation) {
        fail_next_array_allocation = false;
        throw 98;
    }
    return ::operator new(bytes);
}
#define SFR_HASH_ALLOCATE(bytes) test_hash_allocate(bytes)
#define SFR_DA_ALLOCATE(bytes) test_array_allocate(bytes)
#include "../templates/hash_table.hpp"

#define CHECK(condition) do { if (!(condition)) return false; } while (false)

static std::uint32_t reference_hash(std::size_t bits, const std::uint8_t* bytes,
                                    std::size_t count) {
    std::uint32_t hash = 0x811C9DC5u;
    const std::uint64_t width = static_cast<std::uint64_t>(bits);
    for (unsigned int i = 0; i < 8; ++i) {
        const std::uint8_t byte = static_cast<std::uint8_t>(width >> (i * 8));
        hash = (hash ^ byte) * 0x01000193u;
    }
    for (std::size_t i = 0; i < count; ++i) {
        hash = (hash ^ bytes[i]) * 0x01000193u;
    }
    return hash;
}

static bool hash01() {
    HashTable table;
    CHECK(table.key_count() == 0 && table.slot_count() == 8);
    std::uint8_t original[] = {0x35};
    SignatureKey first;
    CHECK(first.assign(8, original, 1));
    CHECK(table.insert(first, 42));
    original[0] = 0xFF; // the key and node must own their bytes
    const std::uint8_t lookup_bytes[] = {0x35};
    SignatureKey lookup;
    CHECK(lookup.assign(8, lookup_bytes, 1));
    const DynamicArray<std::size_t>* bucket = table.find(lookup);
    CHECK(bucket != nullptr && bucket->size() == 1 && *bucket->get(0) == 42);
    CHECK(table.key_count() == 1 && table.slot_count() == 8);
    return true;
}

static bool hash02() {
    HashTable table;
    const std::uint8_t bytes[] = {0x5A};
    SignatureKey key;
    CHECK(key.assign(8, bytes, 1));
    CHECK(table.insert(key, 3) && table.insert(key, 8) && table.insert(key, 5));
    const DynamicArray<std::size_t>* bucket = table.find(key);
    CHECK(bucket != nullptr && bucket->size() == 3 && table.key_count() == 1);
    CHECK(*bucket->get(0) == 3 && *bucket->get(1) == 8 && *bucket->get(2) == 5);
    return true;
}

static bool hash03() {
    const std::uint8_t a[] = {0x00}, b[] = {0x08};
    CHECK(reference_hash(8, a, 1) % 8 == reference_hash(8, b, 1) % 8);
    SignatureKey ka, kb;
    CHECK(ka.assign(8, a, 1) && kb.assign(8, b, 1));
    HashTable table;
    CHECK(table.insert(ka, 10) && table.insert(kb, 20));
    CHECK(table.key_count() == 2 && table.slot_count() == 8);
    CHECK(table.find(ka) != nullptr && *table.find(ka)->get(0) == 10);
    CHECK(table.find(kb) != nullptr && *table.find(kb)->get(0) == 20);
    return true;
}

static bool hash04() {
    HashTable table;
    for (std::uint8_t i = 0; i < 7; ++i) {
        SignatureKey key;
        CHECK(key.assign(8, &i, 1));
        CHECK(table.insert(key, static_cast<std::size_t>(i + 100)));
        CHECK(table.slot_count() == (i < 6 ? 8u : 16u));
    }
    CHECK(table.key_count() == 7);
    for (std::uint8_t i = 0; i < 7; ++i) {
        SignatureKey key;
        CHECK(key.assign(8, &i, 1));
        const DynamicArray<std::size_t>* bucket = table.find(key);
        CHECK(bucket != nullptr && bucket->size() == 1);
        CHECK(*bucket->get(0) == static_cast<std::size_t>(i + 100));
    }
    const std::uint8_t first_byte = 0;
    SignatureKey first;
    CHECK(first.assign(8, &first_byte, 1));
    CHECK(table.insert(first, 200) && table.slot_count() == 16);
    CHECK(table.key_count() == 7 && table.find(first)->size() == 2);
    table.clear();
    CHECK(table.key_count() == 0 && table.slot_count() == 16);
    CHECK(table.find(first) == nullptr);
    CHECK(table.insert(first, 201) && table.slot_count() == 16);
    return true;
}

static bool hash05() {
    HashTable table;
    SignatureKey invalid;
    CHECK(!invalid.valid() && table.find(invalid) == nullptr);
    CHECK(!table.insert(invalid, 1));
    const std::uint8_t good[] = {0x01};
    CHECK(invalid.assign(8, good, 1));
    CHECK(invalid.valid() && invalid.bit_count() == 8 && invalid.byte_count() == 1);
    const std::uint8_t bad_padding[] = {0x00, 0x80};
    CHECK(!invalid.assign(9, bad_padding, 2));
    CHECK(invalid.valid() && invalid.bit_count() == 8 && *invalid.byte_at(0) == 1);
    CHECK(!invalid.assign(0, good, 1));
    CHECK(!invalid.assign(8, nullptr, 1));
    CHECK(!invalid.assign(8, good, 0));
    CHECK(!invalid.assign(std::numeric_limits<std::size_t>::max(), good, 1));
    const std::uint8_t replacement[] = {0x02};
    fail_next_array_allocation = true;
    CHECK(!invalid.assign(8, replacement, 1));
    CHECK(invalid.valid() && *invalid.byte_at(0) == 1);
    CHECK(table.insert(invalid, 9));
    const std::uint8_t absent_byte[] = {0x02};
    SignatureKey absent;
    CHECK(absent.assign(8, absent_byte, 1));
    CHECK(table.find(absent) == nullptr);
    table.clear();
    CHECK(table.key_count() == 0 && table.slot_count() == 8);
    CHECK(table.find(invalid) == nullptr);
    CHECK(table.insert(invalid, 11) && *table.find(invalid)->get(0) == 11);
    return true;
}

static bool hash06() {
    const std::uint8_t b = 0x2B;
    SignatureKey key;
    CHECK(key.assign(8, &b, 1));
    HashTable table;
    CHECK(table.insert(key, 4) && table.insert(key, 4));
    CHECK(table.find(key)->size() == 2);
    CHECK(*table.find(key)->get(0) == 4 && *table.find(key)->get(1) == 4);
    fail_next_array_allocation = true;
    CHECK(!table.insert(key, 5)); // bucket growth failure
    CHECK(table.key_count() == 1 && table.find(key)->size() == 2);

    const std::uint8_t new_byte = 0x2C;
    SignatureKey new_key;
    CHECK(new_key.assign(8, &new_byte, 1));
    hash_allocations_before_failure = 0;
    CHECK(!table.insert(new_key, 7)); // node allocation failure
    CHECK(table.key_count() == 1 && table.find(new_key) == nullptr);
    fail_next_array_allocation = true;
    CHECK(!table.insert(new_key, 7)); // owned-key copy failure
    CHECK(table.key_count() == 1 && table.find(new_key) == nullptr);

    HashTable growing;
    for (std::uint8_t i = 0; i < 6; ++i) {
        SignatureKey item;
        CHECK(item.assign(8, &i, 1) && growing.insert(item, i));
    }
    const std::uint8_t seventh_byte = 6;
    SignatureKey seventh;
    CHECK(seventh.assign(8, &seventh_byte, 1));
    hash_allocations_before_failure = 1; // new node succeeds; rehash slots fail
    CHECK(!growing.insert(seventh, 6));
    CHECK(growing.key_count() == 6 && growing.slot_count() == 8);
    for (std::uint8_t i = 0; i < 6; ++i) {
        SignatureKey item;
        CHECK(item.assign(8, &i, 1));
        CHECK(growing.find(item) != nullptr && *growing.find(item)->get(0) == i);
    }
    CHECK(growing.insert(seventh, 6) && growing.slot_count() == 16);
    HashTable moved(static_cast<HashTable&&>(growing));
    CHECK(growing.key_count() == 0 && growing.slot_count() == 0);
    CHECK(moved.key_count() == 7 && moved.find(seventh) != nullptr);
    CHECK(growing.insert(key, 9) && growing.slot_count() == 8);
    HashTable assigned;
    assigned = static_cast<HashTable&&>(moved);
    CHECK(moved.key_count() == 0 && moved.slot_count() == 0);
    CHECK(assigned.key_count() == 7 && assigned.find(seventh) != nullptr);
    return true;
}

static bool lsh08() {
    const std::uint8_t bytes65[] = {1, 2, 3, 4, 5, 6, 7, 8, 1};
    SignatureKey key65;
    CHECK(key65.assign(65, bytes65, 9));
    CHECK(key65.valid() && key65.bit_count() == 65 && key65.byte_count() == 9);
    CHECK(key65.byte_at(8) != nullptr && *key65.byte_at(8) == 1);
    CHECK(!key65.assign(65, bytes65, 8));
    const std::uint8_t bad_padding[] = {1, 2, 3, 4, 5, 6, 7, 8, 0x81};
    SignatureKey invalid;
    CHECK(!invalid.assign(65, bad_padding, 9));
    const std::uint8_t bytes64[] = {1, 2, 3, 4, 5, 6, 7, 8};
    SignatureKey key64;
    CHECK(key64.assign(64, bytes64, 8));
    HashTable table;
    CHECK(table.insert(key65, 65) && table.insert(key64, 64));
    CHECK(table.key_count() == 2);
    CHECK(table.find(key65) != nullptr && *table.find(key65)->get(0) == 65);
    CHECK(table.find(key64) != nullptr && *table.find(key64)->get(0) == 64);
    CHECK(table.find(invalid) == nullptr);
    return true;
}

static bool eval26_hash_storage() {
    HashTable table;
    HashTableStorage bytes = {};
    CHECK(!table.accounted_storage(nullptr));
    CHECK(table.accounted_storage(&bytes));
    CHECK(bytes.slot_bytes == 8 * sizeof(void*));
    CHECK(bytes.node_bytes == 0 && bytes.key_bytes == 0);
    CHECK(bytes.bucket_bytes == 0 && bytes.total_bytes == bytes.slot_bytes);

    const std::uint8_t first_byte = 1;
    const std::uint8_t second_byte = 2;
    SignatureKey first;
    SignatureKey second;
    CHECK(first.assign(8, &first_byte, 1));
    CHECK(second.assign(8, &second_byte, 1));
    CHECK(table.insert(first, 0) && table.insert(first, 1));
    CHECK(table.insert(second, 2));
    CHECK(table.accounted_storage(&bytes));
    CHECK(bytes.slot_bytes == 8 * sizeof(void*));
    CHECK(bytes.node_bytes > 0 && bytes.key_bytes == 2);
    CHECK(bytes.bucket_bytes == 3 * sizeof(std::size_t));
    CHECK(bytes.total_bytes == bytes.slot_bytes + bytes.node_bytes +
                               bytes.key_bytes + bytes.bucket_bytes);
    table.clear();
    CHECK(table.accounted_storage(&bytes));
    CHECK(bytes.total_bytes == 8 * sizeof(void*));
    HashTable moved(static_cast<HashTable&&>(table));
    CHECK(table.accounted_storage(&bytes) && bytes.total_bytes == 0);
    CHECK(moved.accounted_storage(&bytes));
    CHECK(bytes.total_bytes == 8 * sizeof(void*));
    return true;
}

int main() {
    struct Case { const char* id; bool (*run)(); };
    const Case cases[] = {{"HASH-01", hash01}, {"HASH-02", hash02},
                          {"HASH-03", hash03}, {"HASH-04", hash04},
                          {"HASH-05", hash05}, {"HASH-06", hash06},
                          {"LSH-08", lsh08},
                          {"EVAL-26 hash storage", eval26_hash_storage}};
    int passed = 0;
    for (std::size_t i = 0; i < sizeof(cases) / sizeof(cases[0]); ++i) {
        const bool ok = cases[i].run();
        std::cout << (ok ? "PASS " : "FAIL ") << cases[i].id << '\n';
        if (ok) ++passed;
    }
    std::cout << passed << "/8 passed\n";
    return passed == 8 ? 0 : 1;
}
