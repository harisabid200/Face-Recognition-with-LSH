# DSA Design — Custom Structures

All required project structures must be implemented by the project, with source/header files under root `templates/` as approved. This is a design inventory, not permission to use any particular API or STL facility.

## Required structures

### 1. Dynamic Array

Purpose: contiguous growable storage for gallery records, buckets or other approved sequences. The user explicitly gave a Dynamic Array instead of `std::vector` as an example.

Open contract: generic `DynamicArray<T>` or concrete type; capacity growth; append/access/insert/remove/clear; bounds policy; copy/move semantics; ownership/destruction; iterator policy; exception policy.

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
