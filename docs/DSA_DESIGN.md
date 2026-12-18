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

**Approved Stage 1 contract (D-031; implementation waits for Stage 2):**

- Each LSH table owns a separate custom hash table. A `SignatureKey` owns a bit count `K` and `ceil(K/8)` packed bytes; it supports keys longer than 64 bits without imposing a fixed project K maximum. Numbered bit position `i` lives in byte `i/8` at bit `i%8`; unused high bits of the final byte are zero. Equal keys have equal bit counts and bytes. A table rejects a key whose byte count or padding is inconsistent with its bit count. D-041 maps hyperplane `j` to packed bit `j`; the table treats valid packed bytes as opaque and does not select the D-042 K/L grid or hyperplane order.
- A custom 32-bit FNV-1a byte hash chooses the slot: start at `0x811C9DC5`; for each of eight little-endian bytes of `K`, then each packed signature byte, compute `(hash XOR byte) * 0x01000193` modulo `2^32`; use `hash % slot_count`. Full key equality, not hash equality, determines bucket identity. The constants and XOR-then-multiply order follow [RFC 9923](https://datatracker.ietf.org/doc/html/rfc9923). Hash collisions are resolved by project-owned separate-chaining nodes, never by overwriting a distinct key.
- Each node owns its key and a `DynamicArray<std::size_t>` of gallery record indices. Face IDs remain in the gallery records; this table stores compact indices. Repeated insertion of an index into the same key appends another entry. The index builder should insert each gallery record once per LSH table; later candidate retrieval removes duplicates across and within buckets. No STL container is used for slots, chains or buckets.
- Public table operations are `bool insert(const SignatureKey& key, std::size_t record_index)`, `const DynamicArray<std::size_t>* find(const SignatureKey& key) const`, `std::size_t key_count() const`, `std::size_t slot_count() const`, and `void clear()`. `find` returns `nullptr` for a missing or invalid key. A returned bucket pointer must not be retained across a table mutation or destruction. Deletion of an individual key/index is outside the initial API. Copy is disabled; move transfers ownership, and destruction releases every node, key, bucket and slot allocation. A moved-from table is valid and empty, with slots allocated lazily on its next insertion.
- A new table starts with 8 slots. Inserting a new distinct key that would make `key_count > 3 * slot_count / 4` doubles the slot count and rehashes all nodes before adding the key; appending to an existing bucket does not trigger this threshold. Slot-count arithmetic overflow or allocation/append failure makes `insert` return `false` without losing existing entries or leaking memory. `clear` removes all keys and indices while retaining the current slot array. A failed insertion may leave a completed rehash in place, but all previous key/bucket contents remain accessible and unchanged.
- Let `b = ceil(K/8)`, `u` be distinct keys and `m` be entries in a matched bucket. Hashing and full-key comparison cost O(b). With a suitably distributed hash and bounded load factor, expected lookup is O(b); worst case under collisions is O(u * b). An existing-key insert adds amortized O(1) bucket append work, with O(m) worst-case bucket growth. Rehash is O(u * b). Storage is O(slot_count + total key bytes + total bucket entries + node overhead). These are design bounds, not measured performance claims.

### 3. Custom Max Heap

Purpose: re-rank candidates by cosine similarity and return the agreed top-r results.

**Approved Stage 1 contract (D-032; implementation waits for Stage 2):**

- Each `ScoreEntry` contains a finite `double score` and `std::size_t record_index`; it carries no Person ID. The Max Heap owns a custom `DynamicArray<ScoreEntry>` containing all already-deduplicated scored face candidates. Candidate deduplication occurs before heap construction; the heap does not scan for duplicate indices.
- Priority is greater score first. For exactly equal scores (including `+0.0` versus `-0.0`), smaller stable gallery record index has priority. No epsilon tie is used, preserving a transitive comparator. Both LSH and exact search use this same face-level comparator and frozen gallery order. Group selection from ranked faces remains a separate decision.
- Public operations are `bool build(const DynamicArray<ScoreEntry>& entries)` using bottom-up heapify, `bool push(const ScoreEntry& entry)`, `const ScoreEntry* peek() const`, `bool pop(ScoreEntry* out)`, `std::size_t size() const` and `void clear()`. `peek` returns `nullptr` on empty; `pop` returns false for empty heap or null output without mutation. A pointer from `peek` is invalid after mutation. Copy is disabled; move transfers ownership. `clear` empties the heap and retains its storage capacity.
- `build` replaces the heap only on full success; invalid non-finite scores or allocation failure return false and leave the old heap unchanged. `push` rejects a non-finite score or allocation failure with false and no mutation. D-051 requires cosine producers to clamp only an overshoot within `1e-12` of an endpoint and reject larger out-of-range scores before heap insertion; the heap does not change scores. Heap construction and mutations preserve the parent-priority invariant; no STL heap, sort or container substitutes for the custom structure.
- To return top-r faces, the caller builds the heap from all `c` scored candidates, then pops `min(r,c)` times. `r = 0` yields no results; `r > c` yields all c. The API does not set a numeric default or maximum r. Bottom-up build costs O(c), `peek` O(1), `push` and nonempty `pop` O(log c), top-r extraction O(r log c) up to c, and owned storage O(c).

### 4. Custom Union-Find (selected)

Purpose: maintain predicted components of gallery photo records and let an accepted query resolve to a component. The user explicitly selected Union-Find.

**Approved Stage 1 primitive contract (D-034; implementation waits for Stage 2):**

- `UnionFind` owns two custom `DynamicArray<std::size_t>` arrays: `parent[i]` and `root_size[i]`. Its element indices are frozen gallery record indices in `[0,n)`. Initially `parent[i] = i`, `root_size[i] = 1`, and the component count is n. Only a root's size is authoritative. Every parent chain terminates at a root; the sum of root sizes is n. No Person ID enters this structure.
- Public API: default empty construction; `bool reset(std::size_t n)`; `bool find(std::size_t index, std::size_t* root)`; `bool unite(std::size_t a, std::size_t b)`; `bool component_size(std::size_t index, std::size_t* count)`; `std::size_t element_count() const`; `std::size_t component_count() const`; and `void clear()`. Copy is disabled; move transfers both arrays and counts, leaving the source empty. Destruction releases owned arrays. No STL disjoint-set or container substitutes for these arrays.
- `reset(n)` builds n singleton elements in temporary arrays and replaces the current state only after both are fully built. `reset(0)` succeeds with an empty universe. Capacity/allocation failure returns false and preserves the old state without leaks. `clear()` returns to an empty universe. There is no dynamic addition or removal after reset.
- `find` applies full path compression and writes the canonical root through a nonnull output pointer. `unite` first validates both indices, finds both roots, then attaches the smaller component under the larger one. On equal sizes, the smaller root index wins. A successful new union reduces the component count by one and adds the sizes; repeating a union in the same component succeeds without changing counts. `component_size` returns the size of the index's current root. The root index is a deterministic implementation detail, not a Person ID or a promise that it represents the person.
- An invalid index or null output makes `find`/`component_size` return false without mutation. Invalid inputs make `unite` return false without mutation. Valid operations need no allocation after `reset` and return true, including an already-connected union. The caller can distinguish a new union by comparing component counts. `element_count` and `component_count` are O(1); `reset` and `clear` are O(n); `find`, `unite` and `component_size` are amortized O(alpha(n)) with path compression and union-by-size, with O(log n) worst-case height before compression and O(n) owned index storage. A caller can enumerate one component by scanning `[0,n)` and comparing roots; the grouping rule and its timing are later Stage 1 decisions.

D-046..D-049 specify co-bucket pair generation, inclusive finite-cosine edge criterion, required explicit tau for unlabeled predicted groups and static transactional builds. D-050 selects the top-ranked gallery match's complete component and returns all member Face IDs once in frozen gallery order, without adding the query to Union-Find. D-051 fails startup if a requested component build fails; D-052/D-053 define unverified group display in the service/API. Identity-aware calibration remains open pending valid labels; see `CLUSTERING_PLAN.md`. The primitive alone does not establish same-person truth.

## Other helpers

The owned packed `SignatureKey` is approved by D-031 for LSH hash-table keys. D-041 fixes which generated hyperplane becomes each numbered packed bit; it does not change the custom hash-table structure. A fixed-size 128-float record representation or any other helper still requires its own need and approval. Do not create additional custom containers or abstractions silently.

## No-STL rule

No STL container/algorithm may be used as the implementation of a required custom structure. D-029 permits language `new`/`delete` and the listed non-container headers/facilities: `<string>` for IDs/messages/serialization; `<iostream>`, `<fstream>`, `<sstream>` for I/O; `<cmath>`, `<limits>`, `<cstdint>`, `<cstddef>`, `<new>` and `<utility>` for move utilities. D-041 additionally permits `<random>` only for `std::mt19937_64` and `std::normal_distribution<double>` in LSH hyperplane generation. D-043 additionally permits named `<chrono>` `steady_clock` and duration conversion facilities for algorithm/build timing. These facilities cannot substitute for a custom DSA. STL containers/algorithms, smart pointers, exception-library types, and C file/memory APIs remain unapproved. Ask before using another facility.

## Required explanation

For every implemented structure document: invariant, public operations, ownership, error behavior, best/average/worst time complexity where applicable, memory overhead, tests and why it is appropriate for this project.
