#include <cstddef>
#include <iostream>
#include <new>

static int allocations_before_failure = -1;
static void* test_array_allocate(std::size_t bytes) {
    if (allocations_before_failure == 0) {
        allocations_before_failure = -1;
        throw 66;
    }
    if (allocations_before_failure > 0) --allocations_before_failure;
    return ::operator new(bytes);
}
#define SFR_DA_ALLOCATE(bytes) test_array_allocate(bytes)
#define SFR_UF_TEST_ACCESS
#include "../templates/union_find.hpp"

#define CHECK(condition) do { if (!(condition)) return false; } while (false)

static bool uf01() {
    UnionFind uf;
    CHECK(uf.element_count() == 0 && uf.component_count() == 0);
    CHECK(uf.reset(0) && uf.element_count() == 0);
    CHECK(uf.reset(4) && uf.element_count() == 4 && uf.component_count() == 4);
    for (std::size_t i = 0; i < 4; ++i) {
        std::size_t root = 99, size = 99;
        CHECK(uf.find(i, &root) && root == i);
        CHECK(uf.component_size(i, &size) && size == 1);
    }
    return true;
}

static bool uf02() {
    UnionFind uf;
    CHECK(uf.reset(6));
    for (std::size_t i = 0; i < 6; ++i) {
        std::size_t root = 99;
        CHECK(uf.find(i, &root) && root == i);
    }
    return true;
}

static bool uf03() {
    UnionFind uf;
    CHECK(uf.reset(5));
    CHECK(uf.unite(0, 1)); // root 0 now has size two
    CHECK(uf.unite(2, 0)); // smaller root 2 attaches under 0
    std::size_t root = 99, size = 99;
    CHECK(uf.find(2, &root) && root == 0);
    CHECK(uf.component_size(1, &size) && size == 3);
    CHECK(uf.component_count() == 3);
    return true;
}

static bool uf04() {
    UnionFind uf;
    CHECK(uf.reset(3) && uf.unite(0, 1));
    const std::size_t before = uf.component_count();
    CHECK(uf.unite(1, 0) && uf.unite(0, 0));
    std::size_t size = 0;
    CHECK(uf.component_count() == before);
    CHECK(uf.component_size(0, &size) && size == 2);
    return true;
}

static bool uf05() {
    UnionFind uf;
    CHECK(uf.reset(4) && uf.unite(0, 1) && uf.unite(1, 2));
    std::size_t a = 99, c = 99;
    CHECK(uf.find(0, &a) && uf.find(2, &c) && a == c);
    CHECK(uf.component_count() == 2);
    return true;
}

static bool uf06() {
    UnionFind uf;
    CHECK(uf.reset(6) && uf.unite(0, 1) && uf.unite(2, 3));
    std::size_t a = 99, b = 99, size = 0;
    CHECK(uf.find(0, &a) && uf.find(2, &b) && a != b);
    CHECK(uf.component_size(3, &size) && size == 2);
    CHECK(uf.component_count() == 4);
    return true;
}

static bool uf07() {
    UnionFind uf;
    CHECK(uf.reset(8));
    CHECK(uf.unite(0, 1) && uf.unite(2, 3));
    CHECK(uf.unite(4, 5) && uf.unite(6, 7));
    CHECK(uf.unite(0, 2) && uf.unite(4, 6));
    CHECK(uf.unite(0, 4));
    CHECK(uf.test_parent(7) == 6 && uf.test_parent(6) == 4);
    std::size_t root = 99;
    CHECK(uf.find(7, &root) && root == 0);
    CHECK(uf.test_parent(7) == 0 && uf.test_parent(6) == 0);
    CHECK(uf.test_parent(4) == 0);
    return true;
}

static bool uf08() {
    UnionFind uf;
    CHECK(uf.reset(7));
    CHECK(uf.unite(5, 4)); // equal-size tie favors root 4
    CHECK(uf.unite(3, 2)); // equal-size tie favors root 2
    CHECK(uf.unite(4, 2)); // equal size two favors root 2
    std::size_t root = 99, size = 0;
    CHECK(uf.find(5, &root) && root == 2);
    CHECK(uf.component_size(4, &size) && size == 4);
    CHECK(uf.component_count() == 4);
    return true;
}

static bool uf09() {
    const int evaluation_only_person_ids[] = {7, 8, 7, 9};
    UnionFind with_metadata, without_metadata;
    CHECK(evaluation_only_person_ids[0] == evaluation_only_person_ids[2]);
    CHECK(with_metadata.reset(4) && without_metadata.reset(4));
    CHECK(with_metadata.unite(0, 1) && with_metadata.unite(2, 3));
    CHECK(without_metadata.unite(0, 1) && without_metadata.unite(2, 3));
    for (std::size_t i = 0; i < 4; ++i) {
        std::size_t a = 99, b = 99;
        CHECK(with_metadata.find(i, &a) && without_metadata.find(i, &b));
        CHECK(a == b);
    }
    return true;
}

static bool uf10() {
    UnionFind uf;
    const std::size_t count = 10000;
    CHECK(uf.reset(count));
    for (std::size_t i = 0; i < count; i += 2) CHECK(uf.unite(i, i + 1));
    CHECK(uf.component_count() == count / 2);
    for (std::size_t i = 0; i < count; ++i) {
        std::size_t root = count, size = 0;
        CHECK(uf.find(i, &root) && root < count);
        CHECK(uf.test_parent(i) < count);
        CHECK(uf.component_size(i, &size) && size == 2);
        CHECK(root == i - i % 2);
    }
    return true;
}

static bool uf11() {
    UnionFind uf;
    CHECK(uf.reset(3) && uf.unite(0, 1));
    const std::size_t before_count = uf.component_count();
    const std::size_t before_parent = uf.test_parent(1);
    std::size_t output = 99;
    CHECK(!uf.find(3, &output) && output == 99);
    CHECK(!uf.find(0, nullptr));
    CHECK(!uf.component_size(3, &output) && output == 99);
    CHECK(!uf.component_size(0, nullptr));
    CHECK(!uf.unite(0, 3) && !uf.unite(3, 1));
    CHECK(uf.component_count() == before_count && uf.test_parent(1) == before_parent);
    CHECK(uf.component_size(1, &output) && output == 2);
    return true;
}

static bool uf12() {
    UnionFind uf;
    CHECK(uf.reset(4) && uf.unite(0, 1));
    allocations_before_failure = 1; // first temporary array succeeds; second fails
    CHECK(!uf.reset(10));
    CHECK(uf.element_count() == 4 && uf.component_count() == 3);
    std::size_t root = 99;
    CHECK(uf.find(1, &root) && root == 0);
    CHECK(uf.reset(2) && uf.element_count() == 2 && uf.component_count() == 2);
    UnionFind moved(static_cast<UnionFind&&>(uf));
    CHECK(uf.element_count() == 0 && moved.element_count() == 2);
    UnionFind assigned;
    CHECK(assigned.reset(3));
    assigned = static_cast<UnionFind&&>(moved);
    CHECK(moved.element_count() == 0 && assigned.element_count() == 2);
    assigned.clear();
    CHECK(assigned.element_count() == 0 && assigned.component_count() == 0);
    CHECK(assigned.reset(1) && assigned.component_count() == 1);
    return true;
}

int main() {
    struct Case { const char* id; bool (*run)(); };
    const Case cases[] = {{"UF-01", uf01}, {"UF-02", uf02}, {"UF-03", uf03},
                          {"UF-04", uf04}, {"UF-05", uf05}, {"UF-06", uf06},
                          {"UF-07", uf07}, {"UF-08", uf08}, {"UF-09", uf09},
                          {"UF-10", uf10}, {"UF-11", uf11}, {"UF-12", uf12}};
    int passed = 0;
    for (std::size_t i = 0; i < sizeof(cases) / sizeof(cases[0]); ++i) {
        const bool ok = cases[i].run();
        std::cout << (ok ? "PASS " : "FAIL ") << cases[i].id << '\n';
        if (ok) ++passed;
    }
    std::cout << passed << "/12 passed\n";
    return passed == 12 ? 0 : 1;
}
