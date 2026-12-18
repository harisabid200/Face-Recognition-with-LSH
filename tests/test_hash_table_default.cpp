#include <cstdint>
#include <iostream>
#include "../templates/hash_table.hpp"

int main() {
    const std::uint8_t bytes[] = {0xA5};
    SignatureKey key;
    if (!key.assign(8, bytes, 1)) return 1;
    HashTable table;
    if (!table.insert(key, 12)) return 1;
    const DynamicArray<std::size_t>* bucket = table.find(key);
    if (bucket == nullptr || bucket->size() != 1 || *bucket->get(0) != 12) return 1;
    std::cout << "PASS Hash Table production allocation path\n";
    return 0;
}
