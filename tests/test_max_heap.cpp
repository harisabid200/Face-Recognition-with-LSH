#include <cstddef>
#include <iostream>
#include <limits>
#include <new>

static bool fail_next_array_allocation = false;
static void* test_array_allocate(std::size_t bytes) {
    if (fail_next_array_allocation) {
        fail_next_array_allocation = false;
        throw 77;
    }
    return ::operator new(bytes);
}
#define SFR_DA_ALLOCATE(bytes) test_array_allocate(bytes)
#include "../templates/max_heap.hpp"

#define CHECK(condition) do { if (!(condition)) return false; } while (false)

static std::size_t take_top(MaxHeap& heap, std::size_t requested, ScoreEntry* output) {
    std::size_t count = 0;
    while (count < requested && heap.size() != 0) {
        if (!heap.pop(&output[count])) break;
        ++count;
    }
    return count;
}

static bool heap01() {
    MaxHeap heap;
    const ScoreEntry a = {0.3, 3}, b = {0.9, 9}, c = {0.5, 5};
    CHECK(heap.push(a) && heap.peek()->record_index == 3);
    CHECK(heap.push(b) && heap.peek()->record_index == 9);
    CHECK(heap.push(c) && heap.peek()->record_index == 9);
    ScoreEntry out = {0, 0};
    CHECK(heap.pop(&out) && out.record_index == 9 && heap.peek()->record_index == 5);
    CHECK(heap.pop(&out) && out.record_index == 5 && heap.peek()->record_index == 3);
    CHECK(heap.pop(&out) && out.record_index == 3 && heap.peek() == nullptr);
    return true;
}

static bool heap02() {
    DynamicArray<ScoreEntry> input;
    const ScoreEntry items[] = {{0.2, 2}, {0.8, 8}, {-0.1, 1}, {0.6, 6}, {0.4, 4}};
    for (std::size_t i = 0; i < 5; ++i) CHECK(input.push_back(items[i]));
    MaxHeap heap;
    CHECK(heap.build(input) && heap.size() == 5);
    CHECK(heap.peek() != nullptr && heap.peek()->record_index == 8);
    ScoreEntry out = {0, 0};
    const std::size_t expected[] = {8, 6, 4, 2, 1};
    for (std::size_t i = 0; i < 5; ++i) {
        CHECK(heap.pop(&out) && out.record_index == expected[i]);
    }
    CHECK(input.size() == 5 && input.get(0)->record_index == 2);
    return true;
}

static bool heap03() {
    MaxHeap heap;
    const ScoreEntry a = {-0.8, 1}, b = {0.1, 2};
    CHECK(heap.push(a) && heap.push(b));
    ScoreEntry out = {0, 0};
    CHECK(heap.pop(&out) && out.record_index == 2);
    CHECK(heap.pop(&out) && out.record_index == 1);
    CHECK(heap.size() == 0 && heap.peek() == nullptr);
    CHECK(!heap.pop(&out));
    fail_next_array_allocation = true;
    CHECK(heap.push(a) && heap.size() == 1 && heap.peek()->record_index == 1);
    fail_next_array_allocation = false; // push reused a popped tail slot
    heap.clear();
    CHECK(heap.size() == 0 && heap.peek() == nullptr);
    return true;
}

static bool heap04() {
    MaxHeap heap;
    ScoreEntry out = {0, 0};
    CHECK(heap.peek() == nullptr && !heap.pop(&out) && !heap.pop(nullptr));
    const ScoreEntry one = {0.5, 7};
    CHECK(heap.push(one));
    CHECK(!heap.pop(nullptr) && heap.size() == 1);
    const ScoreEntry nan = {std::numeric_limits<double>::quiet_NaN(), 8};
    const ScoreEntry inf = {std::numeric_limits<double>::infinity(), 9};
    CHECK(!heap.push(nan) && !heap.push(inf));
    CHECK(heap.size() == 1 && heap.peek()->record_index == 7);
    DynamicArray<ScoreEntry> bad;
    CHECK(bad.push_back(one) && bad.push_back(nan));
    CHECK(!heap.build(bad) && heap.size() == 1 && heap.peek()->record_index == 7);
    DynamicArray<ScoreEntry> valid;
    CHECK(valid.push_back(one));
    fail_next_array_allocation = true;
    CHECK(!heap.build(valid) && heap.size() == 1 && heap.peek()->record_index == 7);
    CHECK(heap.pop(&out) && out.record_index == 7);
    heap.clear(); // retain capacity, then inject failure on a new growing heap
    MaxHeap fresh;
    fail_next_array_allocation = true;
    CHECK(!fresh.push(one) && fresh.size() == 0);
    CHECK(fresh.push(one) && fresh.pop(&out) && out.record_index == 7);
    return true;
}

static bool heap05() {
    for (int repeat = 0; repeat < 2; ++repeat) {
        MaxHeap heap;
        const ScoreEntry entries[] = {{0.0, 9}, {-0.0, 2}, {0.0, 5}, {0.7, 4}};
        for (std::size_t i = 0; i < 4; ++i) CHECK(heap.push(entries[i]));
        const std::size_t expected[] = {4, 2, 5, 9};
        ScoreEntry out = {0, 0};
        for (std::size_t i = 0; i < 4; ++i) {
            CHECK(heap.pop(&out) && out.record_index == expected[i]);
        }
    }
    return true;
}

static bool heap06() {
    MaxHeap heap;
    const ScoreEntry entries[] = {{0.2, 2}, {0.9, 9}, {0.5, 5}, {0.7, 7}};
    for (std::size_t i = 0; i < 4; ++i) CHECK(heap.push(entries[i]));
    ScoreEntry output[4] = {{0, 0}, {0, 0}, {0, 0}, {0, 0}};
    CHECK(take_top(heap, 0, output) == 0 && heap.size() == 4);
    CHECK(take_top(heap, 2, output) == 2);
    CHECK(output[0].record_index == 9 && output[1].record_index == 7);
    CHECK(heap.size() == 2 && heap.peek()->record_index == 5);
    return true;
}

static bool heap07() {
    DynamicArray<ScoreEntry> input;
    const ScoreEntry items[] = {{0.8, 7}, {0.8, 2}, {-0.2, 3}};
    for (std::size_t i = 0; i < 3; ++i) CHECK(input.push_back(items[i]));
    MaxHeap lsh, exact;
    CHECK(lsh.build(input) && exact.build(input));
    MaxHeap moved(static_cast<MaxHeap&&>(lsh));
    CHECK(lsh.size() == 0 && moved.size() == 3);
    MaxHeap assigned;
    assigned = static_cast<MaxHeap&&>(moved);
    CHECK(moved.size() == 0 && assigned.size() == 3);
    const std::size_t expected[] = {2, 7, 3};
    ScoreEntry lsh_results[3] = {{0, 0}, {0, 0}, {0, 0}};
    ScoreEntry exact_results[3] = {{0, 0}, {0, 0}, {0, 0}};
    CHECK(take_top(assigned, 10, lsh_results) == 3);
    CHECK(take_top(exact, 10, exact_results) == 3);
    for (std::size_t i = 0; i < 3; ++i) {
        CHECK(lsh_results[i].record_index == expected[i]);
        CHECK(exact_results[i].record_index == expected[i]);
    }
    CHECK(assigned.size() == 0 && exact.size() == 0);
    return true;
}

int main() {
    struct Case { const char* id; bool (*run)(); };
    const Case cases[] = {{"HEAP-01", heap01}, {"HEAP-02", heap02},
                          {"HEAP-03", heap03}, {"HEAP-04", heap04},
                          {"HEAP-05", heap05}, {"HEAP-06", heap06},
                          {"HEAP-07", heap07}};
    int passed = 0;
    for (std::size_t i = 0; i < sizeof(cases) / sizeof(cases[0]); ++i) {
        const bool ok = cases[i].run();
        std::cout << (ok ? "PASS " : "FAIL ") << cases[i].id << '\n';
        if (ok) ++passed;
    }
    std::cout << passed << "/7 passed\n";
    return passed == 7 ? 0 : 1;
}
