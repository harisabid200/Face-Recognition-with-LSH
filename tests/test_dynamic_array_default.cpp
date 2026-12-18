#include <cstdint>
#include <iostream>
#include "../templates/dynamic_array.hpp"

struct alignas(64) Wide {
    int value;
    explicit Wide(int v) : value(v) {}
    Wide(const Wide& other) : value(other.value) {}
    ~Wide() noexcept {}
};

int main() {
    DynamicArray<int> values;
    int first = 12;
    if (!values.push_back(first) || !values.push_back(*values.get(0))) return 1;
    if (values.size() != 2 || values.capacity() != 2) return 1;
    if (*values.get(0) != 12 || *values.get(1) != 12) return 1;
    DynamicArray<int> copy(values);
    if (copy.get(0) == values.get(0) || *copy.get(1) != 12) return 1;
    DynamicArray<Wide> wide;
    Wide item(7);
    for (int i = 0; i < 3; ++i) {
        if (!wide.push_back(item)) return 1;
        if (reinterpret_cast<std::uintptr_t>(wide.get(i)) % alignof(Wide) != 0) return 1;
    }
    std::cout << "PASS Dynamic Array production allocation path\n";
    return 0;
}
