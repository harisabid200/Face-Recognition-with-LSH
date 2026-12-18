#include <iostream>
#include "../templates/max_heap.hpp"

int main() {
    MaxHeap heap;
    const ScoreEntry low = {0.2, 8}, high = {0.9, 2};
    if (!heap.push(low) || !heap.push(high)) return 1;
    ScoreEntry out = {0, 0};
    if (!heap.pop(&out) || out.record_index != 2) return 1;
    std::cout << "PASS Max Heap production allocation path\n";
    return 0;
}
