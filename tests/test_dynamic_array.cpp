#include <cstddef>
#include <cstdint>
#include <iostream>
#include <limits>
#include <new>

// Compile-time allocation seam: deterministic failure tests without changing
// DynamicArray's public API or relying on the operating system to exhaust RAM.
static bool fail_next_allocation = false;
static void* test_allocate(std::size_t bytes) {
    if (fail_next_allocation) {
        fail_next_allocation = false;
        throw 99;
    }
    return ::operator new(bytes);
}
#define SFR_DA_ALLOCATE(bytes) test_allocate(bytes)
#include "../templates/dynamic_array.hpp"

#define CHECK(condition) do { if (!(condition)) return false; } while (false)

struct Tracked {
    static int live;
    static int destroyed;
    static int copies_until_throw;
    int value;
    explicit Tracked(int v) : value(v) { ++live; }
    Tracked(const Tracked& other) : value(other.value) {
        if (copies_until_throw == 0) throw 17;
        if (copies_until_throw > 0) --copies_until_throw;
        ++live;
    }
    ~Tracked() noexcept { --live; ++destroyed; }
};
int Tracked::live = 0;
int Tracked::destroyed = 0;
int Tracked::copies_until_throw = -1;

struct alignas(64) Aligned {
    int value;
    explicit Aligned(int v) : value(v) {}
    Aligned(const Aligned& other) : value(other.value) {}
    ~Aligned() noexcept {}
};

static bool da01() {
    DynamicArray<Tracked> array;
    CHECK(array.size() == 0 && array.capacity() == 0);
    CHECK(Tracked::live == 0);
    return true;
}

static bool da02() {
    DynamicArray<int> array;
    int value = 7;
    CHECK(array.push_back(value));
    CHECK(array.size() == 1 && array.capacity() == 1);
    CHECK(array.get(0) != nullptr && *array.get(0) == 7);
    return true;
}

static bool da03() {
    DynamicArray<int> array;
    const std::size_t expected_capacity[] = {1, 2, 4, 4};
    for (int i = 0; i < 4; ++i) {
        CHECK(array.push_back(i + 10));
        CHECK(array.capacity() == expected_capacity[i]);
    }
    CHECK(array.push_back(*array.get(1))); // alias into old storage during growth
    CHECK(array.capacity() == 8 && array.size() == 5);
    CHECK(*array.get(1) == 11 && *array.get(4) == 11);
    CHECK(array.reserve(13) && array.capacity() == 13);
    CHECK(array.reserve(6) && array.capacity() == 13);
    for (int i = 0; i < 4; ++i) CHECK(*array.get(i) == i + 10);
    return true;
}

static bool da04() {
    DynamicArray<int> array;
    int a = 3, b = 8;
    CHECK(array.push_back(a) && array.push_back(b));
    int* first = array.get(0);
    const DynamicArray<int>& read_only = array;
    const int* last = read_only.get(1);
    CHECK(first != nullptr && last != nullptr && *first == 3 && *last == 8);
    *first = 4;
    CHECK(*read_only.get(0) == 4);
    return true;
}

static bool da05() {
    DynamicArray<int> array;
    int value = 5;
    CHECK(array.push_back(value));
    const DynamicArray<int>& read_only = array;
    CHECK(array.get(1) == nullptr && array.get(100) == nullptr);
    CHECK(read_only.get(1) == nullptr && read_only.get(100) == nullptr);
    CHECK(array.size() == 1 && *array.get(0) == 5);
    return true;
}

static bool da06() {
    DynamicArray<int> source;
    int a = 4, b = 9;
    CHECK(source.push_back(a) && source.push_back(b));
    DynamicArray<int> copy(source);
    CHECK(copy.size() == 2 && copy.get(0) != source.get(0));
    *copy.get(0) = 20;
    CHECK(*source.get(0) == 4);
    DynamicArray<int> assigned;
    assigned = source;
    CHECK(assigned.size() == 2 && assigned.get(0) != source.get(0));
    assigned = assigned;
    CHECK(*assigned.get(1) == 9);
    DynamicArray<int> moved(static_cast<DynamicArray<int>&&>(copy));
    CHECK(copy.size() == 0 && copy.capacity() == 0);
    CHECK(moved.size() == 2 && *moved.get(0) == 20);
    DynamicArray<int> move_assigned;
    CHECK(move_assigned.push_back(a));
    move_assigned = static_cast<DynamicArray<int>&&>(moved);
    CHECK(moved.size() == 0 && moved.capacity() == 0);
    CHECK(move_assigned.size() == 2 && *move_assigned.get(1) == 9);
    move_assigned = static_cast<DynamicArray<int>&&>(move_assigned);
    CHECK(move_assigned.size() == 2);
    return true;
}

static bool da07() {
    int initial_destroyed = Tracked::destroyed;
    {
        DynamicArray<Tracked> array;
        Tracked one(1), two(2);
        CHECK(array.push_back(one) && array.push_back(two));
        CHECK(Tracked::live == 4);
        const std::size_t saved_capacity = array.capacity();
        array.clear();
        CHECK(array.size() == 0 && array.capacity() == saved_capacity);
        CHECK(Tracked::live == 2);
        CHECK(array.push_back(one) && array.size() == 1);
    }
    CHECK(Tracked::live == 0);
    CHECK(Tracked::destroyed - initial_destroyed == 6);
    return true;
}

static bool da08() {
    DynamicArray<Aligned> aligned;
    Aligned item(7);
    for (int i = 0; i < 3; ++i) {
        CHECK(aligned.push_back(item));
        CHECK(reinterpret_cast<std::uintptr_t>(aligned.get(i)) % alignof(Aligned) == 0);
    }
    CHECK(aligned.reserve(9));
    for (std::size_t i = 0; i < aligned.size(); ++i) {
        CHECK(reinterpret_cast<std::uintptr_t>(aligned.get(i)) % alignof(Aligned) == 0);
        CHECK(aligned.get(i)->value == 7);
    }
    DynamicArray<Aligned> aligned_copy(aligned);
    CHECK(reinterpret_cast<std::uintptr_t>(aligned_copy.get(0)) % alignof(Aligned) == 0);

    DynamicArray<int> stress;
    for (int i = 0; i < 10000; ++i) CHECK(stress.push_back(i));
    CHECK(stress.size() == 10000);
    for (int i = 0; i < 10000; ++i) CHECK(*stress.get(i) == i);
    const std::size_t old_capacity = stress.capacity();
    CHECK(!stress.reserve(std::numeric_limits<std::size_t>::max()));
    CHECK(stress.size() == 10000 && stress.capacity() == old_capacity);

    DynamicArray<Tracked> array;
    Tracked one(1), two(2);
    CHECK(array.push_back(one));
    CHECK(Tracked::live == 3);
    fail_next_allocation = true;
    CHECK(!array.reserve(4));
    CHECK(array.size() == 1 && array.capacity() == 1 && array.get(0)->value == 1);
    fail_next_allocation = true;
    CHECK(!array.push_back(two));
    CHECK(array.size() == 1 && array.capacity() == 1 && array.get(0)->value == 1);

    Tracked::copies_until_throw = 0;
    CHECK(!array.reserve(4));
    CHECK(!array.push_back(two));
    CHECK(array.size() == 1 && array.capacity() == 1 && array.get(0)->value == 1);
    CHECK(Tracked::live == 3);
    Tracked::copies_until_throw = -1;

    DynamicArray<Tracked> target;
    CHECK(target.push_back(two));
    // One copied element may exist in temporary storage when the next copy fails.
    CHECK(array.push_back(two));
    CHECK(array.size() == 2 && array.capacity() == 2);
    const int live_before_partial = Tracked::live;
    Tracked::copies_until_throw = 1;
    CHECK(!array.reserve(4));
    CHECK(array.size() == 2 && array.capacity() == 2);
    CHECK(array.get(0)->value == 1 && array.get(1)->value == 2);
    CHECK(Tracked::live == live_before_partial);
    Tracked::copies_until_throw = 2;
    CHECK(!array.push_back(one));
    CHECK(array.size() == 2 && array.capacity() == 2);
    CHECK(Tracked::live == live_before_partial);

    Tracked::copies_until_throw = 0;
    bool copy_ctor_threw = false, copy_assign_threw = false;
    try { DynamicArray<Tracked> failed(array); } catch (...) { copy_ctor_threw = true; }
    try { target = array; } catch (...) { copy_assign_threw = true; }
    CHECK(copy_ctor_threw && copy_assign_threw);
    CHECK(array.size() == 2 && array.get(0)->value == 1 && array.get(1)->value == 2);
    CHECK(target.size() == 1 && target.get(0)->value == 2);
    CHECK(Tracked::live == live_before_partial);
    Tracked::copies_until_throw = -1;

    fail_next_allocation = true;
    bool allocation_threw = false;
    try { DynamicArray<Tracked> failed(array); } catch (...) { allocation_threw = true; }
    CHECK(allocation_threw);
    CHECK(array.size() == 2 && array.get(0)->value == 1 && array.get(1)->value == 2);
    fail_next_allocation = true;
    bool assignment_allocation_threw = false;
    try { target = array; } catch (...) { assignment_allocation_threw = true; }
    CHECK(assignment_allocation_threw && target.size() == 1 && target.get(0)->value == 2);

    DynamicArray<Tracked> spare;
    CHECK(spare.reserve(3) && spare.push_back(one));
    Tracked::copies_until_throw = 0;
    CHECK(!spare.push_back(two)); // failure without a growth allocation
    CHECK(spare.size() == 1 && spare.capacity() == 3 && spare.get(0)->value == 1);
    Tracked::copies_until_throw = -1;
    return true;
}

int main() {
    struct Case { const char* id; bool (*run)(); };
    const Case cases[] = {{"DA-01", da01}, {"DA-02", da02}, {"DA-03", da03},
                          {"DA-04", da04}, {"DA-05", da05}, {"DA-06", da06},
                          {"DA-07", da07}, {"DA-08", da08}};
    int passed = 0;
    for (std::size_t i = 0; i < sizeof(cases) / sizeof(cases[0]); ++i) {
        const bool ok = cases[i].run();
        std::cout << (ok ? "PASS " : "FAIL ") << cases[i].id << '\n';
        if (ok) ++passed;
    }
    if (Tracked::live != 0) {
        std::cout << "FAIL tracked lifetime balance\n";
        return 1;
    }
    std::cout << passed << "/8 passed\n";
    return passed == 8 ? 0 : 1;
}
