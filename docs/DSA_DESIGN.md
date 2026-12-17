# DSA Design — Custom Structures

All required project structures must be implemented by the project, with source/header files under root `templates/` as approved. This is a design inventory, not permission to use any particular API or STL facility.

## Required structures

### 1. Dynamic Array

Purpose: contiguous growable storage for gallery records, buckets or other approved sequences. The user explicitly gave a Dynamic Array instead of `std::vector` as an example.

**Approved Stage 1 contract (D-030; implementation waits for Stage 2):**

- `DynamicArray<T>` owns contiguous raw storage. `T` must be copy-constructible and have a non-throwing destructor; it need not be default-constructible. Only indices `[0, size)` contain constructed elements. An empty array has `size = capacity = 0`.
- Public API: default constructor; copy constructor/assignment; `noexcept` move constructor/assignment; destructor; `std::size_t size() const`, `std::size_t capacity() const`, `bool reserve(std::size_t minimum_capacity)`, `bool push_back(const T& value)`, `T* get(std::size_t index)` plus `const T* get(std::size_t index) const`, and `void clear()`. `get` returns `nullptr` for an invalid index. `reserve` never shrinks; `clear` destroys stored elements, sets size to zero and retains capacity. No insert, erase, iterator or unchecked indexing API is approved.
- `push_back` starts at capacity 1 and doubles capacity when full, checking arithmetic overflow before allocation. `reserve(n)` sets capacity to `n` when `n` exceeds current capacity. Capacity is never less than size. A successful append increases size by one and preserves the old values, including when the appended value aliases an existing element.
- `reserve` and `push_back` return `false` for capacity overflow, allocation failure or element-copy failure; on failure, size, capacity and existing values remain unchanged and no memory leaks. No exception-library type is introduced. Copy construction and copy assignment make independent deep copies; if allocation or element copying throws, the exception propagates, the source and assignment target stay unchanged, and temporary storage is cleaned up. Self-copy assignment is safe. Move construction and move assignment transfer ownership in O(1), leave the source empty, and do not copy elements. Destruction releases all constructed elements and storage exactly once.
- Expected costs: `size`, `capacity`, `get` and move ownership are O(1); `clear`, copy and growing `reserve` are O(n); `push_back` is amortized O(1), worst-case O(n) on growth. Storage is O(capacity × sizeof(T)) plus constant metadata. Use only D-029 facilities and project-owned memory logic; do not wrap an STL container.

### 2. Custom Hash Table

Purpose: map a K-bit signature key to a bucket. Each bucket stores all Face IDs/record indices that share that signature within one LSH table.

Open contract: separate chaining vs open addressing; custom key representation; collision resolution; load factor/growth; deletion (possibly unnecessary); bucket storage; resize/rehash policy; average/worst-case behavior.

### 3. Custom Max Heap

Purpose: re-rank candidates by cosine similarity and return the agreed top-r results.

Open contract: entry type (score + Face ID/record index), tie-breaking, build-heap vs repeated insertion, extract API, whether all candidates are heapified or a bounded strategy is used. Do not silently replace this with `std::priority_queue` or `std::sort`.

### 4. Custom Union-Find (selected)

Purpose: cluster photos belonging to the same person and let a query resolve to a group of gallery photos. The user explicitly selected Union-Find. Parent/rank-or-size arrays, path compression and union policy must be designed and tested. Pair generation and the criterion that triggers a union remain open; see `CLUSTERING_PLAN.md`.

## Other helpers

A custom bit-signature key/bit array or a fixed-size 128-float record representation may be needed. Do not create additional custom containers or abstractions without establishing their need and approval.

## No-STL rule

No STL container/algorithm may be used as the implementation of a required custom structure. D-029 permits only language `new`/`delete` and the listed non-container headers/facilities: `<string>` for IDs/messages/serialization; `<iostream>`, `<fstream>`, `<sstream>` for I/O; `<cmath>`, `<limits>`, `<cstdint>`, `<cstddef>`, `<new>` and `<utility>` for move utilities. These cannot be used to wrap or replace a required custom structure. STL containers/algorithms, smart pointers, exception-library types, and C file/memory APIs are not approved for use. Ask before using another facility. Structure ownership and error semantics remain open.

## Required explanation

For every implemented structure document: invariant, public operations, ownership, error behavior, best/average/worst time complexity where applicable, memory overhead, tests and why it is appropriate for this project.
