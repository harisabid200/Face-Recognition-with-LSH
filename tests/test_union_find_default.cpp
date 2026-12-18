#include <iostream>
#include "../templates/union_find.hpp"

int main() {
    UnionFind uf;
    if (!uf.reset(3) || !uf.unite(0, 1)) return 1;
    std::size_t root = 99, size = 0;
    if (!uf.find(1, &root) || root != 0) return 1;
    if (!uf.component_size(0, &size) || size != 2) return 1;
    std::cout << "PASS Union-Find production allocation path\n";
    return 0;
}
